# -*- coding: utf-8 -*-
"""R10: the index against pages of mainland Chinese journals, as three independent judges saw them (T19).

Three judges compared 61 page pictures of the 15 papers of tools/zh_corpus.json with the blocks the index
holds for them (docs/reports/page-judges/Z1.md, Z2.md, Z3.md). The first half of this file redraws, with
the positions, sizes and fonts the pages have, each defect that was traced and repaired; a test fails on
the scripts as they were before (version 1.2.0). The second half states facts the judges read from the
page pictures and runs on the papers themselves, which are not in the repository:

    python tools/zh_corpus_check.py --papers bench/zh-papers --fetch

A test of the second half is skipped, by name, when its paper is not there. What the judges found and what
stays open is in docs/reports/multimodal-review.md, 'Third review'.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
from contextlib import redirect_stdout

import pytest

import an_extract
import an_formats
import an_index

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZH = (u"催化剂的活性组分在载体表面高度分散并且与载体之间存在较强的相互作用因而在反应条件下保持了稳定的"
      u"晶相结构和较大的比表面积同时孔道结构有利于反应物分子的扩散和产物分子的脱附从而提高了目标产物的"
      u"选择性并抑制了积碳的生成这一结果与文献报道的规律一致也说明制备方法对催化性能具有决定性的影响")


def squeeze(text):
    return re.sub(r"\s+", "", text or "")


# ----------------------------------------------------------------------------- pages given as lines

def L(text, x0, y0, x1, size=10.5, bold=False, **more):
    line = {"text": text, "x0": x0, "y0": y0, "x1": x1, "y1": y0 + size * 1.14, "size": size, "smax": size,
            "bold": bold, "blk": -1}
    line.update(more)
    return line


def index_of(pages, width=595.0, height=842.0):
    doc_pages = [{"page": number, "width": width, "height": height, "images": 0, "ocr": False, "lines": lines}
                 for number, lines in enumerate(pages, 1)]
    doc = {"file": "paper.pdf", "kind": "pdf", "extractor": "lines", "sha256": "0" * 64, "bytes": 1,
           "pages": doc_pages, "units": None, "page_count": len(doc_pages), "paged": True, "geometry": True,
           "bold_info": True, "meta": {"title": None, "author": None, "toc": []}, "diag": {}}
    return an_index.build_index([doc])


def zh_rows(x0, x1, y, rows, size=10.5, step=16.0, first=None, last=None, start=0):
    """Rows of Chinese running text that fill a column; `first` opens it and `last` is its closing row."""
    per_row = int((x1 - x0) / size)
    out = []
    for i in range(rows):
        at = (start + i * per_row) % (len(ZH) - per_row)
        text = ZH[at:at + per_row]
        if i == 0 and first:
            text = (first + ZH)[:per_row] if len(first) < per_row else first
        if i == rows - 1 and last is not None:
            text = last
        out.append(L(text, x0, y + i * step, x1 if len(text) >= per_row else x0 + size * len(text), size))
    return out


def two_columns(y, rows, left=(56.0, 287.0), right=(308.0, 539.0)):
    return zh_rows(left[0], left[1], y, rows) + zh_rows(right[0], right[1], y, rows, start=7)


def blocks(index, btype=None):
    return [b for b in index["blocks"] if btype is None or b["type"] == btype]


def block_with(index, needle, btype=None):
    for block in index["blocks"]:
        if needle in block["text"] and (btype is None or block["type"] == btype):
            return block
    raise AssertionError("no %s block contains %r" % (btype or "", needle))


def section_of(index, block):
    return next(s for s in index["sections"] if s["id"] == block["sec"])


# ----------------------------------------------------------------------------- pages given as spans

class Budget(object):
    def left(self):
        return 600.0


class FakePage(object):
    def __init__(self, page_blocks, width, height):
        self._blocks = page_blocks
        self.rect = type("Rect", (object,), {"width": width, "height": height})()

    def get_text(self, kind, flags=None):
        return {"blocks": self._blocks}

    def get_images(self, full=False):
        return []


class FakeDoc(object):
    is_encrypted = False
    needs_pass = False
    metadata = {}
    permissions = -1

    def __init__(self, pages):
        self._pages = pages
        self.page_count = len(pages)

    def __getitem__(self, number):
        return self._pages[number]

    def get_toc(self, simple=True):
        return []

    def get_page_fonts(self, number):
        names = set(span["font"] for block in self._pages[number]._blocks for line in block["lines"] for span in line["spans"])
        return [(0, "ttf", "Type0", name, "F", "Identity-H") for name in sorted(names)]

    def close(self):
        pass


class FakeFitz(object):
    """Stands for PyMuPDF: the pages are given as the spans PyMuPDF reports for a real page."""
    TEXT_PRESERVE_WHITESPACE = 2
    TEXT_MEDIABOX_CLIP = 64
    VersionBind = "as measured"

    def __init__(self, pages, width, height):
        self._pages = [FakePage(page, width, height) for page in pages]

    def open(self, path):
        return FakeDoc(self._pages)


def S(text, x0, x1, base=100.0, size=10.5, font="FZSSK--GBK1-0", flags=0):
    return {"text": text, "font": font, "size": size, "flags": flags,
            "bbox": (x0, base - 0.86 * size, x1, base + 0.14 * size), "origin": (x0, base)}


def R(*spans):
    box = (min(s["bbox"][0] for s in spans), min(s["bbox"][1] for s in spans),
           max(s["bbox"][2] for s in spans), max(s["bbox"][3] for s in spans))
    return {"spans": list(spans), "bbox": box, "dir": (1.0, 0.0)}


def extract(monkeypatch, rows, width=595.0, height=842.0, more_pages=()):
    """What the PyMuPDF reader makes of a page whose line objects are `rows` (and of further pages)."""
    pages = [[{"type": 0, "number": number, "lines": [row]} for number, row in enumerate(page_rows)]
             for page_rows in [rows] + list(more_pages)]
    monkeypatch.setattr(an_extract, "_import_fitz", lambda: FakeFitz(pages, width, height))
    doc = an_extract._pdf_pymupdf("paper.pdf", Budget(), None)
    full = {"file": "paper.pdf", "kind": "pdf", "sha256": "0" * 64, "bytes": 1, "units": None, "paged": True,
            "bold_info": True, "diag": {}}
    full.update(doc)
    return full


def line_texts(doc):
    return [line["text"] for line in doc["pages"][0]["lines"]]


# ----------------------------------------------------------------------------- characters

def test_greek_letters_of_a_symbol_font_are_not_read_as_latin(monkeypatch):
    """物理学报 10.7498/aps.75.20260829 p.9 (judge Z3): the page prints dσ/dΩ(0°), the blocks had 'ds/dW(0°)'.
    The letters are set in 'EuclidSymbol-Italic', whose character map names the Latin letters that stand
    at the codes of σ and Ω in the Symbol encoding. Nothing in the text shows that they are wrong."""
    doc = extract(monkeypatch, [R(S(u"图7(b) 为", 56, 100, font="FZSSJW--GB1-0"), S("d", 101, 106, font="Euclid"),
                                  S("s", 106, 111, font="EuclidSymbol-Italic"), S("/d", 111, 120, font="Euclid"),
                                  S("W", 120, 128, font="EuclidSymbol-Italic"),
                                  S(u"(0°) 的比值", 128, 180, font="FZSSJW--GB1-0")),
                                R(S(u"基本常数", 56, 98, base=130.0, font="FZSSJW--GB1-0"),
                                  S("a", 99, 104, base=130.0, font="TBROOY+EuclidSymbol-Italic"),
                                  S(u" 随时空变化", 104, 160, base=130.0, font="FZSSJW--GB1-0")),
                                R(S("s", 56, 60, base=160.0, font="TimesNewRomanPSMT"),
                                  S(u" 轨道的电子", 60, 120, base=160.0, font="FZSSJW--GB1-0"))])
    assert line_texts(doc) == [u"图7(b) 为dσ/dΩ(0°) 的比值", u"基本常数α 随时空变化", u"s 轨道的电子"]


def test_the_two_forms_of_phi_are_written_as_the_page_shows_them():
    """工程科学学报 10.13374/j.issn2095-9389.2026.07.17.001 p.4 (judge Z3): the paper uses the looped and the
    straight phi for two different phases. The Symbol font draws the straight form at 'f' and the looped
    one at 'j' (seen on four crops of the page); the text fonts of the same page draw U+03D5 straight and
    U+03C6 looped. Written by the names of the glyphs, the two changed places between text and formulas."""
    assert an_formats.symbol_text(u"\uf066(t)") == u"\u03d5(t)"
    assert an_formats.symbol_text(u"\uf06a(t)") == u"\u03c6(t)"


def test_pieces_of_a_tall_bracket_are_one_bracket(monkeypatch):
    """化工学报 10.11949/0438-1157.20251392 p.5, Eq. (19) (judges Z1, Z2): a brace over two rows is built from
    five pieces of the font FZS_Extra_MPS, whose character map calls them 'ì ï í ï î'. The same font
    holds the bar of a norm at a private-use code: ‖p − p_goal‖ read 'p − p_goal'."""
    extra = "FZS_Extra_MPS"
    rows = [R(S(u"ì", 100, 105, base=100.0, font=extra)), R(S(u"ï", 100, 105, base=108.0, font=extra)),
            R(S(u"í", 100, 105, base=116.0, font=extra)), R(S(u"ï", 100, 105, base=124.0, font=extra)),
            R(S(u"î", 100, 105, base=132.0, font=extra)),
            R(S("u = { Pfc }", 110, 170, base=108.0, font="NEU-BZ-Regular")),
            R(S(u"\ue02e", 200, 203, base=160.0, font=extra), S("p - pgoal", 203, 250, base=160.0, font="NEU-BZ-Italic"),
              S(u"\ue02e", 250, 253, base=160.0, font=extra))]
    doc = extract(monkeypatch, rows)
    texts = line_texts(doc)
    assert not any(ch in text for text in texts for ch in u"ìíîï\ue02e"), texts
    assert texts.count("{") == 1 and u"‖p - pgoal‖" in texts, texts
    final = [b["text"] for b in an_index.build_index([doc])["blocks"]]
    assert sum(text.count("{") for text in final) == 2 and not any(an_formats.BRACKET_PIECE in text for text in final), final


def test_font_whose_text_is_glyph_numbers_is_not_read(monkeypatch):
    """北京化工大学学报 53(3) p.138, Fig. 5 (judge Z2): the labels of the flow sheet are set in a font named after
    a character map ('...-GBK-EUC-H...') that has no way back to characters. Its text is glyph numbers:
    'FEED' read "'&&%" and became a formula block, the digits came out as U+FFFD."""
    odd = "PMIGBK+FZSSK--GBK1-0-GBK-EUC-H20000001-Identity-H"
    rows = [R(S(u"与严格模型相比，各塔顶温度的相对偏差均在百分之二以内，说明简捷模型是可靠的。", 56, 480)),
            R(S(u"'&&%", 116, 140, base=151.0, font=odd)), R(S(u"5\ufffd", 166, 174, base=197.0, font=odd)),
            R(S(u"\ufffd\ufffd\ufffd", 420, 432, base=162.0, font=odd)), R(S(u"4\ufffd", 229, 237, base=191.0, font=odd)),
            R(S(u"4\ufffd", 226, 234, base=225.0, font=odd))]
    doc = extract(monkeypatch, rows)
    assert an_extract.glyph_number_fonts([{"type": 0, "lines": rows}]) == set([odd.split("+")[1]]) or \
        an_extract.glyph_number_fonts([{"type": 0, "lines": rows}]) == set([odd])
    assert [t for t in line_texts(doc)[1:] if t.replace(u"\ufffd", "")] == [], line_texts(doc)
    index = an_index.build_index([doc])
    assert not any("&&" in b["text"] for b in index["blocks"]), [b["text"] for b in index["blocks"]]
    assert index["documents"][0]["layout"].get("undecodable_pieces", 0) == 5
    assert any("font without a character map" in warning for warning in doc["diag"].get("warnings") or [])


def test_fonts_of_one_drawing_are_unreadable_together(monkeypatch):
    """北京化工大学学报 53(3) p.150 (judge Z2, second pass): on a page whose chart has three labels, each the letter
    X of an axis, the font shows nothing but '9' three times: too little to tell what it is. The fonts of
    the drawings on other pages of the paper show it. The three labels stood as body paragraphs '9'."""
    odd = "FZSSK--GBK1-0-GBK-EUC-H20000001-Identity-H"
    first = [R(S(u"与严格模型相比，各塔顶温度的相对偏差均在百分之二以内。", 56, 400)), R(S(u"'&&%", 116, 140, base=151.0, font=odd)),
             R(S(u"\ufffd\ufffd\ufffd", 420, 432, base=162.0, font=odd)), R(S(u"4\ufffd", 229, 237, base=191.0, font=odd))]
    second = [R(S(u"优化后的路径与障碍物之间的最小安全间距始终保持在一米以上。", 56, 420)),
              R(S(u"9", 200, 205, base=300.0, font="E-BX-GBK-EUC-H20000003")), R(S(u"9", 200, 205, base=420.0, font="E-BX-GBK-EUC-H20000003"))]
    doc = extract(monkeypatch, second, more_pages=[first])
    assert [line["text"] for line in doc["pages"][0]["lines"]][1:] == [u"\ufffd", u"\ufffd"]
    index = an_index.build_index([doc])
    assert not any(b["text"].strip() == "9" for b in index["blocks"]), [b["text"] for b in index["blocks"]]


def test_bracket_pieces_show_a_formula_and_leave_its_text(monkeypatch):
    """工程科学学报 10.13374/j.issn2095-9389.2026.07.17.001 p.4 (judge Z3, second pass): with the pieces of the tall
    brackets left out when the page was read, the rows of formulas (6) and (7) and the sentence between
    them looked like a table. The pieces stay on their rows while the page is laid out and leave the text
    of the finished blocks."""
    rows = [R(S(u"\uf0ec", 100, 105, base=100.0, font="SymbolMT")), R(S(u"\uf0ef", 100, 105, base=108.0, font="SymbolMT")),
            R(S(u"\uf0ed", 100, 105, base=116.0, font="SymbolMT")), R(S(u"\uf0ee", 100, 105, base=132.0, font="SymbolMT")),
            R(S("E t ( ) = E e j 2 f t", 110, 250, base=116.0, font="TimesNewRomanPS-ItalicMT"))]
    doc = extract(monkeypatch, rows)
    assert line_texts(doc).count(an_formats.BRACKET_PIECE) == 3 and "{" in line_texts(doc), line_texts(doc)
    index = an_index.build_index([doc])
    assert not any(an_formats.BRACKET_PIECE in b["text"] for b in index["blocks"])
    assert any("{" in b["text"] for b in index["blocks"])


# ----------------------------------------------------------------------------- raised runs

def test_lower_half_of_a_fraction_that_is_an_exponent_is_not_marked_alone(monkeypatch):
    """北京化工大学学报 53(3) p.135, formula (28) (judge Z2, second pass, graded worse): the exponent of Δ is the
    fraction 1/2 set small, its lower half 0.29 of the type size above the baseline and its upper half
    on the row above. Marked as raised, the lower half alone read 'Δ^2', a square where the page has a
    root. A run that is raised stands 0.4 or more above the baseline."""
    doc = extract(monkeypatch, [R(S("+", 111.6, 117.2, base=653.4, size=10.3, font="NEU-BZ-Regular"),
                                  S(u"Δ", 120.8, 127.0, base=653.4, size=10.3, font="NEU-BZ-Italic"),
                                  S("2", 127.2, 130.0, base=650.4, size=5.4, font="NEU-BZ-Regular"),
                                  S("+", 133.0, 138.6, base=653.4, size=10.3, font="NEU-BZ-Regular"),
                                  S(u"CE(1 + |X(s)|", 142.0, 200.0, base=653.4, size=10.3, font="NEU-BZ-Italic"),
                                  S("l+1", 200.5, 211.0, base=649.2, size=5.4, font="NEU-BZ-Italic"),
                                  S(u")Δ", 211.5, 228.5, base=653.4, size=10.3, font="NEU-BZ-Italic"),
                                  S(u"γ", 228.5, 231.5, base=649.2, size=5.4, font="NEU-BZ-Italic"))])
    text = line_texts(doc)[0]
    assert u"Δ^2" not in text and u"|^l+1" in text and u"Δ^γ" in text, text



def test_small_run_above_the_baseline_is_marked_as_raised(monkeypatch):
    """化工学报 10.11949/0438-1157.20251392 p.1 (judge Z1, 10 pages): 'mS cm' and a '-1' at half the size, 3.9 pt
    above the baseline. The file does not flag the run as superscript, so the unit read 'cm -1'."""
    doc = extract(monkeypatch, [R(S(u"离子电导率可达177.2 mS cm", 86, 429, base=271.8, size=8.8),
                                  S("-1", 429.1, 434.0, base=267.9, size=4.6, font="NEU-BZ-Regular", flags=4),
                                  S(u"。将其应用于燃料电池", 434.1, 526, base=271.8, size=8.8))])
    assert line_texts(doc) == [u"离子电导率可达177.2 mS cm^-1。将其应用于燃料电池"]


def test_raised_run_that_opens_the_next_piece_of_its_row_joins_the_piece_before(monkeypatch):
    """The same page as PyMuPDF reports it: the line object ends at 'mS cm', and the next one opens with the
    raised '-1' and goes on with the text. A third object is a raised run alone at the end of its row."""
    doc = extract(monkeypatch, [
        R(S(u"与对照膜相比，其离子电导率可达 177.2 mS cm", 86, 429, base=271.8, size=8.8)),
        R(S("-1", 429.1, 434.0, base=267.9, size=4.6, font="NEU-BZ-Regular", flags=4),
          S(u"。将其应用于燃料电池", 434.1, 526, base=271.8, size=8.8)),
        R(S(u"与电解水测试，在电流密度为500 mA cm", 86, 300, base=285.0, size=8.8)),
        R(S("-2", 300.1, 305.0, base=281.1, size=4.6, font="NEU-BZ-Regular", flags=4)),
        R(S(u"展现突出的可见光捕获效率", 86, 237, base=613.0, size=10.3)),
        R(S("[28]", 237.8, 250.0, base=609.0, size=5.1, font="NEU-BZ-Regular", flags=4),
          S(u"，在多种硫基光催化剂中", 250.0, 360, base=613.0, size=10.3))])
    index = an_index.build_index([doc])
    text = " ".join(b["text"] for b in index["blocks"])
    assert u"177.2 mS cm^-1。将其应用于燃料电池" in text, text
    assert u"500 mA cm^-2" in text, text
    assert "^[" not in text and "[28]" in text, text


# ----------------------------------------------------------------------------- numbers

def decimal_page(prose):
    """A page of 北京化工大学学报: text whose decimals are set with a wide full stop, and a table in Latin type."""
    lines = [L(u"基于人工势场的无人机三维路径规划", 150.0, 50.0, 445.0, 18.0)]
    lines += zh_rows(56.0, 539.0, 90.0, 6, last=u"具有决定性的影响。")
    for i, text in enumerate(prose):
        lines.append(L(text, 56.0, 210.0 + 16.0 * i, 56.0 + 10.5 * len(text) if len(text) < 46 else 539.0))
    for i in range(12):
        lines += [L("%d.%03d" % (i, 137 * i % 1000), 100.0 + 110.0 * k, 400.0 + 14.0 * i, 140.0 + 110.0 * k, 9.0)
                  for k in range(4)]
    return lines


def test_decimals_of_the_text_are_closed_up_when_the_tables_write_them_tight():
    """北京化工大学学报 53(3), four papers (judge Z2, 11 pages): the text writes '31. 6%' (53 times in one paper,
    never '31.6%'), the tables '31.6'. Counted over the whole paper the tight form won, so nothing was
    closed up, and a line that began with '10. 3%' was read as item 10 of a list (8 of 8 such lines)."""
    prose = [u"为进一步验证所提方法的有效性，在相同实验环境下进行了重复测试，结果显示优化后的路径在冗余节点数上平均减少",
             u"10. 3%，路径曲率平均降低3. 1%，且最大曲率始终低于无人机的机动极限，表明路径在几何上具备良好的可跟踪",
             u"性，各塔顶温度的相对偏差为31. 6%。"]
    index = index_of([decimal_page(prose)])
    assert index["documents"][0]["layout"].get("decimals_closed_up", 0) >= 3
    para = block_with(index, u"平均减少")
    assert para["type"] == "para" and u"平均减少10.3%，路径曲率平均降低3.1%" in squeeze(para["text"]), para["text"]
    assert u"相对偏差为31.6%。" in para["text"]
    assert not blocks(index, "list"), [b["text"] for b in blocks(index, "list")]


def test_number_at_the_start_of_a_line_inside_a_sentence_is_no_list_item():
    """The same line in a paper that writes its other decimals tight: nothing is closed up, and '10. 3%'
    after a row that ends in the middle of a sentence is still the number the sentence goes on with."""
    prose = [u"为进一步验证所提方法的有效性，在相同实验环境下进行了重复测试，结果显示优化后的路径在冗余节点数上平均减少",
             u"10. 3%，路径曲率平均降低3.1%，最大曲率为0.25，平均耗时0.8 s，成功率为99.5%，表明路径在几何上具备良好的可",
             u"跟踪性。"]
    index = index_of([decimal_page(prose)])
    para = block_with(index, u"平均减少")
    assert u"路径曲率平均降低3.1%" in para["text"] and u"跟踪性。" in para["text"], para["text"]
    assert not blocks(index, "list"), [b["text"] for b in blocks(index, "list")]


# ----------------------------------------------------------------------------- headings

def heading_page():
    """化工学报 10.11949/0438-1157.20251084 pp.2-7: '2 硫基催化剂的基本信息', then the sub-sections 2.1 to 2.3, each
    a bold row that ends with a bracket; the first row under it is two pieces, text and a raised citation."""
    lines = [L(u"2 硫基催化剂的基本信息", 65.3, 60.0, 190.0, 12.0, True)]
    lines += zh_rows(65.3, 296.0, 84.0, 4, 10.3, last=u"并非越多越优。")
    y = 150.0
    for title, opening in ((u"2.1 硫化镉（CdS）", u"CdS 具有极佳的可见光响应能力"), (u"2.2 硫化铟（In2S3）", u"In2S3具有窄带隙和显著的可见光"),
                           (u"2.3 硫化锌（ZnS）", u"ZnS 是一种宽禁带半导体材料其")):
        lines.append(L(title, 65.3, y, 65.3 + 10.3 * len(title) * 0.8, 10.3, True))
        lines += [L(opening, 86.3, y + 18.0, 237.7, 10.3), L(u"[28]，在多种硫", 237.8, y + 18.0, 296.0, 10.3)]
        lines += zh_rows(65.3, 296.0, y + 34.0, 4, 10.3, last=u"得到了广泛的研究。")
        y += 34.0 + 4 * 16.0 + 6.0
    lines += zh_rows(317.0, 547.0, 60.0, 30, 10.3, start=5)
    return lines


def test_bold_numbered_row_that_ends_with_a_bracket_is_a_heading():
    """Judge Z1, p.7: the page shows the bold heading '2.3 硫化锌(ZnS)'; the blocks had it as a list item, and
    the outline had no heading between page 2 and page 12. 2.1 and 2.2 had run into their paragraphs,
    because a bold row that ends with ')' was taken for a bold sentence, so 2.3 followed nothing."""
    index = index_of([heading_page()], width=612.0, height=825.0)
    found = dict((b["text"], b["level"]) for b in blocks(index, "heading"))
    for title in (u"2.1 硫化镉（CdS）", u"2.2 硫化铟（In2S3）", u"2.3 硫化锌（ZnS）"):
        assert found.get(title) == 2, found
    assert block_with(index, u"CdS 具有极佳")["type"] == "para"


def test_bold_sub_section_number_may_run_ahead_of_the_last_one_seen():
    """The same page when 2.1 and 2.2 are not there as headings (set at the start of their paragraphs): the
    bold row '2.3 硫化锌（ZnS）' on its own is still the heading of a sub-section, not item 2.3 of a list."""
    lines = [L(u"2 硫基催化剂的基本信息", 65.3, 60.0, 190.0, 12.0, True)]
    lines += zh_rows(65.3, 296.0, 84.0, 6, 10.3, last=u"并非越多越优。")
    lines.append(L(u"2.3 硫化锌（ZnS）", 65.3, 186.0, 153.0, 10.3, True))
    lines += zh_rows(65.3, 296.0, 204.0, 6, 10.3, first=u"宽禁带半导体材料硫化锌具有", last=u"得到了广泛的研究。")
    lines += zh_rows(317.0, 547.0, 60.0, 30, 10.3, start=5)
    index = index_of([lines], width=612.0, height=825.0)
    assert (u"2.3 硫化锌（ZnS）", 2) in [(b["text"], b["level"]) for b in blocks(index, "heading")]
    assert not blocks(index, "list")


def run_in_page():
    """化工学报 10.11949/0438-1157.20251401 pp.4-6: the third-level headings stand at the start of their
    paragraphs: the number, the title in another typeface, a gap of one character, then the text."""
    lines = [L(u"1 模型描述", 65.3, 60.0, 130.0, 12.0, True)]
    lines += zh_rows(65.3, 296.0, 84.0, 3, 10.3, last=u"如下所述。")
    lines.append(L(u"1.1 数学模型", 65.3, 136.0, 130.0, 10.3, True))
    lines += [L(u"1.1.1", 65.3, 154.0, 86.2, 10.3),
              L(u"物质传输模型 PEMFC 准二维模型的控制", 96.8, 154.0, 296.0, 10.3,
                gap_split=[[u"物质传输模型", 162.0, u"PEMFC 准二维模型的控制", 173.2]])]
    lines += zh_rows(65.3, 296.0, 170.0, 3, 10.3, last=u"其中气体组分控制方程可以表示为下式。")
    lines.append(L(u"1.1.2 电化学模型 电池输出电压可以通过能量守", 65.3, 222.0, 296.0, 10.3,
                   gap_split=[[u"1.1.2", 86.2, u"电化学模型 电池输出电压可以通过能量守", 96.8],
                              [u"1.1.2 电化学模型", 149.1, u"电池输出电压可以通过能量守", 159.8]]))
    lines += zh_rows(65.3, 296.0, 238.0, 3, 10.3, last=u"恒计算得到。")
    lines += zh_rows(317.0, 547.0, 60.0, 30, 10.3, start=5)
    return lines


def test_heading_set_at_the_start_of_its_paragraph_is_cut_off_it():
    """Judge Z1 (p.4, from the outline): 'heading B043, level 3, reads 1.3.1 物质传输模型 PEMFC 准二维模型的
    控制方程遵从质量守恒和能量守恒定律。其中 ...: a heading that holds a body sentence'; 1.3.2 and 1.3.3 stood in
    the middle of the paragraphs before them."""
    index = index_of([run_in_page()], width=612.0, height=825.0)
    found = dict((b["text"], b["level"]) for b in blocks(index, "heading"))
    assert found.get(u"1.1.1 物质传输模型") == 3 and found.get(u"1.1.2 电化学模型") == 3, found
    first = block_with(index, u"PEMFC 准二维模型的控制", "para")
    assert first["text"].startswith(u"PEMFC") and u"物质传输模型" not in first["text"]
    assert section_of(index, first)["title"] == u"1.1.1 物质传输模型"
    second = block_with(index, u"电池输出电压可以通过能量守", "para")
    assert second["text"].startswith(u"电池输出电压") and second["text"].endswith(u"恒计算得到。")
    assert not any(u"1.1.2" in b["text"] for b in blocks(index, "para"))


def test_reader_keeps_where_the_gap_after_a_run_in_title_stands(monkeypatch):
    """Page 6 of the same paper as PyMuPDF reports it: number, title and text are one line object with a gap
    of 10.6 pt after the number and after the title (type size 10.3)."""
    doc = extract(monkeypatch, [R(S("1.3.3", 65.3, 86.2, font="NEU-BZ-Regular", size=10.3), S(" ", 86.2, 96.8, size=10.3),
                                  S(u"热力学模型", 96.8, 149.1, font="FZKTK--GBK1-0", size=10.3), S(" ", 149.1, 159.8, size=10.3),
                                  S(u"等效热导率的计算公式为", 159.8, 270.0, size=10.3))])
    line = doc["pages"][0]["lines"][0]
    assert [cut[0] for cut in line.get("gap_split") or []] == ["1.3.3", u"1.3.3 热力学模型"], line
    assert line["gap_split"][1][2] == u"等效热导率的计算公式为" and line["gap_split"][1][3] == 159.8


def manuscript_pages():
    """工程科学学报 10.13374/j.issn2095-9389.2026.07.17.001 (an accepted manuscript in one column) pp.4, 5, 12-13."""
    one = [L(u"3 实验结果与分析", 70.9, 80.0, 180.0, 12.0, True)]
    one += zh_rows(70.9, 524.0, 104.0, 3, last=u"如下所述。")
    one += [L(u"3.1 两种布置方案综合对比分析", 70.9, 160.0, 240.0, 10.5, True)]
    one += [L(u"3.1.1 拓扑覆盖与测温性能对比分析", 70.9, 180.0, 250.0)]
    one += zh_rows(70.9, 524.0, 198.0, 4, first=u"其中，为插值权重系数；", last=u"的方向一致。")
    # a row of a display formula in 12 pt, and a line of text with the bars of a norm in 14 pt on its row
    one += [L(u"2 + ( )- ( ϕ t ϕ t − τ z )) 2", 351.0, 290.0, 450.0, 12.0)]
    one += [L(u"其中，wi 为插值权重系数；", 91.9, 330.0, 218.1), L(u"‖ ‖", 222.0, 327.0, 250.0, 14.0),
            L(u"为目标插值点与已知测点之间的欧氏距离；基函数选", 255.1, 330.0, 524.0)]
    one += zh_rows(70.9, 524.0, 346.0, 22, first=u"用薄板样条函数。", last=u"提供更丰富的空间测量信息。")
    one += [L(u"3.1.2 重构空间插值算法对比", 70.9, 698.0, 202.1)]
    two = zh_rows(70.9, 524.0, 80.0, 30, first=u"为了比较两种重构算法的空间插值能力", last=u"的规律一致。")
    return [one, two]


def test_numbered_heading_on_the_last_row_of_a_page_is_a_heading():
    """Judge Z3, p.13: 'the heading 3.3.2 重构空间插值算法对比 lost into a paragraph on p12, which files the top of
    p13 under 3.3.1'. The row is the last of its page, so no text under it showed that it heads something."""
    index = index_of(manuscript_pages())
    found = dict((b["text"], b["level"]) for b in blocks(index, "heading"))
    assert found.get(u"3.1.2 重构空间插值算法对比") == 3, found
    assert section_of(index, block_with(index, u"为了比较两种重构算法"))["title"] == u"3.1.2 重构空间插值算法对比"
    assert block_with(index, u"提供更丰富的空间测量信息。")["text"].endswith(u"空间测量信息。")


