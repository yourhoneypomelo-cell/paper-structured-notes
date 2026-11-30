# -*- coding: utf-8 -*-
"""R3, R4: what four real Chinese papers showed (T11).

A journal template with bookmarks on its title lines, a LaTeX two-column paper with a figure on top
of one column, a physics article full of inline formulas and a Traditional Chinese review set like a
word processor file: one typeface, one size and one line spacing for headings and text alike.
Each test rebuilds one of those situations with a small synthetic file.
"""
from __future__ import annotations

import os

import pytest
from conftest import CJK_PLAIN_STYLE, LATIN_STYLE, build_pdf, fitz_or_skip

import an_extract
import an_index
from an_formats import (NumberSequence, caption_label, classify_heading_text, cn_number, heading_core,
                        units_from_text)

BODY_A = u"全光谱吸收材料被视为提升太阳能利用率与光电流的关键策略，然而在人工分子系统中，吸收展宽往往伴随能隙缩小与能阶匹配不佳等根本性挑战，显示单纯追求宽光谱吸收并不足以保证元件效率的提升。"
BODY_B = u"太阳光的能谱连续且宽广，涵盖紫外、可见至近红外区，无论是自然界的光合作用，或人工的光电转换元件，其性能皆取决于吸光材料能否有效捕获并利用不同波段的光子，这也是材料设计的出发点。"
BODY_C = u"推拉型分子通过给体与受体之间的电荷转移降低激发能，使吸收向长波方向移动，同时保持较高的摩尔消光系数，因此成为宽光谱吸收材料中研究最多的一类结构，其合成路线也最为成熟。"
BODY_D = u"醌式共振结构能够降低键长交替程度，从而缩小能隙并延伸共轭长度，这类材料在近红外区表现出强吸收，但稳定性通常较差，需要通过侧链工程与稠环策略加以改善，才能用于实际元件。"
# the same four paragraphs in traditional characters, for a file set in a traditional typeface
TRAD_A = u"全光譜吸收材料被視為提升太陽能利用率與光電流的關鍵策略，然而在人工分子系統中，吸收展寬往往伴隨能隙縮小與能階匹配不佳等根本性挑戰，顯示單純追求寬光譜吸收並不足以保證元件效率的提升。"
TRAD_B = u"太陽光的能譜連續且寬廣，涵蓋紫外、可見至近紅外區，無論是自然界的光合作用，或人工的光電轉換元件，其性能皆取決於吸光材料能否有效捕獲並利用不同波段的光子，這也是材料設計的出發點。"
TRAD_C = u"推拉型分子通過給體與受體之間的電荷轉移降低激發能，使吸收向長波方向移動，同時保持較高的莫耳消光係數，因此成為寬光譜吸收材料中研究最多的一類結構，其合成路線也最為成熟。"
TRAD_D = u"醌式共振結構能夠降低鍵長交替程度，從而縮小能隙並延伸共軛長度，這類材料在近紅外區表現出強吸收，但穩定性通常較差，需要通過側鏈工程與稠環策略加以改善，才能用於實際元件。"


# ----------------------------------------------------------------------------- builders

def manuscript(path, pages, font="china-ss", size=12.0, toc=None):
    """Write a PDF row by row, the way a word processor sets a manuscript.

    `pages` is a list of pages; a page is a list of columns (x, y, characters per row, items).
    An item is ("row", text) for one row at the column edge, ("center", text), ("para", text) for a
    justified paragraph with a first-line indent of two characters, ("flush", text) for one without
    indent, ("spaced", text) for a row with one character per piece, ("mixed", runs) for a row of
    runs in different sizes, or ("skip", rows) for empty rows. Every row advances by the same amount.
    """
    fitz = fitz_or_skip()
    doc = fitz.open()
    step = 1.6 * size
    for columns in pages:
        page = doc.new_page(width=595, height=842)
        for x, y, chars, items in columns:
            for item in items:
                kind, text = item[0], item[1]
                if kind == "skip":
                    y += step * text
                    continue
                if kind == "mixed":
                    # one row set in runs of different sizes: (text, size, rise above the baseline)
                    rx = x + (item[2] if len(item) > 2 else 0.0)
                    for run, run_size, rise in text:
                        page.insert_text((rx, y - rise), run, fontsize=run_size, fontname=font)
                        rx += run_size * len(run)  # the built-in Chinese faces set every glyph on a full square
                    y += step
                    continue
                if kind == "row":
                    rows = [(x, text)]
                elif kind == "center":
                    rows = [(x + (chars - len(text)) * size / 2.0, text)]
                elif kind == "spaced":
                    start = x + (chars - 2 * len(text)) * size / 2.0
                    for n, ch in enumerate(text):
                        page.insert_text((start + n * 2 * size, y), ch, fontsize=size, fontname=font)
                    y += step
                    continue
                else:
                    first = chars - 2 if kind == "para" else chars
                    rows = [(x + (2 * size if kind == "para" else 0), text[:first])]
                    rest = text[first:]
                    while rest:
                        rows.append((x, rest[:chars]))
                        rest = rest[chars:]
                for rx, row in rows:
                    page.insert_text((rx, y), row, fontsize=size, fontname=font)
                    y += step
    if toc:
        doc.set_toc(toc)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc.save(path)
    doc.close()
    return path


