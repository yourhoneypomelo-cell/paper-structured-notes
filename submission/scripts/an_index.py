# -*- coding: utf-8 -*-
"""AnchorNote index: numbered blocks and sentences with page, section and paragraph.

A block is one paragraph, heading, caption, table, equation or list item of the paper, in reading order.
Every later step cites blocks by id (B037) and sentences by number (B037.2), so the index is the single
place where a note can be traced back to the source. Standard library only.
"""
from __future__ import annotations

import difflib
import re
from collections import OrderedDict

from an_common import cjk_ratio, est_tokens, norm_ws
from an_formats import (BACK_HEADINGS, KNOWN_HEADINGS, REFERENCE_HEADINGS, NumberSequence, caption_label,
                        classify_heading_text, heading_core, join_lines)

READABLE_TYPES = set(["title", "heading", "abstract", "para", "list", "caption", "table", "equation", "code",
                      "footnote", "figtext"])
NOTE_TYPES = set(["abstract", "para", "list", "caption", "table", "equation", "footnote", "code", "figtext"])
CLIP_IN_COPY = {"figtext": 260, "table": 1400, "code": 900, "equation": 220}
_TERMINAL_END = re.compile(u"[.!?。！？:：;；”\"’')\\]）】]$")
# a sentence end proper: a closing bracket or quote counts only after a full stop, a colon and the like
_SENT_END = re.compile(u"[.!?。！？:：;；][\"'”’)\\]）】」』]*$")
_PAGE_NUMBER = re.compile(u"^\\W*(?:page\\s*)?\\d{1,4}(?:\\s*(?:/|of)\\s*\\d{1,4})?\\W*$|^[-–—]\\s*\\d{1,4}\\s*[-–—]$"
                          u"|^第\\s*\\d{1,4}\\s*页$", re.I)
_MATH = re.compile(u"[=≈≤≥∑∫∏√∝→±×÷∂∇∞∈∀∃⊂⊆∪∩λμσθαβγδεωπΔΣΩ]")
_EQ_END = re.compile(u"[（(]\\s*([A-Z]?\\d{1,3}[a-z]?)\\s*[）)]\\s*[.,，。]?$")
_BULLET = re.compile(u"^(?:[•·▪■◦●○\\-–*]|\\(?\\d{1,2}[.)]|\\([a-z]\\)|[a-z]\\))\\s+\\S")
_REF_ENTRY = re.compile(u"^[\\[［]\\d{1,3}[\\]］]\\s*\\S")
_LETTERED = re.compile(u"^[(（][a-z][)）]\\s*\\S")
_KEYWORDS_START = re.compile(u"^(?:key\\s?words?|index terms|关键词|關鍵詞|关键字)\\s*[:：]?\\s*\\S", re.I)
_FRONT_NOTE = re.compile(
    u"^[*†‡§¶\\d\\s]{0,3}(?:收稿日期|修回日期|录用日期|接受日期|基金项目|资助项目|作者简介|通信作者|通讯作者|通訊作者|"
    u"Received\\b|Manuscript received|Corresponding author|Correspondence\\b|E-?mail\\s*:|Foundation item|"
    u"Supported by|Funding\\s*:|Copyright\\b|©|Permission to make digital|This work is licensed)", re.I)
_WORD_END = re.compile(u"[A-Za-z]{3,}[.!?。]$")
_ABSTRACT_START = re.compile(u"^(abstract|summary|(?:[内內]容)?摘\\s*要|提\\s*要)\\s*[:：.—–-]*\\s*", re.I)

# Abbreviations after which a period does not end the sentence. Units and words that often end a
# sentence (min, max, wt, mol, etc) are left out on purpose: 'for 120 min. The ratio' is two sentences.
ABBREVIATIONS = set([
    "e.g", "i.e", "et al", "al", "fig", "figs", "eq", "eqs", "eqn", "ref", "refs", "vs", "cf", "dr", "prof",
    "mr", "mrs", "ms", "no", "nos", "sec", "tab", "approx", "ca", "resp", "vol", "pp", "viz", "u.s", "u.k",
    "ph.d", "m.sc", "b.sc", "suppl", "supp", "app", "chap", "incl", "esp",
])


# ----------------------------------------------------------------------------- sentences

_SENT_BREAK = re.compile(
    # sentence end followed by a footnote mark: 'library.1 Because' (a letter must precede the period,
    # so the decimal in '93.2 F1' is not a sentence end)
    u"(?:((?:(?<=[A-Za-z\u4e00-\u9fff)\\]])[.!?]+[\"'”’)\\]]*\\d{1,2}"
    # the same with the mark of a raised run, which cannot be a decimal: 'Table 1.^3,4 We'
    u"|[.!?]+[\"'”’)\\]]*\\^\\d{1,3}(?:[,\\-–]\\d{1,3}){0,4}))"
    # plain sentence end
    u"|([.!?]+[\"'”’)\\]]*))"
    u"(\\s+)(?=[\"'“‘(\\[]?[A-Z0-9\u4e00-\u9fff])"
    # Chinese sentence end
    u"|([。！？；]+[”’）】」]*)(\\s*)")


def split_sentences(text):
    """Sentence spans [start, end) of a paragraph. Abbreviations and decimals do not end a sentence."""
    spans = []
    start = 0
    n = len(text)
    for match in _SENT_BREAK.finditer(text):
        punct = match.group(1) or match.group(2)
        if punct:
            which = 1 if match.group(1) else 2
            end = match.end(which)
            before = text[start:match.start(which)]
            tail = before.rsplit(None, 1)[-1] if before.strip() else ""
            tail_core = tail.strip("([\"'“‘").lower().rstrip(".")
            if punct == ".":
                if tail_core in ABBREVIATIONS:
                    continue
                if len(tail_core) == 1 and tail_core.isalpha():
                    # a single capital letter is an initial ('J. Smith'). A lower-case letter is a
                    # variable ('for each atom i. The features') and a letter after a number is a
                    # unit ('for 4 h. The samples'): both end the sentence.
                    words = before.split()
                    after_number = len(words) >= 2 and words[-2][-1:].isdigit()
                    if tail.strip("([\"'“‘")[:1].isupper() and not after_number:
                        continue
                if re.search(r"\b(?:Fig|Figs|Eq|Eqs|Ref|Refs|Tab|Sec|No|Vol|pp)$", before):
                    continue
            nxt = match.end(3)
        else:
            end = match.end(4)
            nxt = match.end(5)
        if end - start >= 2:
            spans.append([start, end])
            start = nxt
    if start < n and text[start:].strip():
        spans.append([start, n])
    if not spans:
        spans = [[0, n]]
    merged = []
    for span in spans:
        piece = text[span[0]:span[1]]
        cjk = sum(1 for ch in piece if u"\u4e00" <= ch <= u"\u9fff")
        # a fragment too short to be a sentence joins the one before it; four Chinese characters
        # already make a sentence, twelve Latin characters do not
        if merged and len(piece) < 12 and cjk < 4:
            merged[-1][1] = span[1]
        else:
            merged.append(span)
    out = []
    for span in merged:
        out.extend(_split_long_chinese(text, span[0], span[1]))
    return out


_CLAUSE_END = re.compile(u"[，；]\\s*|(?<=[\u4e00-\u9fff）」』”])\\s+(?=[\u4e00-\u9fff（「『“])")
LONG_SENTENCE = 260


def _split_long_chinese(text, start, end):
    """Cut a Chinese 'sentence' of several hundred characters into citable pieces at its clauses.

    Some text layers lose the full stops and enumeration commas of a Chinese paper, so a whole
    paragraph arrives as one sentence, and a quote of it would be the paragraph. The pieces end at
    a comma or at a space that stands where a mark was lost, and each is at least 80 characters.
    Text of normal sentence length is not touched.
    """
    piece = text[start:end]
    if end - start <= LONG_SENTENCE or sum(1 for ch in piece if u"\u4e00" <= ch <= u"\u9fff") < 0.2 * len(piece):
        return [[start, end]]
    spans = []
    begin = start
    for match in _CLAUSE_END.finditer(piece):
        cut = start + match.end()
        if cut - begin >= 80 and end - cut >= 40:
            spans.append([begin, cut])
            begin = cut
    spans.append([begin, end])
    return spans


# ----------------------------------------------------------------------------- PDF pages to raw blocks