def test_formula_row_and_text_beside_a_large_sign_are_no_headings():
    """Judge Z3, p.5 of the same paper: 'a body line becomes a section title in the outline, the next blocks are
    filed under it'. The line shares its row with the bars of a norm set in 14 pt. On p.4 a row of a display
    formula in 12 pt that begins with '2' read as section 2."""
    index = index_of(manuscript_pages())
    headings = [b["text"] for b in blocks(index, "heading")]
    assert not any(text.startswith(u"其中") or text.startswith("2 +") for text in headings), headings
    assert headings == [u"3 实验结果与分析", u"3.1 两种布置方案综合对比分析", u"3.1.1 拓扑覆盖与测温性能对比分析",
                        u"3.1.2 重构空间插值算法对比"], headings


# ----------------------------------------------------------------------------- the reference list

def reference_pages(tail=None):
    """物理学报 75(22) pp.10-11: entries in 8 pt Latin type, the number hanging to the left of the entry, no
    full stop at the end of an entry; a row may end 'Phys. Rev.' and the entry go on with 'Lett. 109 ...'."""
    one = two_columns(60.0, 40)
    two = zh_rows(56.0, 287.0, 60.0, 6, last=u"为后续研究奠定了基础。")
    two.append(L(u"参考文献", 56.0, 170.0, 104.0, 12.0, True))
    left = [[u"[1] Gillaspy J D 2001 J. Phys. B: At. Mol. Opt. Phys. 34 R93"],
            [u"[2] Derevianko A, Dzuba V A, Flambaum V V 2012 Phys. Rev.", u"Lett. 109 180801"],
            [u"[3] Safronova M S, Dzuba V A, Flambaum V V, Kozlov M G,", u"[1] as extended by Porsev S G 2014 Phys. Rev. Lett. 113 0308"],
            [(u"[4]", u"Peres A 1979 J. Appl. Phys. 50 5569")], [(u"[5]", u"Bosch H S, Hale G M 1992 Nucl. Fusion 32 611")],
            [u"[6] Draganic I, Crespo Lopez-Urrutia J R, DuBois R, Fritzsche S,"]]
    right = [[u"Shabaev V M, Soria Orts R, Tupitsyn I I, Zou Y 2003 Phys. Rev.", u"Lett. 91 183001"],
             [u"[7] Beiersdorfer P 2010 J. Phys. B: At. Mol. Opt. Phys. 43 074032"]]
    right += [[u"[%d] Micke P, Kuhn S, Buchauer L, et al. 2018 Rev. Sci. Instrum. 89 0631%02d" % (n, n)] for n in range(8, 19)]
    for entries, x, y in ((left, 53.0, 196.0), (right, 308.0, 60.0)):
        for entry in entries:
            for number, row in enumerate(entry):
                if isinstance(row, tuple):
                    two += [L(row[0], x, y, x + 13.0, 8.0), L(row[1], x + 19.0, y, x + 19.0 + 3.7 * len(row[1]), 8.0)]
                else:
                    full = len(row) >= 55
                    start = x if (number == 0 and row.startswith("[") and not row.startswith("[1] as")) else x + 19.0
                    two.append(L(row, start, y, x + 231.0 if full else start + 3.7 * len(row), 8.0))
                y += 11.0
    return [one, two + (tail or [])]