def full(text, chars, rows=3, indent=2):
    """`text` repeated and cut so that a paragraph of `rows` rows ends exactly at the right edge."""
    need = rows * chars - indent
    cut = (text * (need // len(text) + 1))[:need]
    return cut[:-1] + u"在" if cut[-1] in u"。，；、" else cut


def prepare(make_case, build, *args, **kwargs):
    case = make_case(paper=None)
    build(os.path.join(case.input, "paper.pdf"), *args, **kwargs)
    code, out = case.run("prepare")
    assert code == 0, out
    return case


def headings(case):
    return [b["text"] for b in case.index()["blocks"] if b["type"] == "heading"]


def sections(case):
    return dict((s["title"], s) for s in case.index()["sections"])


# ----------------------------------------------------------------------------- heading words

def test_heading_words_are_compared_without_spaces_and_in_simplified_form():
    assert heading_core(u"参 考 文 献") == u"参考文献"
    assert heading_core(u"參考文獻") == u"参考文献"
    assert heading_core(u"關鍵詞") == u"关键词"
    assert heading_core(u"五 結語") == u"结语"
    assert heading_core(u"一 緒論") == u"绪论", "the numeral goes, the heading word is folded"
    assert heading_core(u"一种新的测度指标") == u"一种新的测度指标", "一 inside a word is not a numeral"
    assert heading_core(u"（二）数据来源") == u"数据来源"
    assert heading_core(u"1引言") == u"引言"
    assert heading_core(u"3D 表征学习与掩码自编码器") == u"3d 表征学习与掩码自编码器", "the 3 of 3D is not a section number"
    assert heading_core("2.1. Materials and Methods") == "materials and methods"


def test_section_roles_of_spaced_and_traditional_headings():
    kind = an_index._section_kind
    assert kind(u"参 考 文 献") == "references"
    assert kind(u"參考文獻") == "references"
    assert kind(u"References and Notes") == "references"
    assert kind(u"摘 要") == "abstract"
    assert kind(u"致謝") == "back"
    assert kind(u"附錄 A") == "appendix"
    assert kind(u"關鍵詞") == "front"
    assert kind(u"4 结 论") == "body"


def test_chinese_numerals():
    assert [cn_number(t) for t in (u"三", u"十", u"十二", u"二十", u"二十三", "7")] == [3, 10, 12, 20, 23, 7]
    assert cn_number(u"百") is None and cn_number("") is None and cn_number(u"三三") is None


def test_headings_numbered_with_chinese_numerals():
    assert classify_heading_text(u"一、引言") == (1, "C1", "strong")
    assert classify_heading_text(u"二 全光譜吸收對太陽能電池效能的影響") == (1, "C2", "numbered")
    assert classify_heading_text(u"三 全光譜吸收材料的分子工程:") == (1, "C3", "numbered"), "a colon after the name"
    assert classify_heading_text(u"（二）数据来源") == (2, "P2", "numbered")
    assert classify_heading_text(u"一方面，材料的吸收受能隙限制") is None
    assert classify_heading_text(u"Keywords:") is None, "a bare label with a colon stays text"
    assert classify_heading_text(u"Results:") is None


def test_chinese_sentence_with_acronyms_is_not_a_heading_in_capitals():
    line = u"EIT 光谱的相位噪声随耦合光失谐变化，将PD 转化后的电信号接入频谱分析仪，在耦"
    assert classify_heading_text(line) is None
    assert classify_heading_text("RESULTS AND DISCUSSION")[2] == "strong"
    assert classify_heading_text("EXPERIMENTAL PROTOCOL")[2] == "weak"


def test_captions_with_traditional_characters_and_chinese_numerals():
    assert caption_label(u"圖三 鍵長交替結構示意圖") == ("Figure", "3")
    assert caption_label(u"表二 实验条件") == ("Table", "2")
    assert caption_label(u"图式1 合成路线") == ("Scheme", "1")
    assert caption_label(u"附圖 2 元件結構") == ("Supplementary Figure", "2")
    assert caption_label(u"表明该方法有效") is None
    assert caption_label(u"图十分清晰地显示了趋势") is None
    assert caption_label(u"图二给出了结果") is None, "a sentence that starts with a figure number"


def test_numbering_styles_nest_and_inner_numbers_restart():
    seq = NumberSequence()
    assert seq.accept("C1") and seq.level("C1") == 1
    assert seq.accept("1") and seq.level("1") == 2, "'1.' inside '一、' is one level down"
    assert seq.accept("2") and seq.accept("3")
    assert not seq.accept("1"), "'1.' after '3.' without a new outer section is a list item"
    assert seq.accept("C2")
    assert seq.accept("1"), "a new outer section restarts the inner numbers"
    assert not seq.accept("C5"), "an outer number that skips three is not a heading"
    assert seq.accept("C3") and seq.accept("P1") and seq.level("P1") == 3


def test_decimal_numbering_alone_keeps_its_levels():
    seq = NumberSequence()
    assert seq.accept("1") and seq.level("1") == 1
    assert seq.accept("1.1") and seq.level("1.1") == 2
    assert seq.accept("2") and not seq.accept("5") and seq.accept("3")
    assert not seq.used() is False


def test_text_file_with_chinese_numbering_gets_nested_sections(make_case):
    paper = u"\n\n".join([
        u"钴基催化剂研究", u"摘要：研究了钴基催化剂的性能。转化率达到87.5%。",
        u"一、引言", BODY_A, u"二、实验部分", u"（一）催化剂制备", BODY_B, u"（二）性能评价", BODY_C,
        u"三、结果与讨论", u"（一）转化率", BODY_D, u"四、结论", u"转化率在240 ℃下达到87.5%。", u"参考文献",
        u"[1] 王强. 钴基催化剂[J]. 化工学报, 2020, 71(1): 1-10."])
    case = make_case(paper=paper, paper_name="paper.txt")
    assert case.run("prepare")[0] == 0
    found = sections(case)
    assert found[u"二、实验部分"]["level"] == 1 and found[u"（一）催化剂制备"]["level"] == 2
    assert found[u"（二）性能评价"]["parent"] == found[u"二、实验部分"]["id"]
    assert found[u"（一）转化率"]["parent"] == found[u"三、结果与讨论"]["id"], "（一） starts again in section 三"
    assert found[u"（一）转化率"]["num"] == u"三（一）", "the locator says which （一） is meant"
    assert found[u"参考文献"]["kind"] == "references"


# ----------------------------------------------------------------------------- one typeface, one line spacing

def zh_manuscript(make_case):
    """A Traditional Chinese review set like a word processor file, as in arXiv 2512.24678."""
    chars = 40
    items = [
        ("center", u"全光譜吸收材料：分子設計與光伏應用挑戰"), ("center", u"周憲辛"), ("center", u"靜宜大學應用化學系"),
        ("row", u"摘要"), ("para", TRAD_A),
        ("row", u"一 全光譜吸收簡介"), ("para", TRAD_B),
        ("center", u"圖一 吸光分子材料的吸收光譜示意圖"), ("para", TRAD_C),
        ("row", u"二 全光譜吸收材料的分子工程:"), ("para", TRAD_A),
        ("row", u"1. 推拉型分子設計"), ("para", TRAD_C),
        ("row", u"2. 醌式共振結構"), ("para", TRAD_D),
    ]
    more = [
        ("row", u"三 光伏應用與挑戰"), ("para", TRAD_B),
        ("row", u"1. 半導體導帶工程"), ("para", TRAD_A),
        ("row", u"四 結語"), ("para", TRAD_D),
        ("row", u"參考文獻"),
        ("flush", u"[1] 王強, 劉洋. 全光譜吸收染料的研究進展[J]. 化學季刊, 2020, 71(1): 1-10."),
        ("flush", u"[2] 李明, 趙磊. 推拉型分子的設計原則[J]. 化學季刊, 2021, 72(2): 11-20."),
    ]
    return prepare(make_case, manuscript, [[(54.0, 72.0, chars, items)], [(54.0, 72.0, chars, more)]],
                   font="china-t")


def test_headings_set_like_body_text_are_found_by_their_words(make_case):
    case = zh_manuscript(make_case)
    assert headings(case) == [u"摘要", u"一 全光譜吸收簡介", u"二 全光譜吸收材料的分子工程:", u"1. 推拉型分子設計",
                              u"2. 醌式共振結構", u"三 光伏應用與挑戰", u"1. 半導體導帶工程", u"四 結語", u"參考文獻"]
    found = sections(case)
    assert found[u"摘要"]["kind"] == "abstract" and found[u"參考文獻"]["kind"] == "references"
    assert found[u"四 結語"]["level"] == 1


def test_arabic_numbers_inside_chinese_numbered_sections_are_one_level_down(make_case):
    case = zh_manuscript(make_case)
    found = sections(case)
    by_id = dict((s["id"], s) for s in case.index()["sections"])
    first = [s for s in case.index()["sections"] if s["title"] == u"1. 推拉型分子設計"][0]
    again = [s for s in case.index()["sections"] if s["title"] == u"1. 半導體導帶工程"][0]
    assert first["level"] == 2 and by_id[first["parent"]]["title"].startswith(u"二 ")
    assert again["level"] == 2 and by_id[again["parent"]]["title"].startswith(u"三 "), "numbering restarts"
    assert first["num"] == u"二.1" and again["num"] == u"三.1"
    assert found[u"三 光伏應用與挑戰"]["num"] == u"三"


def test_caption_with_chinese_numeral_is_cut_from_the_paragraph_after_it(make_case):
    case = zh_manuscript(make_case)
    caption = case.block(u"圖一 吸光分子材料")
    assert caption["type"] == "caption" and caption["label"] == "Figure 1"
    assert caption["text"] == u"圖一 吸光分子材料的吸收光譜示意圖"
    body = case.block(u"推拉型分子通過給體")
    assert body["type"] == "para" and body["id"] != caption["id"]
    assert case.index()["figures"][0]["label"] == "Figure 1"


def test_reference_entries_of_a_traditional_chinese_paper_are_not_read_as_text(make_case):
    case = zh_manuscript(make_case)
    assert case.block(u"全光譜吸收染料的研究進展")["type"] == "reference"
    assert case.index()["stats"]["reference_blocks"] == 2


def test_heading_set_with_spaces_between_its_characters(make_case):
    pages = [[(54.0, 72.0, 40, [
        ("center", u"钴颗粒尺寸对费托合成性能的影响规律研究"), ("row", u"1 引言"), ("para", BODY_A),
        ("row", u"2 结论"), ("para", BODY_B), ("spaced", u"参考文献"),
        ("flush", u"[1] 王强, 刘洋. 钴基费托合成催化剂研究进展[J]. 化工学报, 2020, 71(1): 1-10."),
        ("flush", u"[2] 李明, 赵磊. 费托合成反应器研究[J]. 化工进展, 2021, 40(2): 11-20.")])]]
    case = prepare(make_case, manuscript, pages)
    block = case.block(u"参 考 文 献")
    assert block["type"] == "heading", "one piece per character is one row, not a table"
    assert sections(case)[u"参 考 文 献"]["kind"] == "references"
    assert case.block(u"钴基费托合成催化剂研究进展")["type"] == "reference"
    assert not [b for b in case.index()["blocks"] if b["type"] == "table"]


# ----------------------------------------------------------------------------- paragraphs across pages

def test_chinese_paragraph_cut_by_a_page_break_is_one_block(make_case):
    chars = 40
    open_part = full(BODY_A, chars)  # three rows, the last one full and without end punctuation
    assert open_part[-1] not in u"。，；、"
    rest = u"其余部分在下一页继续说明这一结论的适用范围，并给出了相应的实验证据。"
    pages = [[(54.0, 72.0, chars, [("center", u"钴颗粒尺寸对费托合成性能的影响规律研究"), ("row", u"1 引言"),
                                   ("para", BODY_B), ("para", open_part)])],
             [(54.0, 72.0, chars, [("flush", rest), ("para", BODY_C), ("row", u"2 结论"), ("para", BODY_D)])]]
    case = prepare(make_case, manuscript, pages)
    block = case.block(u"其余部分在下一页继续")
    assert block["text"] == open_part + rest
    assert block["page"] == 1 and block["page_end"] == 2
    assert case.block(u"推拉型分子通过给体")["id"] != block["id"], "an indented paragraph starts a new block"


def test_page_end_row_with_acronyms_stays_text(make_case):
    chars = 40
    row = (u"EIT 光谱的相位噪声随耦合光失谐变化，将PD 转化后的电信号接入频谱分析仪，在耦合光激光器扫描时测量")
    pages = [[(54.0, 72.0, chars, [("center", u"调制稳频对电磁诱导透明的光谱噪声影响"), ("row", u"1 引言"),
                                   ("para", BODY_A), ("row", u"2 实验装置"), ("para", BODY_B), ("row", row)])],
             [(54.0, 72.0, chars, [("flush", u"稳频输出端与检测输出端的噪声谱，结果表明外调制稳频未引入额外的相位噪声。"),
                                   ("row", u"3 结论"), ("para", BODY_C)])]]
    case = prepare(make_case, manuscript, pages)
    assert headings(case) == [u"1 引言", u"2 实验装置", u"3 结论"]
    assert case.block(u"EIT 光谱")["type"] == "para"


def test_row_that_ends_in_a_superscript_citation_stays_in_its_paragraph(make_case):
    """'也随之出现[18-20]。': the small citation has more characters than the text before it, but less width."""
    chars = 40
    lead = full(BODY_A, chars, rows=2)
    last = [(u"也随之出现", 12.0, 0.0), ("[18-20]", 6.0, 4.0), (u"。", 12.0, 0.0)]
    pages = [[(54.0, 72.0, chars, [("center", u"钴颗粒尺寸对费托合成性能的影响规律研究"), ("row", u"1 引言"),
                                   ("para", lead), ("mixed", last), ("para", BODY_B), ("row", u"2 结论"),
                                   ("para", BODY_C)])]]
    case = prepare(make_case, manuscript, pages)
    block = case.block(u"也随之出现")
    assert block["text"].startswith(lead[:20]), "the last row was not cut off as a block of small type"
    assert block["text"].replace(" ", "").endswith(u"也随之出现[18-20]。")
    assert case.block(BODY_B[:20])["id"] != block["id"]


def test_row_made_taller_by_one_large_sign_keeps_its_place(make_case):
    """A minus sign from a symbol font stretched the box of its row above the row before it."""
    chars = 40
    first = u"结果显示，不同时间发表的论文，其新颖性指标整体上介于两个数值之间，未产生较大波动，但存在"
    second = [(u"轻微时间变化趋势，即发表越早的论文整体的新颖性偏低。组间比较显示（", 12.0, 0.0), (u"×", 26.0, 0.0),
              (u"22.724）", 12.0, 0.0)]
    # the first row of the paragraph is indented, so a row wrongly taken to share its height sorts before it
    pages = [[(54.0, 72.0, chars, [("center", u"钴颗粒尺寸对费托合成性能的影响规律研究"), ("row", u"1 引言"),
                                   ("para", BODY_A), ("mixed", [(first[:chars - 2], 12.0, 0.0)], 24.0),
                                   ("mixed", second), ("flush", u"论文的新颖性存在统计学差异。"), ("row", u"2 结论"),
                                   ("para", BODY_C)])]]
    case = prepare(make_case, manuscript, pages)
    text = case.block(u"轻微时间变化趋势")["text"]
    assert text.index(first[:10]) < text.index(u"轻微时间变化趋势") < text.index(u"22.724") < text.index(u"统计学差异")


def test_one_row_caption_is_cut_from_the_table_rows_under_it(make_case):
    rows = [u"研究领域 样本量 均值 标准差 中位数", u"物理科学 8509 0.561 0.157 0.558", u"生命科学 5101 0.538 0.118 0.544",
            u"健康科学 3511 0.555 0.161 0.557", u"社会科学 2903 0.649 0.264 0.646"]
    pages = [[(54.0, 72.0, 40, [("center", u"不同学科论文新颖性的比较研究及其影响因素"), ("row", u"1 结果"), ("para", BODY_A),
                                ("center", u"表1 不同学科论文新颖性的基本情况")] + [("row", r) for r in rows] +
               [("para", BODY_B), ("row", u"2 结论"), ("para", BODY_C)])]]
    case = prepare(make_case, manuscript, pages)
    caption = case.block(u"表1 不同学科")
    assert caption["type"] == "caption" and caption["text"] == u"表1 不同学科论文新颖性的基本情况"
    table = case.block(u"物理科学 8509")
    assert table["type"] == "table" and len(table["sents"]) == 5, "one citable row per table row"
    assert u"社会科学 2903 0.649" in table["text"] and BODY_B[:10] not in table["text"]
    assert case.block(BODY_B[:20])["type"] == "para"
    assert case.index()["tables"][0]["label"] == "Table 1"


def test_bookmarked_appendix_heading_next_to_table_pieces_stays_a_heading(make_case):
    text = ("The models were trained on a single graphics card and the training time was between two and six "
            "hours depending on the dataset, with the same optimiser settings for every model in this study. ")
    pages = [[("title", "Higher Order Message Passing"), ("h1", "1 Introduction"), ("p", text * 2),
              ("h1", "2 Results"), ("p", text), ("h1", "References"),
              ("p", "[1] Smith J, Lee K. Message passing networks. J. Chem. Phys. 2019, 150, 1-10."),
              ("h1", "A Appendix"), ("h2", "A.1 Tensor shapes"), ("p", text),
              ("small", "m(t) [N_atoms, N_channels] (11)"), ("small", "i,kLM"),
              ("h2", "A.2 Training Details"), ("p", text * 2)]]
    toc = [[1, "1 Introduction", 1], [1, "2 Results", 1], [1, "References", 1], [1, "A Appendix", 1],
           [2, "A.1 Tensor shapes", 1], [2, "A.2 Training Details", 1]]
    case = prepare(make_case, build_pdf, pages, toc=toc)
    assert "A.2 Training Details" in headings(case)
    found = sections(case)
    assert found["A.2 Training Details"]["kind"] == "appendix"
    assert found["A.2 Training Details"]["parent"] == found["A Appendix"]["id"]


# ----------------------------------------------------------------------------- two columns

def test_column_that_starts_lower_under_a_figure_does_not_reorder_the_page(make_case):
    """Page 6 of arXiv 2601.02392: a figure on top of the left column, text from the top on the right."""
    chars = 20
    size = 10.5
    left = [("row", u"图2 掩码率敏感性示意图"), ("para", BODY_A[:70]), ("row", u"4.2 数据效率分析"), ("para", BODY_B),
            ("row", u"5 结论"), ("para", BODY_C)]
    right = [("para", BODY_D), ("row", u"5.1 未来工作"), ("para", BODY_A), ("row", u"参考文献"),
             ("flush", u"[1] 王强, 刘洋. 钴基催化剂[J]. 化工学报, 2020, 71(1): 1-10.")]
    first = [(54.0, 72.0, 46, [("center", u"基于自监督掩码自编码器的冠状动脉钙化去除方法研究"),
                               ("row", u"4 实验"), ("para", BODY_A), ("row", u"4.1 掩码率的影响"), ("para", BODY_B)])]
    pages = [first, [(50.0, 300.0, chars, left), (300.0, 70.0, chars, right)]]
    case = prepare(make_case, manuscript, pages, size=size)
    assert case.index()["documents"][0]["layout"]["two_column_pages"] == [2]
    assert headings(case) == [u"4 实验", u"4.1 掩码率的影响", u"4.2 数据效率分析", u"5 结论", u"5.1 未来工作", u"参考文献"]
    found = sections(case)
    assert found[u"5.1 未来工作"]["parent"] == found[u"5 结论"]["id"]
    by_id = dict((s["id"], s["title"]) for s in case.index()["sections"])
    assert by_id[case.block(BODY_D[:20])["sec"]] == u"5 结论", "the top of the right column follows the left column"


def test_line_across_a_narrow_gutter_is_cut_where_the_right_column_starts():
    def line(x0, x1, words, text=None):
        return {"text": text or " ".join(w[2] for w in words), "x0": x0, "x1": x1, "y0": 100.0, "y1": 110.0,
                "size": 8.0, "words": words}
    column = [line(303.0, 553.0, [[303.0, 420.0, u"右栏的一行"], [423.0, 553.0, u"文字"]]) for _ in range(3)]
    joined = line(62.0, 553.0, [[62.0, 299.0, u"人们提出了重大的硬件改进。"], [303.0, 380.0, u"领域。Steckmann"],
                                [383.0, 553.0, u"开发了基"]])
    title = line(62.0, 553.0, [[62.0, 298.0, "A title that spans"], [301.0, 553.0, "both columns of the page"]])
    out = an_index._cut_at_gutter(column + [joined, title], 300.8)
    texts = [l["text"] for l in out]
    assert u"人们提出了重大的硬件改进。" in texts and u"领域。Steckmann 开发了基" in texts
    assert "A title that spans both columns of the page" in texts, "an ordinary word space is not a gutter"
    cut = [l for l in out if l["text"] == u"领域。Steckmann 开发了基"][0]
    assert cut["x0"] == 303.0 and cut["x1"] == 553.0


# ----------------------------------------------------------------------------- bookmarks

ZH_BODY = [("h1", u"1 引言"), ("p", BODY_A), ("h1", u"2 研究设计"), ("h2", u"2.1 指标设计"), ("p", BODY_B),
           ("h2", u"2.2 团队规模和FWCI 对新颖性的影响"), ("p", BODY_C), ("h1", u"3 结论"), ("p", BODY_D)]
BIG_HEADINGS = dict(CJK_PLAIN_STYLE, h1=(13, "china-ss"), h2=(11.5, "china-ss"), author=(14, "china-ss"))


def test_bookmarks_on_title_and_author_lines_do_not_open_sections(make_case):
    title = u"基于知识非常规重组的学术论文新颖性测度指标研究"
    authors = u"梁国强，孙健，林歌歌，张硕"
    abstract = u"摘要：" + BODY_A
    pages = [[("title", title), ("author", authors), ("small", u"（北京工业大学经济与管理学院，北京，100124）"),
              ("small", abstract), ("small", u"关键词：新颖性；知识重组；团队规模")] + ZH_BODY]
    toc = [[1, title, 1], [2, authors, 1], [2, u"1  引言", 1], [2, u"2  研究设计", 1], [3, u"2.1 指标设计", 1],
           [3, u"2.2 团队规模和FWCI对新颖性的影响", 1], [2, u"3 结论", 1]]
    case = prepare(make_case, build_pdf, pages, style=BIG_HEADINGS, toc=toc)
    assert headings(case) == [u"1 引言", u"2 研究设计", u"2.1 指标设计", u"2.2 团队规模和FWCI 对新颖性的影响", u"3 结论"]
    assert case.index()["documents"][0]["title"] == title
    assert case.block(authors)["type"] == "para"
    assert case.block(u"摘要：")["type"] == "abstract", "the abstract stays in the front matter"
    found = sections(case)
    assert found[u"1 引言"]["level"] == 1 and found[u"2.1 指标设计"]["level"] == 2


def test_sections_hung_under_the_title_bookmark_still_start_at_level_one(make_case):
    """'参考文献' is level 1 by its word; it must not keep the numbered sections one level down."""
    title = u"基于知识非常规重组的学术论文新颖性测度指标研究"
    pages = [[("title", title), ("small", u"摘要：" + BODY_A)] + ZH_BODY +
             [("h1", u"参考文献"), ("small", u"[1] 王强, 刘洋. 新颖性测度研究进展[J]. 情报学报, 2020, 39(1): 1-10."),
              ("h2", u"附录"), ("p", BODY_A)]]
    toc = [[1, title, 1], [2, u"1 引言", 1], [2, u"2 研究设计", 1], [3, u"2.1 指标设计", 1],
           [3, u"2.2 团队规模和FWCI对新颖性的影响", 1], [2, u"3 结论", 1], [3, u"参考文献", 1], [3, u"附录", 1]]
    case = prepare(make_case, build_pdf, pages, style=BIG_HEADINGS, toc=toc)
    found = sections(case)
    assert [found[t]["level"] for t in (u"1 引言", u"2 研究设计", u"2.1 指标设计", u"3 结论")] == [1, 1, 2, 1]
    assert found[u"参考文献"]["level"] == 1 and found[u"参考文献"]["kind"] == "references"
    assert found[u"附录"]["level"] == 1 and found[u"附录"]["kind"] == "appendix" and found[u"附录"]["parent"] is None
    skeleton = [s["title"] for s in an_index.note_sections(case.index())]
    assert skeleton == [u"1 引言", u"2 研究设计", u"3 结论"], "the note skeleton lists the top sections of the body"


def test_bookmark_that_differs_only_in_spaces_still_names_its_heading(make_case):
    key = an_index.toc_key
    assert key(u"2.3 团队规模、参考文献量和FWCI 对论文新颖性的影响") == key(u"2.3 团队规模、参考文献量和FWCI对论文新颖性的影响")
    assert key(u"心脏 CT 中的挑战：物理、硬件与伪影") == key(u"2.1 心脏CT 中的挑战：物理、硬件与伪影")


def test_bookmark_cut_short_and_bookmark_with_other_punctuation():
    long_title = "research on novelty measurement indicator of academic papers based on recombination"
    toc = {an_index.toc_key(long_title[:49]): 2, an_index.toc_key(u"2.4 回归分析：模型与结果"): 3,
           an_index.toc_key("1 Dataset"): 1}
    numbers = {an_index.toc_key(u"2.4 回归分析：模型与结果"): set(["2.4"]), an_index.toc_key("1 Dataset"): set(["1"]),
               an_index.toc_key(long_title[:49]): set([""])}
    level = an_index._toc_level
    assert level(an_index.toc_key(long_title), toc, None, numbers) == 2, "a bookmark cut off after 49 characters"
    assert level(an_index.toc_key(u"2.4 回归分析——模型与结果"), toc, "2.4", numbers) == 3, "same number, same first words"
    assert level(an_index.toc_key("3.2 Dataset"), toc, "3.2", numbers) is None, "another number is another section"
    assert level(an_index.toc_key("Figure labels"), toc, None, numbers) is None


# ----------------------------------------------------------------------------- labels that read like headings

def test_affiliation_line_that_starts_with_a_number_is_not_the_first_section(make_case):
    pages = [[("title", u"调制稳频对电磁诱导透明的光谱噪声影响研究"), ("small", u"侯婧华1，苏楠2，刘瑶2"),
              ("p", u"1 山西大学物理电子工程学院"), ("p", u"2 山西大学光电研究所"), ("small", u"摘要：" + BODY_A),
              ("h1", u"1 引言"), ("p", BODY_B), ("h1", u"2 基本原理"), ("p", BODY_C), ("h1", u"3 结论"), ("p", BODY_D)]]
    case = prepare(make_case, build_pdf, pages, style=CJK_PLAIN_STYLE)
    assert headings(case) == [u"1 引言", u"2 基本原理", u"3 结论"]
    assert case.block(u"山西大学物理电子工程学院")["type"] != "heading"


def test_word_under_a_chart_is_a_label_and_a_bare_word_does_not_close_a_numbered_section(make_case):
    text = ("The conversion rises with the temperature for every catalyst in this study, and the selectivity "
            "to heavy hydrocarbons stays above eighty percent over the whole range that was tested here. ")
    pages = [[("title", "Cobalt Particle Size and Activity"), ("h1", "1 Introduction"), ("p", text * 2),
              ("h1", "2 Experiments"), ("h2", "2.1 Setup"), ("p", text),
              ("p", "Model"), ("cap", "Figure 1: Conversion of the three catalysts as a function of temperature."),
              ("p", text), ("h2", "Analysis"), ("p", text * 2),
              ("h2", "2.2 Results"), ("p", text), ("h1", "3 Conclusion"), ("p", text)]]
    case = prepare(make_case, build_pdf, pages, style=LATIN_STYLE)
    found = headings(case)
    assert "Model" not in found, "a word between a chart and its caption is a label"
    assert found == ["1 Introduction", "2 Experiments", "2.1 Setup", "Analysis", "2.2 Results", "3 Conclusion"]
    secs = sections(case)
    assert secs["Analysis"]["level"] == 3 and secs["Analysis"]["parent"] == secs["2.1 Setup"]["id"]
    assert secs["2.2 Results"]["parent"] == secs["2 Experiments"]["id"], "the bare heading did not close section 2"


# ----------------------------------------------------------------------------- formulas and tables

def piece(text, x0, y0, size=10.5):
    width = sum(size if ord(ch) >= 0x2E80 else size * 0.5 for ch in text)
    return {"text": text, "x0": x0, "x1": x0 + width, "y0": y0, "y1": y0 + size, "size": size, "bold": False}


def test_paragraph_with_inline_formula_pieces_is_not_a_table():
    rows = [piece(u"考虑如图所示的阶梯型三能级系统。基态和中间态的能级间隔表示为", 70, 100), piece("ab", 450, 104, 6),
            piece(u"，中", 460, 100), piece(u"间态和里德堡态的能级间隔表示为", 70, 120), piece("bc", 400, 124, 6),
            piece(u"；探测光", 410, 120), piece("v", 470, 120), piece(u"作用于", 480, 120), piece("p", 70, 144, 6),
            piece("=", 80, 140), piece("ab", 90, 144, 6), piece(u"；双光子失谐表示为零时系统处于共振状态。", 110, 140)]
    assert not an_index._looks_like_table({"lines": rows}, 10.5)
    cells = [piece(t, 70 + 90 * (n % 4), 100 + 14 * (n // 4)) for n, t in enumerate(
        [u"催化剂", u"粒径", u"转化率", u"选择性", "Co-6", "6.1", "74.2", "79.5", "Co-9", "9.3", "87.5", "81.2",
         "Co-14", "14.2", "66.8", "83.0"])]
    assert an_index._looks_like_table({"lines": cells}, 10.5)


def test_formula_that_arrives_glyph_by_glyph_is_an_equation_not_a_table():
    glyphs = ["S", "( , )", "z", "=", "e", u"−", "i t", "X", "( ,0)", "z", "dt", "(13)"]
    lines = [piece(g, 100 + 22 * n, 200) for n, g in enumerate(glyphs)]
    assert an_index._looks_like_equation(lines)
    cells = [piece(g, 100 + 40 * n, 200) for n, g in enumerate(["A", "B", "C", "+", u"−", "+", "Yes", "No"])]
    assert not an_index._looks_like_equation(cells), "letters and signs in table cells, no brackets"


# ----------------------------------------------------------------------------- text that cannot be decoded

MOJIBAKE = (u"Ⴟ Dense-Unetဃ઒ሱщ઒ఖႨႿႵཋ CT֥ ᄯ႕č CTA߶ Ӂളᄑሑເ႕č blooming artifactsస༮ bෙಖཞ Dense-Unetຩ઎ "
            u"čDCNN૫ᅚགྷԛਔమ ᆃᄝ၄࿐ਵ ༎ಌb൳ 3Dᄉဃ઒ሱщ઒ఖč MAEࣉ đ໡ૌิԛਔ Dense-MAEุ෍ ")


def test_letters_from_many_unrelated_scripts_show_a_wrong_character_map():
    share, scripts = an_extract.odd_script_share(MOJIBAKE)
    assert scripts >= 5 and share >= 0.1
    for clean in (u"钴基催化剂在240 ℃下转化率达到87.5%，α-Al2O3 载体，Δ = 3.2 eV，Иванов и др.",
                  "The best catalyst reached a conversion of 87.5% (Smith et al.).",
                  u"هذه دراسة عن المحفزات المعدنية في تفاعلات الهدرجة"):
        share, scripts = an_extract.odd_script_share(clean)
        assert scripts < 5, clean


def garbled_backend(path, budget, password, start=0):
    lines = [an_extract._line(MOJIBAKE[n:n + 40]) for n in range(0, len(MOJIBAKE) - 40, 20)] * 4
    pages = [{"page": n, "width": None, "height": None, "lines": [dict(l) for l in lines], "images": 0, "ocr": False}
             for n in (1, 2)]
    return {"extractor": "pypdf test", "pages": pages, "page_count": 2, "pending": [],
            "meta": {"title": None, "author": None, "toc": []}, "info": {"encrypted": False}, "geometry": False}


def test_pdf_whose_text_cannot_be_decoded_is_reported_not_read(make_case, monkeypatch):
    fitz_or_skip()
    monkeypatch.setattr(an_extract, "backend_available", lambda name: name == "pypdf")
    monkeypatch.setitem(an_extract._PDF_FUNCS, "pypdf", garbled_backend)
    monkeypatch.setattr(an_extract, "ocr_tools", lambda: {"available": False, "languages": [], "render": None,
                                                          "tesseract": None, "pdftoppm": None})
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), [[("title", "A Paper"), ("p", "Some text. " * 30)]])
    code, out = case.run("prepare")
    assert code == 0
    assert "garbled_text" in out
    result = case.result()
    assert result["status_detail"]["parse"]["state"] == "failed" and result["status_detail"]["parse"]["reason"] == "garbled_text"
    assert result["evidence"] == [], "nothing is quoted from text that is not the paper's"
    assert result["status_detail"]["human_takeover"]


def test_readable_extractor_is_preferred_to_one_that_returns_more_garbled_text(make_case, monkeypatch):
    fitz_or_skip()
    real = an_extract.backend_available
    monkeypatch.setattr(an_extract, "PDF_BACKENDS", ["pypdf", "pymupdf"])
    monkeypatch.setattr(an_extract, "backend_available", lambda name: name == "pypdf" or real(name))
    monkeypatch.setitem(an_extract._PDF_FUNCS, "pypdf", garbled_backend)
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"),
              [[("title", "A Study of Cobalt Catalysts"), ("h1", "1 Introduction"),
                ("p", "The best catalyst in this study reached a conversion of 87.5% at the highest temperature. " * 3)]])
    code, out = case.run("prepare")
    assert code == 0 and "parse=ok" in out, out
    assert "pymupdf" in case.index()["documents"][0]["extractor"]
    assert case.block("87.5%")["type"] == "para"