def _median(values, default=0.0):
    values = sorted(values)
    if not values:
        return default
    return values[len(values) // 2]


def _body_size(pages):
    weights = {}
    for page in pages:
        for line in page["lines"]:
            if line["size"]:
                key = round(line["size"] * 2) / 2.0
                weights[key] = weights.get(key, 0) + len(line["text"])
    if not weights:
        return None
    return max(weights.items(), key=lambda kv: kv[1])[0]


def _mark_furniture(pages):
    """Flag running headers, footers and page numbers. Returns the list of removed strings."""
    removed = {}
    count = len(pages)
    seen = {}
    for page in pages:
        height = page.get("height")
        for line in page["lines"]:
            line["furn"] = False
            if not height or line["y0"] is None:
                continue
            in_margin = line["y1"] < 0.085 * height or line["y0"] > 0.915 * height
            line["margin"] = in_margin
            if in_margin:
                key = re.sub(r"\d+", "#", line["text"].lower())
                seen.setdefault(key, set()).add(page["page"])
    # a margin line that recurs on about a third of the pages is a running header or footer; two
    # pages are enough in a short paper, and for headers that alternate between odd and even pages
    threshold = max(2, int(0.3 * count + 0.5))
    repeated = set(k for k, v in seen.items() if len(v) >= threshold)
    for page in pages:
        for line in page["lines"]:
            if not line.get("margin"):
                continue
            key = re.sub(r"\d+", "#", line["text"].lower())
            if key in repeated or _PAGE_NUMBER.match(line["text"]):
                line["furn"] = True
                removed[key] = removed.get(key, 0) + 1
    # Pages read by OCR: no positions, and the same running header is read a little differently on
    # every page ('2 情报学报 第xx卷', '4 情 报学 报第 XX 卷'). The first and last lines of a page that
    # read alike, letters only, on about a third of the pages are furniture; left in, a header
    # that starts with the page number reads like a numbered heading.
    scanned = [p for p in pages if p.get("ocr") and p["lines"] and all(l["y0"] is None for l in p["lines"])]
    if len(scanned) >= 2:
        groups = []
        for page in scanned:
            for line in page["lines"][:2] + page["lines"][-2:]:
                if _PAGE_NUMBER.match(line["text"]):
                    line["furn"] = True
                    continue
                key = re.sub(u"[\\W\\d_]+", "", line["text"].lower())
                if not 3 <= len(key) < 60:
                    continue
                for group in groups:
                    if key == group["key"] or difflib.SequenceMatcher(None, key, group["key"]).ratio() >= 0.72:
                        group["pages"].add(page["page"])
                        group["lines"].append(line)
                        break
                else:
                    groups.append({"key": key, "pages": set([page["page"]]), "lines": [line]})
        need = max(2, int(0.3 * len(scanned) + 0.5))
        for group in groups:
            if len(group["pages"]) >= need:
                for line in group["lines"]:
                    line["furn"] = True
                removed[group["key"]] = len(group["lines"])
    if not any(page.get("height") for page in pages):
        # no geometry: drop lines that repeat on most pages and bare page numbers at page edges
        seen = {}
        for page in pages:
            edge = page["lines"][:2] + page["lines"][-2:]
            for line in edge:
                key = re.sub(r"\d+", "#", line["text"].lower())
                seen.setdefault(key, set()).add(page["page"])
        repeated = set(k for k, v in seen.items() if len(v) >= max(3, int(0.4 * count + 0.5)) and len(k) < 90)
        for page in pages:
            edge = page["lines"][:2] + page["lines"][-2:]
            for line in edge:
                key = re.sub(r"\d+", "#", line["text"].lower())
                if key in repeated or _PAGE_NUMBER.match(line["text"]):
                    line["furn"] = True
                    removed[key] = removed.get(key, 0) + 1
    return sorted(removed.items(), key=lambda kv: -kv[1])[:12]


def _column_split(lines, width, hint=None):
    """x of the gutter if the page has two text columns, else None.

    A page with few lines, typically the last one, cannot show its columns by itself. With `hint`,
    the gutter the other pages of the document use, such a page counts as two-column when it has
    text on both sides of that gutter and almost none across it.
    """
    if hint is not None:
        some = [l for l in lines if l["x0"] is not None and len(l["text"]) >= 4]
        total = float(sum(len(l["text"]) for l in some))
        if len(some) < 4 or not total:
            return None
        crossing = sum(len(l["text"]) for l in some if l["x0"] < hint - 2 and l["x1"] > hint + 2)
        left_n = sum(1 for l in some if l["x1"] <= hint + 2)
        right_n = sum(1 for l in some if l["x0"] >= hint - 2)
        if left_n >= 2 and right_n >= 2 and crossing <= 0.25 * total:
            return hint
        return None
    usable = [l for l in lines if l["x0"] is not None and len(l["text"]) >= 12]
    if len(usable) < 16 or not width:
        return None
    left = sorted(l["x0"] for l in usable)[int(0.05 * len(usable))]
    right = sorted(l["x1"] for l in usable)[int(0.95 * len(usable)) - 1]
    if right - left < 0.5 * width:
        return None
    mid = (left + right) / 2.0
    best = None
    step = max(1.0, width / 240.0)
    x = mid - 0.1 * width
    total_chars = float(sum(len(l["text"]) for l in usable))
    while x <= mid + 0.1 * width:
        crossing = sum(len(l["text"]) for l in usable if l["x0"] < x - 2 and l["x1"] > x + 2)
        score = (crossing, abs(x - mid))
        if best is None or score < best[0]:
            best = (score, x)
        x += step
    crossing, _ = best[0]
    x = best[1]
    lchars = sum(len(l["text"]) for l in usable if l["x1"] <= x + 2)
    rchars = sum(len(l["text"]) for l in usable if l["x0"] >= x - 2)
    ln = sum(1 for l in usable if l["x1"] <= x + 2)
    rn = sum(1 for l in usable if l["x0"] >= x - 2)
    if ln >= 6 and rn >= 6 and crossing <= 0.4 * total_chars and lchars >= 0.15 * total_chars \
            and rchars >= 0.15 * total_chars:
        return x
    return None


def _v_overlap(a, b):
    """Vertical overlap of two lines as a share of the smaller height."""
    top = max(a["y0"], b["y0"])
    bottom = min(a["y1"], b["y1"])
    smaller = min(a["y1"] - a["y0"], b["y1"] - b["y0"])
    if smaller <= 0:
        return 0.0
    return max(0.0, bottom - top) / smaller


def _row_order(lines):
    """Top-to-bottom order where pieces that share a text row are read left to right.

    Pieces of one row can have different tops (small capitals, superscripts), so rows are formed by
    vertical overlap with the first piece of the row, not by comparing tops.
    """
    rows = []
    for line in sorted(lines, key=lambda l: (l["y0"], l["x0"])):
        if rows and _v_overlap(rows[-1][0], line) >= 0.5:
            rows[-1].append(line)
        else:
            rows.append([line])
    ordered = []
    for row in rows:
        ordered += sorted(row, key=lambda l: l["x0"])
    return ordered


def _side_stats(rows, edge):
    """How the pieces on one side of a gutter read: rows, mean length, one piece per row, a caption."""
    held = [row for row in rows if row]
    if not held:
        return {"rows": 0, "mean": 0.0, "single": 0.0, "caption": False, "aligned": 0.0}
    chars = sum(len(l["text"]) for row in held for l in row)
    em = held[0][0]["size"] or 10.0
    single = sum(1 for row in held if len(row) == 1 or all(
        b["x0"] - a["x1"] < 1.0 * em for a, b in zip(row, row[1:])))
    left = min(l["x0"] for row in held for l in row)
    aligned = sum(1 for row in held if min(l["x0"] for l in row) <= left + 3.0 * em)
    return {"rows": len(held), "mean": chars / float(len(held)), "single": single / float(len(held)),
            "caption": any(caption_label(row[0]["text"]) for row in held),
            "aligned": aligned / float(len(held))}


def _side_bands(lines):
    """Stretches of a one-column page where two things stand side by side: [(lines of the band, x)].

    Text that wraps around a figure, a figure with its caption set beside it, two algorithms or two
    author blocks next to each other: read row by row, the two sides run into each other. A band is
    a run of rows with one gutter that no piece crosses, where one side is running text and a
    caption stands in the band, or where both sides are running text. The rows of a table are not
    a band: its cells are short, and no caption stands inside it.
    """
    rows = []
    for line in sorted(lines, key=lambda l: (l["y0"], l["x0"])):
        if rows and _v_overlap(rows[-1][0], line) >= 0.5:
            rows[-1].append(line)
        else:
            rows.append([line])
    if len(rows) < 4:
        return []
    rows = [sorted(row, key=lambda l: l["x0"]) for row in rows]
    low = min(l["x0"] for l in lines)
    high = max(l["x1"] for l in lines)
    width = high - low
    if width <= 0:
        return []

    def fits(row, g0, g1):
        """The gutter narrowed by this row, or None when a piece of the row crosses it."""
        centre = (g0 + g1) / 2.0
        for piece in row:
            if piece["x0"] < centre < piece["x1"]:
                return None
            if piece["x1"] <= centre:
                g0 = max(g0, piece["x1"])
            else:
                g1 = min(g1, piece["x0"])
        em = row[0]["size"] or 10.0
        return (g0, g1) if g1 - g0 >= 0.5 * em else None

    bands = []
    taken = 0  # rows before this one belong to a band already
    i = 0
    while i < len(rows):
        row = rows[i]
        em = row[0]["size"] or 10.0
        seeds = [(a["x1"], b["x0"]) for a, b in zip(row, row[1:]) if b["x0"] - a["x1"] >= 1.0 * em]
        found = None
        for g0, g1 in sorted(seeds, key=lambda g: g[0] - g[1]):
            first, last, gutter = i, i, (g0, g1)
            two_sided = [i]
            j = i + 1
            while j < len(rows) and j - two_sided[-1] <= 6:
                narrowed = fits(rows[j], gutter[0], gutter[1])
                if narrowed is None:
                    break
                gutter = narrowed
                centre = (gutter[0] + gutter[1]) / 2.0
                if any(l["x0"] >= centre for l in rows[j]):
                    two_sided.append(j)
                j += 1
            last = two_sided[-1]
            j = i - 1
            reach = i
            while j >= taken and reach - j <= 6:
                narrowed = fits(rows[j], gutter[0], gutter[1])
                if narrowed is None:
                    break
                gutter = narrowed
                centre = (gutter[0] + gutter[1]) / 2.0
                if any(l["x0"] >= centre for l in rows[j]):
                    reach = j
                j -= 1
            first = reach
            centre = (gutter[0] + gutter[1]) / 2.0
            if last - first + 1 < 3 or gutter[0] - low < 0.2 * width or high - gutter[1] < 0.15 * width:
                continue
            span = rows[first:last + 1]
            left = _side_stats([[l for l in r if l["x1"] <= centre] for r in span], centre)
            right = _side_stats([[l for l in r if l["x0"] >= centre] for r in span], centre)
            texty = lambda s, rows_min: (s["rows"] >= rows_min and s["mean"] >= 22 and s["single"] >= 0.8)
            captions = left["caption"] or right["caption"]
            beside_float = captions and ((texty(left, 4) and right["rows"] >= 2)
                                         or (texty(right, 4) and left["rows"] >= 2))
            both_text = (texty(left, 4) and texty(right, 4) and left["aligned"] >= 0.7
                         and right["aligned"] >= 0.7) or (
                left["caption"] and right["caption"] and left["rows"] >= 2 and right["rows"] >= 2
                and left["mean"] >= 18 and right["mean"] >= 18)
            if beside_float or both_text:
                found = (first, last, centre)
                break
        if found:
            first, last, centre = found
            bands.append(([l for r in rows[first:last + 1] for l in r], centre))
            taken = last + 1
            i = last + 1
        else:
            i += 1
    return bands


def _mark_full_width_zone(lines):
    """Re-tag as full-width the left or right lines that stand above the top of the other column.

    The two columns of a zone start at the same height. A line on one side with nothing beside it and
    the other column starting only below it belongs to the full-width text above the columns: the
    short last line of a title or of an abstract, an author line, a keyword line. Without this, such
    a line is taken for the first line of the left column and cut off from its paragraph.
    """
    ordered = sorted(lines, key=lambda l: (l["y0"], l["x0"]))
    segments = [[]]
    for line in ordered:
        if line["col"] == "S":
            segments.append([])
        else:
            segments[-1].append(line)
    for number, segment in enumerate(segments):
        left = [l for l in segment if l["col"] == "L"]
        right = [l for l in segment if l["col"] == "R"]
        if not left or not right:
            # text on one side only between two full-width lines (or on the whole page): there is
            # no second column in this stretch, so it reads as full-width text
            for line in segment:
                line["col"] = "S"
            continue
        top_left = min(l["y0"] for l in left)
        top_right = min(l["y0"] for l in right)
        if top_right > top_left:
            _retag_above(left, top_right, number == 0)
        elif top_left > top_right:
            _retag_above(right, top_left, number == 0)


def _retag_above(side, limit, page_top):
    """Mark as full-width the lines of one column that end above `limit`, the top of the other column.

    Such lines are the leftovers of full-width text: one to a few short rows. Rows of running text
    that fill their column are something else, a column that starts higher because a figure stands
    on top of the other one, and they stay in their column. At the top of a page, with no
    full-width text above, only one or two rows can be such a leftover.
    """
    above = [l for l in side if l["y1"] <= limit + 1.0]
    if not above:
        return
    rows = []
    for line in sorted(above, key=lambda l: (l["y0"], l["x0"])):
        if rows and _v_overlap(rows[-1][0], line) >= 0.5:
            rows[-1].append(line)
        else:
            rows.append([line])
    if page_top and len(rows) > 2:
        return
    if len(rows) > 4:
        low = min(l["x0"] for l in side)
        high = max(l["x1"] for l in side)
        filled = 0
        for row in rows:
            em = row[0]["size"] or 10.0
            if min(l["x0"] for l in row) <= low + 3.0 * em and max(l["x1"] for l in row) >= high - 1.5 * em:
                filled += 1
        if filled * 2 >= len(rows):
            return
    for line in above:
        line["col"] = "S"


def _cut_at_gutter(lines, split):
    """Cut a line that runs across the gutter into its left and its right piece.

    With a narrow gutter some extractors join the end of a left-column row and the start of the
    row beside it into one line. Where the extractor gives word boxes, the gap that stands on the
    gutter shows: it is wider than a word space, and a line of full-width text has no such gap.
    """
    out = []
    # where the rows of the right column start: a word that begins exactly there after a gap is
    # the start of such a row even when an overfull left row has eaten most of the gutter
    starts = {}
    for line in lines:
        if line["x0"] >= split - 2.0:
            starts[round(line["x0"])] = starts.get(round(line["x0"]), 0) + 1
    right_start = max(starts.items(), key=lambda kv: kv[1])[0] if starts else None
    for line in lines:
        words = line.get("words")
        cut = None
        if words and line["x0"] < split < line["x1"]:
            em = line["size"] or 10.0
            for k in range(len(words) - 1):
                gap = words[k + 1][0] - words[k][1]
                at_start = right_start is not None and abs(words[k + 1][0] - right_start) <= max(1.0, 0.15 * em)
                if words[k][1] <= split + 0.5 * em and words[k + 1][0] >= split - 0.5 * em \
                        and (gap >= 0.6 * em or (gap >= 0.3 * em and at_start)):
                    cut = k + 1
                    break
        if cut is None:
            out.append(line)
            continue
        for part in (words[:cut], words[cut:]):
            piece = dict(line)
            piece["words"] = part
            piece["text"] = norm_ws(" ".join(w[2] for w in part))
            piece["x0"] = part[0][0]
            piece["x1"] = part[-1][1]
            out.append(piece)
    return out


def _order_lines(page, hint=None):
    """Lines of one page in reading order, each tagged with its column: L, R or S (spanning or single).

    The gutter that was found is kept in page["split"], so pages that cannot decide for themselves
    can be ordered again with the gutter of the other pages as `hint`.
    """
    page["split"] = None
    lines = [l for l in page["lines"] if not l.get("furn")]
    if not lines:
        return [], False
    if lines[0]["x0"] is None:
        for line in lines:
            line["col"] = "S"
        return lines, False
    if page.get("preordered"):
        # the extractor reported no line widths, so columns cannot be measured; its own order is
        # kept, and a jump back up the page marks the start of the next column
        column = 1
        prev = None
        height = page.get("height") or 800.0
        for line in lines:
            if prev is not None and line["y0"] < prev["y0"] - 0.25 * height:
                column += 1
            line["col"] = "C%d" % column
            prev = line
        return lines, False  # nothing was reordered, so the page is not reported as rearranged
    width = page.get("width") or max(l["x1"] for l in lines)
    split = _column_split(lines, width, hint)
    if split is None:
        for line in lines:
            line["col"] = "S"
        bands = _side_bands(lines)
        if not bands:
            return _row_order(lines), False
        # Above a band, its left side, its right side, below it: the text keeps its flow and what
        # stands beside it (a figure with its caption, a second algorithm) follows as a whole.
        page["side_bands"] = len(bands)
        ordered = []
        rest = sorted(lines, key=lambda l: (l["y0"], l["x0"]))
        for number, (members, x) in enumerate(bands, 1):
            ids = set(id(l) for l in members)
            top = min(l["y0"] for l in members)
            above = [l for l in rest if id(l) not in ids and l["y0"] < top]
            rest = [l for l in rest if id(l) not in ids and l["y0"] >= top]
            beside = [l for l in members if (l["x0"] + l["x1"]) / 2.0 >= x]
            for line in beside:
                line["col"] = "W%d" % number
            ordered += _row_order(above) + _row_order([l for l in members if (l["x0"] + l["x1"]) / 2.0 < x])
            ordered += _row_order(beside)
        return ordered + _row_order(rest), False
    page["split"] = split
    lines = _cut_at_gutter(lines, split)
    usable = [l for l in lines]
    col_width = (max(l["x1"] for l in usable) - min(l["x0"] for l in usable)) / 2.0
    for line in lines:
        if line["x0"] < split - 0.12 * col_width and line["x1"] > split + 0.12 * col_width:
            line["col"] = "S"
        elif (line["x0"] + line["x1"]) / 2.0 < split:
            line["col"] = "L"
        else:
            line["col"] = "R"
    _mark_full_width_zone(lines)
    ordered = []
    left = []
    right = []
    span = []
    for line in sorted(lines, key=lambda l: (l["y0"], l["x0"])):
        if line["col"] == "S":
            if left or right:
                ordered += _row_order(left) + _row_order(right)
                left, right = [], []
            span.append(line)
            continue
        if span:
            ordered += _row_order(span)
            span = []
        if line["col"] == "L":
            left.append(line)
        else:
            right.append(line)
    ordered += _row_order(span) + _row_order(left) + _row_order(right)
    return ordered, True


def _visual_blocks(pages, body):
    """Group ordered lines into visual blocks using gaps, font changes, indents and columns."""
    gaps = []
    for page in pages:
        prev = None
        for line in page["ordered"]:
            if prev is not None and line["y0"] is not None and prev["col"] == line["col"]:
                gap = line["y0"] - prev["y1"]
                if 0 <= gap < 40:
                    gaps.append(gap)
            prev = line
    typical_gap = _median(gaps, 2.0)
    blocks = []
    for page in pages:
        current = None
        ordered = page["ordered"]
        right_edge = {}
        left_col = {}
        for line in ordered:
            if line["x1"] is not None:
                right_edge[line["col"]] = max(right_edge.get(line["col"], 0.0), line["x1"])
                left_col[line["col"]] = min(left_col.get(line["col"], 1e9), line["x0"])
        # Rows that read like a heading by their words, end before the edge of their column and
        # stand above running text. A table cell 'Model' or a label in a figure reads like a
        # heading too, but what follows it is another short piece, not a full line.
        rows = []
        start = 0
        while start < len(ordered):
            end = start + 1
            if ordered[start]["y0"] is not None:
                while end < len(ordered) and ordered[end]["y0"] is not None \
                        and ordered[end]["col"] == ordered[start]["col"] \
                        and _v_overlap(ordered[start], ordered[end]) >= 0.5:
                    end += 1
            rows.append((start, end))
            start = end
        # rows laid out as a grid: three or more pieces set well apart, as the cells of a table row are
        grid_row = {}
        for start, end in rows:
            if end - start >= 3 and ordered[start]["y0"] is not None:
                pieces = sorted(ordered[start:end], key=lambda l: l["x0"])
                wide = sum(1 for a, b in zip(pieces, pieces[1:])
                           if b["x0"] - a["x1"] >= 1.5 * (a["size"] or body or 10.0))
                grid_row[start] = wide >= 2
        heading_row = {}
        for number in range(len(rows) - 1, -1, -1):
            start, end = rows[number]
            first = ordered[start]
            if first["y0"] is None or number + 1 >= len(rows):
                continue
            below = ordered[rows[number + 1][0]:rows[number + 1][1]]
            if below[0]["y0"] is None or below[0]["col"] != first["col"]:
                continue
            right = right_edge.get(first["col"], 1e9)
            em = below[0]["size"] or body or 10.0
            words = below[0]["text"]
            # running text below: one piece that fills the column, or a shorter one that reads as a sentence
            full_line = (len(below) == 1 and caption_label(words) is None
                         and below[0]["x0"] <= left_col.get(first["col"], 0.0) + 4.0 * em
                         and (below[0]["x1"] >= right - 1.5 * em or (
                             _vis_len(words) >= 16 and bool(_TERMINAL_END.search(words) or _PROSE_MARK.search(words)))))
            label = _block_text(ordered[start:end])
            # '摘要', '關鍵詞' or 'Keywords' alone on a row is a label whatever stands under it
            front_label = len(label) <= 14 and _section_kind(label) in ("abstract", "front")
            if (full_line or front_label or heading_row.get(rows[number + 1][0])) \
                    and _heading_row(ordered[start:end], right):
                heading_row[start] = True
        # The piece that takes the most room speaks for its row: a row that ends in a few small
        # capitals or a superscript is not set in smaller type, and 'gin (+33.1%) and' beside the
        # rest of its sentence is not a formula.
        row_size = {}
        row_words = {}
        for start, end in rows:
            pieces = ordered[start:end]
            if pieces[0]["y0"] is not None and len(pieces) > 1:
                widest = max(pieces, key=lambda l: l["x1"] - l["x0"])
                words = " ".join(l["text"] for l in sorted(pieces, key=lambda l: l["x0"]))
            else:
                widest, words = pieces[0], pieces[0]["text"]
            for position in range(start, end):
                row_size[position] = widest["size"]
                row_words[position] = words
        for position, line in enumerate(ordered):
            geo = line["y0"] is not None
            start_new = current is None
            if not start_new:
                prev = current["lines"][-1]
                height = max((line["y1"] - line["y0"]) if geo else 0, (prev["y1"] - prev["y0"]) if geo else 0,
                             (body or 10) * 1.05)
                if not geo:
                    start_new = False
                elif prev["col"] != line["col"]:
                    start_new = True
                else:
                    gap = line["y0"] - prev["y1"]
                    same_row = _v_overlap(prev, line) >= 0.5
                    # a break needs the piece and its row to agree: a row whose last piece is a few
                    # small capitals is not set in smaller type. The row alone never asks for a break:
                    # a tick label '4' that shares its row with the larger legend title 'Model' would
                    # otherwise start a block '4 Model' that reads like a heading
                    size_now, size_before = row_size[position], row_size[position - 1]
                    size_change = bool(line["size"] and prev["size"] and abs(line["size"] - prev["size"]) > 0.9
                                       and size_now and size_before and abs(size_now - size_before) > 0.9)
                    words_now, words_before = row_words[position], row_words[position - 1]
                    formula_edge = (_mathy(line["text"]) != _mathy(prev["text"])
                                    and _mathy(words_now) != _mathy(words_before))
                    # the block so far is a caption: its first sentence may be bold, its parts lettered
                    in_caption = caption_label(current["lines"][0]["text"]) is not None
                    bold_change = line["bold"] != prev["bold"] and (
                        len(prev["text"]) < 90 and not _TERMINAL_END.search(prev["text"]) if prev["bold"]
                        else len(line["text"]) < 90)
                    left_edge = min(l["x0"] for l in current["lines"])
                    indent = line["x0"] - left_edge
                    prev_ended = bool(_TERMINAL_END.search(prev["text"]))
                    if bold_change and prev["bold"] and line.get("bold_lead") and not prev_ended \
                            and prev["x1"] >= right_edge.get(prev["col"], 1e9) - 1.5 * (prev["size"] or 10.0):
                        # a bold phrase that fills its line and runs on into the next line opens a
                        # paragraph or a list item; a heading would end before the edge of the column
                        bold_change = False
                    if same_row:
                        start_new = False
                    elif grid_row.get(position) and not current.get("grid") \
                            and caption_label(current["lines"][0]["text"]) and len(current["lines"]) <= 4:
                        # the first row of a table right under its caption: the caption ends here
                        start_new = True
                    elif _one_row_caption(current["lines"], right_edge.get(line["col"], 1e9),
                                          left_col.get(line["col"], 0.0)):
                        # a caption that takes one short row is complete; the table or the text
                        # under it is not part of it
                        start_new = True
                    elif gap < -height:
                        start_new = True
                    elif formula_edge and max(len(line["text"]), len(prev["text"])) > 45 \
                            and not (_mathy(words_now) and not prev_ended and indent < 0.6 * (body or 10.0)
                                     and _WORD_END.search(words_now)):
                        # a display formula set right under or above a full line of prose is its own block;
                        # '... are encoded as an' / 'S × S × (B ∗ 5 + C) tensor.' is one sentence going on
                        start_new = True
                    elif gap > max(typical_gap * 1.9 + 1.5, 0.45 * height):
                        start_new = True
                    elif size_change and (len(line["text"]) < 100 or len(prev["text"]) < 100):
                        start_new = True
                    elif bold_change and not in_caption:
                        start_new = True
                    elif caption_label(line["text"]) and (prev_ended or gap > 0.25 * height
                                                          or len(prev["text"]) < 40):
                        # a caption starts after a finished line, a gap or loose figure text; a full
                        # unfinished line before it means 'Table 6.' merely continues a sentence
                        start_new = True
                    elif _BULLET.match(line["text"]) and (prev_ended or indent < 3) \
                            and not (in_caption and _LETTERED.match(line["text"])) \
                            and not (not prev_ended and _LETTERED.match(line["text"])
                                     and prev["x1"] >= right_edge.get(prev["col"], 1e9) - 1.5 * (prev["size"] or 10.0)):
                        # ('(a) ...' right under 'Figure 2: ...' is a part of that caption)
                        start_new = True
                    elif _REF_ENTRY.match(line["text"]) and (
                            _SENT_END.search(prev["text"]) or _REF_ENTRY.match(current["lines"][0]["text"])):
                        # '[12] Author ...' after a finished entry: the next entry of a reference list. A
                        # citation '[43]' that happens to start a line of running text is not one.
                        start_new = True
                    elif len(line["text"]) > 12 and _ABSTRACT_START.match(line["text"]) and (
                            prev_ended or prev["x1"] < right_edge.get(prev["col"], 1e9) - 3.0 * (prev["size"] or 10.0)):
                        # '摘要：...' or 'Abstract: ...' right under an affiliation line set in the same type
                        start_new = True
                    elif _KEYWORDS_START.match(line["text"]) and prev_ended:
                        # 'Key words: ...' or '关键词 ...' right under the last line of the abstract
                        start_new = True
                    elif indent > max(5.0, 0.6 * (body or 10)) and indent < 60 \
                            and _SENT_END.search(prev["text"]) and len(current["lines"]) >= 1:
                        # (a closing bracket at the line end does not finish a sentence: the first line
                        # of a list item '(a) ... 耦合（coupling）' is not a paragraph of its own)
                        start_new = True
                    else:
                        # A manuscript set with one line spacing and one typeface throughout gives
                        # none of the signs above. What is left is where the lines end.
                        em = line["size"] or body or 10.0
                        right = right_edge.get(line["col"], 1e9)
                        prev_short = prev["x1"] < right - 3.0 * em
                        styled = bool(body and line["size"] and (line["bold"] or line["size"] > body * 1.04))
                        if heading_row.get(position) and (prev_ended or prev_short):
                            # a heading row after a finished paragraph
                            start_new = True
                        elif current.get("heading_row") and not (
                                styled and line["bold"] == prev["bold"] and not size_change):
                            # the row above was a heading on its own; a second row in the same
                            # heading style would be the heading running on
                            start_new = True
                        elif prev_short and not prev_ended and line["x1"] >= right - 1.5 * em \
                                and 1.2 * em <= line["x0"] - left_col.get(line["col"], line["x0"]) <= 4.0 * em:
                            # a short line without end punctuation (a caption, a heading) and then
                            # a full line with a first-line indent: a new paragraph starts
                            start_new = True
            if start_new:
                current = {"page": page["page"], "lines": [line], "col": line["col"], "ocr": bool(page.get("ocr")),
                           "height": page.get("height"), "width": page.get("width"),
                           "heading_row": bool(heading_row.get(position)), "grid": bool(grid_row.get(position))}
                blocks.append(current)
            else:
                current["lines"].append(line)
                if grid_row.get(position):
                    current["grid"] = True
    return blocks, typical_gap


def _one_row_caption(lines, right, left):
    """Whether the block so far is a caption that fits in one row well short of the column width.

    A caption that wraps fills its first row. 'Table 2' alone on a row is only the label, with the
    name of the table on the next row, so it is not complete.
    """
    first = lines[0]
    if first.get("y0") is None or any(_v_overlap(first, l) < 0.5 for l in lines[1:]):
        return False
    text = _block_text(lines)
    if caption_label(text) is None or len(text) < 8:
        return False
    width = max(l["x1"] for l in lines) - min(l["x0"] for l in lines)
    return right > left and width < 0.75 * (right - left)


def _heading_row(row, right):
    """Whether one text row reads like a heading by its words and ends before the edge of its column.

    A numbered or known heading that wraps fills its first row; one that ends early is complete.
    """
    text = _block_text(row)
    if not text or len(text) > 80:
        return False
    if max(l["x1"] for l in row) > right - 3.0 * (row[0]["size"] or 10.0):
        return False
    cand = classify_heading_text(text)
    return bool(cand and cand[2] in ("strong", "numbered"))


def _plain_blocks(pages):
    """Blocks for pages without geometry (pypdf, plain pdftotext, OCR): blank lines and headings split."""
    blocks = []
    for page in pages:
        current = None
        lengths = sorted(len(l["text"]) for l in page["ordered"])
        typical = lengths[int(0.75 * (len(lengths) - 1))] if lengths else 80  # length of a full line
        for line in page["ordered"]:
            text = line["text"]
            cand = classify_heading_text(text) if len(text) <= 120 else None
            is_cap = caption_label(text) is not None
            start_new = current is None
            heading_start = bool(current is None and cand and cand[2] in ("strong", "numbered"))
            if not start_new:
                prev = current["lines"][-1]["text"]
                prev_ended = bool(_TERMINAL_END.search(prev))
                prev_short = len(prev) < 0.6 * typical  # a short line ends a paragraph or is a title
                if current.get("solo"):
                    start_new = True
                    heading_start = bool(cand and cand[2] in ("strong", "numbered") and (prev_ended or prev_short))
                elif cand and (cand[2] == "strong" or prev_ended or prev_short):
                    # without font facts a numbered line counts as a heading only after a finished
                    # or short line, so a wrapped line that starts with a number stays in its paragraph
                    start_new = True
                    heading_start = True
                elif is_cap and (prev_ended or prev_short):
                    start_new = True
                elif _BULLET.match(text) and prev_ended:
                    start_new = True
                elif prev_ended and prev_short and len(current["lines"]) >= 2:
                    start_new = True
            if start_new:
                current = {"page": page["page"], "lines": [line], "col": "S", "ocr": bool(page.get("ocr")),
                           "height": None, "width": None, "solo": heading_start and len(text) < 100}
                blocks.append(current)
            else:
                current["lines"].append(line)
    return blocks


def _rows_text(lines):
    """Rows of a table, cells separated by ' | ', with a cell kept empty where a row has nothing in a column.

    A regression table leaves the first columns of a row empty when a variable enters only in the
    later models. Written without the empty cells, '0.027 | 0.028 | 0.028' would read as the values
    of models 1 to 3 when they belong to models 2 to 4.

    Rows are formed by height: a piece joins the row whose band holds its middle, unless that row
    already has a piece in the same place. So a row label set halfway between the coefficient and
    the standard error below it joins the coefficient row. The rows with the most pieces show where
    the columns are; every other piece goes to the column whose middle is nearest to its own. A
    piece that reaches over two columns (a note under the table, a spanning header) is left as it is.
    """
    if any(l.get("x0") is None or l.get("y0") is None for l in lines):
        return "\n".join(l["text"] for l in lines)
    rows = []
    for piece in sorted(lines, key=lambda l: (l["y0"], l["x0"])):
        middle = (piece["y0"] + piece["y1"]) / 2.0
        home = None
        for row in reversed(rows[-3:]):
            if row["y0"] - 1.0 <= middle <= row["y1"] + 1.0 and not any(
                    min(c["x1"], piece["x1"]) - max(c["x0"], piece["x0"]) > 1.0 for c in row["cells"]):
                home = row
                break
        if home is None:
            rows.append({"y0": piece["y0"], "y1": piece["y1"], "cells": [piece]})
        else:
            home["cells"].append(piece)
    rows = [sorted(row["cells"], key=lambda l: l["x0"]) for row in rows]
    widest = max(len(row) for row in rows) if rows else 0
    if widest < 3 or all(len(row) == widest for row in rows):
        return "\n".join(" | ".join(c["text"] for c in row) for row in rows)
    full = [row for row in rows if len(row) == widest]
    anchors = [sum((row[k]["x0"] + row[k]["x1"]) / 2.0 for row in full) / len(full) for k in range(widest)]
    out = []
    for row in rows:
        if len(row) == widest or any(sum(1 for a in anchors if piece["x0"] <= a <= piece["x1"]) >= 2 for piece in row):
            out.append(" | ".join(c["text"] for c in row))
            continue
        cells = [""] * widest
        for piece in row:
            middle = (piece["x0"] + piece["x1"]) / 2.0
            nearest = min(range(widest), key=lambda n: abs(anchors[n] - middle))
            cells[nearest] = (cells[nearest] + " " + piece["text"]).strip()
        while cells and not cells[-1]:
            cells.pop()
        out.append(" | ".join(cells))
    return "\n".join(out)


def _vis_len(text):
    """Width of a text in Latin character cells: a Chinese, Japanese or Korean character takes two.

    Line-length rules are about how much of the column a line fills. A full line of a Chinese column
    holds about 22 characters and is as wide as 44 Latin ones.
    """
    return sum(2 if ord(ch) >= 0x2E80 else 1 for ch in text)


_PANEL_LABELS = re.compile(u"^(?:[（(][a-zA-Z][）)]\\s*)+$")  # '(a) (b)' under a figure
_PROSE_MARK = re.compile(u"[。，；：？！]|[a-z]{2,}[,;:] |[a-z]{3,}\\. [A-Z]")


def _mathy(text):
    """A short piece that is formula material rather than prose: operators, Greek, lost glyphs, few letters.

    A piece with sentence punctuation is prose however few letters it has: '论文的新颖性低(p<0.001)，见表2。'
    """
    if _PROSE_MARK.search(text) or _PANEL_LABELS.match(text):
        return False
    signs = "=" in text or bool(_MATH.search(text))
    if not signs and re.search(u"[.。;；]\\s*$", text) and re.search(u"[A-Za-z\u4e00-\u9fff]{2,}", text):
        return False  # 'F1 score of 91.0%.', 'et al., 2013).': the last words of a sentence
    if re.match(u"^[a-z]{2,}\\s", text) and re.search(u"[.。]\\s*$", text):
        return False  # 'as Ti ∈ R^H.': a sentence that ends in a symbol
    cjk = sum(1 for ch in text if u"\u4e00" <= ch <= u"\u9fff")
    if cjk >= 6 and cjk >= 0.5 * len(text) and "=" not in text:
        return False  # '造成吸收峰的消光係數（ε）下降': a Greek letter does not make a phrase a formula
    if _vis_len(text) > 34:
        # a longer row of a display formula: an equals sign, no word of four letters, no Chinese
        return (_vis_len(text) <= 160 and "=" in text
                and not re.search(u"[A-Za-z]{4,}|[\u4e00-\u9fff]", text)
                and len(re.findall(u"\\b[a-z]{3}\\b", text)) <= 1)  # 'for the H = 768 and ...' is prose
    if _MATH.search(text) or u"\ufffd" in text:
        return True
    letters = sum(1 for ch in text if ch.isalpha())
    return letters < 0.5 * len(text) and not re.match(r"^[\d.,%\s\-+]+$", text)


def _numeric_lines(lines):
    return sum(1 for l in lines if len(re.findall(r"\d", l["text"])) >= max(2, 0.3 * len(l["text"])))


def _looks_like_table(vb, body):
    """A block of table cells: mostly short pieces, many of them numbers or several to a row.

    Running text is not a table even when its lines are short and full of figures: lines that carry
    sentence punctuation show prose.
    """
    lines = vb["lines"]
    if len(lines) < 4 or lines[0]["y0"] is None:
        return False
    short = sum(1 for l in lines if _vis_len(l["text"]) <= 28)
    prose = sum(1 for l in lines if _PROSE_MARK.search(l["text"]))
    if prose >= 0.4 * len(lines):
        return False
    # a paragraph with inline formulas arrives as a few full lines and many loose symbols; the
    # full lines hold most of its characters, which is never so for the cells of a table
    total = sum(len(l["text"]) for l in lines)
    if total and sum(len(l["text"]) for l in lines if _vis_len(l["text"]) > 40) >= 0.5 * total:
        return False
    numeric = _numeric_lines(lines)
    same_row = sum(1 for a, b in zip(lines, lines[1:]) if abs(a["y0"] - b["y0"]) < 3.0)
    if prose == 0 and numeric >= 0.6 * len(lines):
        # rows of figures that the extractor kept whole, one line per table row
        return True
    return short >= 0.7 * len(lines) and (numeric >= 0.3 * len(lines) or same_row >= 0.3 * len(lines))


_FORMULA_PIECE = re.compile(u"^[\\s()\\[\\]{}（）,，.;:=+\\-−–*/^_|<>≤≥'′A-Za-z0-9\u0370-\u03ff\u2200-\u22ff"
                            u"\ue000-\uf8ff\ufffd]{1,6}$")
_BRACKET_PIECE = re.compile(u"^[\\s()\\[\\]{}（）=,，]+$")


def _looks_like_equation(lines):
    """A block made of formula pieces: most lines are math fragments and few are rows of numbers.

    A display formula can also arrive glyph by glyph, as single letters, brackets and signs. Table
    cells do not look like that: brackets and equals signs never stand alone in a cell.
    """
    if not lines:
        return False
    if _numeric_lines(lines) >= 0.3 * len(lines):
        return False
    # a sentence that leads up to its formula ('吸光度可表示为下式：A = εbc') arrives as full lines of
    # prose and a handful of symbols: the prose holds most of the characters
    total = sum(len(l["text"]) for l in lines)
    if total and sum(len(l["text"]) for l in lines if _vis_len(l["text"]) > 40 and not _mathy(l["text"])) >= 0.5 * total:
        return False
    if sum(1 for l in lines if _mathy(l["text"])) >= 0.6 * len(lines):
        return True
    if len(lines) <= 8 and "=" in "".join(l["text"] for l in lines) \
            and _mathy(" ".join(l["text"] for l in lines)):
        # a short formula in a few pieces, 'KEv = 1 −' '3' 'N ∗(N −1)' '2L': read as one line it is a formula
        return True
    if len(lines) < 5:
        return False
    tiny = sum(1 for l in lines if _FORMULA_PIECE.match(l["text"]))
    brackets = sum(1 for l in lines if _BRACKET_PIECE.match(l["text"]))
    return tiny >= 0.85 * len(lines) and brackets >= 2


_APPX_HEAD = re.compile(u"^([A-Z])((?:\\.\\d{1,2}){0,2})\\.?\\s+([A-Z\u4e00-\u9fff].{1,100})$")
_STARTS_OK = re.compile(u"^[A-Z0-9\u4e00-\u9fff（(]")  # a heading does not start in lower case
# (no '^' here: it marks a raised run, and 'S^2 activation' is a heading; glyphs that could not be
# decoded are formula material)
_NOT_IN_HEADING = re.compile(u"[\\[\\]{}#=|<>@\\\\_~\ue000-\uf8ff\ufffd]|\\.\\.\\.")


_LEAD_NUMBER = re.compile(u"^\\s*(\\d{1,2}(?:\\.\\d{1,2}){0,3})[.．]?\\s")
_AFFILIATION = re.compile(
    u"\\b(?:Universit|Institut|Department|Dept\\b|College|School of|Laborator|Academy|Hospital|Faculty|"
    u"Research Cent|Cent(?:er|re) (?:for|of)|Inc\\b|Ltd\\b|Corp\\b|GmbH|Co\\., )"
    u"|大学|学院|研究所|研究院|实验室|科学院|医院|公司|研究中心|大學|學院|實驗室|醫院", re.I)


def toc_key(text):
    """A heading as a bookmark key: its core without any white space.

    Extractors differ on the space between a Chinese and a Latin run ('FWCI对' in the bookmark,
    'FWCI 对' on the page), so bookmark titles and page text are compared without spaces, and
    without the '^' that marks a raised run on the page ('S^2' there, 'S2' in the bookmark).
    """
    return re.sub(u"[\\s^]+", "", heading_core(text))


def _toc_level(key, toc_titles, number=None, toc_numbers=None):
    """Level of a heading in the file's own table of contents, or None.

    A bookmark title can carry extra text (a footnote merged into it), so a bookmark that starts with
    the heading text also counts when the text is long enough to be specific; the reverse, a block
    longer than its bookmark, counts for a few extra characters such as a footnote mark, or when the
    bookmark is long enough to have been cut off by the program that wrote it.
    When the block and the bookmark both carry a section number, the numbers must agree: a table
    cell '1 Dataset' is not the section '3.2 Dataset'. The same number with the same first words is
    a match even when the rest differs in punctuation.
    """
    found = None
    if key in toc_titles:
        found = key
    elif len(key) >= 8:
        for title in toc_titles:
            if title.startswith(key) or (len(title) >= 8 and key.startswith(title)
                                         and (len(key) - len(title) <= 4 or len(title) >= 30)):
                found = title
                break
    if found is None and number and toc_numbers and len(key) >= 2:
        for title, numbers in toc_numbers.items():
            if number in numbers and len(title) >= 2:
                same = 0
                for a, b in zip(title, key):
                    if a != b:
                        break
                    same += 1
                if same >= min(4, len(title), len(key)):
                    found = title
                    break
    if found is None:
        return None
    known = (toc_numbers or {}).get(found)
    if number and known and "" not in known and number not in known:
        return None
    return toc_titles[found]


def _block_text(lines):
    """Text of a visual block: pieces that share a row and stand apart are joined with a space.

    Chinese lines are otherwise joined without spaces, which glues a label to the text set beside it:
    '摘 要' in front of the first sentence of the abstract, '关键词' in front of the first keyword.
    """
    parts = []
    prev = None
    for line in lines:
        if (parts and prev is not None and line.get("y0") is not None and prev.get("y0") is not None
                and _v_overlap(prev, line) >= 0.5
                and line["x0"] - prev["x1"] >= 0.3 * (line.get("size") or 10.0)):
            parts[-1] = parts[-1] + " " + line["text"]
        else:
            parts.append(line["text"])
        prev = line
    return join_lines(parts)


def _heading_like_title(text):
    """Whether the words after a section number read like a title rather than a sentence."""
    words = re.sub(u"^\\S+\\s+", "", text.strip()).split()
    if len(words) <= 5:
        return True
    long_words = [w for w in words if len(w) > 3]
    capitalized = sum(1 for w in long_words if w[:1].isupper())
    return bool(long_words) and capitalized * 2 >= len(long_words)


def _classify_pdf_blocks(vblocks, body, first_page, toc_titles, geometry, bold_info=True, toc_numbers=None):
    """Turn visual blocks into typed raw blocks.

    A heading is accepted on words (known heading, numbering in sequence, table of contents) or on style
    (larger or bold type). Style alone is not trusted on the first page before the first real heading,
    where author names and journal banners are set in large type.
    """
    seq = NumberSequence()
    raw = []
    title_size = 0.0
    title_idx = None
    seen_real = False
    toc_depth = max(toc_titles.values()) if len(toc_titles) >= 5 else 0
    toc_numbered = any(number for numbers in (toc_numbers or {}).values() for number in numbers)
    if geometry:
        for idx, vb in enumerate(vblocks):
            if vb["page"] != first_page:
                break
            # the largest glyphs decide: a title in small capitals has its dominant size below its capitals
            size = max(l.get("smax") or l["size"] or 0 for l in vb["lines"])
            top = vb["lines"][0]["y0"]
            text = _block_text(vb["lines"])
            if _section_kind(text) == "abstract" or heading_core(text) in _SURE_HEADINGS:
                # the title stands before the abstract and the introduction: what follows them
                # on the first page (the labels of a figure set in large type) is not a title
                break
            if (vb["height"] and top < 0.55 * vb["height"] and size > title_size + 0.2 and 8 <= len(text) <= 300
                    and not _PAGE_NUMBER.match(text) and classify_heading_text(text) is None
                    and caption_label(text) is None):
                title_size = size
                title_idx = idx
        if body and title_size < body * 1.15:
            title_idx = None
    # left and right edge of the text in each column of each page, to tell a line that fills its
    # column from one that ends early and a first line that is indented from one that is not
    edges = {}
    if geometry:
        for vb in vblocks:
            xs = [(l["x0"], l["x1"]) for l in vb["lines"] if l.get("x0") is not None]
            if xs:
                key = (vb["page"], vb["col"])
                low, high = edges.get(key, (1e9, -1e9))
                edges[key] = (min(low, min(x[0] for x in xs)), max(high, max(x[1] for x in xs)))
    for idx, vb in enumerate(vblocks):
        lines = vb["lines"]
        text = _block_text(lines)
        if not text:
            continue
        # pieces that share a row count as one row: a section number is often a piece of its own, and a
        # heading set with spaces between its characters arrives as one piece per character
        nrows = 1 + sum(1 for a, b in zip(lines, lines[1:]) if a["y0"] is None or _v_overlap(a, b) < 0.5)
        size = max(l["size"] or 0 for l in lines) if geometry else 0
        bold = geometry and sum(1 for l in lines if l["bold"]) * 2 >= len(lines)
        ratio = (size / body) if (geometry and body and size) else 1.0
        entry = {"type": "para", "text": text, "page": vb["page"], "level": None, "label": None,
                 "ocr": vb["ocr"], "col": vb["col"], "size": size, "line": None,
                 "front_zone": vb["page"] == first_page and not seen_real,
                 "styled": bool(bold or ratio >= 1.04 or not geometry)}
        placed = [l for l in lines if l.get("x0") is not None and l.get("y0") is not None] if geometry else []
        if placed:
            # the rectangle of the block on its page, in the units of the page (origin top left)
            entry["boxes"] = [[vb["page"], min(l["x0"] for l in placed), min(l["y0"] for l in placed),
                               max(l["x1"] for l in placed), max(l["y1"] for l in placed)]]
        if geometry and len(lines) <= 80 and all(l.get("x0") is not None and l.get("y0") is not None for l in lines):
            # where each piece stands, kept for loose pieces that turn out to be the cells of one table
            entry["pieces"] = [{"x0": l["x0"], "x1": l["x1"], "y0": l["y0"], "y1": l["y1"], "text": l["text"]}
                               for l in lines]
        edge = edges.get((vb["page"], vb["col"]))
        if edge and lines[-1].get("x1") is not None and lines[0].get("x0") is not None:
            em = lines[-1]["size"] or body or 10.0
            # the last line reaches the right edge: the paragraph may go on in the next column or page
            # (or the right edge of the block itself, for an abstract set narrower than the page: its
            # last row is as long as its longest row)
            entry["open_end"] = lines[-1]["x1"] >= edge[1] - 1.2 * em or (
                nrows >= 3 and lines[-1]["x1"] >= max(l["x1"] for l in lines) - 0.5 * em)
            entry["indented"] = lines[0]["x0"] >= edge[0] + 1.2 * em
            # left edge of the first and of the last row: a list item hangs its later rows further in
            entry["x_first"] = min(l["x0"] for l in lines if _v_overlap(l, lines[0]) >= 0.5)
            entry["x_last"] = min(l["x0"] for l in lines if _v_overlap(l, lines[-1]) >= 0.5)
            entry["rows"] = nrows
        label = caption_label(text)
        # a footnote mark set as superscript at the end of the line is not part of a heading's title
        mark = lines[-1].get("tail_mark")
        bare = text[:-len(mark)].rstrip() if (mark and text.endswith(mark) and len(text) > len(mark) + 3) else text
        cand = classify_heading_text(bare) if len(text) <= 160 and nrows <= 3 else None
        if cand and vb["ocr"] and cand[2] in ("numbered", "weak") and not _reads_like_words(bare):
            # OCR of a chart gives lines such as '(6) SMR ERT' or '5 砺 = a rm': a number, then noise
            cand = None
        lead = _LEAD_NUMBER.match(bare)
        toc_level = _toc_level(toc_key(bare), toc_titles, lead.group(1) if lead else None,
                               toc_numbers) if len(text) <= 160 else None
        in_toc = toc_level is not None
        letters = len(re.findall(u"[A-Za-z\u4e00-\u9fff]", text))
        ended = bool(_TERMINAL_END.search(text))
        digits = sum(1 for ch in text if ch.isdigit())
        # a heading set apart by style alone must read like words: no brackets, operators or mostly digits
        style_ok = (geometry and not entry["front_zone"] and bool(_STARTS_OK.match(text)) and letters >= 3
                    and not _NOT_IN_HEADING.search(text) and digits <= 0.3 * len(text))
        appx = _APPX_HEAD.match(text) if len(text) <= 110 else None
        smax = max(l.get("smax") or l["size"] or 0 for l in lines) if geometry else 0
        ratio_max = (smax / body) if (geometry and body and smax) else 1.0
        ascii_letters = [ch for ch in text if ch.isalpha() and ord(ch) < 128]
        mostly_caps = bool(ascii_letters) and sum(1 for ch in ascii_letters if ch.isupper()) >= 0.8 * len(ascii_letters)
        numbered_ok = False
        list_item = False
        unstyled = False
        if cand and cand[2] == "numbered" and not in_toc:
            styled = bold or ratio >= 1.04 or ratio_max >= 1.08 or mostly_caps or not geometry
            if not styled and not bold_info and nrows == 1:
                # the extractor reports no bold face: a single row that forms a block of its own
                # counts; a single-number line must also be short or in title case, because
                # '2. The model generalizes to ...' is a list item
                styled = cand[0] >= 2 or _heading_like_title(text)
            elif not styled and nrows == 1 and cjk_ratio(bare) >= 0.3:
                # Chinese headings are often set in another typeface at body size, with no bold flag:
                # a short numbered row of its own counts, and is confirmed later by what follows it
                styled = unstyled = len(bare) <= 32
            elif not styled and nrows == 1 and cand[0] >= 2:
                # '2.1. Materials' in italics at body size: numbered lists do not use this numbering
                styled = unstyled = len(bare) <= 80 and len(bare.split()) <= 13
            # when the file carries its own table of contents, a numbered line at a depth the table
            # covers but does not list is not a section heading
            covered = toc_depth and cand[0] <= toc_depth
            # among the title lines an author 'I. Sutskever' reads like the Roman heading 'I. Methods',
            # and an affiliation '1 Institute of Chemistry' like the first section
            initial = bool(entry["front_zone"] and (
                (cand[1] and cand[1][:1] == "R" and not mostly_caps) or _AFFILIATION.search(bare)))
            numbered_ok = styled and not covered and not initial and seq.accept(cand[1])
            # a numbered line that does not continue the section numbering is a list item, whatever its style
            list_item = not numbered_ok
        # a bookmark on a line among the title lines that does not read like a heading: programs that
        # write bookmarks from paragraph styles list the title and the author line as well
        toc_front = bool(in_toc and entry["front_zone"] and (cand is None or cand[2] == "weak"))
        if toc_front and (toc_numbered or len(re.findall(u"[，,、;；·]", bare)) >= 2):
            # the bookmarks number the real sections, or the line reads like a list of names
            in_toc = toc_front = False
        if idx == title_idx:
            entry["type"] = "title"
            entry["level"] = 0
        elif label and len(text) <= 2500:
            entry["type"] = "caption"
            entry["label"] = "%s %s" % label
        elif in_toc and nrows <= 3:
            entry["type"] = "heading"
            entry["level"] = toc_level
            entry["numbered"] = bool((cand and cand[1]) or lead or (appx and appx.group(2)))
            entry["in_toc"] = True
            if toc_front:
                entry["toc_front"] = True
            else:
                seen_real = True
            if cand and cand[1]:
                seq.force(cand[1])
        elif cand and (cand[2] == "strong" or numbered_ok) and not (
                cand[2] == "strong" and not cand[1] and geometry and ratio_max < 0.93):
            # (a known word in type smaller than the body, 'Model' under a chart, is a label and falls through)
            if cand[2] == "strong" and cand[1] and not seq.accept(cand[1]):
                seq.force(cand[1])
            entry["type"] = "heading"
            entry["level"] = seq.level(cand[1], cand[0])
            # a bare 'Model' or 'Analysis': how much it counts is decided once the whole paper is known
            entry["bare_known"] = bool(not cand[1] and _section_kind(bare) == "body"
                                       and heading_core(bare) not in _SURE_HEADINGS)
            entry["numbered"] = bool(cand[1])
            entry["unstyled"] = bool(unstyled and cand[2] != "strong")
            seen_real = True
        elif list_item:
            entry["type"] = "list" if len(text) < 600 else "para"
        elif style_ok and appx and (bold or ratio >= 1.04) and nrows <= 2 and not ended:
            entry["type"] = "heading"
            entry["level"] = 1 + appx.group(2).count(".")
            entry["style_only"] = True
            entry["numbered"] = True
        elif style_ok and ratio >= 1.13 and len(text) <= 160 and nrows <= 3 and not ended:
            entry["type"] = "heading"
            entry["level"] = 1 if ratio >= 1.3 else 2
            entry["style_only"] = True
        elif style_ok and bold and len(text) <= 100 and nrows <= 2 and not ended and ratio >= 0.97 \
                and len(text.split()) <= 12 and (cand is not None or len(text) <= 60):
            entry["type"] = "heading"
            entry["level"] = cand[0] if (cand and cand[2] != "weak") else 3
            entry["style_only"] = True
        elif cand and cand[2] == "weak" and len(text) <= 60 and (not geometry or (ratio >= 0.95 and style_ok)):
            entry["type"] = "heading"
            # an unnumbered heading in a paper that numbers its sections is a minor heading
            entry["level"] = 3 if seq.used() else cand[0]
            entry["style_only"] = True
        elif geometry and _looks_like_equation(lines) and len(text) <= 600:
            entry["type"] = "equation"
            number = _equation_number(lines, text)
            if number:
                entry["label"] = "Eq. (%s)" % number
        elif geometry and not entry["front_zone"] and len(text) <= 500 and _equation_number(lines, text) \
                and re.search(u"[=≈∑∫∏]", text) and len(re.findall(r"[A-Za-z]{4,}", text)) <= 4 \
                and sum(1 for ch in text if u"\u4e00" <= ch <= u"\u9fff") <= 12:
            # a display formula with its number: its indices are digits, which makes its pieces
            # look like the cells of a table (MACE, Eq. 8)
            entry["type"] = "equation"
            entry["label"] = "Eq. (%s)" % _equation_number(lines, text)
        elif geometry and not entry["front_zone"] and _looks_like_table(vb, body):
            entry["type"] = "table"
            entry["text"] = _rows_text(lines)
        elif len(lines) <= 3 and len(text) <= 240 and _EQ_END.search(text) and _MATH.search(text) \
                and len(re.findall(r"[A-Za-z]{4,}", text)) <= 4 \
                and sum(1 for ch in text if u"\u4e00" <= ch <= u"\u9fff") <= 12:
            entry["type"] = "equation"
            entry["label"] = "Eq. (%s)" % _EQ_END.search(text).group(1)
        elif geometry and body and size and size <= 0.9 * body and vb["height"] \
                and lines[0]["y0"] > 0.72 * vb["height"] and 20 <= len(text) < 700 \
                and re.match(u"^[\\d*†‡§¶a-z]\\s?\\S", text) and len(re.findall(r"[A-Za-z]{3,}", text)) >= 3:
            entry["type"] = "footnote"
        elif geometry and vb["height"] and vb["page"] == first_page and lines[0]["y0"] > 0.6 * vb["height"] \
                and _FRONT_NOTE.match(text) and len(text) < 1500:
            # received and revised dates, funding, author details at the foot of the first page:
            # a footnote of the title block, which the text above it runs past
            entry["type"] = "footnote"
        elif _BULLET.match(text) and len(text) < 600:
            entry["type"] = "list"
        if entry["type"] == "heading":
            entry["text"] = bare
        raw.append(entry)
    return raw


_EQ_PIECE = re.compile(u"^[（(]\\s*([A-Z]?\\d{1,3}[a-z]?)\\s*[）)]$")


def _equation_number(lines, text):
    """The number of a display formula: '(8)' at its end, or as a piece of its own at the right."""
    found = _EQ_END.search(text)
    if found:
        return found.group(1)
    for line in lines:
        found = _EQ_PIECE.match(line["text"].strip())
        if found:
            return found.group(1)
    return None


def _reads_like_words(text):
    """Whether the title part of a numbered line read by OCR is language: two Chinese characters in a
    row or a word of four letters, and no sign that only a formula or a chart would hold."""
    title = _LEAD_NUMBER.sub("", text, 1) if _LEAD_NUMBER.match(text) else re.sub(u"^[（(\\[]?[\\dA-Za-z一二三四五六七八九十]{1,3}[)）\\].、．]*\\s*", "", text)
    if re.search(u"[=|<>~_\\\\]", title):
        return False
    return bool(re.search(u"[\u4e00-\u9fff]{2}|[A-Za-z]{4}", title))


def _is_fragment(entry):
    """Loose text that is not prose: table cells, formula pieces and labels inside figures."""
    if entry["type"] in ("table", "equation"):
        return True
    return (entry["type"] == "para" and _vis_len(entry["text"]) < 60 and not entry.get("front_zone")
            and not _TERMINAL_END.search(entry["text"]))


# headings that are never a table cell or a label inside a figure
_SURE_HEADINGS = set(["introduction", "conclusion", "conclusions", u"引言", u"前言", u"绪论", u"导言", u"导论",
                      u"结论", u"结语", u"总结"])


def _opens_with_prose(entry):
    """A formula block that starts with a sentence: '效率可用以下公式描述：PCE = ...'."""
    return entry["type"] == "equation" and bool(_PROSE_MARK.search(entry["text"][:60]))


def _nearest_caption(raw, start, end, reach=4):
    """'Figure' or 'Table' for the closest caption around raw[start:end] on the same page, else None."""
    page = raw[start]["page"]
    for distance in range(1, reach + 1):
        for index in (end - 1 + distance, start - distance):
            if 0 <= index < len(raw) and raw[index]["page"] == page and raw[index]["type"] == "caption":
                label = raw[index].get("label") or ""
                if "Figure" in label:
                    return "Figure"
                if "Table" in label:
                    return "Table"
    return None


def _union_boxes(boxes):
    """One rectangle per page around the given [page, x0, y0, x1, y1] rectangles."""
    merged = OrderedDict()
    for page, x0, y0, x1, y1 in boxes:
        if page in merged:
            old = merged[page]
            merged[page] = [page, min(old[1], x0), min(old[2], y0), max(old[3], x1), max(old[4], y1)]
        else:
            merged[page] = [page, x0, y0, x1, y1]
    return list(merged.values())


def _postprocess_raw(raw):
    """Demote headings that only looked like one, and merge runs of loose fragments into one block."""
    numbered_count = sum(1 for e in raw if e["type"] == "heading" and e.get("numbered"))
    bare = [e for e in raw if e["type"] == "heading" and e.get("bare_known")]
    numbered_paper = numbered_count >= 3 and numbered_count >= len(bare)
    if numbered_paper:
        # in a paper that numbers its sections a bare 'Model' or 'Analysis' is a minor heading at
        # most: it must not close the numbered section it stands in
        for entry in bare:
            entry["level"] = 3
    # from the last block to the first, so that a run of figure labels that all look like headings
    # is demoted as a whole instead of each one vouching for the one before it
    for i in range(len(raw) - 1, -1, -1):
        entry = raw[i]
        if entry["type"] != "heading":
            continue
        nxt = raw[i + 1] if i + 1 < len(raw) else None
        prev = raw[i - 1] if i > 0 and raw[i - 1]["page"] == entry["page"] else None
        demote = False
        if entry.get("toc_front"):
            # a bookmarked line among the title lines opens a section only when running text follows
            # it; an author line is followed by an affiliation, a second title by more names
            long_enough = nxt is not None and len(nxt["text"]) >= (100 if cjk_ratio(nxt["text"]) >= 0.3 else 200)
            demote = not (long_enough and nxt["type"] in ("para", "abstract")
                          and len(split_sentences(nxt["text"])) >= 2)
        if entry.get("style_only") or entry.get("unstyled"):
            # a heading known only by its look or its numbering is kept when body text or a firmly
            # known heading follows it; Chinese text needs fewer characters for the same content
            # a numbered heading ('A.1 Setup', '2.1 Materials') carries more proof than a look alone:
            # a shorter paragraph after it is enough, and it vouches for the heading before it
            numbered = bool(entry.get("numbered"))
            # a section may open with a figure or a formula: the text after it is what counts. A
            # formula block that starts with a sentence ('效率可用以下公式描述：PCE = ...') is text.
            after = nxt
            step = i + 1
            while (after is not None and step - i <= 3 and after["type"] in ("caption", "figtext", "equation")
                   and not _opens_with_prose(after)):
                step += 1
                after = raw[step] if step < len(raw) else None
            enough = after is not None and (len(after["text"]) >= 100 or (len(after["text"]) >= 40 and (
                numbered or cjk_ratio(after["text"]) >= 0.3)))
            keep = after is not None and (
                (after["type"] == "heading" and (after.get("numbered") or not (
                    after.get("style_only") or after.get("unstyled"))))
                or ((after["type"] in ("para", "list", "abstract") or _opens_with_prose(after)) and enough))
            demote = not keep
        if not entry.get("numbered") and len(entry["text"].split()) <= 3 \
                and _section_kind(entry["text"]) == "body" and heading_core(entry["text"]) not in _SURE_HEADINGS:
            # a short unnumbered word next to table cells or figure labels is a label, not a heading;
            # 'Abstract', '摘要' or 'References' are never such labels, 'Model' and '方法' often are
            if (prev is not None and _is_fragment(prev)) or (nxt is not None and _is_fragment(nxt)):
                demote = True
            # the same word between the text of a figure and its caption: a label unless it is set
            # as a heading, and always a label in a paper whose sections carry numbers
            elif entry.get("bare_known") and (not entry.get("styled") or numbered_paper) and (
                    (prev is not None and prev["type"] in ("figtext", "table"))
                    or (nxt is not None and nxt["type"] in ("caption", "figtext", "table"))):
                demote = True
        if demote:
            entry["type"] = "para"
            entry["level"] = None
    merged = []
    run = []
    run_start = [0]

    def flush(position):
        if len(run) >= 2:
            text = "\n".join(item["text"] for item in run)
            digits = sum(1 for ch in text if ch.isdigit())
            first = dict(run[0])
            first["boxes"] = _union_boxes(box for item in run for box in (item.get("boxes") or []))
            pieces = [piece for item in run for piece in item["text"].split("\n")]
            math = sum(1 for piece in pieces if _mathy(piece))
            caption = _nearest_caption(raw, run_start[0], position)
            numbered = [m for m in (_EQ_END.search(piece) for piece in pieces) if m]
            # the number of a formula is often a piece of its own at the right edge: '(11)'
            numbered += [m for m in (_EQ_PIECE.match(cell["text"].strip())
                                     for item in run for cell in (item.get("pieces") or [])) if m]
            formula = bool(numbered and digits < 0.2 * len(text) and re.search(u"[=≈×÷±−+/∑∫]", text))
            if formula and not any(item.get("label") for item in run):
                run[-1]["label"] = "Eq. (%s)" % numbered[-1].group(1)
            if all(item["type"] == "equation" for item in run) or formula or (
                    caption != "Table" and math >= 0.6 * len(pieces) and digits < 0.2 * len(text)):
                # formula pieces are one equation; the text is kept as extracted and may be garbled
                first["type"] = "equation"
                first["text"] = " ".join(item["text"].replace("\n", " ") for item in run)
                labels = [item.get("label") for item in run if item.get("label")]
                first["label"] = labels[-1] if labels else None
            elif caption == "Figure":
                first["type"] = "figtext"
                first["text"] = text
                first["label"] = None
            elif caption == "Table" or digits >= 0.06 * len(text):
                first["type"] = "table"
                # the pieces of a table that arrived as several blocks are laid out again as one
                # grid, so that every value stands under its own column
                cells = [piece for item in run for piece in (item.get("pieces") or [])]
                first["text"] = _rows_text(cells) if cells and all(item.get("pieces") for item in run) else text
                first["label"] = None
            else:
                first["type"] = "figtext"
                first["text"] = text
                first["label"] = None
            merged.append(first)
        else:
            merged.extend(run)
        del run[:]

    for position, entry in enumerate(raw):
        if _is_fragment(entry) and (not run or run[-1]["page"] == entry["page"]):
            if not run:
                run_start[0] = position
            run.append(entry)
            continue
        flush(position)
        if _is_fragment(entry):
            run_start[0] = position
            run.append(entry)
        else:
            merged.append(entry)
    flush(len(raw))
    return merged


def _table_columns(text, rows):
    """The number of cells that most of the given rows of a table have."""
    counts = [row.count(" | ") + 1 for row in rows if row.strip()]
    return max(set(counts), key=counts.count) if counts else 0


def _join_split_tables(raw):
    """Join a table that runs over a page break: the rows on the next page have no header of their own.

    The second part is the first thing on its page, has no caption above it and as many columns as
    the first part. A new table on the next page comes with its caption, so it is left alone. Read
    as two blocks, the rows of the second part stand without the column names that give them meaning.
    """
    out = []
    for entry in raw:
        prev = out[-1] if out else None
        if (entry["type"] == "table" and prev is not None and prev["type"] == "table"
                and not entry.get("label") and entry["page"] == prev.get("page_end", prev["page"]) + 1):
            first = prev["text"].split("\n")
            second = entry["text"].split("\n")
            columns = _table_columns(prev["text"], first[-4:])
            if columns >= 2 and columns == _table_columns(entry["text"], second[:4]):
                prev["text"] = prev["text"] + "\n" + entry["text"]
                prev["page_end"] = entry.get("page_end", entry["page"])
                prev["boxes"] = (prev.get("boxes") or []) + (entry.get("boxes") or [])
                continue
        out.append(entry)
    return out


_SKIPPABLE = ("caption", "table", "figtext", "footnote")
_DANGLING = re.compile(r"\b(?:is|are|was|were|be|the|a|an|of|and|or|to|in|on|at|for|with|by|as|that|which|from|"
                       r"than|into|between|their|its|our|this|these|those|we|can|will|not)$", re.I)


def _merge_continuations(raw):
    """Join a paragraph that a column break, a page break or a figure cut in two.

    An unfinished paragraph stays open while only captions, tables, figure text and footnotes follow.
    The next paragraph continues it when it starts in lower case, when the open one ends in a hyphen,
    or when the open one ends in a word that cannot end a sentence ('... the group of interest is').
    Chinese has no capitals to show a new sentence, so there the page decides: the open paragraph
    ended on a line that fills its column and the next one starts without a first-line indent.
    A display equation between two paragraphs is not skipped, so the reading order stays text,
    equation, text.
    """
    out = []
    pending = None
    gap = 0
    for entry in raw:
        # '(k) of A ...' typed as a list item because of its first three characters
        lettered = entry["type"] == "list" and bool(_LETTERED.match(entry["text"]))
        if (entry["type"] == "para" or lettered) and pending is not None:
            prev = out[pending]
            first = entry["text"][:1]
            # a word cut at the line end goes on in lower case: 'irrele-' 'vant'. A block that starts
            # with a capital after a hyphen is something else, a table or a caption beside the column
            hyphen = prev["text"].endswith("-") and first.isalpha() and not first.isupper()
            # the next block starts where the later rows of the open one start: the same paragraph or
            # list item goes on, also when that edge is the hanging indent of a list
            same_edge = bool((prev.get("rows") or 1) >= 2 and prev.get("x_last") is not None
                             and entry.get("x_first") is not None
                             and abs(entry["x_first"] - prev["x_last"]) <= 0.6 * (prev.get("size") or 10.0))
            # (for Latin text this is the rule marker uses: the last line is full, or ends in a hyphen,
            # and the block in the next column or on the next page starts without an indent; an
            # abstract cut at '(β' and going on with '= 0.027, p < 0.001), which means' shows no
            # lower case and no dangling word, only this)
            flows = bool(prev.get("open_end") and (same_edge or not entry.get("indented"))
                         and (cjk_ratio(prev["text"][-200:]) >= 0.2 or cjk_ratio(entry["text"][:80]) >= 0.3
                              or ((prev.get("rows") or 1) >= 2 and not _BULLET.match(entry["text"]))))
            continues = (first.islower() or first in u"，,;；)）" or hyphen or flows
                         or bool(_DANGLING.search(prev["text"])))
            moved = (prev.get("page_end", prev["page"]) != entry["page"] or prev.get("col") != entry.get("col")
                     or gap > 0)
            # The rows of a paragraph with tall inline formulas stand further apart than its other
            # rows, so the paragraph arrives in pieces. The piece right under an unfinished full row,
            # starting in lower case or with a bracket, is the same paragraph going on.
            run_on = False
            if not moved and prev.get("boxes") and entry.get("boxes") and prev.get("open_end") \
                    and prev["boxes"][-1][0] == entry["boxes"][0][0] \
                    and (first.islower() or first in u"(（,，;；)）"):
                run_on = entry["boxes"][0][2] - prev["boxes"][-1][4] <= 1.2 * (prev.get("size") or 10.0)
            if lettered and not run_on:
                continues = False
            if (continues or run_on) and (moved or hyphen or run_on) and (
                    len(entry["text"]) >= 30 or hyphen or run_on or (flows and len(entry["text"]) >= 8)):
                prev["text"] = join_lines([prev["text"], entry["text"]])
                prev["boxes"] = (prev.get("boxes") or []) + (entry.get("boxes") or [])
                prev["page_end"] = entry.get("page_end", entry["page"])
                prev["col"] = entry.get("col")
                prev["open_end"] = entry.get("open_end")
                prev["x_last"] = entry.get("x_last")
                prev["rows"] = (prev.get("rows") or 1) + (entry.get("rows") or 1)
                gap = 0
                if _SENT_END.search(prev["text"]):
                    pending = None
                continue
        out.append(entry)
        if entry["type"] in ("para", "list") and not _SENT_END.search(entry["text"]) and (
                (entry["type"] == "para" and len(entry["text"]) >= 80)
                or (entry.get("open_end") and _vis_len(entry["text"]) >= 40)):
            pending = len(out) - 1
            gap = 0
        elif (entry["type"] in _SKIPPABLE or (entry["type"] == "para" and _is_fragment(entry))) \
                and pending is not None and gap < 14:
            # (a loose piece, a label of a figure or a cell of a table that was not recognised,
            # stands between the two halves just as a caption does)
            gap += 1
        else:
            pending = None
            gap = 0
    return out


def raw_blocks_from_pdf(doc):
    """Typed raw blocks of a paged document, plus facts about the layout."""
    pages = doc["pages"] or []
    removed = _mark_furniture(pages)
    two_col = []
    for page in pages:
        ordered, is_two = _order_lines(page)
        page["ordered"] = ordered
        if is_two:
            two_col.append(page["page"])
    # a page with too few lines to show its columns is ordered again with the gutter of the others
    found = [p for p in pages if p.get("split") is not None]
    if found:
        for page in pages:
            if page.get("split") is not None or page.get("preordered") or not page["lines"] \
                    or page["lines"][0]["x0"] is None:
                continue
            same = sorted(p["split"] for p in found if abs((p.get("width") or 0) - (page.get("width") or 0)) < 2)
            if not same:
                continue
            ordered, is_two = _order_lines(page, hint=same[len(same) // 2])
            page["ordered"] = ordered
            if is_two:
                two_col.append(page["page"])
        two_col.sort()
    geometry = bool(doc.get("geometry")) and any(l["y0"] is not None for p in pages for l in p["lines"])
    body = _body_size(pages) if geometry else None
    toc_titles = {}
    toc_numbers = {}
    for entry in (doc.get("meta") or {}).get("toc") or []:
        try:
            level, title = int(entry[0]), str(entry[1])
        except Exception:
            continue
        core = toc_key(title)
        if core:
            toc_titles.setdefault(core, max(1, min(level, 4)))
            lead = _LEAD_NUMBER.match(title)
            toc_numbers.setdefault(core, set()).add(lead.group(1) if lead else "")
    geo_pages = [p for p in pages if any(l["y0"] is not None for l in p["ordered"])]
    plain_pages = [p for p in pages if p not in geo_pages]
    vblocks = []
    if geometry and geo_pages:
        vb, _ = _visual_blocks(geo_pages, body)
        vblocks += vb
    if plain_pages or not geometry:
        vblocks += _plain_blocks(plain_pages if geometry else pages)
    vblocks.sort(key=lambda b: b["page"])
    first_page = pages[0]["page"] if pages else 1
    raw = _classify_pdf_blocks(vblocks, body, first_page, toc_titles, geometry, bool(doc.get("bold_info", True)),
                               toc_numbers)
    raw = _postprocess_raw(raw)
    raw = _join_split_tables(raw)
    raw = _merge_continuations(raw)
    layout = {"two_column_pages": two_col, "body_font_size": body, "furniture_removed": removed,
              "toc_entries": len(toc_titles), "geometry": geometry}
    return raw, layout


def raw_blocks_from_units(doc):
    raw = []
    for item in doc["units"] or []:
        text = item["text"].strip()
        if not text:
            continue
        raw.append({"type": item["type"], "text": text, "page": item.get("page"), "level": item.get("level"),
                    "label": item.get("label"), "ocr": False, "line": item.get("line")})
    return raw, {"two_column_pages": [], "body_font_size": None, "furniture_removed": [], "toc_entries": 0,
                 "geometry": False}


# ----------------------------------------------------------------------------- index

def _section_kind(title):
    """Role of a section, from its heading: abstract, references, back, appendix, front or body.

    heading_core has already removed the numbering, the spaces between Chinese characters and the
    difference between traditional and simplified characters.
    """
    core = heading_core(title)
    if core in ("abstract", "summary", u"摘要", u"中文摘要", u"英文摘要", u"内容摘要", u"提要"):
        return "abstract"
    if core in REFERENCE_HEADINGS or re.match(u"^(参考文献|references)\\W", core):
        return "references"
    if core in BACK_HEADINGS:
        return "back"
    if re.match(u"^(appendix|appendices|supplementary|supporting information|附录|补充材料|补充信息|支撑信息|支持信息)",
                core):
        return "appendix"
    if core in ("keywords", "key words", "index terms", u"关键词", u"关键字"):
        return "front"
    return "body"


_ABBR = re.compile(r"((?:[A-Za-z][A-Za-z\-]+[ \-]){1,7})\(([A-Z][A-Za-z0-9\-]{1,9})s?\)")
_STOP = set(["of", "and", "the", "for", "in", "on", "to", "with", "by", "a", "an", "at", "from"])


def find_abbreviations(blocks, limit=60):
    """'full name (ABBR)' pairs stated by the paper, in order of first appearance."""
    found = {}
    order = []
    for block in blocks:
        if block["type"] not in NOTE_TYPES:
            continue
        for match in _ABBR.finditer(block["text"]):
            abbr = match.group(2)
            letters = [ch for ch in abbr if ch.isalpha() and ch.isupper()]
            if len(letters) < 2 or abbr in found:
                continue
            words = match.group(1).replace("-", " ").split()
            best = None
            for take in range(len(letters), min(len(words), len(letters) + 3) + 1):
                cand = words[-take:]
                initials = [w[0].upper() for w in cand if w.lower() not in _STOP]
                if initials[:len(letters)] == letters or "".join(initials) == "".join(letters):
                    best = cand
                    break
            if best:
                found[abbr] = {"abbr": abbr, "full": " ".join(best), "block": block["id"]}
                order.append(abbr)
                if len(order) >= limit:
                    return [found[a] for a in order]
    return [found[a] for a in order]


_REF_FIG = re.compile(u"(?:Fig(?:ure|s)?\\.?|图)\\s*(\\d{1,2})")
_REF_TAB = re.compile(u"(?:Table|Tab\\.|表)\\s*(\\d{1,2})")
_REF_EQ = re.compile(u"(?:Eq(?:uation|s)?\\.?|式)\\s*[（(]?(\\d{1,2})[）)]?")


def missing_references(blocks):
    """Figures, tables and equations the text refers to but whose caption or body was not extracted."""
    referred = {"Figure": set(), "Table": set(), "Eq": set()}
    present = {"Figure": set(), "Table": set(), "Eq": set()}
    for block in blocks:
        if block["type"] == "caption" and block.get("label"):
            parts = block["label"].split()
            if parts[0] in ("Figure", "Table") and parts[-1].isdigit():
                present[parts[0]].add(int(parts[-1]))
        elif block["type"] == "equation" and block.get("label"):
            digits = re.findall(r"\d+", block["label"])
            if digits:
                present["Eq"].add(int(digits[0]))
        if block["type"] in ("para", "list", "abstract"):
            for regex, key in ((_REF_FIG, "Figure"), (_REF_TAB, "Table")):
                for number in regex.findall(block["text"]):
                    referred[key].add(int(number))
    out = {}
    # equations are left out: display equations are often extracted as loose text, so their absence
    # as separate blocks does not show that they are missing
    for key in ("Figure", "Table"):
        missing = sorted(n for n in referred[key] - present[key] if n <= 60)
        if missing and present[key]:
            out[key] = missing
    return out


_SEC_NUM = re.compile(u"^(\\d{1,2}(?:\\.\\d{1,2}){0,3})[.．:：]?\\s+\\S")
_APPX_NUM = re.compile(u"^([A-Z](?:\\.\\d{1,2}){0,3})[.．:：]?\\s+\\S")


_OTHER_NUM = re.compile(u"^(?:([一二三四五六七八九十]{1,3})(?:[、．.]|\\s)|([（(][一二三四五六七八九十]{1,3}[）)])"
                        u"|([IVX]{1,5})[.．]\\s)")


def section_number(title, appendix=False):
    """The paper's own number of a heading ('3.2', 'A.5.1', '三', '（二）', 'IV'), or None."""
    match = _SEC_NUM.match(title)
    if match:
        return match.group(1)
    if appendix:
        match = _APPX_NUM.match(title)
        if match:
            return match.group(1)
    cand = classify_heading_text(title)
    if cand and cand[1] and cand[1][:1] in ("C", "P", "R"):
        match = _OTHER_NUM.match(title.strip())
        if match:
            return (match.group(1) or match.group(2) or match.group(3)).replace("(", u"（").replace(")", u"）")
    return None


def _nested_number(number, parent):
    """Number of a section whose numbering restarts inside its parent: '1' under '三' is '三.1'.

    Papers that number their sections '一、' and the parts inside them '1.' start again at 1 in every
    section, so the inner number alone would not say which section is meant.
    """
    outer = (parent or {}).get("num")
    if not number or not outer or re.match(r"^[\dA-Z]", outer):
        return number
    if number[:1] == u"（":
        return outer + number
    if re.match(r"^\d", number):
        return outer + "." + number
    return number


def short_title(title, limit=30):
    """A heading shortened at a word boundary, for locators of sections without a number."""
    title = norm_ws(title)
    if len(title) <= limit:
        return title
    cut = title[:limit]
    if " " in cut[10:]:
        cut = cut[:cut.rindex(" ")]
    return cut.rstrip(u" ,:：-") + u"…"


_JUNK_TITLE = re.compile(u"^(microsoft (word|powerpoint|office)|untitled|无标题|未命名|新建|document\\d*$|doc\\d+$|"
                         u"title$|paper$|manuscript$|pdf$)|\\.(docx?|pdf|tex|dvi|wps|rtf|txt|indd|qxd|md)$"
                         u"|g-?mail|[邮郵]件\\s*-|^(?:re|fwd?|回复|转发)\\s*[:：]", re.I)


def _squeeze(text):
    """Letters and digits only, lower case: for comparing two wordings of one title."""
    return re.sub(u"[\\W_]+", "", text or "").lower()


def _usable_meta_title(text):
    """The title in the file's metadata, unless it is empty, a file name or a template name."""
    text = norm_ws(text or "")
    if len(text) < 4 or _JUNK_TITLE.search(text) or not re.search(u"[A-Za-z\u4e00-\u9fff]{2}", text):
        return None
    return text


def _choose_title(page_title, meta_title, first_page_text):
    """The document title: the title block of the first page, checked against the file's metadata.

    A metadata title is often a file name, a mail subject or the title in another language, so
    the page comes first. The metadata title is used when no title block was found, or when the
    first page shows it and the block picked as the title is something else, such as a journal
    banner set in larger type.
    """
    if not page_title:
        return meta_title
    if not meta_title:
        return page_title
    meta = _squeeze(meta_title)
    page = _squeeze(page_title)
    if not meta or meta in page or page in meta:
        return page_title
    if len(meta) >= 12 and meta in _squeeze(first_page_text):
        return meta_title
    return page_title


def _normalize_headings(raw):
    """Make heading levels start at 1 and turn a leading document-title heading into the title.

    Markdown, HTML and Word files often carry the paper title as the first heading and the sections one
    level below it. Without this step every section would hang under the title, or under the abstract.
    """
    headings = [i for i, e in enumerate(raw) if e["type"] == "heading"]
    if not headings:
        return raw
    has_title = any(e["type"] == "title" for e in raw)
    first = headings[0]
    if not has_title and classify_heading_text(raw[first]["text"]) is None \
            and not any(e["type"] in ("para", "list", "table") and len(e["text"]) > 200 for e in raw[:first]):
        level = raw[first].get("level") or 1
        same = [i for i in headings[1:] if (raw[i].get("level") or 1) <= level]
        nxt = headings[1] if len(headings) > 1 else len(raw)
        between = sum(len(e["text"]) for e in raw[first + 1:nxt])
        if not same or between < 600:
            raw[first]["type"] = "title"
            raw[first]["level"] = 0
            headings = headings[1:]
    levels = [raw[i].get("level") or 1 for i in headings]
    # the sections of the body decide where level 1 is. 'References' and 'Abstract' are level 1
    # whatever the file says, so they must not hold the body one level down: bookmarks often
    # hang every section under the title of the paper.
    body = [raw[i].get("level") or 1 for i in headings if _section_kind(raw[i]["text"]) == "body"]
    base = min(body) if body else (min(levels) if levels else 1)
    if base > 1:
        for i in headings:
            raw[i]["level"] = max(1, (raw[i].get("level") or 1) - (base - 1))
    return raw


def build_index(docs):
    """Assemble the block index over all extracted documents."""
    blocks = []
    sections = []
    documents = []
    counter = 0
    sec_counter = 0
    for doc_no, doc in enumerate(docs, 1):
        if doc["pages"] is not None:
            raw, layout = raw_blocks_from_pdf(doc)
        elif doc["units"] is not None:
            raw, layout = raw_blocks_from_units(doc)
        else:
            raw, layout = [], {"two_column_pages": [], "body_font_size": None, "furniture_removed": [],
                               "toc_entries": 0, "geometry": False}
        raw = _normalize_headings(raw)
        first_id = None
        stack = []  # (level, section index)
        sec_counter += 1
        front = {"id": "S%d" % sec_counter, "doc": doc_no, "title": "Front matter", "level": 0, "parent": None,
                 "kind": "front", "num": None, "first": None, "last": None, "page_start": None, "page_end": None,
                 "blocks": 0, "chars": 0}
        sections.append(front)
        current = front
        in_refs = False
        after_refs = False
        para_no = {}
        labels_seen = set()
        page_title = None
        heading_sizes = sorted(set(e["size"] for e in raw if e["type"] == "heading" and e.get("size")), reverse=True)
        for entry in raw:
            etype = entry["type"]
            text = entry["text"]
            if etype == "heading":
                level = entry.get("level") or 1
                cand = classify_heading_text(text)
                if cand is None and entry.get("size") and len(heading_sizes) > 1 and not entry.get("level"):
                    level = min(3, heading_sizes.index(entry["size"]) + 1)
                level = max(1, min(int(level), 4))
                kind = _section_kind(text)
                if in_refs and kind == "body":
                    level = 1  # a heading after the reference list starts new material, not a sub-part of it
                if after_refs and re.match(u"^[A-Z][.．]?\\s+\\S", text):
                    level = 1  # 'A Details', 'B. Proofs': top-level appendix parts
                if kind in ("references", "back", "abstract") or (kind == "appendix" and (level > 2 or in_refs)):
                    level = 1
                if after_refs and kind == "body" and level == 1:
                    kind = "appendix"
                while stack and stack[-1][0] >= level:
                    stack.pop()
                parent = sections[stack[-1][1]]["id"] if stack else None
                sec_counter += 1
                number = _nested_number(section_number(text, after_refs or kind == "appendix"),
                                        sections[stack[-1][1]] if stack else None)
                current = {"id": "S%d" % sec_counter, "doc": doc_no, "title": text, "level": level, "parent": parent,
                           "kind": kind, "num": number, "first": None, "last": None, "page_start": None,
                           "page_end": None, "blocks": 0, "chars": 0}
                if stack and kind == "body":
                    current["kind"] = sections[stack[-1][1]]["kind"]
                sections.append(current)
                stack.append((level, len(sections) - 1))
                in_refs = current["kind"] == "references"
                after_refs = after_refs or in_refs
            elif in_refs and etype in ("para", "list", "footnote"):
                etype = "reference"
            elif etype == "para" and current is front and _ABSTRACT_START.match(text) and (
                    len(text) > 200 or (len(text) > 60 and cjk_ratio(text) >= 0.3)):
                etype = "abstract"
            if etype == "title" and not page_title:
                page_title = text
            counter += 1
            block_id = "B%03d" % counter
            if first_id is None:
                first_id = block_id
            para = None
            if etype in ("para", "list", "abstract"):
                para_no[current["id"]] = para_no.get(current["id"], 0) + 1
                para = para_no[current["id"]]
            label = entry.get("label")
            if etype == "caption" and label:
                # an appendix that numbers its figures and tables from 1 again: 'Table 1' there is
                # not the Table 1 of the paper, and a locator must say which one is meant
                if label in labels_seen and (current["kind"] == "appendix" or after_refs):
                    label = "Appendix " + label
                labels_seen.add(label)
            block = {"id": block_id, "doc": doc_no, "type": etype, "page": entry.get("page"),
                     "page_end": entry.get("page_end") or entry.get("page"), "sec": current["id"], "para": para,
                     "text": text, "label": label, "line": entry.get("line"),
                     "ocr": bool(entry.get("ocr"))}
            if entry.get("boxes"):
                block["boxes"] = [[int(box[0])] + [round(float(v), 1) for v in box[1:]] for box in entry["boxes"]]
            if etype == "heading":
                block["level"] = current["level"]
            if etype in ("para", "list", "abstract", "footnote", "caption"):
                block["sents"] = split_sentences(text)
            elif etype in ("table", "figtext") and "\n" in text:
                # a table is cited by row: each row is one citable unit
                spans = []
                start = 0
                for row in text.split("\n"):
                    if row.strip():
                        spans.append([start, start + len(row)])
                    start += len(row) + 1
                block["sents"] = spans or [[0, len(text)]]
            else:
                block["sents"] = [[0, len(text)]]
            blocks.append(block)
            chain = [current]
            if current is not front:
                chain = [sections[i] for _, i in stack]
            for sec in chain:
                if sec["first"] is None:
                    sec["first"] = block_id
                    sec["page_start"] = block["page"]
                sec["last"] = block_id
                if block["page_end"] is not None:
                    sec["page_end"] = block["page_end"]
                sec["blocks"] += 1
                sec["chars"] += len(text)
        doc_blocks = [b for b in blocks if b["doc"] == doc_no]
        first_page = doc_blocks[0]["page"] if doc_blocks else None
        sizes = [(p["page"], [round(float(p["width"]), 1), round(float(p["height"]), 1)])
                 for p in (doc.get("pages") or []) if p.get("width") and p.get("height")]
        if sizes and any(b.get("boxes") for b in doc_blocks):
            common = max(set(tuple(s) for _, s in sizes), key=lambda s: sum(1 for _, t in sizes if tuple(t) == s))
            layout["page_size"] = list(common)
            other = OrderedDict((str(page), size) for page, size in sizes if tuple(size) != common)
            if other:
                layout["page_sizes_other"] = other
        title_text = _choose_title(page_title, _usable_meta_title((doc.get("meta") or {}).get("title")),
                                   " ".join(b["text"] for b in doc_blocks[:60] if b["page"] == first_page))
        sample = " ".join(b["text"] for b in doc_blocks[:80])
        language = "zh" if cjk_ratio(sample) >= 0.3 else ("en" if sample.strip() else None)
        heading_count = sum(1 for b in doc_blocks if b["type"] == "heading")
        documents.append({
            "doc": doc_no, "file": doc["file"], "kind": doc["kind"], "extractor": doc["extractor"],
            "sha256": doc["sha256"], "bytes": doc["bytes"], "pages": doc.get("page_count"),
            "paged": bool(doc.get("paged")), "title": norm_ws(title_text) if title_text else None,
            "author": (doc.get("meta") or {}).get("author"), "language": language,
            "first_block": first_id, "last_block": doc_blocks[-1]["id"] if doc_blocks else None,
            "blocks": len(doc_blocks), "headings": heading_count, "layout": layout, "diag": doc["diag"],
        })
    sections = [s for s in sections if s["blocks"] > 0]
    figures = [{"label": b["label"], "block": b["id"], "page": b["page"]} for b in blocks
               if b["type"] == "caption" and b.get("label") and "Figure" in b["label"]]
    tables = [{"label": b["label"], "block": b["id"], "page": b["page"]} for b in blocks
              if b["type"] == "caption" and b.get("label") and "Table" in b["label"]]
    readable = [b for b in blocks if b["type"] in READABLE_TYPES]
    text_all = " ".join(b["text"] for b in readable)
    index = {
        "version": 2, "documents": documents, "blocks": blocks, "sections": sections,
        "figures": figures, "tables": tables, "abbreviations": find_abbreviations(blocks),
        "missing_refs": missing_references(blocks),
        "stats": {"blocks": len(blocks), "readable_blocks": len(readable),
                  "reference_blocks": sum(1 for b in blocks if b["type"] == "reference"),
                  "chars": len(text_all), "est_tokens": est_tokens(text_all),
                  "sentences": sum(len(b["sents"]) for b in readable)},
    }
    kind, signals = paper_kind(index)
    index["paper_kind"] = {"kind": kind, "signals": signals}
    return index


# ----------------------------------------------------------------------------- views

_REVIEW_TITLE = re.compile(
    u"综述|綜述|述评|述評|评述|評述|研究进展|研究進展|进展与|進展與|回顾与展望|回顧與展望|"
    u"\\breview\\b|\\boverview\\b|\\btutorial\\b|\\broadmap\\b|state[- ]of[- ]the[- ]art|"
    u"\\brecent (?:advances|progress|developments)\\b|^(?:advances|progress) in\\b", re.I)
_REVIEW_ABSTRACT = re.compile(
    u"本文综述|本文綜述|本综述|本綜述|综述了|綜述了|本文回顾|本文回顧|系统梳理|系統梳理|进行了综述|進行了綜述|"
    u"\\b(?:this|the present|our) (?:review|overview|tutorial)\\b|\\bin this review\\b|\\bwe review\\b|"
    u"\\bthis (?:article|paper|work) reviews\\b|\\bliterature review\\b", re.I)
# 'survey' and 'perspective' also name a questionnaire study and a point of view: they count only in a
# paper with a long reference list
_REVIEW_WEAK = re.compile(u"\\bsurvey\\b|\\bperspective\\b", re.I)
# what the abstract of a paper with results of its own says
_OWN_RESULT = re.compile(
    u"\\bwe (?:propose|present|introduce|develop|show|prove|demonstrate|report|find|found|design|build)\\b|"
    u"\\bour (?:method|model|approach|results|experiments)\\b|本文提出|本研究提出|我们提出|我們提出|提出了一种|提出一种|"
    u"提出一種|实验结果表明|實驗結果表明|结果表明|結果表明", re.I)
# titles of the sections in which a paper reports its own work, compared with the whole heading
# ('三 全光譜吸收材料的分子工程' names a topic of a review; '2 Materials and methods' does not)
_OWN_WORK = re.compile(
    u"^(?:materials? (?:and|&) methods?|methods?|methodology|approach|experimental(?: section| details| setup| "
    u"methods?| procedures?)?|experiments?(?: and results)?|experimental results|results?(?: and discussions?)?|"
    u"evaluation|implementation(?: details)?|model|data(?: and methods?)?|"
    u"实验(?:部分|方法|结果|设计|材料|与方法)?|材料与方法|研究方法|方法|结果(?:与讨论|与分析|和讨论)?|"
    u"数据(?:与方法|来源)?|模型(?:与方法)?|研究设计|实证分析)$", re.I)


def paper_kind(index):
    """('review', [signals]) when the first document reads as a review article, else ('research', []).

    A review has no data and experiments of its own, so the fields of a paper card mean something
    else there. It is a guess from three kinds of sign, and prepare words it as one: the title, the
    abstract, and a long reference list in a paper without a section on methods or results whose
    abstract claims no result of its own.
    """
    if not index["documents"]:
        return "research", []
    doc = index["documents"][0]
    blocks = [b for b in index["blocks"] if b["doc"] == doc["doc"]]
    signals = []
    references = sum(1 for b in blocks if b["type"] == "reference")
    title = doc.get("title") or " ".join(b["text"] for b in blocks if b["type"] == "title")
    in_abstract = set(s["id"] for s in index["sections"] if s["kind"] == "abstract")
    abstract = " ".join(b["text"] for b in blocks if b["type"] == "abstract"
                        or (b["sec"] in in_abstract and b["type"] == "para"))[:3000]
    found = _REVIEW_TITLE.search(title or "") or (references >= 80 and _REVIEW_WEAK.search(title or ""))
    if found:
        signals.append(u"标题含“%s”" % found.group(0).strip())
    found = _REVIEW_ABSTRACT.search(abstract) or (references >= 80 and _REVIEW_WEAK.search(abstract))
    if found:
        signals.append(u"摘要含“%s”" % found.group(0).strip())
    own = [s for s in index["sections"] if s["doc"] == doc["doc"] and s["kind"] == "body" and s["level"] <= 1
           and _OWN_WORK.match(heading_core(s["title"]))]
    if references >= 100 and not own and not _OWN_RESULT.search(abstract):
        signals.append(u"参考文献 %d 条，没有方法或结果章节，摘要也没有声称自己的结果" % references)
    return ("review", signals) if signals else ("research", [])


def block_map(index):
    return dict((b["id"], b) for b in index["blocks"])


def section_map(index):
    return dict((s["id"], s) for s in index["sections"])


def sec_label(section):
    """Short label of a section for locators: its own number when it has one, else its id."""
    if section is None:
        return "?"
    if section.get("num"):
        return section["num"]
    return section["id"]


def page_label(block):
    if block.get("page") is None:
        if block.get("line"):
            return "L%d" % block["line"]
        return ""
    if block.get("page_end") and block["page_end"] != block["page"]:
        return "p%d-%d" % (block["page"], block["page_end"])
    return "p%d" % block["page"]


def sentence_text(block, number):
    """Text of sentence `number` (1-based) of a block, or None."""
    sents = block.get("sents") or [[0, len(block["text"])]]
    if number < 1 or number > len(sents):
        return None
    start, end = sents[number - 1]
    return block["text"][start:end].strip()


def render_block(block, mark_sentences=True, max_line=1800, full=False):
    """One block of the reading copy: '[B037|p5] First sentence. {2}Second sentence.'

    Tables, figure text and code are clipped unless `full` is set; the note says how to see the rest.
    """
    tags = [block["id"]]
    page = page_label(block)
    if page:
        tags.append(page)
    if block["type"] not in ("para",):
        tags.append(block["type"] + ((" " + block["label"]) if block.get("label") else ""))
    if block.get("ocr"):
        tags.append("ocr")
    head = "[" + "|".join(tags) + "] "
    sents = block.get("sents") or []
    if block["type"] in CLIP_IN_COPY:
        if block["type"] in ("table", "figtext") and len(sents) > 1:
            rows = [block["text"][s:e].strip() for s, e in sents]
            body = " ".join(r if i == 0 else "{%d}%s" % (i + 1, r) for i, r in enumerate(rows))
        else:
            body = block["text"].replace("\n", " ⏎ ")
        limit = CLIP_IN_COPY[block["type"]]
        if not full and len(body) > limit:
            body = body[:limit].rstrip() + " …(+%d chars; show --blocks %s --full)" % (len(body) - limit, block["id"])
        parts = [body]
    elif mark_sentences and len(sents) > 1:
        parts = []
        for i, (start, end) in enumerate(sents, 1):
            piece = block["text"][start:end].strip()
            parts.append(piece if i == 1 else "{%d}%s" % (i, piece))
    else:
        parts = [block["text"]]
    lines = []
    line = head
    for part in parts:
        if len(line) + len(part) + 1 > max_line and line.strip() and line != head:
            lines.append(line.rstrip())
            line = "  "
        while len(part) > max_line:
            lines.append((line + part[:max_line - len(line)]).rstrip())
            part = part[max_line - len(line):]
            line = "  "
        line += part + " "
    lines.append(line.rstrip())
    return "\n".join(lines)


def section_header(section, index):
    pages = ""
    if section.get("page_start") is not None:
        pages = ", p%s" % section["page_start"]
        if section.get("page_end") and section["page_end"] != section["page_start"]:
            pages += "-%s" % section["page_end"]
    title = section["title"]
    doc = ""
    if len(index["documents"]) > 1:
        doc = "doc%d " % section["doc"]
    return "== %s%s %s (%s–%s%s) ==" % (doc, section["id"], title, section["first"], section["last"], pages)


def reading_copy(index):
    """Full reading copy as text; reference entries are summarized, not listed."""
    sections = section_map(index)
    out = ["# AnchorNote reading copy. Cite a block as [@B037] or a sentence as [@B037.2]; {n} marks sentence n.",
           ""]
    last_sec = None
    refs = 0
    for block in index["blocks"]:
        if block["sec"] != last_sec:
            if refs:
                out.append("  (%d reference entries not shown)" % refs)
                refs = 0
            out.append("")
            out.append(section_header(sections[block["sec"]], index))
            last_sec = block["sec"]
        if block["type"] == "reference":
            refs += 1
            continue
        out.append(render_block(block))
    if refs:
        out.append("  (%d reference entries not shown)" % refs)
    return "\n".join(out) + "\n"


def outline_text(index, max_sections=120):
    """Section tree with block ranges and pages, figures, tables, abbreviations and gaps."""
    out = []
    multi = len(index["documents"]) > 1
    for doc in index["documents"]:
        layout = doc.get("layout") or {}
        facts = [doc["file"], doc.get("kind") or "?"]
        if doc.get("pages"):
            facts.append("%s pages" % doc["pages"])
        if doc.get("extractor"):
            facts.append(doc["extractor"])
        if layout.get("two_column_pages"):
            facts.append("two-column pages: %d" % len(layout["two_column_pages"]))
        facts.append("language: %s" % (doc.get("language") or "?"))
        out.append("DOC %d: %s" % (doc["doc"], " | ".join(facts)))
        if doc.get("title"):
            out.append("  title: %s" % doc["title"][:200])
    shown = 0
    for section in index["sections"]:
        if shown >= max_sections:
            out.append("  … %d more sections" % (len(index["sections"]) - shown))
            break
        shown += 1
        indent = "  " * max(0, section["level"])
        pages = ""
        if section.get("page_start") is not None:
            pages = " p%s" % section["page_start"]
            if section.get("page_end") and section["page_end"] != section["page_start"]:
                pages += "-%s" % section["page_end"]
        doc = ("doc%d " % section["doc"]) if multi else ""
        out.append("%s%s%s [%s] %s  (%s–%s%s, %d chars)" % (
            indent, doc, section["id"], section["kind"], section["title"][:90], section["first"], section["last"],
            pages, section["chars"]))
    if index["figures"] or index["tables"]:
        items = ["%s=%s%s" % (f["label"], f["block"], (" p%s" % f["page"]) if f["page"] else "")
                 for f in (index["figures"] + index["tables"])[:60]]
        out.append("FIGURES AND TABLES: " + "; ".join(items))
    if index["abbreviations"]:
        out.append("ABBREVIATIONS STATED BY THE PAPER: " + "; ".join(
            "%s = %s (%s)" % (a["abbr"], a["full"], a["block"]) for a in index["abbreviations"][:40]))
    if index["missing_refs"]:
        parts = []
        for key, numbers in sorted(index["missing_refs"].items()):
            parts.append("%s %s" % (key, ", ".join(str(n) for n in numbers[:20])))
        out.append("REFERRED TO BUT NOT EXTRACTED (caption or body missing): " + "; ".join(parts))
    return "\n".join(out)


def note_sections(index, large=9000):
    """Sections the note skeleton lists: every level-1 body section, plus level-2 children of large ones."""
    chosen = []
    by_id = section_map(index)
    language = dict((d["doc"], d.get("language")) for d in index["documents"])
    for section in index["sections"]:
        if section["kind"] != "body":
            continue  # appendices can be noted too, but the skeleton asks only for the body
        if section["level"] <= 1:
            chosen.append(section)
        elif section["level"] == 2:
            parent = by_id.get(section["parent"])
            # a Chinese character carries about three times what a Latin one does
            limit = large / 3.0 if language.get(section["doc"]) == "zh" else large
            if parent is not None and parent["chars"] >= limit and parent["kind"] == "body":
                chosen.append(section)
    if not chosen:
        chosen = [s for s in index["sections"] if s["kind"] in ("front", "abstract", "body")]
    return chosen