def test_reference_list_is_cut_at_the_numbers_of_its_entries():
    """Judges Z1, Z2, Z3 on all 15 reference pages: 119 of 136 entries of one set shared a block with another
    entry or were cut ('Lett. 109 180801 [9] Safronova ...'); two short entries became a table."""
    index = index_of(reference_pages())
    entries = [b["text"] for b in blocks(index, "reference")]
    assert [text.split(" ")[0] for text in entries] == ["[%d]" % n for n in range(1, 19)], entries
    assert entries[1].endswith("Phys. Rev. Lett. 109 180801")
    assert "[1] as extended by Porsev" in entries[2], "a citation at the start of a row began a new entry"
    assert entries[3] == u"[4] Peres A 1979 J. Appl. Phys. 50 5569" and not blocks(index, "table")
    assert entries[5].endswith("Zou Y 2003 Phys. Rev. Lett. 91 183001"), "the entry was cut at the column break"


def test_numbers_that_start_an_entry_are_the_longest_run_that_never_falls():
    pages = [{"page": 1, "ordered": [L(u"参考文献", 56.0, 20.0, 104.0)] + [
        L(text, 56.0, 40.0 + 12.0 * i, 280.0, 8.0) for i, text in enumerate(
            [u"[1] A", u"[2] B", u"[7] see also", u"[3] C", u"more of C", u"[4] D", u"[1] cited in D", u"[6] E"])]}]
    for line in pages[0]["ordered"]:
        line["col"] = "S"
    body = [L(ZH[:40], 56.0, 20.0 + 14.0 * i, 500.0, col="S") for i in range(40)]
    rows = an_index._reference_rows([{"page": 0, "ordered": body}] + pages)
    assert sorted(rows.values()) == [1, 2, 3, 4, 6], rows


