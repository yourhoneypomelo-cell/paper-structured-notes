# -*- coding: utf-8 -*-
"""AnchorNote extraction: turn a material file into pages of lines (PDF) or typed units (other formats).

The evaluator image is not published, so PDF extractors are probed at run time and tried in order:
PyMuPDF, pdfplumber, pdfminer.six, pypdf, the pdftotext command. OCR runs only when a page has no text
layer and tesseract is present. Every step works under a time budget and reports what it did not reach.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

from an_common import read_bytes, read_json, sha256_file
from an_formats import PUA_SYMBOL, RAISED_RUN, SYMBOL_PUA, symbol_text  # noqa: E402
from an_formats import clean_line, units_from_bytes, units_from_docx, units_from_json

# Tried in this order: the two fast extractors with exact line boxes first, then the slower ones.
PDF_BACKENDS = ["pymupdf", "pdftotext", "pdfplumber", "pdfminer", "pypdf"]
_PROBE = {}


class PdfEncrypted(Exception):
    pass


# ----------------------------------------------------------------------------- probing

def _import_fitz():
    try:
        import pymupdf as fitz  # PyMuPDF 1.24.3 and later
        if hasattr(fitz, "open"):
            return fitz
    except Exception:
        pass
    try:
        import fitz
        if hasattr(fitz, "open") and (hasattr(fitz, "Document") or hasattr(fitz, "VersionBind")):
            return fitz
    except Exception:
        pass
    return None


_DIST_NAMES = {"pdfminer": "pdfminer.six", "PIL": "Pillow", "pymupdf": "PyMuPDF", "fitz": "PyMuPDF"}


def _module_version(name):
    """Version of an installed module without importing it (imports of PDF libraries are slow)."""
    try:
        import importlib.util
        if importlib.util.find_spec(name) is None:
            return None
    except Exception:
        return None
    try:
        try:
            from importlib import metadata
        except ImportError:  # Python 3.7
            import importlib_metadata as metadata
        return metadata.version(_DIST_NAMES.get(name, name))
    except Exception:
        return "installed"


_AVAIL = {}
_WHICH = {}
_OCR = {}


def which(exe):
    """Path of a command, looked up once. A PATH search is slow on some systems, so nothing is probed early."""
    if exe not in _WHICH:
        _WHICH[exe] = shutil.which(exe)
    return _WHICH[exe]


def _has_module(name):
    try:
        import importlib.util
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def backend_available(name):
    """Whether one PDF extractor can be used here. Checked on first need and cached."""
    if name not in _AVAIL:
        if name == "pymupdf":
            ok = _import_fitz() is not None
        elif name == "pdfplumber":
            ok = _has_module("pdfplumber")
        elif name == "pdfminer":
            ok = _has_module("pdfminer")
        elif name == "pypdf":
            ok = _has_module("pypdf") or _has_module("PyPDF2")
        elif name == "pdftotext":
            ok = which("pdftotext") is not None
        else:
            ok = False
        _AVAIL[name] = bool(ok)
    return _AVAIL[name]


def ocr_tools():
    """OCR facts of this machine, probed on first need: tesseract, its languages, a page renderer."""
    if _OCR:
        return _OCR
    info = {"available": False, "languages": [], "render": None, "tesseract": which("tesseract"), "pdftoppm": None}
    if info["tesseract"]:
        code, out, _ = _run([info["tesseract"], "--list-langs"], 15)
        langs = [l.strip() for l in out.decode("utf-8", errors="replace").splitlines()[1:] if l.strip()]
        if code == 0 and langs:
            info["languages"] = langs
            info["available"] = True
            if backend_available("pymupdf"):
                info["render"] = "pymupdf"
            else:
                info["pdftoppm"] = which("pdftoppm")
                info["render"] = "pdftoppm" if info["pdftoppm"] else None
    _OCR.update(info)
    return _OCR


def _run(cmd, timeout=20, stdin=None):
    """Run a command without a shell. Returns (code, stdout bytes, stderr text). Never raises."""
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, input=stdin)
        return proc.returncode, proc.stdout, proc.stderr.decode("utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return -9, b"", "timed out after %ss" % timeout
    except Exception as exc:
        return -1, b"", str(exc)


def probe_tools(refresh=False):
    """Full inventory of this machine, for `doctor`. A normal run probes lazily and never calls this."""
    if _PROBE and not refresh:
        return _PROBE
    info = {"python": sys.version.split()[0], "platform": sys.platform, "modules": {}, "commands": {},
            "pdf_backends": [], "ocr": {}}
    version = _module_version("pymupdf") or _module_version("fitz")
    if version and _import_fitz() is not None:
        info["modules"]["pymupdf"] = version
    for name in ("pdfplumber", "pdfminer", "pypdf", "PyPDF2", "pytesseract", "PIL"):
        version = _module_version(name)
        if version:
            info["modules"][name] = version
    for exe in ("pdftotext", "pdftoppm", "pdfinfo", "tesseract", "mutool", "soffice", "libreoffice"):
        path = which(exe)
        if path:
            info["commands"][exe] = path
    info["pdf_backends"] = [name for name in PDF_BACKENDS if backend_available(name)]
    info["ocr"] = dict(ocr_tools())
    _PROBE.clear()
    _PROBE.update(info)
    return _PROBE


# ----------------------------------------------------------------------------- PDF backends

def _line(text, x0=None, y0=None, x1=None, y1=None, size=None, bold=False, blk=-1):
    return {"text": text, "x0": x0, "y0": y0, "x1": x1, "y1": y1, "size": size, "bold": bool(bold), "blk": blk}


_BOLD_FONT = re.compile(r"bold|black|heavy|demi|[-_]medi(?:ital)?$|cmbx|sfbx|[-_,.]bd?$|bx\d|-semibold|ubuntu-b$",
                        re.I)
# Chinese typesetting marks headings with a heading typeface (黑体) at body size instead of a bold
# weight: SimHei, STHeiti, FZHei-B01, HYHeiTi, 方正黑体. 'YaHei' is a screen text face and is left out.
# Founder typesetting, which most mainland journals use, names its faces by initials: FZHTK and FZHTJW
# are 黑体, FZDHTK 大黑, FZCHTK 粗黑 (FZSSK is the text face 书宋, FZKTK 楷体, FZFSK 仿宋).
_HEADING_FACE = re.compile(u"(?<!ya)hei(?:ti)?(?![a-z])|黑体|黑简|大黑|粗黑|dahei|xihei|^fz[dcxz]?ht", re.I)


def is_bold_font(name):
    """Whether a font name denotes a bold face or a heading typeface.

    Names differ by foundry: 'Times-Bold', 'NimbusRomNo9L-Medi' (the bold of that family), 'CMBX10'
    (Computer Modern bold extended), 'Arial,Bold', 'AdvOT-B', and for Chinese 'SimHei' or 'STHeiti'.
    The subset prefix 'ABCDEF+' is dropped.
    """
    name = str(name or "")
    if "+" in name:
        name = name.split("+", 1)[1]
    return bool(_BOLD_FONT.search(name) or _HEADING_FACE.search(name))


def bold_share(spans):
    """Share of a line that is set bold or in a heading face, counted over the characters that show it.

    A Chinese heading is set in a heading face, its section number and the Latin words in it in the
    Latin companion face, which has no bold name: '2.3 冷却液加热的影响', '5.1 入口Reynolds 数对 ... 的影响'.
    So where a line holds Chinese characters they decide; elsewhere the letters do, and digits,
    signs and spaces never count.
    """
    counts = {"han": [0, 0], "letter": [0, 0], "any": [0, 0]}
    for span in spans:
        is_bold = bool((span.get("flags", 0) & 16) or is_bold_font(span.get("font")))
        for ch in span.get("text", ""):
            if ch.isspace():
                continue
            kinds = ["any"]
            if u"\u4e00" <= ch <= u"\u9fff":
                kinds.append("han")
            if ch.isalpha():
                kinds.append("letter")
            for kind in kinds:
                counts[kind][1] += 1
                counts[kind][0] += 1 if is_bold else 0
    for kind, least in (("han", 2), ("letter", 1), ("any", 1)):
        if counts[kind][1] >= least:
            return counts[kind][0] / float(counts[kind][1])
    return 0.0


_RAISED_RUN = RAISED_RUN
# fonts whose private-use code points are pictures, not Symbol-font letters
_DINGBAT_FONT = re.compile(u"wingding|webding|dingbat|marlett", re.I)
# The Symbol font and the fonts made after it (the Euclid Symbol of MathType) hold Greek letters where a
# text font holds Latin ones, and no Latin letter at all. A file whose character map says otherwise
# gives 's' for a sigma and 'W' for an omega: 'ds/dW' where the page prints dσ/dΩ.
_SYMBOL_FONT = re.compile(u"(?:^|\\+)(?:euclid ?symbol|symbol(?:mt|ps)?|mt ?symbol)(?:$|[-,])", re.I)
_SYMBOL_LETTERS = dict((code, SYMBOL_PUA[0xF000 + code]) for code in
                       list(range(0x41, 0x5B)) + list(range(0x61, 0x7B)))
# The font of Founder typesetting that holds the pieces of tall brackets stores them at the codes the
# Symbol font uses, and its character map calls them accented letters: the three pieces of a brace
# read 'ì í î' with 'ï' between them. The top piece is written as the bracket; the others say nothing more.
_PIECE_FONT = re.compile(u"(?:^|\\+)FZS_Extra", re.I)
_PIECE_LETTERS = dict((code, SYMBOL_PUA.get(0xF000 + code, u"")) for code in range(0xE6, 0xFF))
_PIECE_LETTERS[0xE02E] = u"\u2016"      # the bar of a norm


def glyph_number_fonts(blocks):
    """Fonts of a page whose text is glyph numbers and not characters. Returns a set of font names.

    A drawing program can embed a Chinese font under the name of the character map it was read with
    ('FZSSK--GBK1-0-GBK-EUC-H...') and no map back to characters. Its text is then the numbers of its
    glyphs: the digits and blanks of a figure label come out below the printable range (as control
    characters, or as U+FFFD), its letters shifted ('FEED' reads "'&&%"), and its Chinese characters
    as whatever has that number. Such a font is known by its name and by a tenth or more of what it
    sets being unreadable; nothing it sets can be read, so all of it is written as U+FFFD.
    """
    counts = {}
    for block in blocks:
        for raw in block.get("lines", []) if block.get("type", 0) == 0 else []:
            for span in raw.get("spans", []):
                name = span.get("font") or ""
                if not _CMAP_NAMED_FONT.search(name):
                    continue
                entry = counts.setdefault(name, [0, 0])
                for ch in span.get("text", ""):
                    if ch in u" \t\n\r\u00a0":
                        continue
                    entry[1] += 1
                    entry[0] += 1 if (u"\x01" <= ch <= u"\x1f" or ch == u"\ufffd") else 0
    return set(name for name, (odd, total) in counts.items() if odd >= 3 and odd >= 0.1 * total)


# the name of a character map of the Adobe collections inside a font name
_CMAP_NAMED_FONT = re.compile(u"-(?:EUC|UCS2|UTF16|RKSJ|B5)-[HV]|(?:GBK2K|B5pc|GBpc)-[HV]")
_NOT_BLANK = re.compile(u"\\S")


def glyph_rows(top, bottom, baseline, size):
    """Top and bottom of a run of text whose box is far taller than its type: where the glyphs are.

    The box of a run is as tall as the ascent and descent its font declares. A box up to 1.6 times
    the size is that of an ordinary font and is returned as it is. A taller one is cut to the room
    glyphs take around their baseline, 1.1 of the size above it and 0.35 below.
    """
    if size <= 0 or bottom - top <= 1.6 * size:
        return top, bottom
    high, low = max(top, baseline - 1.1 * size), min(bottom, baseline + 0.35 * size)
    return (high, low) if low - high >= 0.5 * size else (top, bottom)


def _turn_page(page, sideways, unsure=False):
    """Read a page whose text is set at a right angle in the frame of that text. Returns the page.

    `sideways` holds (direction, line) for the lines that run up ('up') or down the page. When they
    are most of the page, a wide table turned on its side, every such line gets the box it has once
    the page is turned so that the text reads from left to right, and the page gets the width and
    the height of that frame. The box on the page as it is printed stays in line["box"] and the
    size of the printed page in page["size0"], for the rectangles in the index. The few upright
    lines of such a page are its running header and page number and are dropped. A page with only a
    little turned text (axis labels, a stamp in the margin) is left as it is; that text is not
    read, and page["turned_chars"] says how much of it there is.
    """
    chars = {}
    for direction, line in sideways:
        chars[direction] = chars.get(direction, 0) + len(line["text"])
    if not chars:
        return page
    direction = max(chars, key=lambda k: chars[k])
    upright = sum(len(l["text"]) for l in page["lines"])
    # (where the direction is only guessed from the shape of a line, the short cells of a turned table
    # count among the upright lines, so the turned text need only outweigh them)
    if chars[direction] < 200 or chars[direction] < (1 if unsure else 3) * upright:
        page["turned_chars"] = sum(chars.values())
        return page
    width, height = page["width"], page["height"]
    lines = []
    if unsure:
        # An extractor that reports boxes and no direction shows a turned line by its shape, tall and
        # narrow. A short cell ('2.85') is not tall, so it arrived among the upright lines: on a page
        # that is turned, everything outside the header and the footer is turned with it.
        sideways = list(sideways) + [(direction, line) for line in page["lines"]
                                     if line["y1"] >= 0.085 * height and line["y0"] <= 0.915 * height]
    for way, line in sideways:
        if way != direction:
            continue
        x0, y0, x1, y1 = line["x0"], line["y0"], line["x1"], line["y1"]
        line["box"] = [x0, y0, x1, y1]
        if direction == "up":   # reads from the foot of the page to its head; rows follow from left to right
            line["x0"], line["x1"], line["y0"], line["y1"] = height - y1, height - y0, x0, x1
            if line.get("words"):
                line["words"] = sorted(([round(height - w[4], 1), round(height - w[3], 1), w[2]]
                                        for w in line["words"] if len(w) >= 5), key=lambda w: w[0]) or None
        else:                   # reads from the head to the foot; rows follow from right to left
            line["x0"], line["x1"], line["y0"], line["y1"] = y0, y1, width - x1, width - x0
            if line.get("words"):
                line["words"] = sorted(([round(w[3], 1), round(w[4], 1), w[2]]
                                        for w in line["words"] if len(w) >= 5), key=lambda w: w[0]) or None
        if not line.get("words"):
            line.pop("words", None)
        lines.append(line)
    page["lines"] = lines
    page["turned"] = direction
    page["size0"] = [width, height]
    page["width"], page["height"] = height, width
    return page


def _pdf_pymupdf(path, budget, password, start=0):
    fitz = _import_fitz()
    doc = fitz.open(path)
    info = {"encrypted": bool(getattr(doc, "is_encrypted", False)), "password_used": False, "restricted": []}
    if getattr(doc, "needs_pass", False):
        if not doc.authenticate(password or ""):
            doc.close()
            raise PdfEncrypted("a password is required to open the file")
        info["password_used"] = bool(password)
    meta = doc.metadata or {}
    if meta.get("encryption"):
        # a PDF with only an owner password opens without one but is still an encrypted file
        info["encrypted"] = True
        info["encryption"] = str(meta.get("encryption"))
    try:
        perms = int(doc.permissions)
        for name, label in (("PDF_PERM_COPY", "copy and extract"), ("PDF_PERM_PRINT", "print"),
                            ("PDF_PERM_MODIFY", "modify")):
            bit = getattr(fitz, name, None)
            if bit and info["encrypted"] and not perms & bit:
                info["restricted"].append(label)
    except Exception:
        pass
    try:
        toc = doc.get_toc(simple=True)
    except Exception:
        toc = []
    flags = 0
    for name in ("TEXT_PRESERVE_WHITESPACE", "TEXT_MEDIABOX_CLIP"):
        flags |= getattr(fitz, name, 0)
    pages = []
    pending = []
    count = doc.page_count
    # A font that one page shows to hold glyph numbers holds them on every page: a page with three
    # labels of a chart shows too little of it to tell. Looked for only in files that have such a font.
    doc_unreadable = set()
    try:
        suspect = [pno for pno in range(start, count)
                   if any(_CMAP_NAMED_FONT.search(str(item[3])) for item in doc.get_page_fonts(pno))][:60]
    except Exception:
        suspect = []
    if suspect:
        seen = []
        for pno in suspect:
            if budget.left() < 10:
                break
            try:
                seen += (doc[pno].get_text("dict", flags=flags) if flags else doc[pno].get_text("dict")).get("blocks", [])
            except Exception:
                continue
        doc_unreadable = glyph_number_fonts(seen)
        if doc_unreadable:
            # the fonts of one drawing: where one of them is glyph numbers, the others named this way are
            # too, however few characters they set ('9' for the 'X' of an axis, three times on a page)
            doc_unreadable |= set(span.get("font") for block in seen if block.get("type", 0) == 0
                                  for line in block.get("lines", []) for span in line.get("spans", [])
                                  if _CMAP_NAMED_FONT.search(span.get("font") or ""))
    for pno in range(start, count):
        if budget.left() < 2:
            pending = list(range(pno + 1, count + 1))
            break
        page = doc[pno]
        try:
            data = page.get_text("dict", flags=flags) if flags else page.get_text("dict")
        except Exception:
            data = page.get_text("dict")
        lines = []
        sideways = []
        unreadable = glyph_number_fonts(data.get("blocks", [])) | doc_unreadable
        for block in data.get("blocks", []):
            if block.get("type", 0) != 0:
                continue
            for raw in block.get("lines", []):
                spans = raw.get("spans", [])
                # A raised run inside a line is marked with '^': '10' and a raised '5' must not read
                # '105', nor 'cm' and '−1' read 'cm−1' as if it were a difference, nor a citation
                # mark '12' after 'efficiency' read as part of a number. What the mark means (a power,
                # a unit, a reference) is for the reader; that the run is raised is a fact of the page.
                # Only a run that starts with a digit, a letter or a sign needs the mark: '[18-20]'
                # and footnote signs such as '*' cannot be mistaken for part of the word before them.
                pieces = []
                raised = False      # the run before this one was raised: one mark for 'cm' '−' '1'
                tail_raised = False
                lead_raised = False
                # A run is raised when the file says so, or when it is small and stands above the baseline
                # of the run that takes the most room on the line. Founder typesetting sets 'cm' and a
                # raised '-1' at half the size without the flag, and starts a new line object there.
                direction = raw.get("dir", (1.0, 0.0))
                wide = [s for s in spans if s.get("text", "").strip() and s.get("bbox")]
                ref = max(wide, key=lambda s: s["bbox"][2] - s["bbox"][0]) if wide else None
                ref_size = float(ref.get("size", 0) or 0) if ref else 0.0
                ref_base = ref["origin"][1] if (ref and ref.get("origin") and abs(direction[1]) <= 0.5) else None
                for span in spans:
                    piece = span.get("text", "")
                    font = span.get("font") or ""
                    if font in unreadable:
                        piece = _NOT_BLANK.sub(u"\ufffd", piece)
                    elif _SYMBOL_FONT.search(font):
                        piece = piece.translate(_SYMBOL_LETTERS)
                    elif _PIECE_FONT.search(font):
                        piece = piece.translate(_PIECE_LETTERS)
                    if PUA_SYMBOL.search(piece):
                        # before the test for a raised run: the minus of 'cm' '−' '1' is such a character
                        if _DINGBAT_FONT.search(span.get("font") or ""):
                            # a bullet when it opens the line, otherwise a picture that has no text
                            piece = PUA_SYMBOL.sub(u"\ufffd" if "".join(pieces).strip() else u"\u2022", piece)
                        else:
                            piece = symbol_text(piece)
                    if not piece.strip():
                        pieces.append(piece)
                        continue
                    sup = bool(span.get("flags", 0) & 1)
                    if not sup and ref_base is not None and span is not ref and span.get("origin"):
                        small = float(span.get("size", 0) or 0)
                        # (a third of the type size or more: raised runs stand 0.4 to 0.55 above the
                        # baseline; the lower half of a fraction that is itself an exponent stands 0.25
                        # above it, and marked alone it would turn a root into a square)
                        sup = 0 < small <= 0.8 * ref_size and span["origin"][1] <= ref_base - 0.33 * ref_size
                    sup = sup and len(piece.strip()) <= 12
                    if sup and not raised and _RAISED_RUN.match(piece.strip()):
                        if "".join(pieces).strip():
                            lead = len(piece) - len(piece.lstrip())
                            piece = piece[:lead] + "^" + piece[lead:]
                            tail_raised = True
                        else:
                            # the raised run opens this piece: whether it belongs to the piece before it
                            # on the row is known only when the rows are put together
                            lead_raised = True
                    elif not sup:
                        tail_raised = False
                    raised = sup
                    pieces.append(piece)
                text = clean_line("".join(pieces))
                if not text:
                    continue
                turned = None
                if abs(direction[1]) > 0.5:
                    # Text at a right angle: the stamp in the margin of an arXiv paper, the axis label of
                    # a plot, or a wide table turned on its side. It is kept apart, and read only when it
                    # turns out to be most of the page (_turn_page). Slanted text is a watermark.
                    if abs(direction[0]) > 0.2:
                        continue
                    turned = "up" if direction[1] < 0 else "down"
                # The run that takes the most room on the line gives the line its size and its
                # height. Counting characters instead lets a superscript citation '[18-20]' outvote
                # the four Chinese characters before it, and the box of the whole line is stretched
                # by one tall sign from a symbol font, which puts the line above the one before it.
                widths = {}
                for span in spans:
                    box = span.get("bbox")
                    if span.get("text", "").strip() and box:
                        key = round(float(span.get("size", 0)), 1)
                        widths[key] = widths.get(key, 0.0) + max(0.0, box[2] - box[0])
                if widths:
                    main_size = max(widths.items(), key=lambda kv: (kv[1], kv[0]))[0]
                    main = max((s for s in spans if round(float(s.get("size", 0)), 1) == main_size
                                and s.get("text", "").strip()), key=lambda s: len(s.get("text", "")))
                else:
                    main = max(spans, key=lambda s: len(s.get("text", "").strip()))
                # a line counts as bold only when nearly all of it is bold, so a bold run-in phrase
                # at the start of a paragraph does not turn the line into a heading
                bold = bold_share(spans) >= 0.9
                x0, y0, x1, y1 = raw.get("bbox", (None, None, None, None))
                main_box = main.get("bbox")
                if main_box and y0 is not None and main_box[3] > main_box[1] and not turned:
                    y0, y1 = max(y0, main_box[1]), min(y1, main_box[3])
                    # Some fonts declare an ascent and a descent far beyond their glyphs (the Latin face
                    # of Founder typesetting: 1.34 and 1.03 of the size), so a row that holds a Latin
                    # word is twice as tall as the rows around it and overlaps them. The baseline says
                    # where the glyphs are: at most 1.1 of the size above it and 0.35 below.
                    base = main.get("origin")
                    if base:
                        y0, y1 = glyph_rows(y0, y1, base[1], float(main.get("size", 0) or 0))
                entry = _line(text, x0, y0, x1, y1, round(float(main.get("size", 0)), 1), bold,
                              block.get("number", -1))
                entry["smax"] = round(max(float(s.get("size", 0)) for s in spans
                                          if s.get("text", "").strip() or len(spans) == 1), 1)
                if ref_base is not None:
                    entry["base"] = round(ref_base, 1)
                if lead_raised:
                    entry["raised_lead"] = True
                if ref_base is not None and len(pieces) == len(spans):
                    # A short run, a gap of about one character, then text: where the gap stands is kept,
                    # so that the row can be cut there when what stands before the gap turns out to be
                    # the number and the title of a section set at the start of its paragraph.
                    shown = [k for k, s in enumerate(spans) if pieces[k].strip() and s.get("bbox")]
                    for a, b in zip(shown, shown[1:]):
                        if spans[b]["bbox"][0] - spans[a]["bbox"][2] >= 0.9 * ref_size:
                            # ('1.3.3', a gap, '热力学模型', a gap, the text: the second gap is the one)
                            lead_text, rest_text = clean_line("".join(pieces[:b])), clean_line("".join(pieces[b:]))
                            if len(lead_text) > 24 or re.search(u"[。；，：:;,]", lead_text):
                                break
                            if len(lead_text) >= 2 and len(rest_text) >= 4:
                                entry.setdefault("gap_split", []).append(
                                    [lead_text, round(spans[a]["bbox"][2], 1), rest_text, round(spans[b]["bbox"][0], 1)])
                filled = [s for s in spans if s.get("text", "").strip()]
                if filled:
                    # the line starts in bold: a bold phrase may run on from the line above
                    entry["bold_lead"] = bool((filled[0].get("flags", 0) & 16) or is_bold_font(filled[0].get("font")))
                if len(filled) >= 2:
                    last = filled[-1]
                    tail = last.get("text", "").strip()
                    small = float(last.get("size", 0)) <= 0.8 * float(main.get("size", 0) or 1)
                    if ((last.get("flags", 0) & 1) or small) and re.match(u"^[\\d*†‡§,]{1,3}$", tail):
                        # a footnote mark set as superscript at the line end, with the '^' put before it
                        entry["tail_mark"] = ("^" + tail) if (tail_raised and text.endswith("^" + tail)) else tail
                if turned:
                    sideways.append((turned, entry))
                    continue
                lines.append(entry)
        try:
            images = len(page.get_images(full=False))
        except Exception:
            images = 0
        pages.append(_turn_page({"page": pno + 1, "width": float(page.rect.width), "height": float(page.rect.height),
                                 "lines": lines, "images": images, "ocr": False}, sideways))
    doc.close()
    version = getattr(fitz, "VersionBind", None) or getattr(fitz, "__version__", "")
    return {"extractor": "pymupdf %s" % version, "pages": pages, "page_count": count, "pending": pending,
            "meta": {"title": meta.get("title") or None, "author": meta.get("author") or None, "toc": toc},
            "info": info, "geometry": True}


def _group_words(words, page_height):
    """Group pdfplumber words into line segments; a wide gap starts a new segment (other column)."""
    words = sorted(words, key=lambda w: (round(w["top"] / 2.0), w["x0"]))
    rows = []
    for word in words:
        placed = False
        for row in rows[-6:]:
            ref = row[-1]
            if abs(ref["top"] - word["top"]) <= max(2.0, 0.35 * float(ref.get("size") or 9)):
                row.append(word)
                placed = True
                break
        if not placed:
            rows.append([word])
    lines = []
    for row in rows:
        row.sort(key=lambda w: w["x0"])
        segment = [row[0]]
        for word in row[1:]:
            size = float(segment[-1].get("size") or 9)
            # a gap wider than a stretched word space starts a new segment. The limit is kept low on
            # purpose: a column gutter must split (17 pt at 11 pt type), and pieces of one line that
            # are split by mistake are joined again later because they share a row
            if word["x0"] - segment[-1]["x1"] > max(7.0, 0.75 * size):
                lines.append(segment)
                segment = [word]
            else:
                segment.append(word)
        lines.append(segment)
    out = []
    for segment in lines:
        text = clean_line(" ".join(w["text"] for w in segment))
        if not text:
            continue
        sizes = sorted(float(w.get("size") or 0) for w in segment)
        chars = sum(len(w["text"]) for w in segment)
        bold_chars = sum(len(w["text"]) for w in segment if is_bold_font(w.get("fontname")))
        entry = _line(text, min(w["x0"] for w in segment), min(w["top"] for w in segment),
                      max(w["x1"] for w in segment), max(w["bottom"] for w in segment),
                      round(sizes[len(sizes) // 2], 1), bold_chars >= 0.9 * max(1, chars), -1)
        entry["smax"] = round(sizes[-1], 1)
        out.append(entry)
    out.sort(key=lambda l: (l["y0"], l["x0"]))
    return out


def _pdf_pdfplumber(path, budget, password, start=0):
    import pdfplumber
    try:
        pdf = pdfplumber.open(path, password=password or "")
    except Exception as exc:
        if "password" in str(exc).lower() or "PDFPasswordIncorrect" in type(exc).__name__:
            raise PdfEncrypted("a password is required to open the file")
        raise
    pages = []
    pending = []
    with pdf:
        count = len(pdf.pages)
        meta = pdf.metadata or {}
        for pno, page in enumerate(pdf.pages):
            if pno < start:
                continue
            if budget.left() < 2:
                pending = list(range(pno + 1, count + 1))
                break
            try:
                # rotated text (such as the arXiv stamp in the margin) is left out
                upright = page.filter(lambda obj: obj.get("object_type") != "char" or obj.get("upright", True))
            except Exception:
                upright = page
            words = None
            # the default tolerance of 3 pt swallows the narrow word spaces of tightly set lines;
            # a tolerance relative to the font size keeps the words apart (newer versions only)
            for kwargs in ({"x_tolerance_ratio": 0.15}, {"x_tolerance": 1.5}, {}):
                try:
                    words = upright.extract_words(keep_blank_chars=False, extra_attrs=["size", "fontname"],
                                                  **kwargs)
                    break
                except TypeError:
                    continue
                except Exception:
                    break
            if words is None:
                words = upright.extract_words()
            lines = _group_words(words, float(page.height)) if words else []
            pages.append({"page": pno + 1, "width": float(page.width), "height": float(page.height),
                          "lines": lines, "images": len(getattr(page, "images", []) or []), "ocr": False})
    return {"extractor": "pdfplumber %s" % getattr(pdfplumber, "__version__", ""), "pages": pages,
            "page_count": count, "pending": pending,
            "meta": {"title": meta.get("Title") or None, "author": meta.get("Author") or None, "toc": []},
            "info": {"encrypted": False}, "geometry": True}


def _pdf_pdfminer(path, budget, password, start=0):
    from pdfminer.high_level import extract_pages
    from pdfminer.layout import LTChar, LTTextBox, LTTextLine
    try:
        from pdfminer.layout import LTTextLineVertical
    except Exception:
        LTTextLineVertical = ()
    pages = []
    pending = []
    count = start
    try:
        total = None
        try:
            from pdfminer.pdfdocument import PDFDocument
            from pdfminer.pdfpage import PDFPage
            from pdfminer.pdfparser import PDFParser
            with open(path, "rb") as fh:
                total = sum(1 for _ in PDFPage.create_pages(PDFDocument(PDFParser(fh), password or "")))
        except Exception:
            total = None
        iterator = extract_pages(path, password=password or "", page_numbers=range(start, 100000))
        for offset, layout in enumerate(iterator):
            pno = start + offset
            if budget.left() < 2:
                pending = list(range(pno + 1, total + 1)) if total else ["%d+" % (pno + 1)]
                break
            count = pno + 1
            height = float(layout.height)
            lines = []
            for box_no, element in enumerate(layout):
                if not isinstance(element, LTTextBox):
                    continue
                for raw in element:
                    if not isinstance(raw, LTTextLine) or isinstance(raw, LTTextLineVertical):
                        continue
                    text = clean_line(raw.get_text())
                    if not text:
                        continue
                    chars = [ch for ch in raw if isinstance(ch, LTChar) and ch.get_text().strip()]
                    if chars and sum(1 for ch in chars if not getattr(ch, "upright", True)) * 2 > len(chars):
                        continue  # rotated text such as a margin stamp
                    sizes = sorted(round(float(ch.size), 1) for ch in chars) or [None]
                    bold = bool(chars) and sum(1 for ch in chars if is_bold_font(ch.fontname)) >= 0.9 * len(chars)
                    x0, y0, x1, y1 = raw.bbox
                    entry = _line(text, x0, height - y1, x1, height - y0, sizes[len(sizes) // 2], bold, box_no)
                    entry["smax"] = sizes[-1]
                    lines.append(entry)
            pages.append({"page": pno + 1, "width": float(layout.width), "height": height, "lines": lines,
                          "images": 0, "ocr": False})
    except Exception as exc:
        if "password" in str(exc).lower() or "PDFPasswordIncorrect" in type(exc).__name__:
            raise PdfEncrypted("a password is required to open the file")
        if not pages:
            raise
    import pdfminer
    return {"extractor": "pdfminer.six %s" % getattr(pdfminer, "__version__", ""), "pages": pages,
            "page_count": total or count, "pending": pending, "meta": {"title": None, "author": None, "toc": []},
            "info": {"encrypted": False}, "geometry": True}


def _pypdf_lines(page, height):
    """Lines of one page from pypdf's text visitor: text with position and font size.

    pypdf reports text chunks in content-stream order with their text matrix. Chunks that share a
    baseline form a line. The order of arrival is kept as the reading order, because a width is not
    reported and columns cannot be measured; the page is marked 'preordered' for the index.
    """
    chunks = []

    def visitor(text, cm, tm, font_dict, font_size):
        if not text or not text.strip():
            if text and "\n" in text and chunks:
                chunks[-1][5] = True
            return
        try:
            if abs(float(tm[1])) > abs(float(tm[0])):
                return  # rotated text such as a margin stamp
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            size = abs(float(font_size or 0)) * (abs(float(tm[3])) or 1.0) if font_size else 0.0
        except Exception:
            return
        font = str((font_dict or {}).get("/BaseFont", "")) if font_dict else ""
        chunks.append([float(x), float(y), size, text, is_bold_font(font), text.endswith("\n")])

    page.extract_text(visitor_text=visitor)
    lines = []
    current = None
    for x, y, size, text, bold, ends in chunks:
        same = current is not None and not current["ends"] and abs(y - current["y"]) <= max(1.0, 0.45 * (size or 9))
        if same:
            current["parts"].append(text)
            current["chars"] += len(text.strip())
            current["bold_chars"] += len(text.strip()) if bold else 0
            current["x0"] = min(current["x0"], x)
            current["sizes"].append(size)
        else:
            current = {"x0": x, "y": y, "parts": [text], "sizes": [size], "chars": len(text.strip()),
                       "bold_chars": len(text.strip()) if bold else 0, "ends": False}
            lines.append(current)
        current["ends"] = ends
    out = []
    for item in lines:
        text = clean_line("".join(item["parts"]))
        if not text:
            continue
        sizes = sorted(s for s in item["sizes"] if s) or [0.0]
        size = sizes[len(sizes) // 2]
        top = (height - item["y"] - 0.8 * size) if height else None
        entry = _line(text, item["x0"], top, item["x0"] + 0.5 * (size or 9) * len(text),
                      (top + 1.05 * size) if top is not None else None, round(size, 1) or None,
                      item["bold_chars"] >= 0.9 * max(1, item["chars"]), -1)
        entry["smax"] = round(sizes[-1], 1) or None
        out.append(entry)
    return out


def _pdf_pypdf(path, budget, password, start=0):
    try:
        import pypdf as lib
    except Exception:
        import PyPDF2 as lib
    reader = lib.PdfReader(path)
    info = {"encrypted": bool(getattr(reader, "is_encrypted", False))}
    if info["encrypted"]:
        try:
            ok = reader.decrypt(password or "")
        except Exception as exc:
            raise PdfEncrypted("cannot decrypt: %s" % exc)
        if not ok:
            raise PdfEncrypted("a password is required to open the file")
    pages = []
    pending = []
    count = len(reader.pages)
    positioned = 0
    for pno in range(start, count):
        if budget.left() < 2:
            pending = list(range(pno + 1, count + 1))
            break
        page = reader.pages[pno]
        box = getattr(page, "mediabox", None)
        width = float(box.width) if box is not None else None
        height = float(box.height) if box is not None else None
        lines = []
        try:
            lines = _pypdf_lines(page, height)
        except Exception:
            lines = []
        entry = {"page": pno + 1, "width": width, "height": height, "lines": lines, "images": 0, "ocr": False}
        if lines and height:
            entry["preordered"] = True
            positioned += 1
        else:
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""
            entry["lines"] = [l for l in (_line(clean_line(t)) for t in text.split("\n")) if l["text"]]
        pages.append(entry)
    meta = {}
    try:
        meta = dict(reader.metadata or {})
    except Exception:
        meta = {}
    return {"extractor": "%s %s" % (lib.__name__, getattr(lib, "__version__", "")), "pages": pages,
            "page_count": count, "pending": pending,
            "meta": {"title": meta.get("/Title") or None, "author": meta.get("/Author") or None, "toc": []},
            "info": info, "geometry": positioned > 0}


_BBOX_TAG = re.compile(r"<(page|block|line|word)\b([^>]*)>|</(page|block|line|word)>|([^<]+)")
_ATTR = re.compile(r'(\w+)="([^"]*)"')


def _pdfinfo_meta(path, password=None):
    """Title and author from `pdfinfo`, the companion of pdftotext; empty when it is not installed.

    pdftotext reports word boxes and no fonts, so the size of a line is only an estimate and the
    title cannot always be told from a label inside a figure. The title the file itself declares
    helps there; the index uses it only when the first page shows the same words.
    """
    meta = {"title": None, "author": None, "toc": []}
    exe = which("pdfinfo")
    if not exe:
        return meta
    cmd = [exe, "-enc", "UTF-8"]
    if password is not None:
        cmd += ["-upw", password]
    try:
        code, out, _ = _run(cmd + [path], 10)
    except Exception:
        return meta
    if code != 0:
        return meta
    for line in out.decode("utf-8", errors="replace").splitlines():
        key, _, value = line.partition(":")
        value = value.strip()
        if value and key.strip() == "Title":
            meta["title"] = value
        elif value and key.strip() == "Author":
            meta["author"] = value
    return meta


def _bbox_pages(text):
    """Pages of lines from the output of `pdftotext -bbox-layout`: one line per <line>, with its word boxes."""
    import html as html_mod
    pages = []
    page = None
    words = []
    spans = []
    word_box = None
    heights = []
    widths = []
    box = None
    blk = -1
    for match in _BBOX_TAG.finditer(text):
        tag, attrs, closing, data = match.groups()
        if tag == "page":
            values = dict(_ATTR.findall(attrs))
            page = {"page": len(pages) + 1, "width": float(values.get("width", 0) or 0),
                    "height": float(values.get("height", 0) or 0), "lines": [], "images": 0, "ocr": False}
            pages.append(page)
        elif tag == "block":
            blk += 1
        elif tag == "line":
            values = dict(_ATTR.findall(attrs))
            box = [float(values.get(k, 0) or 0) for k in ("xMin", "yMin", "xMax", "yMax")]
            words = []
            spans = []
            word_box = None
            heights = []
            widths = []
        elif tag == "word" and box is not None:
            values = dict(_ATTR.findall(attrs))
            word_box = None
            try:
                heights.append(float(values["yMax"]) - float(values["yMin"]))
                widths.append(float(values["xMax"]) - float(values["xMin"]))
                word_box = (float(values["xMin"]), float(values["xMax"]), heights[-1],
                            float(values["yMin"]), float(values["yMax"]))
            except (KeyError, ValueError):
                pass
        elif data is not None and box is not None and data.strip():
            words.append(html_mod.unescape(data.strip()))
            spans.append(word_box)
        elif closing == "line" and page is not None and box is not None:
            boxes = None
            if len(spans) == len(words) and all(s is not None for s in spans):
                boxes = []
                for span, word in zip(spans, words):
                    last = boxes[-1] if boxes else None
                    # small capitals arrive as a tall initial and the rest of the word, 'R' and
                    # 'EFERENCES'; a real one-letter word is as tall as its neighbour and set apart
                    if (last is not None and len(last[2]) == 1 and last[2].isupper() and len(word) >= 2
                            and word.isalpha() and word.isupper() and last[3] >= 1.12 * span[2]
                            and span[0] - last[1] <= 0.25 * last[3]):
                        last[1] = span[1]
                        last[2] += word
                    else:
                        boxes.append([span[0], span[1], word, span[2], span[3], span[4]])
                words = [b[2] for b in boxes]
            joined = clean_line(" ".join(words))
            # a rotated line (margin stamp) is a tall, narrow box whose words are taller than wide
            rotated = len(joined) > 6 and (box[3] - box[1]) > 3.0 * max(1.0, box[2] - box[0])
            if not rotated and heights and widths and len(joined) > 6:
                rotated = sum(heights) > 2.0 * sum(widths)
            if joined and rotated:
                # kept apart: read when it is most of the page, a table turned on its side (_turn_page).
                # Its words follow each other along the page, so their widths are its type size.
                entry = _line(joined, box[0], box[1], box[2], box[3],
                              round(sorted(widths)[len(widths) // 2] * 0.82, 1) if widths else None, False, blk)
                entry["smax"] = entry["size"]
                if boxes and len(boxes) >= 2:
                    entry["words"] = [[round(b[0], 1), round(b[1], 1), b[2], round(b[4], 1), round(b[5], 1)]
                                      for b in boxes]
                    upward = boxes[0][4] > boxes[-1][4]
                else:
                    upward = True
                page.setdefault("sideways", []).append(("up" if upward else "down", entry))
            elif joined:
                top, bottom = box[1], box[3]
                if boxes:
                    # The words that take most of the width of the line give its size and its height:
                    # the median word lets one superscript count as much as ten Chinese characters set
                    # as one word, and some fonts report boxes twice as tall as their glyphs (the Latin
                    # face of Founder typesetting), which a mixed line must not inherit.
                    # Where the line holds Chinese words, they speak for it: the faces Chinese is set in
                    # report honest boxes, and the Latin words of the line are set in the same size.
                    han = [b for b in boxes if sum(1 for ch in b[2] if u"\u4e00" <= ch <= u"\u9fff") >= 2]
                    classes = {}
                    for b in han or boxes:
                        classes[round(b[3] * 2) / 2.0] = classes.get(round(b[3] * 2) / 2.0, 0.0) + (b[1] - b[0])
                    tall = max(classes.items(), key=lambda kv: (kv[1], -kv[0]))[0]
                    chosen = [b for b in (han or boxes) if round(b[3] * 2) / 2.0 == tall]
                    top, bottom = min(b[4] for b in chosen), max(b[5] for b in chosen)
                    size = tall * 0.82
                else:
                    ordered = sorted(heights) or [box[3] - box[1]]
                    size = ordered[len(ordered) // 2] * 0.82
                # (the smaller of two measures: over the whole line, which counts the room between the
                # cells of a table row as type, and word by word, which capitals make too large)
                measured = []
                for b in boxes or []:
                    width_cells = sum(2 if ord(ch) >= 0x2E80 else 1 for ch in b[2])
                    if width_cells >= 2:
                        measured.append(2.0 * (b[1] - b[0]) / width_cells)
                cells = sum(2 if ord(ch) >= 0x2E80 else 1 for ch in joined)
                by_width = 2.0 * (box[2] - box[0]) / cells if cells >= 8 else None
                if measured and cells >= 4:
                    by_words = sorted(measured)[len(measured) // 2]
                    by_width = min(by_width, by_words) if by_width else by_words
                if by_width and size > 1.45 * by_width:
                    # the box is far too tall for letters of this width: the font, not the type size.
                    # The width gives the size, and the glyphs stand in the middle of the box.
                    size = 0.94 * by_width
                    middle = (top + bottom) / 2.0
                    top, bottom = middle - 0.67 * size, middle + 0.55 * size
                entry = _line(joined, box[0], top, box[2], bottom, round(size, 1), False, blk)
                entry["smax"] = entry["size"]
                if boxes and len(boxes) >= 2:
                    # word boxes, so a line that runs across the gutter of two columns can be cut there
                    entry["words"] = [[round(b[0], 1), round(b[1], 1), b[2]] for b in boxes]
                page["lines"].append(entry)
            box = None
    for page in pages:
        _turn_page(page, page.pop("sideways", []), unsure=True)
    return pages


def _pdf_pdftotext(path, budget, password, start=0):
    exe = which("pdftotext")  # one fast call for the whole file, so `start` is not needed
    timeout = max(10, min(120, int(budget.left())))
    cmd = [exe, "-bbox-layout", "-enc", "UTF-8"]
    if password is not None:
        cmd += ["-upw", password]
    code, out, err = _run(cmd + [path, "-"], timeout)
    if "ncorrect password" in err or "ermission" in err and code != 0:
        raise PdfEncrypted("a password is required to open the file")
    pages = []
    if code == 0 and b"<page" in out:
        pages = _bbox_pages(out.decode("utf-8", errors="replace"))
        return {"extractor": "pdftotext -bbox-layout", "pages": pages, "page_count": len(pages), "pending": [],
                "meta": _pdfinfo_meta(path, password), "info": {"encrypted": False}, "geometry": True,
                "bold_info": False}
    cmd = [exe, "-enc", "UTF-8"]
    if password is not None:
        cmd += ["-upw", password]
    code, out, err = _run(cmd + [path, "-"], timeout)
    if code != 0:
        if "ncorrect password" in err:
            raise PdfEncrypted("a password is required to open the file")
        raise RuntimeError("pdftotext failed: %s" % err.strip()[:200])
    chunks = out.decode("utf-8", errors="replace").split("\f")
    if chunks and not chunks[-1].strip():
        chunks = chunks[:-1]
    for pno, chunk in enumerate(chunks):
        lines = [_line(clean_line(l)) for l in chunk.split("\n")]
        pages.append({"page": pno + 1, "width": None, "height": None, "lines": [l for l in lines if l["text"]],
                      "images": 0, "ocr": False})
    return {"extractor": "pdftotext", "pages": pages, "page_count": len(pages), "pending": [],
            "meta": {"title": None, "author": None, "toc": []}, "info": {"encrypted": False}, "geometry": False}


_PDF_FUNCS = {"pymupdf": _pdf_pymupdf, "pdfplumber": _pdf_pdfplumber, "pdfminer": _pdf_pdfminer,
              "pypdf": _pdf_pypdf, "pdftotext": _pdf_pdftotext}
_GARBLE = re.compile(u"\\(cid:\\d+\\)|[\ufffd\ue000-\uf8ff]")


def _page_chars(page):
    return sum(len(l["text"]) for l in page["lines"])


def odd_script_share(text):
    """Share of the letters that come from scripts a paper does not mix, and how many such scripts.

    A font whose character map cannot be decoded yields valid letters from unrelated scripts,
    Georgian next to Myanmar next to Ethiopic in one line. A paper written in Arabic or Thai uses
    one such script; text decoded with the wrong map uses many.
    """
    letters = 0
    odd = 0
    blocks = set()
    for ch in text:
        code = ord(ch)
        if not ch.isalpha():
            continue
        letters += 1
        if (code < 0x250 or 0x370 <= code <= 0x52F or 0x1E00 <= code <= 0x1FFF or 0x2100 <= code <= 0x214F
                or 0x2E80 <= code <= 0x9FFF or 0xAC00 <= code <= 0xD7AF or 0xF900 <= code <= 0xFAFF
                or 0xFF00 <= code <= 0xFFEF or code >= 0x1D400):
            continue
        odd += 1
        blocks.add(code >> 8)
    return (odd / float(letters) if letters else 0.0), len(blocks)


def _quality(result):
    pages = result["pages"]
    total = sum(_page_chars(p) for p in pages)
    empty = [p["page"] for p in pages if _page_chars(p) < 25]
    sample = [l["text"] for p in pages[:6] for l in p["lines"]]
    joined = " ".join(sample)
    undecoded = len(_GARBLE.findall(joined)) / float(max(1, len(joined) / 4.0)) if joined else 0.0
    # Characters that cannot be decoded and sit in a few lines, the signs of formulas set in a symbol
    # font or the labels inside a figure, leave the prose readable. A text layer that cannot be
    # decoded has them in most of its lines, and only that counts as garbled.
    rows = [t for t in sample if len(t) >= 8]
    spread = sum(1 for t in rows if _GARBLE.search(t)) / float(len(rows)) if rows else 0.0
    garbled = undecoded if spread >= 0.25 else min(undecoded, 0.14)
    share, scripts = odd_script_share(joined[:30000])
    if scripts >= 5 and share >= 0.1:
        garbled = max(garbled, 0.3 + share)
    return {"chars": total, "empty_pages": empty, "garbled": round(min(1.0, garbled), 3),
            "undecoded": round(min(1.0, max(undecoded, garbled)), 3), "spread": round(spread, 3),
            "text_pages": len(pages) - len(empty)}


# ----------------------------------------------------------------------------- OCR

def _ocr_langs(ocr):
    langs = ocr["languages"]
    chosen = [l for l in ("chi_sim", "eng") if l in langs]
    if not chosen and langs:
        chosen = [l for l in langs if l not in ("osd", "equ")][:1]
    return "+".join(chosen)


_OCR_CJK_GAP = re.compile(u"(?<=[\u2e80-\u9fff\uff00-\uffef\u3000-\u303f])[ \t]+(?=[\u2e80-\u9fff\uff00-\uffef\u3000-\u303f])")


_OCR_PUNCT_GAP = re.compile(u"[ \t]+(?=[，。；：、！？）】》」])|(?<=[（【《「])[ \t]+")


def squeeze_cjk_spaces(text):
    """Remove the spaces OCR puts between Chinese characters and around Chinese punctuation.

    Spaces between Latin words, and between a Latin word and a Chinese character, stay.
    """
    return _OCR_PUNCT_GAP.sub("", _OCR_CJK_GAP.sub("", text))


def reads_like_prose(text):
    """Whether recognized text holds running text: three lines or more that read like sentences, half of it.

    A line reads like a sentence when it has ten Chinese characters and they are most of it, or five
    words of three letters and letters are most of it. What OCR makes of a plot, a micrograph or a
    table turned on its side is short scraps of letters, digits and signs.
    """
    total = 0
    good = 0
    lines = 0
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        total += len(line)
        han = sum(1 for ch in line if u"\u4e00" <= ch <= u"\u9fff")
        letters = sum(1 for ch in line if ch.isalpha() and ord(ch) < 0x250)
        words = len(re.findall(r"[A-Za-z]{3,}", line))
        if (han >= 10 and han >= 0.6 * len(line)) or (words >= 5 and letters >= 0.7 * len(line.replace(" ", ""))):
            good += len(line)
            lines += 1
    return lines >= 3 and good >= 0.5 * total


def _ocr_image(image_path, ocr, timeout):
    lang = _ocr_langs(ocr)
    tail = ["-l", lang] if lang else []
    # The picture goes in through stdin: tesseract on Windows cannot open a file whose path holds
    # non-ASCII characters (a work folder under a Chinese directory name), and reports only
    # 'cannot read input file'. The path form is the fallback for a tesseract without stdin.
    code, out, err = -1, b"", ""
    try:
        with open(image_path, "rb") as fh:
            data = fh.read()
        code, out, err = _run([ocr["tesseract"], "stdin", "stdout"] + tail, timeout, stdin=data)
    except OSError as exc:
        err = str(exc)
    if code != 0:
        code, out, err = _run([ocr["tesseract"], image_path, "stdout"] + tail, timeout)
    if code != 0:
        return None, err.strip()[:160]
    return squeeze_cjk_spaces(out.decode("utf-8", errors="replace")), None


def _render_page(path, pno, out_png, ocr, dpi=200):
    if ocr["render"] == "pymupdf":
        fitz = _import_fitz()
        doc = fitz.open(path)
        try:
            if getattr(doc, "needs_pass", False):
                doc.authenticate("")
            pix = doc[pno - 1].get_pixmap(dpi=dpi)
            pix.save(out_png)
        finally:
            doc.close()
        return os.path.isfile(out_png)
    if ocr["render"] == "pdftoppm":
        prefix = out_png[:-4]
        code, _, _ = _run([ocr["pdftoppm"], "-f", str(pno), "-l", str(pno), "-r", str(dpi),
                           "-png", "-singlefile", path, prefix], 60)
        return code == 0 and os.path.isfile(out_png)
    return False


def ocr_pdf_pages(path, page_numbers, cache_dir, budget, tools):
    """OCR the given pages. Results are cached per page so a later call continues where this one stopped."""
    done = {}
    pending = []
    errors = []
    if not os.path.isdir(cache_dir):
        os.makedirs(cache_dir)
    for pno in page_numbers:
        cache = os.path.join(cache_dir, "page-%04d.txt" % pno)
        if os.path.isfile(cache):
            with open(cache, "r", encoding="utf-8") as fh:
                done[pno] = fh.read()
            continue
        if budget.left() < 12:
            pending.append(pno)
            continue
        png = os.path.join(cache_dir, "page-%04d.png" % pno)
        try:
            rendered = _render_page(path, pno, png, tools)
        except Exception as exc:
            rendered = False
            errors.append("page %d: render failed: %s" % (pno, exc))
        if not rendered:
            pending.append(pno)
            continue
        text, err = _ocr_image(png, tools, max(10, min(90, int(budget.left()))))
        try:
            os.remove(png)
        except OSError:
            pass
        if text is None:
            errors.append("page %d: OCR failed: %s" % (pno, err))
            pending.append(pno)
            continue
        with open(cache, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        done[pno] = text
    return done, pending, errors


# ----------------------------------------------------------------------------- PDF entry

def extract_pdf(path, an_dir, budget, backend=None, password=None, allow_ocr=True):
    """Extract a PDF with the first extractor that yields usable text. Returns (result or None, diag)."""
    diag = {"state": "failed", "reason": None, "tried": [], "warnings": [], "errors": [], "encrypted": False,
            "empty_pages": [], "ocr_pages": [], "pages_pending": [], "garbled": 0.0, "human_takeover": []}
    if backend and backend not in _PDF_FUNCS:
        diag["reason"] = "no_pdf_extractor"
        diag["errors"].append("unknown extractor %s; choose one of: %s" % (backend, ", ".join(PDF_BACKENDS)))
        return None, diag
    order = [backend] if backend else PDF_BACKENDS
    best = None
    best_quality = None
    digest = sha256_file(path)[:16]
    for name in order:
        if not backend_available(name):
            diag["tried"].append({"backend": name, "result": "not installed"})
            continue
        # pages that an earlier call extracted before its time ran out are kept, so a second
        # `prepare` continues instead of starting again
        cache_path = os.path.join(an_dir, "pages", "%s-%s.json" % (digest, name))
        cached = None
        if os.path.isfile(cache_path):
            cached, _, cache_err = read_json(cache_path)
            if cache_err or not isinstance(cached, dict) or not cached.get("pages"):
                cached = None
        try:
            result = _PDF_FUNCS[name](path, budget, password, start=len(cached["pages"]) if cached else 0)
            if cached:
                result["pages"] = cached["pages"] + result["pages"]
                result["meta"] = cached.get("meta") or result["meta"]
            if (result.get("pending") or cached) and result["pages"]:
                try:
                    if not os.path.isdir(os.path.dirname(cache_path)):
                        os.makedirs(os.path.dirname(cache_path))
                    with open(cache_path, "w", encoding="utf-8") as fh:
                        json.dump({"pages": result["pages"], "meta": result["meta"]}, fh)
                except Exception:
                    pass
        except PdfEncrypted as exc:
            diag["encrypted"] = True
            diag["reason"] = "encrypted"
            diag["errors"].append("the PDF is encrypted: %s" % exc)
            diag["tried"].append({"backend": name, "result": "encrypted"})
            diag["human_takeover"].append("supply the password or an unprotected copy of the PDF")
            return None, diag
        except Exception as exc:
            diag["tried"].append({"backend": name, "result": "error: %s" % str(exc)[:160]})
            continue
        quality = _quality(result)
        diag["tried"].append({"backend": name, "result": "ok", "chars": quality["chars"],
                              "text_pages": quality["text_pages"], "garbled": quality["garbled"]})
        # readable text first, then more text: an extractor that cannot decode the fonts returns as
        # many characters as one that can
        if best is None or quality["garbled"] + 0.1 < best_quality["garbled"] or (
                quality["garbled"] <= best_quality["garbled"] + 0.05
                and quality["chars"] > best_quality["chars"] * 1.2):
            best, best_quality = result, quality
        if quality["garbled"] < 0.15 and quality["chars"] > 0:
            break
        if quality["chars"] == 0:
            break  # no text layer: another extractor will not find one
    if best is None:
        tried = "; ".join("%s %s" % (t["backend"], t["result"]) for t in diag["tried"])
        if all(t["result"] == "not installed" for t in diag["tried"]):
            diag["reason"] = "no_pdf_extractor"
            diag["errors"].append("no PDF text extractor is installed here (%s)" % tried)
            diag["human_takeover"].append(
                "install one of pymupdf, pdfplumber, pdfminer.six, pypdf or poppler-utils, or supply the text")
        else:
            diag["reason"] = "damaged_or_unreadable"
            diag["errors"].append("no extractor could open the PDF: %s" % tried)
            diag["human_takeover"].append("check that the file is a complete PDF and supply a readable copy")
        return None, diag

    quality = best_quality
    diag["encrypted"] = bool(best["info"].get("encrypted"))
    if diag["encrypted"]:
        if best["info"].get("password_used"):
            diag["warnings"].append("the PDF is encrypted and was opened with the supplied password")
        else:
            diag["warnings"].append("the PDF carries encryption flags but opened without a password")
        restricted = best["info"].get("restricted") or []
        if restricted:
            diag["restricted"] = restricted
            diag["warnings"].append(
                "the PDF restricts these actions: %s; its text was read only to write these notes, "
                "check the usage rights before reusing quotes" % ", ".join(restricted))
    diag["garbled"] = quality["garbled"]
    diag["pages_pending"] = list(best.get("pending") or [])
    if diag["pages_pending"]:
        diag["reason"] = "time_budget"
        diag["warnings"].append("the time budget of this command ran out: pages %s are not extracted yet; "
                                "run prepare again to continue before reading" % _ranges(diag["pages_pending"]))
    empty = quality["empty_pages"]
    pages = best["pages"]
    scanned = bool(pages) and len(empty) >= max(1, int(0.5 * len(pages) + 0.5))
    # a page whose text layer holds text at a right angle that was not read is not a scan: OCR of a
    # table turned on its side returns noise
    turned = [p["page"] for p in pages if p["page"] in empty and (p.get("turned_chars") or 0) >= 100]
    if turned:
        diag["warnings"].append("pages %s hold text set at a right angle (a table or a figure turned on its side) "
                                "that was not read" % _ranges(turned))
        diag["human_takeover"].append("read the sideways content of pages %s in the PDF itself" % _ranges(turned))
    need_ocr = [p for p in empty if p not in turned] if empty else []
    garbled_layer = quality["garbled"] >= 0.3
    if garbled_layer:
        diag["warnings"].append("the text layer looks garbled (font encoding); OCR is used where possible")
        need_ocr = [p["page"] for p in pages]
        scanned = True
    if need_ocr and allow_ocr:
        tools = ocr_tools()
        if tools["available"] and tools["render"]:
            cache_dir = os.path.join(an_dir, "ocr", sha256_file(path)[:16])
            done, pending, errors = ocr_pdf_pages(path, need_ocr, cache_dir, budget, tools)
            diag["errors"] += errors[:5]
            pictures = []
            for page in pages:
                text = done.get(page["page"])
                if text and not scanned and not garbled_layer and not reads_like_prose(text):
                    # one page without a text layer in a paper that has one: a figure. What OCR makes
                    # of a plot or a micrograph is noise, and noise in the index can be quoted.
                    pictures.append(page["page"])
                    continue
                # recognized text replaces an empty page, and a garbled one whatever its length
                if text and (len(text.strip()) > _page_chars(page) or (garbled_layer and len(text.strip()) >= 25)):
                    page["lines"] = [{"text": t, "x0": None, "y0": None, "x1": None, "y1": None, "size": None,
                                      "bold": False, "blk": -1}
                                     for t in (clean_line(l) for l in text.split("\n")) if t]
                    page["ocr"] = True
                    diag["ocr_pages"].append(page["page"])
            if pictures:
                diag["warnings"].append("pages %s have no text layer and OCR found no running text on them "
                                        "(figures): nothing was read from them" % _ranges(pictures))
            if pending:
                diag["warnings"].append("OCR not finished for pages %s; run prepare --resume to continue"
                                        % _ranges(pending))
                diag["pages_pending"] += pending
            if diag["ocr_pages"]:
                best["extractor"] += " + tesseract (%s)" % _ocr_langs(tools)
                best["geometry"] = best["geometry"] and not scanned
        else:
            if scanned and not garbled_layer:
                diag["reason"] = "scanned_no_ocr"
                diag["errors"].append("%d of %d pages have no text layer and no OCR tool is available"
                                      % (len(empty), len(pages)))
                diag["human_takeover"].append("run OCR on the PDF (for example tesseract) and supply the text")
            elif not scanned:
                diag["warnings"].append("pages without text (figures or scans, no OCR available): %s" % _ranges(empty))
    final_quality = _quality(best)
    diag["empty_pages"] = final_quality["empty_pages"]
    diag["garbled"] = final_quality["garbled"]
    if 0.15 <= final_quality["undecoded"] and final_quality["garbled"] < 0.3:
        diag["warnings"].append("part of the text layer could not be decoded (symbols set in special fonts, "
                                "mostly formulas): quote numbers and symbols only where the text reads cleanly")
    if final_quality["chars"] < 200:
        diag["state"] = "failed"
        diag["reason"] = diag["reason"] or ("scanned_no_ocr" if scanned else "no_text")
        if not diag["errors"]:
            diag["errors"].append("the PDF yielded almost no text (%d characters)" % final_quality["chars"])
    elif final_quality["garbled"] >= 0.3 and not diag["pages_pending"]:
        # characters came out, but not the paper's: reading them would mean guessing the content
        diag["state"] = "failed"
        diag["reason"] = "garbled_text"
        diag["errors"].append("the text layer of the PDF cannot be decoded (font encoding) with the extractors "
                              "installed here (%s), and OCR is not available or did not help"
                              % ", ".join(t["backend"] for t in diag["tried"] if t["result"] == "ok"))
        diag["human_takeover"].append("supply a copy of the PDF whose text can be copied, or the text itself; "
                                      "installing pymupdf or pdfminer.six usually reads such files")
        best = None  # the undecodable text is dropped, so that nothing can be quoted from it
    elif diag["pages_pending"] or (scanned and len(final_quality["empty_pages"]) > 0) \
            or len(final_quality["empty_pages"]) > 0.3 * max(1, len(pages)):
        diag["state"] = "partial"
        diag["reason"] = diag["reason"] or "some_pages_unread"
        if final_quality["empty_pages"]:
            diag["human_takeover"].append("pages without readable text: %s" % _ranges(final_quality["empty_pages"]))
    else:
        diag["state"] = "ok"
        diag["reason"] = None
    return best, diag


def _ranges(numbers):
    """[1,2,3,7] -> '1-3, 7'."""
    nums = sorted(set(n for n in numbers if isinstance(n, int)))
    extra = [str(n) for n in numbers if not isinstance(n, int)]
    out = []
    start = prev = None
    for n in nums:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append("%d" % start if start == prev else "%d-%d" % (start, prev))
            start = prev = n
    if start is not None:
        out.append("%d" % start if start == prev else "%d-%d" % (start, prev))
    return ", ".join(out + extra)


# ----------------------------------------------------------------------------- dispatch

def sniff_kind(path, ext):
    """Kind of a file from its first bytes; the extension is only a fallback."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(2048)
    except Exception:
        return "unreadable"
    if not head:
        return "empty"
    if b"%PDF-" in head[:1024]:
        return "pdf"
    if head.startswith(b"PK\x03\x04"):
        return "docx" if ext in ("docx", "docm", "") else ("docx" if ext == "doc" else "zip")
    if head.startswith(b"\xd0\xcf\x11\xe0"):
        return "ole"
    if head[:4] in (b"\x89PNG", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1", b"GIF8", b"II*\x00", b"MM\x00*") \
            or head.startswith(b"\xff\xd8\xff"):
        return "image"
    if ext in ("png", "jpg", "jpeg", "tif", "tiff", "bmp", "gif", "webp"):
        return "image"
    if ext in ("md", "markdown", "rst"):
        return "markdown"
    if ext in ("html", "htm", "xhtml", "xml"):
        return "html"
    if ext in ("tex", "latex"):
        return "latex"
    if ext in ("json", "jsonl"):
        return "json"
    if head[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "text"  # UTF-16 with a byte order mark
    control = sum(1 for byte in bytearray(head) if byte < 9 or byte == 11 or 14 <= byte < 32 or byte == 127)
    if control > len(head) * 0.02:
        return "binary"  # text files hold almost no control characters
    stripped = head.lstrip()
    if stripped[:5].lower() in (b"<?xml", b"<html", b"<!doc") or stripped[:8].lower().startswith(b"<article"):
        return "html"
    return "text"


def extract_material(item, an_dir, budget, backend=None, password=None, allow_ocr=True):
    """Extract one material. Returns a document dict; `diag.state` is ok, partial or failed."""
    path = item["path"]
    ext = item.get("ext", "")
    doc = {"file": item.get("rel") or os.path.basename(path), "path": path, "ext": ext, "kind": None,
           "bytes": item.get("bytes", 0), "sha256": None, "extractor": None, "page_count": None, "pages": None,
           "units": None, "geometry": False, "paged": False,
           "meta": {"title": None, "author": None, "toc": []},
           "diag": {"state": "failed", "reason": None, "warnings": [], "errors": [], "tried": [],
                    "encrypted": False, "empty_pages": [], "ocr_pages": [], "pages_pending": [], "garbled": 0.0,
                    "human_takeover": []}}
    diag = doc["diag"]
    if not os.path.isfile(path):
        diag["reason"] = "material_missing"
        diag["errors"].append("file not found: %s" % path)
        return doc
    try:
        doc["sha256"] = sha256_file(path)
        doc["bytes"] = os.path.getsize(path)
    except Exception as exc:
        diag["reason"] = "unreadable"
        diag["errors"].append("cannot read the file: %s" % exc)
        return doc
    kind = sniff_kind(path, ext)
    doc["kind"] = kind
    expected = {"pdf": "pdf", "docx": "docx", "md": "markdown", "markdown": "markdown", "html": "html",
                "htm": "html", "tex": "latex", "json": "json", "txt": "text"}.get(ext)
    if expected and kind not in (expected, "text" if expected in ("markdown", "latex", "json", "html") else expected):
        diag["warnings"].append("the file extension .%s does not match its content (%s); the content decides"
                                % (ext, kind))
    try:
        if kind == "empty":
            diag["reason"] = "empty_file"
            diag["errors"].append("the file is empty (0 bytes)")
        elif kind == "pdf":
            result, pdf_diag = extract_pdf(path, an_dir, budget, backend, password, allow_ocr)
            for key, value in pdf_diag.items():
                diag[key] = value
            if result is not None:
                doc["extractor"] = result["extractor"]
                doc["pages"] = result["pages"]
                doc["page_count"] = result["page_count"]
                doc["geometry"] = bool(result["geometry"])
                doc["bold_info"] = bool(result.get("bold_info", True))
                doc["paged"] = True
                doc["meta"] = result["meta"]
        elif kind == "docx":
            units, info = units_from_docx(path)
            doc["units"] = units
            doc["extractor"] = "docx xml (standard library)"
            doc["paged"] = bool(info.get("paged"))
            diag["warnings"] += info.get("warnings", [])
            diag["state"] = "ok" if units else "failed"
            if not units:
                diag["reason"] = "no_text"
                diag["errors"].append("the Word file holds no text")
        elif kind == "json":
            if ext == "jsonl":
                import json as json_mod
                rows = []
                for line in read_bytes(path).decode("utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if line:
                        try:
                            rows.append(json_mod.loads(line))
                        except ValueError:
                            pass
                obj, err = rows, (None if rows else "no JSON lines could be parsed")
            else:
                obj, _, err = read_json(path)
            if err:
                diag["reason"] = "damaged_or_unreadable"
                diag["errors"].append("JSON not readable: %s" % err)
            else:
                units, info = units_from_json(obj)
                doc["units"] = units
                doc["extractor"] = "json walker (standard library)"
                doc["paged"] = bool(info.get("paged"))
                diag["state"] = "ok" if units else "failed"
                if not units:
                    diag["reason"] = "no_text"
                    diag["errors"].append("the JSON file holds no paper text")
        elif kind in ("text", "markdown", "html", "latex"):
            sub = {"markdown": "md", "html": "html", "latex": "tex", "text": "txt"}[kind]
            units, info = units_from_bytes(read_bytes(path), sub)
            doc["units"] = units
            doc["extractor"] = "%s reader (standard library)" % kind
            doc["paged"] = bool(info.get("paged"))
            diag["warnings"] += info.get("warnings", [])
            total = sum(len(u["text"]) for u in units)
            diag["state"] = "ok" if total >= 200 else ("partial" if units else "failed")
            if total < 200:
                diag["reason"] = "no_text" if not units else "very_short"
                diag["errors" if not units else "warnings"].append("the file holds %d characters of text" % total)
        elif kind == "image":
            tools = ocr_tools() if allow_ocr else {"available": False}
            if allow_ocr and tools["available"]:
                text, err = _ocr_image(path, tools, max(10, min(90, int(budget.left()))))
                if text and text.strip():
                    doc["pages"] = [{"page": 1, "width": None, "height": None, "images": 1, "ocr": True,
                                     "lines": [{"text": t, "x0": None, "y0": None, "x1": None, "y1": None,
                                                "size": None, "bold": False, "blk": -1}
                                               for t in (clean_line(l) for l in text.split("\n")) if t]}]
                    doc["page_count"] = 1
                    doc["paged"] = True
                    doc["extractor"] = "tesseract (%s)" % _ocr_langs(tools)
                    diag["ocr_pages"] = [1]
                    diag["state"] = "ok"
                else:
                    diag["reason"] = "ocr_failed"
                    diag["errors"].append("OCR gave no text: %s" % (err or "empty result"))
            else:
                diag["reason"] = "scanned_no_ocr"
                diag["errors"].append("the material is an image and no OCR tool is available")
                diag["human_takeover"].append("run OCR on the image and supply the text")
        else:
            diag["reason"] = "unsupported_format"
            diag["errors"].append("unsupported file type (%s, .%s)" % (kind, ext))
            diag["human_takeover"].append("convert the file to PDF, DOCX, Markdown or text")
    except Exception as exc:
        diag["state"] = "failed"
        diag["reason"] = diag["reason"] or "extract_error"
        diag["errors"].append("extraction stopped: %s: %s" % (type(exc).__name__, str(exc)[:200]))
    return doc