def test_ocr_text_loses_the_spaces_between_chinese_characters():
    assert an_extract.squeeze_cjk_spaces(u"基 于 Dense-Unet 的 自 监 督 掩 码") == u"基于 Dense-Unet 的自监督掩码"
    assert an_extract.squeeze_cjk_spaces(u"转 化 率 为 87.5% ， 选 择 性 81.2%") == u"转化率为 87.5%，选择性 81.2%"
    assert an_extract.squeeze_cjk_spaces("plain English text") == "plain English text"


# ----------------------------------------------------------------------------- pdftotext

BBOX_XML = u"""<doc><page width="612.000000" height="792.000000"><flow><block xMin="100" yMin="100" xMax="300" yMax="112">
<line xMin="100.0" yMin="100.0" xMax="190.0" yMax="112.0"><word xMin="100.0" yMin="100.0" xMax="108.5" yMax="112.0">R</word>
<word xMin="108.9" yMin="102.4" xMax="190.0" yMax="112.0">EFERENCES</word></line>
<line xMin="100.0" yMin="130.0" xMax="300.0" yMax="142.0"><word xMin="100.0" yMin="130.0" xMax="108.5" yMax="142.0">A</word>
<word xMin="112.0" yMin="130.0" xMax="160.0" yMax="142.0">PROOF</word>
<word xMin="164.0" yMin="130.0" xMax="300.0" yMax="142.0">OF THEOREM</word></line>
</block></flow></page></doc>"""