def test_english_title_and_abstract_after_the_reference_list_are_not_references():
    """北京化工大学学报 53(3) p.137 and 物理学报 (judge Z2, p.5 of buct-16450): after the last entry the page prints
    the English title, the authors, 'Abstract：...' and 'Key words：...'. No heading announces them, so all
    of it was typed as reference entries and was lost to the notes."""
    tail = [L(u"Convergence of the truncated Euler method for non-autonomous stochastic", 74.0, 480.0, 521.0, 14.0, True),
            L(u"differential equations with Hölder continuous diffusion coefficients", 90.0, 498.0, 505.0, 14.0, True),
            L(u"LU YuYing LAN GuangQiang*", 221.0, 530.0, 375.0, 10.5),
            L(u"（College of Mathematics and Physics，Beijing University of Chemical Technology，Beijing 100029，China）", 100.0, 548.0, 495.0, 9.0),
            L(u"Abstract：We studied the convergence of the truncated Euler method for one-dimensional non-autonomous", 57.0, 576.0, 541.0, 9.0),
            L(u"stochastic differential equations whose diffusion coefficients are Hölder continuous, using the", 57.0, 588.0, 541.0, 9.0),
            L(u"Yamada-Watanabe approximation technique. A numerical example is given to illustrate the conclusion.", 57.0, 600.0, 520.0, 9.0),
            L(u"Key words：non-autonomous stochastic differential equation；Hölder continuous；convergence", 57.0, 614.0, 500.0, 9.0)]
    index = index_of(reference_pages(tail))
    assert len(blocks(index, "reference")) == 18, [b["text"][:30] for b in blocks(index, "reference")]
    abstract = block_with(index, u"We studied the convergence")
    assert abstract["type"] == "abstract", abstract["type"]
    section = section_of(index, abstract)
    assert section["kind"] != "references" and section["title"].startswith(u"Convergence of the truncated"), section
    assert block_with(index, u"LU YuYing")["type"] != "reference"


# ----------------------------------------------------------------------------- what is not the paper's text

def test_running_header_below_the_margin_band_is_removed_with_its_page_number():
    """计算机研究与发展 10.7544/issn1000-1239.202660306 (judge Z3, all three inner pages): the running header
    stands at a tenth of the page height, below the band where headers are looked for, and changes
    between left and right pages, so each form is on fewer than half of the pages. Header and page number
    stood as paragraphs between the body blocks."""
    pages = [two_columns(110.0, 40)]
    for number in range(2, 8):
        if number % 2 == 0:
            head = [L(str(number), 57.0, 84.0, 65.0, 9.0), L(u"计算机研究与发展 2026，63（5）", 400.0, 84.0, 539.0, 9.0)]
        else:
            head = [L(u"覃妮等：基于冲突感知和语义对齐的多模态情感分析方法", 57.0, 84.0, 290.0, 9.0), L(str(number), 528.0, 84.0, 539.0, 9.0)]
        pages.append(head + two_columns(110.0, 40))
    index = index_of(pages)
    texts = [b["text"] for b in index["blocks"]]
    assert not any(u"计算机研究与发展 2026" in text or u"覃妮等" in text for text in texts)
    assert not any(re.match(r"^\d{1,2}$", text.strip()) for text in texts), [t for t in texts if len(t) < 4]