def test_small_capitals_from_pdftotext_are_joined_into_words(monkeypatch, tmp_path):
    monkeypatch.setattr(an_extract, "which", lambda exe: "pdftotext")
    monkeypatch.setattr(an_extract, "_run", lambda cmd, timeout=20, stdin=None: (0, BBOX_XML.encode("utf-8"), ""))

    class Budget(object):
        def left(self):
            return 60

    result = an_extract._pdf_pdftotext(str(tmp_path / "x.pdf"), Budget(), None)
    texts = [l["text"] for l in result["pages"][0]["lines"]]
    assert texts == ["REFERENCES", "A PROOF OF THEOREM"], "a one-letter word of full height stays a word"
    assert classify_heading_text(texts[0])[2] == "strong"


# ----------------------------------------------------------------------------- document title

def test_title_comes_from_the_page_and_metadata_is_only_a_cross_check():
    usable = an_index._usable_meta_title
    for junk in ("Microsoft Word - final_v3.docx", "untitled", " ", "paper.pdf", "Document1", u"未命名", "1234"):
        assert usable(junk) is None, junk
    assert usable("Attention Is All You Need") == "Attention Is All You Need"
    choose = an_index._choose_title
    page = u"基于Dense-Unet 的自监督掩码自编码器用于冠状动脉钙化去除"
    assert choose(page, "Self-Supervised Masked Autoencoders for Calcium Removal", page + u" 陈默 摘要") == page
    banner = "Chemical Engineering Journal"
    real = "Cobalt particle size effects in Fischer-Tropsch synthesis"
    assert choose(banner, real, banner + " " + real + " J. Smith") == real, "the page shows the metadata title"
    assert choose(None, real, "") == real and choose(page, None, "") == page
    assert choose("Attention Is All You Need", "Attention is All you Need - arXiv", "") == "Attention Is All You Need"


def test_metadata_title_in_another_language_does_not_replace_the_page_title(make_case):
    fitz = fitz_or_skip()
    title = u"钴颗粒尺寸对费托合成性能的影响规律研究"
    case = make_case(paper=None)
    path = os.path.join(case.input, "paper.pdf")
    build_pdf(path, [[("title", title), ("h1", u"1 引言"), ("p", BODY_A), ("h1", u"2 结论"), ("p", BODY_B)]],
              style=dict(CJK_PLAIN_STYLE, h1=(13, "china-ss")))
    doc = fitz.open(path)
    doc.set_metadata({"title": "Effect of Cobalt Particle Size on Fischer-Tropsch Synthesis"})
    doc.saveIncr()
    doc.close()
    assert case.run("prepare")[0] == 0
    assert case.index()["documents"][0]["title"] == title


@pytest.mark.parametrize("name", ["一、引言", "（二）数据来源", "第三章 实验方法", "2.1 催化剂制备"])
def test_section_numbers_of_all_numbering_styles(name):
    number = an_index.section_number(name)
    assert number == {"一、引言": u"一", "（二）数据来源": u"（二）", "第三章 实验方法": None, "2.1 催化剂制备": "2.1"}[name]