def test_reference_number_at_the_head_of_a_column_is_no_page_number():
    """物理学报 10.7498/aps.75.20260829 p.11: '[7]' is the first piece of the right column and stands at the
    height of the running header of other pages. It is the number of a reference."""
    pages = [two_columns(110.0, 40)]
    for number in range(2, 8):
        head = [L(u"物 理 学 报 Acta Phys. Sin. Vol. 75, No. 2 (2026) 02%d" % number, 150.0, 84.0, 445.0, 9.0)]
        pages.append(head + two_columns(110.0, 40))
    pages[3] = [L(u"物 理 学 报 Acta Phys. Sin. Vol. 75, No. 2 (2026) 029", 150.0, 60.0, 445.0, 9.0),
                L(u"[7]", 311.5, 86.0, 320.0, 8.0), L(u"Lestone J P, Finch S, Friesen F 2024 Fusion Sci. Tech. 80 89", 326.2, 86.0, 538.8, 8.0)]
    pages[3] += zh_rows(56.0, 287.0, 86.0, 42) + zh_rows(308.0, 539.0, 102.0, 41, start=7)
    index = index_of(pages)
    assert block_with(index, u"Lestone J P")["text"].startswith(u"[7]")


def test_row_set_on_both_sides_of_the_gutter_under_the_keywords_is_full_width_text():
    """物理学报 10.7498/aps.75.20260683 p.1 (judge Z3, two first pages): 'DOI: ...' at the left and 'CSTR: ...' at
    the right of one row under the keywords. The right piece was read as the first row of the right column,
    in the middle of the sentence that runs from the foot of the left column to the head of the right one."""
    first = [L(u"高温超导电子束离子阱的研制与高电荷态氩离子精密谱测量", 106.0, 94.0, 490.0, 18.0),
             L(u"周晓鹏 刘鑫 汶伟强 袁洋 刘畅 黄忠魁 汪寒冰 张啦 黄新华 肖君 张少锋 马新文", 82.0, 160.0, 514.0, 10.5)]
    first += zh_rows(77.0, 519.0, 312.0, 7, 9.0, 14.0, first=u"高电荷态离子发射光谱的精密测量在等离子体诊断中具有关键作用，", last=u"为实验平台。")
    first += [L(u"关键词: 电子束离子阱, 高电荷态离子, 精密光谱, 禁戒跃迁, 电子束离子阱装置", 76.0, 458.0, 420.0, 10.0),
              L(u"DOI: 10.7498/aps.75.20260683", 76.0, 474.0, 223.0, 10.0),
              L(u"CSTR: 32037.14.aps.75.20260683", 318.0, 474.0, 506.0, 10.0),
              L(u"1 引 言", 56.5, 547.0, 120.0, 14.0)]
    first += zh_rows(56.5, 284.4, 576.0, 8, first=u"高电荷态离子是原子失去多个电子后形成的多电荷")
    first += zh_rows(310.8, 538.7, 527.0, 11, first=u"场干扰不敏感的特性被认为是下一代光学原子钟极", start=11)
    body = two_columns(60.0, 44, left=(56.5, 284.4), right=(310.8, 538.7))
    index = index_of([first, body, body], height=793.0)
    order = [b["id"] for b in index["blocks"]]
    cstr, heading = block_with(index, u"CSTR: 32037"), block_with(index, u"1 引 言", "heading")
    assert order.index(cstr["id"]) < order.index(heading["id"]), "the CSTR line was read inside the columns"
    para = block_with(index, u"高电荷态离子是原子失去多个电子")
    assert u"场干扰不敏感的特性" in para["text"] and "CSTR" not in para["text"], para["text"][-80:]
    assert "DOI" not in block_with(index, u"关键词: 电子束离子阱")["text"], "the keywords run into the DOI line"


def test_row_on_both_sides_is_found_under_a_keywords_line_that_ends_before_the_gutter():
    """物理学报 10.7498/aps.75.20260829 p.1 (judge Z3, both passes): here the last line of the abstract and the
    keywords end before the gutter, so they stand on the left side only, and 'CSTR: ...' stayed inside the
    sentence that runs from the left column into the right one."""
    first = [L(u"低能氘氚聚变反应截面实验测量及数据评价", 126.0, 94.0, 470.0, 18.0),
             L(u"孙俊杰 邓春凤 韩子杰 路新新", 200.0, 150.0, 396.0, 10.5)]
    first += zh_rows(77.0, 519.0, 208.0, 11, 9.0, 14.0, first=u"本文对氘氚聚变反应截面测量实验及相关的数据评价工作进行综述，")
    first += [L(u"数据集可在科学数据银行中访问获取。", 76.8, 362.0, 315.1, 9.0),
              L(u"关键词: 氘氚聚变, 反应截面, 核数据评价, 参数化公式", 76.5, 390.9, 310.9, 10.0),
              L(u"DOI: 10.7498/aps.75.20260829", 76.0, 406.6, 222.6, 10.0),
              L(u"CSTR: 32037.14.aps.75.20260829", 318.5, 406.6, 506.1, 10.0),
              L(u"1 引 言", 56.5, 479.5, 119.8, 14.0)]
    first += zh_rows(56.5, 284.4, 508.8, 12, first=u"可控核聚变被视为人类能源的终极解决方案其将从")
    first += zh_rows(310.8, 538.7, 459.0, 15, first=u"聚变反应截面实验数据对于可控核聚变研究具有极", start=11)
    body = two_columns(60.0, 44, left=(56.5, 284.4), right=(310.8, 538.7))
    index = index_of([first, body, body], height=793.0)
    line = block_with(index, u"CSTR: 32037")
    assert line["text"] == u"DOI: 10.7498/aps.75.20260829 CSTR: 32037.14.aps.75.20260829", line["text"]
    para = block_with(index, u"可控核聚变被视为人类能源")
    assert u"聚变反应截面实验数据对于可控核聚变研究" in para["text"], para["text"][-60:]


# ----------------------------------------------------------------------------- tables

def table_pieces(rows, xs=(330.0, 400.0, 460.0, 520.0), top=100.0, pitch=20.0):
    """The pieces of a table: (height in rows, cells), a cell None where the row has nothing in a column."""
    pieces = []
    for at, cells in rows:
        for k, cell in enumerate(cells):
            if cell is not None:
                pieces.append({"text": cell, "x0": xs[k] - 16.0, "x1": xs[k] + 16.0, "y0": top + pitch * at,
                               "y1": top + pitch * at + 10.0})
    return pieces


TABLE_5 = [(0, [u"分类归属", u"项目名称", u"规格", u"CO2排量"]), (1, [None, u"乳化沥青", "11 kg", "4.18"]),
           (2, [None, "SBS", "1.33 kg", "4.65"]), (2.5, [u"A组分", None, None, None]), (3, [None, u"橡胶油", "0.5 kg", "0.67"]),
           (4, [None, u"丁苯橡胶", "1.33 kg", "5.16"]), (5, [None, u"丙烯酸酯", "1.33 kg", "5.3"]),
           (6, [u"B组分", u"乙酸乙酯", "0.933 kg", "2.35"]), (7, [None, u"醇酸树脂（乳液）", "0.4 kg", "2.24"]),
           (8, [u"能耗", u"电能", "25.7 MJ", "6.74"]), (9, [u"总计", None, None, "31.5"])]


def test_label_centred_over_its_row_group_goes_to_the_first_row_of_the_group():
    """北京化工大学学报 53(3) p.107, Table 5 (judge Z2, 7 of 10 tables; seen again on a crop of the page): 'A组分'
    is centred beside four rows and 'B组分' beside three. Read by height, 'A组分' stood alone between its
    second and third row and 'B组分' on its middle row, so 丙烯酸酯, the first row of B, read as a row of A."""
    rows = an_index._rows_text(table_pieces(TABLE_5)).split("\n")
    assert rows == [u"分类归属 | 项目名称 | 规格 | CO2排量", u"A组分 | 乳化沥青 | 11 kg | 4.18", u" | SBS | 1.33 kg | 4.65",
                    u" | 橡胶油 | 0.5 kg | 0.67", u" | 丁苯橡胶 | 1.33 kg | 5.16", u"B组分 | 丙烯酸酯 | 1.33 kg | 5.3",
                    u" | 乙酸乙酯 | 0.933 kg | 2.35", u" | 醇酸树脂（乳液） | 0.4 kg | 2.24", u"能耗 | 电能 | 25.7 MJ | 6.74",
                    u"总计 |  |  | 31.5"], rows


def test_labels_on_the_middle_rows_of_odd_groups_of_numbers_go_to_the_first_rows():
    """The same journal, p.143 (seen on a crop): '芳烃装置' and '催化裂化装置' each beside five rows of numbers.
    No label stands alone, so the table is known by its first row under the header having no label."""
    rows = [(0, [u"案例", "TC/K", "TB/K", "AR"])]
    rows += [(1 + k, [u"芳烃装置" if k == 2 else None, str(416 - 50 * k), str(479 + 20 * k), str(5 + k)]) for k in range(5)]
    rows += [(6 + k, [u"催化裂化装置" if k == 2 else None, str(323 - 20 * k), str(413 + 40 * k), str(14 + k)]) for k in range(5)]
    out = an_index._rows_text(table_pieces(rows)).split("\n")
    assert out[1] == u"芳烃装置 | 416 | 479 | 5" and out[3] == u" | 316 | 519 | 7", out
    assert out[6] == u"催化裂化装置 | 323 | 413 | 14" and len(out) == 11, out


def test_tables_with_labels_on_the_first_row_or_on_a_row_of_their_own_are_left_as_they_are():
    """A label printed on the first row of its group, and a group title that has a row to itself, read rightly
    by height. Three rows to a group make the first kind look like centred labels read one row late."""
    top_aligned = [(0, [u"装置", "TC/K", "TB/K", "AR"])]
    for g, name in enumerate([u"芳烃装置", u"催化裂化装置", u"加氢装置"]):
        top_aligned += [(1 + 3 * g + k, [name if k == 0 else None, str(400 - 10 * k), str(500 + k), str(5 + g)]) for k in range(3)]
    titled = [(0, [u"分类归属", u"项目名称", u"规格", u"排量"]), (1, [u"原材料", None, None, None]), (2, [None, u"沥青", "6 kg", "0.899"]),
              (3, [None, u"大豆油", "6 kg", "34.7"]), (4, [u"能耗", None, None, None]), (5, [None, u"电能", "4.32 MJ", "1.25"]),
              (6, [None, u"蒸汽热能", "6.36 MJ", "0.734"])]
    for rows in (top_aligned, titled):
        expected = [" | ".join(c or "" for c in cells).rstrip(" |") for _, cells in rows]
        got = [row.rstrip(" |") for row in an_index._rows_text(table_pieces(rows)).split("\n")]
        assert got == expected, got


# ----------------------------------------------------------------------------- the papers themselves

PAPERS = os.path.join(ROOT, "bench", "zh-papers")
_CACHE = {}


def paper(name, tmp_path_factory):
    """The index of one paper of the corpus, built once per session through the command line of the Skill."""
    if name in _CACHE:
        return _CACHE[name]
    pdf = os.path.join(PAPERS, name + ".pdf")
    if not os.path.isfile(pdf):
        pytest.skip("bench/zh-papers/%s.pdf is not here; run python tools/zh_corpus_check.py --papers bench/zh-papers --fetch" % name)
    pytest.importorskip("fitz")
    import anchornote

    folder = str(tmp_path_factory.mktemp("zh-" + name.replace(".", "-")))
    materials = os.path.join(folder, "input", "materials")
    os.makedirs(materials)
    shutil.copyfile(pdf, os.path.join(materials, "paper.pdf"))
    with open(os.path.join(folder, "input", "case.json"), "w", encoding="utf-8") as fh:
        json.dump({"case_id": "truth", "output_contract": ["summary", "status"]}, fh)
    with open(os.path.join(folder, "input", "task.md"), "w", encoding="utf-8") as fh:
        fh.write("Summarize the paper.\n")
    sink = io.StringIO()
    with redirect_stdout(sink):
        code = anchornote.main(["prepare", "--input", os.path.join(folder, "input"), "--work", os.path.join(folder, "work"),
                                "--out", os.path.join(folder, "out"), "--backend", "pymupdf"])
    assert code == 0, sink.getvalue()[-800:]
    with open(os.path.join(folder, "work", "an", "index.json"), "r", encoding="utf-8") as fh:
        _CACHE[name] = json.load(fh)
    return _CACHE[name]


def reference_numbers(index):
    return [int(m.group(1)) for m in (re.match(u"[\\[［](\\d{1,3})[\\]］]", b["text"]) for b in blocks(index, "reference")) if m]


@pytest.mark.parametrize("name,count", [("hgxb-44573", 70), ("hgxb-44578", 35), ("hgxb-44586", 33), ("hgxb-44591", 41),
                                        ("hgxb-44595", 34), ("hgxb-44600", 30)])
def test_every_reference_of_a_ciesc_paper_is_a_block_of_its_own(name, count, tmp_path_factory):
    """The publisher's article page gives the number of references of each paper of 化工学报. Before, 24 of 85
    entries on the five pages judge Z1 read were not one whole block."""
    index = paper(name, tmp_path_factory)
    assert reference_numbers(index) == list(range(1, count + 1))
    assert len(blocks(index, "reference")) == count


def test_ciesc_review_outline_and_reference_14(tmp_path_factory):
    """Judge Z1, pp.7, 10 and 19 of hgxb-44573: bold headings 2.3 and 2.5 were list items; reference [14] held
    lines of page 20 that belong to [17] and [18] ('the effect of BiVO4 and Pt ...')."""
    index = paper("hgxb-44573", tmp_path_factory)
    found = dict((b["text"], b["level"]) for b in blocks(index, "heading"))
    for title in (u"2.1 硫化镉（CdS）", u"2.2 硫化铟（In2S3）", u"2.3 硫化锌（ZnS）", u"2.4 硫铟锌（ZnIn2S4）", u"2.5 硫锌镉（CdZnS）"):
        assert found.get(title) == 2, sorted(found)
    entry = next(b for b in blocks(index, "reference") if b["text"].startswith("[14]"))
    assert "the effect of BiVO" not in entry["text"] and "[17]" not in entry["text"], entry["text"]


def test_ciesc_units_and_charges_keep_their_raised_part(tmp_path_factory):
    """Judge Z1, p.1 of hgxb-44586: 'unit exponents and ion charges are plain digits and signs, mostly after a
    blank ("cm -2", "H +")'. The page prints 177.2 mS cm⁻¹ and OH⁻."""
    index = paper("hgxb-44586", tmp_path_factory)
    abstract = block_with(index, u"离子电导率可达", "abstract")
    assert u"177.2 mS cm^-1。" in abstract["text"], abstract["text"]
    assert not any(re.search(u"cm -[12]|OH -", b["text"]) for b in index["blocks"])


def test_ciesc_third_level_headings_and_brace(tmp_path_factory):
    """Judge Z1: the outline of hgxb-44591 (p.4) and Eq. (19) of hgxb-44578 (p.5)."""
    index = paper("hgxb-44591", tmp_path_factory)
    found = dict((b["text"], b["level"]) for b in blocks(index, "heading"))
    for title in (u"1.3.1 物质传输模型", u"1.3.2 电化学模型", u"1.3.3 热力学模型"):
        assert found.get(title) == 3, sorted(found)
    assert block_with(index, u"PEMFC 准二维模型的控制方程遵从", "para")["text"].startswith(u"PEMFC")
    index = paper("hgxb-44578", tmp_path_factory)
    assert not any(ch in b["text"] for b in index["blocks"] if b["page"] == 5 for ch in u"ìíîï")
    assert "{" in block_with(index, u"(19)", "equation")["text"]


def test_buct_decimals_figure_labels_and_english_abstract(tmp_path_factory):
    """Judge Z2: p.7 of buct-16480 ('平均减少' / list block '10. 3%，路径曲率 ...'), p.7 of buct-16470 ('FEED'
    arrives as the formula block "'&&%"), p.5-6 of buct-16450 (reference list and what follows it)."""
    index = paper("buct-16480", tmp_path_factory)
    para = block_with(index, u"在冗余节点数上平均减少")
    assert para["type"] == "para" and u"平均减少10.3%，路径曲率平均降低3.1%" in squeeze(para["text"])
    index = paper("buct-16470", tmp_path_factory)
    assert not any("&&" in b["text"] for b in index["blocks"])
    assert index["documents"][0]["layout"].get("undecodable_pieces", 0) > 0
    index = paper("buct-16450", tmp_path_factory)
    assert reference_numbers(index) == list(range(1, 11)) and len(blocks(index, "reference")) == 10
    abstract = block_with(index, u"Abstract：We studied")
    assert abstract["type"] == "abstract" and section_of(index, abstract)["kind"] != "references"


def test_aps_greek_letters_cstr_row_and_references(tmp_path_factory):
    """Judge Z3: p.9 of aps-20260829 (dσ/dΩ read 'ds/dW'), p.1 of aps-20260683 ('基本常数 α' read '基本常数a';
    the CSTR identifier inside a body sentence), reference pages of both."""
    index = paper("aps-20260829", tmp_path_factory)
    assert any(u"dσ/dΩ(0°)" in b["text"] for b in index["blocks"] if b["page"] in (8, 9))
    assert not any("ds/dW" in b["text"] for b in index["blocks"])
    assert reference_numbers(index) == list(range(1, 70))
    index = paper("aps-20260683", tmp_path_factory)
    assert any(u"基本常数α" in squeeze(b["text"]) for b in index["blocks"] if b["page"] == 1)
    para = block_with(index, u"极化率低且对外")
    assert u"场干扰不敏感的特性" in para["text"] and "CSTR" not in para["text"]
    assert reference_numbers(index) == list(range(1, 62))


def test_cje_manuscript_outline(tmp_path_factory):
    """Judge Z3, pp.5 and 13 of cje-20260717: one false section in the outline, one sub-section lost."""
    index = paper("cje-20260717", tmp_path_factory)
    headings = [b["text"] for b in blocks(index, "heading")]
    assert u"3.3.2 重构空间插值算法对比" in headings, headings
    assert not any(text.startswith(u"其中") or text.startswith("2 +") for text in headings), headings
    assert [text for text in headings if re.match(r"\d", text)] == sorted(
        [text for text in headings if re.match(r"\d", text)], key=lambda t: [int(n) for n in t.split(" ")[0].split(".")])


def test_what_the_second_pass_of_the_judges_found_worse(tmp_path_factory):
    """Second pass, judges Z1, Z2, Z3: cell bars inside Eq. (20) of hgxb-44578 p.5; 'Δ^2 + Δ^γ' for Δ^(1/2) + Δ^γ
    on buct-16450 p.4; three paragraphs '9' on buct-16480 p.7; formulas (6) to (8) of cje-20260717 p.4 as a
    table and in three blocks; the CSTR line of aps-20260829 p.1 inside a sentence."""
    index = paper("hgxb-44578", tmp_path_factory)
    assert " | " not in block_with(index, u"(20)", "equation")["text"]
    index = paper("buct-16450", tmp_path_factory)
    assert not any(u"Δ^2 + Δ^γ" in b["text"] for b in index["blocks"])
    index = paper("buct-16480", tmp_path_factory)
    assert not any(b["text"].strip() == "9" for b in index["blocks"])
    index = paper("cje-20260717", tmp_path_factory)
    assert not [b["id"] for b in blocks(index, "table") if b["page"] == 4]
    assert block_with(index, u"其中E0 为初始振幅")["type"] == "para"
    eight = block_with(index, u"8(8)", "equation")
    assert "cos 2" in eight["text"] and eight["label"] == "Eq. (8)", eight["text"]
    index = paper("aps-20260829", tmp_path_factory)
    para = block_with(index, u"故低能")
    assert "CSTR" not in para["text"] and u"故低能 D-T 聚变反应截面实验数据" in para["text"], para["text"][-90:]


def test_buct_row_group_labels(tmp_path_factory):
    """Judge Z2, p.7 of buct-16492 (Table 5) and p.12 of buct-16470; both tables seen again on crops of the pages."""
    index = paper("buct-16492", tmp_path_factory)
    table = block_with(index, u"醇酸树脂（乳液）", "table")
    rows = table["text"].split("\n")
    assert u"A组分 | 乳化沥青 | 11 kg | 4.18" in rows and u"B组分 | 丙烯酸酯 | 1.33 kg | 5.3" in rows, rows
    assert u" | 乙酸乙酯 | 0.933 kg | 2.35" in rows and u"A组分" not in rows
    index = paper("buct-16470", tmp_path_factory)
    rows = block_with(index, u"416 | 479", "table")["text"].split("\n")
    assert u"芳烃装置 | 416 | 479 | 5 | 27" in rows and u"催化裂化装置 | 323 | 413 | 14 | 45" in rows, rows


def test_crad_and_cje_headers_and_references(tmp_path_factory):
    """Judge Z3: the running header of crad-202660306 stood as a paragraph on every inner page; on p.13-14 of
    cje-2026.04.04.001 the end of one reference was attached to another entry across the page break."""
    index = paper("crad-202660306", tmp_path_factory)
    assert not any(u"覃妮等：基于冲突感知和语义对齐的多模态情感分析方法" in b["text"] for b in index["blocks"] if b["page"] > 1)
    assert reference_numbers(index) == list(range(1, 44))
    index = paper("cje-2026.04.04.001", tmp_path_factory)
    assert reference_numbers(index) == list(range(1, 29)) and len(blocks(index, "reference")) == 28
