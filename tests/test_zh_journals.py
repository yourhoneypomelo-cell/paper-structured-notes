# -*- coding: utf-8 -*-
"""R3, R4, R10: what the pages of mainland Chinese journals do to the index (T18).

The contest statement lists papers that are not in Chinese as a special case, so Chinese papers are
the normal one. Fifteen open-access papers of five journals (tools/zh_corpus.json) showed defects that
no English corpus shows. Each test redraws the page where one of them was seen, with the positions and
sizes the page has; the papers themselves are not in the repository. What was measured on the papers
is in docs/reports/multimodal-review.md, section 'Chinese journals'.
"""
from __future__ import annotations

import pytest

from conftest import fitz_or_skip

import an_extract
import an_formats
import an_index

ZH = (u"催化剂的活性组分在载体表面高度分散并且与载体之间存在较强的相互作用因而在反应条件下保持了稳定的"
      u"晶相结构和较大的比表面积同时孔道结构有利于反应物分子的扩散和产物分子的脱附从而提高了目标产物的"
      u"选择性并抑制了积碳的生成这一结果与文献报道的规律一致也说明制备方法对催化性能具有决定性的影响")
EN = ("the catalyst keeps a stable crystal phase and a large surface area under the reaction conditions and its "
      "pore structure favours the diffusion of the reactants and the desorption of the products which raises the "
      "selectivity to the target product and suppresses the formation of coke in agreement with earlier reports ")


def index_of(pages, width=595.0, height=842.0, toc=None, extractor="lines"):
    """The index of a paper given as line pieces: (text, x0, y0, x1, size[, bold[, size of the largest glyphs]]) per page."""
    doc_pages = []
    for number, lines in enumerate(pages, 1):
        doc_pages.append({"page": number, "width": width, "height": height, "images": 0, "ocr": False, "lines": [
            {"text": l[0], "x0": l[1], "y0": l[2], "x1": l[3], "y1": l[2] + l[4] * 1.14, "size": l[4],
             "smax": l[6] if len(l) > 6 else l[4], "bold": bool(l[5]) if len(l) > 5 else False, "blk": -1} for l in lines]})
    doc = {"file": "paper.pdf", "kind": "pdf", "extractor": extractor, "sha256": "0" * 64, "bytes": 1,
           "pages": doc_pages, "units": None, "page_count": len(doc_pages), "paged": True, "geometry": True,
           "bold_info": True, "meta": {"title": None, "author": None, "toc": toc or []}, "diag": {}}
    return an_index.build_index([doc])


def zh_rows(x0, x1, y, rows, size=10.5, step=16.0, first=None, last=None, start=0):
    """Rows of Chinese running text that fill a column; `first` opens it and `last` is its closing row."""
    per_row = int((x1 - x0) / size)
    out = []
    for i in range(rows):
        at = (start + i * per_row) % (len(ZH) - per_row)
        text = ZH[at:at + per_row]
        if i == 0 and first:
            text = first
        closing = i == rows - 1 and last is not None
        if closing:
            text = last
        assert len(text) <= per_row + 1, "the row %r does not fit a column of %d characters" % (text, per_row)
        # a full row ends at the edge of the column; a shorter one ends where its characters end
        out.append((text, x0, y + i * step, x1 if len(text) >= per_row else x0 + size * len(text), size))
    return out


def en_rows(x0, x1, y, rows, size=8.0, step=10.0, start=0):
    per_row = int((x1 - x0) / (0.46 * size))
    out = []
    for i in range(rows):
        at = (start + i * per_row) % (len(EN) - per_row)
        out.append((EN[at:at + per_row].strip(), x0, y + i * step, x1, size))
    return out


def two_columns(y, rows, left_first=None, right_first=None, left_last=None, right_last=None, size=10.5):
    """A stretch set in the two columns of a Chinese journal page: 56-287 and 308-539."""
    return (zh_rows(56.0, 287.0, y, rows, size, first=left_first, last=left_last)
            + zh_rows(308.0, 539.0, y, rows, size, first=right_first, last=right_last, start=7))


def block_with(index, needle, btype=None):
    for block in index["blocks"]:
        if needle in block["text"] and (btype is None or block["type"] == btype):
            return block
    raise AssertionError("no block contains %r" % needle)


def texts(index, btype):
    return [b["text"] for b in index["blocks"] if b["type"] == btype]


# ----------------------------------------------------------------------------- the size of the body text

def test_body_size_is_the_size_that_takes_the_most_room_not_the_most_characters():
    """物理学报 75(22), 10.7498/aps.75.20260683: ten pages of 10.5 pt Chinese text, then two pages of
    references and an English abstract in 8 pt Latin type. A row of Latin type holds three times the
    characters of a row of Chinese, so by characters the body came out as 8 pt, and a paragraph that
    a figure had cut after three rows was 'larger than the body': a heading."""
    one = [(u"高温超导电子束离子阱的研制", 56.0, 60.0, 400.0, 18.0),
           (u"1 引 言", 56.0, 100.0, 110.0, 14.0)]
    one += two_columns(130.0, 40)
    two = two_columns(60.0, 12)
    two += [(u"电子枪以单晶作为阴极材料该材料兼具高热稳定性", 56.0, 272.0, 287.0, 10.5),
            (u"低功函数和高亮度等特点是目前常用的热阴极之一", 56.0, 288.0, 287.0, 10.5),
            (u"其发射面经过抛光处理后能够获得均匀的电子束流", 56.0, 304.0, 287.0, 10.5)]
    two += [(u"参考文献", 56.0, 360.0, 100.0, 11.0, True)]
    two += en_rows(56.0, 287.0, 380.0, 44) + en_rows(308.0, 539.0, 60.0, 76)
    three = en_rows(56.0, 287.0, 60.0, 76) + en_rows(308.0, 539.0, 60.0, 76)
    body = two_columns(60.0, 46)
    index = index_of([one, body, body, two, three])
    assert index["documents"][0]["layout"]["body_font_size"] == 10.5
    assert not any(u"电子枪以单晶" in text for text in texts(index, "heading")), texts(index, "heading")


# ----------------------------------------------------------------------------- two columns

def figure_page(with_caption=True):
    """化工学报 10.11949/0438-1157.20251084 p.6: a figure and its two captions across the page, then seven
    rows in two columns."""
    lines = []
    if with_caption:
        lines += [(u"图5 透射电镜图像以及光催化产氢性能图和核壳光催化剂的稳定性测试与循环产氢测试结果的比较", 66.0, 536.0, 546.0, 8.8),
                  (u"和产氢反应机制示意图", 250.0, 551.0, 345.0, 8.8)]
        lines += [("Fig.5 Transmission electron microscope images of the catalysts, the photocatalytic hydrogen evolution rate of the", 66.0, 566.0, 546.0, 8.8),
                  ("catalysts, uninterrupted stability tests of the core and shell photocatalysts, recycling hydrogen generation tests and", 70.0, 580.0, 542.0, 8.8),
                  ("the reaction mechanism for photocatalytic hydrogen evolution on the heterojunction", 148.0, 594.0, 457.0, 8.8)]
    lines += zh_rows(65.0, 296.0, 628.0, 8, first=u"倍，在多次循环后产氢量仅下降约百分之八而对照", last=u"的方向。")
    lines += zh_rows(317.0, 547.0, 628.0, 8, first=u"该团队通过化学气相沉积与水热法原位耦合借助纳", start=9)
    return lines


def journal_page(y=79.0, rows=44):
    return zh_rows(65.0, 296.0, y, rows) + zh_rows(317.0, 547.0, y, rows, start=5)


def test_two_columns_under_a_figure_set_across_the_page_are_read_one_after_the_other():
    index = index_of([journal_page(), figure_page(), journal_page()], width=612.0, height=825.0)
    assert 2 in index["documents"][0]["layout"]["two_column_pages"]
    left = block_with(index, u"在多次循环后产氢量仅下降")
    assert left["text"].endswith(u"的方向。"), left["text"][-30:]
    assert u"该团队通过化学气相沉积" not in left["text"], "the right column was read into the left one"
    caption = block_with(index, u"图5 透射电镜图像", "caption")
    assert u"产氢反应机制示意图" in caption["text"]


def test_page_takes_the_gutter_of_the_document_when_its_own_stands_beside_it():
    """化工学报 10.11949/0438-1157.20251392 p.9: a figure across the page whose labels reach over the gutter,
    under it the last paragraph of the paper in the left column and the reference list in the right
    one, its numbers hanging in the gutter. The numbers are short and the labels cross the gutter, so
    the page found a gutter of its own to the right of the numbers, and '[3]', '[4]' were read into
    the paragraph as if it cited them."""
    page = [("Current density (mA cm-2) and power density of the cell", 180.0, 100.0 + 22.0 * i, 328.0, 7.0) for i in range(12)]
    page += [(u"图11 两种膜的燃料电池性能、电解水性能和相关性能的对比图以及在不同背压条件下测得的极化曲线和功率密度", 66.0, 380.0, 546.0, 8.8),
             ("Fig. 11 Fuel cell performance, water electrolysis performance and comparative performance diagram of the membranes", 66.0, 394.0, 546.0, 8.8)]
    page += zh_rows(65.0, 296.0, 435.0, 14, first=u"呈现更优异的性能特征：一方面其离子电导率大幅", last=u"膜提供了一种有效策略。")
    y = 435.0
    for number in range(3, 12):
        page.append(("[%d]" % number, 316.7, y, 325.1, 7.8))
        page += en_rows(336.6, 549.0, y, 3, 7.8, 12.2, start=number)
        y += 36.6
    index = index_of([journal_page(), page, journal_page()], width=612.0, height=825.0)
    last = block_with(index, u"呈现更优异的性能特征")
    assert "[" not in last["text"], last["text"]
    assert last["text"].endswith(u"膜提供了一种有效策略。")


def test_heading_beside_text_of_the_other_column_stays_a_heading():
    """工程科学学报 10.13374/j.issn2095-9389.2026.04.04.001 p.5: a flow chart stands over the gutter and little
    text in the left column, so the page found a gutter of its own inside that column, and the
    heading '3 ...' of the left column was read as one line with the row beside it."""
    page = [("Calculate the information entropy value of every index and its objective weight", 249.0, 90.0 + 26.0 * i, 425.0, 8.0)
            for i in range(12)]
    page += [("Fig. 1 Flow chart of the evaluation method", 255.0, 410.0, 420.0, 9.0)]
    page += zh_rows(302.0, 532.0, 440.0, 20, start=3)
    page += zh_rows(48.0, 285.0, 660.0, 2, last=u"为第个指标的综合权重。")
    page += [(u"3 基于综合赋权的多维联系云模型的构建", 48.0, 696.0, 273.0, 12.0, True)]
    page += zh_rows(48.0, 285.0, 716.0, 3, start=11)
    first = [(u"1 岩体可爆性评价指标体系", 48.0, 60.0, 200.0, 12.0, True)]
    first += zh_rows(48.0, 285.0, 80.0, 20, last=u"具有决定性的影响。")
    first += [(u"2 综合权重计算方法", 48.0, 404.0, 170.0, 12.0, True)]
    first += zh_rows(48.0, 285.0, 424.0, 22) + zh_rows(302.0, 532.0, 80.0, 44, start=5)
    plain = zh_rows(48.0, 285.0, 80.0, 44) + zh_rows(302.0, 532.0, 80.0, 44, start=5)
    index = index_of([first, page, plain], width=592.0, height=842.0)
    assert u"3 基于综合赋权的多维联系云模型的构建" in texts(index, "heading"), texts(index, "heading")


def test_caption_that_arrives_in_pieces_across_the_gutter_is_one_line():
    """化工学报 10.11949/0438-1157.20251084 p.6: the extractor hands over the first row of a caption in four
    pieces, cut where the typeface changes; the pieces overlap by a few points. Tagged one by one, two
    went to the left column, under the text that stands above the figure, one was full-width and one
    went to the right column."""
    page = zh_rows(65.0, 296.0, 79.0, 5, last=u"具有决定性的影响。") + zh_rows(317.0, 547.0, 79.0, 5, start=3, last=u"与文献报道的规律一致。")
    page += [(u"图5 透射电镜（TEM）图像：", 65.6, 336.6, 178.6, 8.8), (u"（a）CoSx；", 171.1, 336.6, 212.2, 8.8),
             (u"（b）CoSx@In2S3和（c）CoSx@Vs-In2S3；", 204.7, 336.6, 345.1, 8.8),
             (u"（d）光催化产氢性能图；核壳光催化剂的", 337.6, 336.6, 546.7, 8.8),
             (u"（e）稳定性测试和循环产氢测试结果示意图", 183.9, 351.0, 418.0, 8.8)]
    page += zh_rows(65.0, 296.0, 390.0, 26) + zh_rows(317.0, 547.0, 390.0, 26, start=9)
    index = index_of([journal_page(), page, journal_page()], width=612.0, height=825.0)
    caption = block_with(index, u"图5 透射电镜", "caption")
    assert u"（a）CoSx；（b）CoSx@In2S3和（c）CoSx@Vs-In2S3；（d）光催化产氢性能图" in caption["text"].replace(" ", ""), caption["text"]


def test_abstract_label_set_with_a_space_between_its_characters_stays_with_the_abstract():
    """北京化工大学学报 53(5), 10.13543/j.bhxbzr.2026.05.012 p.1: '摘' is a piece of its own to the left of
    '要：...', and the row of authors above it arrives as a left and a right half. With pieces on both
    sides of the gutter above the abstract, '摘' was read with the left ones, far from '要'."""
    page = [(u"基于人工势场的无人机三维路径规划", 129.0, 156.0, 465.0, 22.0),
            (u"蒋博伟 邢长达", 150.0, 199.0, 250.0, 12.0), (u"徐军 李新", 345.0, 199.0, 440.0, 12.0),
            (u"摘", 77.5, 247.0, 86.5, 9.0),
            (u"要：为了解决传统人工势场法在无人机路径规划中存在局部极小值陷阱和目标不可达的问题提出", 98.0, 247.0, 517.0, 9.0),
            (u"一种分阶段人工势场策略首先选择传统人工势场引导同时融合模拟退火算法的全局寻优特性克服局部极", 77.5, 261.0, 517.0, 9.0),
            (u"小值实验结果表明所提方法能够规划出一条相对平滑且安全的路径。", 77.5, 275.0, 360.0, 9.0),
            (u"引 言", 56.0, 383.0, 98.0, 13.7)]
    page += two_columns(409.0, 20)
    index = index_of([page, zh_rows(56.0, 287.0, 79.0, 44) + zh_rows(308.0, 539.0, 79.0, 44, start=5)], height=808.0)
    abstract = block_with(index, u"为了解决传统人工势场法")
    assert abstract["type"] == "abstract", abstract["type"]
    assert abstract["text"].startswith(u"摘 要："), abstract["text"][:12]


# ----------------------------------------------------------------------------- headings

def test_heading_face_of_founder_typesetting_counts_as_bold():
    """Founder FX names its faces by initials. FZHTK and FZHTJW are 黑体, the face of headings."""
    assert an_extract.is_bold_font("ABCDEF+FZHTK--GBK1-0")
    assert an_extract.is_bold_font("FZHTJW--GB1-0")
    assert not an_extract.is_bold_font("FZSSK--GBK1-0")
    assert not an_extract.is_bold_font("FZKTK--GBK1-0")
    assert not an_extract.is_bold_font("FZFSK--GBK1-0")


def test_reference_heading_with_a_colon_opens_the_reference_list():
    """北京化工大学学报 prints '参考文献：'. Read as a label, the references stayed in the last section."""
    assert an_formats.classify_heading_text(u"参考文献：") is not None
    assert an_formats.classify_heading_text("References:") is not None
    assert an_formats.classify_heading_text(u"关键词：") is None
    page = [(u"3 结论", 56.0, 60.0, 100.0, 13.7, True)] + zh_rows(56.0, 287.0, 84.0, 6, last=u"具有决定性的影响。")
    page += [(u"参考文献：", 56.0, 200.0, 109.0, 10.5, True),
             (u"［1］ PETERSON L, GOSEA I V, BENNER P. Digital twins in process engineering[J].", 56.0, 220.0, 287.0, 9.0),
             (u"Chemical Engineering Journal, 2025, 500: 1-12.", 76.0, 234.0, 250.0, 9.0),
             (u"［2］ 王强. 精馏塔简捷模型研究进展[J]. 化工学报, 2020, 71(1): 1-10.", 56.0, 248.0, 287.0, 9.0)]
    index = index_of([page])
    assert [s["title"].rstrip(u"：") for s in index["sections"] if s["kind"] == "references"] == [u"参考文献"]
    assert any(u"PETERSON" in text for text in texts(index, "reference"))


def test_sentence_about_a_section_is_not_a_chapter_heading():
    assert an_formats.classify_heading_text(u"第2节融合模拟退火的人工势场算法虽然能够帮助无人机逃脱局部极小值，但是在") is None
    assert an_formats.classify_heading_text(u"第二章 实验部分") == (1, None, "strong")


def test_tick_label_and_legend_title_of_a_chart_are_not_a_numbered_heading():
    """arXiv:2203.02155 p.54: '4' at the left of a chart and 'Model' 300 pt to its right share a row."""
    page = [("1 Introduction", 72.0, 60.0, 180.0, 12.0, True)]
    page += [(EN[:95], 72.0, 80.0 + 12.0 * i, 523.0, 10.0) for i in range(6)]
    page += [("2 Related work", 72.0, 160.0, 180.0, 12.0, True)]
    page += [(EN[10:105], 72.0, 180.0 + 12.0 * i, 523.0, 10.0) for i in range(6)]
    page += [("3 Method", 72.0, 262.0, 150.0, 12.0, True)]
    page += [(EN[20:115], 72.0, 282.0 + 12.0 * i, 523.0, 10.0) for i in range(6)]
    page += [("4", 128.0, 400.0, 134.0, 11.5), ("Model", 430.0, 400.0, 457.0, 11.5)]
    page += [(EN[30:125], 72.0, 430.0 + 12.0 * i, 523.0, 10.0) for i in range(6)]
    index = index_of([page])
    assert "4 Model" not in texts(index, "heading"), texts(index, "heading")


def test_appendix_label_in_type_smaller_than_the_body_is_a_heading():
    """arXiv:2512.18979 p.10: '附录A' above a table, in the 9 pt of the appendix; the body is 10 pt."""
    page = [(u"1 引言", 72.0, 60.0, 120.0, 12.0, True)]
    page += [(ZH[i:i + 44], 72.0, 84.0 + 15.0 * i, 523.0, 10.0) for i in range(30)]
    page += [(u"附录A", 74.0, 560.0, 102.0, 9.0),
             (u"表1 三组论文的多样性分布", 250.0, 576.0, 365.0, 9.0)]
    page += [(u"组别 %d" % i, 100.0, 592.0 + 12.0 * i, 140.0, 9.0) for i in range(4)]
    page += [(u"0.%d1" % i, 300.0, 592.0 + 12.0 * i, 330.0, 9.0) for i in range(4)]
    page += [(u"0.%d7" % i, 420.0, 592.0 + 12.0 * i, 450.0, 9.0) for i in range(4)]
    index = index_of([page])
    assert u"附录A" in texts(index, "heading"), texts(index, "heading")


# ----------------------------------------------------------------------------- what the extractor adds

def founder_page(decimal, heading):
    page = [(heading, 56.0, 60.0, 150.0, 10.5, True)]
    page += zh_rows(56.0, 287.0, 80.0, 6, last=u"碳足迹总量为" + decimal + u" kg。")
    page += [(u"如表3 所示，碳排放总量为85" + decimal[2:] + u" kg，又可降低成本约2" + decimal[2:] + u"元。", 56.0, 180.0, 287.0, 10.5)]
    page += zh_rows(56.0, 287.0, 196.0, 5, last=u"粒径为3" + decimal[2:] + u" nm，孔径为7" + decimal[2:] + u" nm。")
    return page


def test_spaces_the_extractor_reads_into_decimals_and_section_numbers_are_closed_up():
    """北京化工大学学报 53(5), 10.13543/j.bhxbzr.2026.05.002: Founder typesetting sets the full stop of a number
    with room after it; the text layer reads '48. 8 kg' and '1. 1 橡胶改性剂'. A note that says 48.8 must
    find 48.8 in the paper, and '1. 1' is section 1.1, not item 1 of a list."""
    index = index_of([[(u"1 改性剂的种类及其影响", 56.0, 30.0, 200.0, 13.7, True)] + founder_page(u"48. 8", u"1. 1 橡胶改性剂")])
    assert u"1.1 橡胶改性剂" in texts(index, "heading"), texts(index, "heading")
    body = " ".join(texts(index, "para"))
    assert u"48.8 kg" in body and u"85.8 kg" in body and ". 8" not in body
    assert index["documents"][0]["layout"].get("decimals_closed_up")


def test_full_stop_before_a_number_is_left_alone_where_decimals_are_written_as_usual():
    """物理学报 ends its Chinese sentences with '.': '... 如图5 所示. 3 种模态 ...' is a sentence end."""
    page = [(u"1 引 言", 56.0, 60.0, 110.0, 14.0, True)]
    page += [(u"功函数约为2.69 eV, 束流强度为1.25 mA, 束斑直径为0.35 mm, 能量为4.75 keV.", 56.0, 84.0, 539.0, 10.5),
             (u"原理如图5 所示. 3 种模态同时受到约束, 相对偏差小于0.5%, 分辨率为0.02 nm.", 56.0, 100.0, 539.0, 10.5),
             (u"测量的不确定度为0.003 nm. 2 个系统给出一致的结果. 5 次测量的平均值为1.2 nm.", 56.0, 116.0, 539.0, 10.5)]
    index = index_of([page])
    body = " ".join(texts(index, "para"))
    assert u"所示. 3 种模态" in body and u"0.003 nm. 2 个系统" in body
    assert "decimals_closed_up" not in index["documents"][0]["layout"]


def test_spaces_around_chinese_punctuation_are_not_part_of_the_text():
    """北京化工大学学报 53(5), the citation line on p.1: '（simulated annealing， SA）', '2026， 53 （5） ： 117−125'.
    The page shows no space after the comma or before the colon."""
    page = [(u"1 引 言", 56.0, 60.0, 110.0, 14.0, True),
            (u"模拟退火算法（ simulated annealing， SA ）最早由文献［13］提出， 2026， 53（5） ： 117−125。", 56.0, 84.0, 539.0, 10.5)]
    index = index_of([page])
    assert u"模拟退火算法（simulated annealing，SA）最早由文献［13］提出，2026，53（5）：117−125。" in " ".join(texts(index, "para"))
    english = an_index._FW_GAP.sub("", u"the \u201cinstruction-tuned\u201d models (see \u2018Methods\u2019) work")
    assert english == u"the \u201cinstruction-tuned\u201d models (see \u2018Methods\u2019) work", "quotation marks of English text keep their spaces"


def test_space_after_a_bracket_stays_where_it_is_all_that_is_left_of_a_lost_mark():
    """arXiv:2512.24678: the text layer lost most of its commas and full stops; '（density of states） 此外'
    has a space where the page has a comma, and long sentences are cut into citable pieces at such spaces."""
    page = [(u"一 全光譜吸收簡介", 72.0, 60.0, 200.0, 12.0, True)]
    page += [(u"有效態密度（density of states） 此外用以下方程式也可求得開路電壓的數值", 72.0, 84.0, 523.0, 10.5),
             (u"電荷轉移態（charge-transfer state） 因此無法達到太陽能電池需要的電荷分離", 72.0, 100.0, 523.0, 10.5)]
    page += [(u"雙光子吸收（two-photon absorption）所需的分子特性與比爾定律（Beer-Lambert Law）來表示的吸光度", 72.0, 116.0 + 16.0 * i, 523.0, 10.5)
             for i in range(6)]
    index = index_of([page])
    body = " ".join(texts(index, "para"))
    assert u"（density of states） 此外" in body and u"（charge-transfer state） 因此" in body


# ----------------------------------------------------------------------------- sentences that end in '.'

def test_chinese_sentences_that_end_in_a_latin_full_stop_are_split_and_not_reported_as_unpunctuated():
    """物理学报 and 工程科学学报 end a Chinese sentence with '.', as journals of physics and mathematics do.
    The check for a text layer that lost its punctuation counted only '。' and warned about every such
    paper; a sentence end with no space after it was not a sentence end."""
    text = u"装置采用共轭光学系统实现高精度波长定标. 系统以标准灯为光源.原理如图6所示. 3 种模态均受约束."
    spans = an_index.split_sentences(text)
    assert [text[a:b] for a, b in spans] == [u"装置采用共轭光学系统实现高精度波长定标.", u"系统以标准灯为光源.",
                                              u"原理如图6所示.", u"3 种模态均受约束."]
    sentence = (ZH[:38] + u". ")
    page = [(u"1 引 言", 56.0, 60.0, 110.0, 14.0, True)]
    page += [(sentence + ZH[40:44], 56.0, 84.0 + 16.0 * i, 539.0, 10.5) for i in range(44)]
    index = index_of([page, page])
    diag = index["documents"][0]["diag"]
    assert not any("full stop" in w for w in diag.get("warnings") or []), diag
    assert "punctuation_unreliable" not in index["documents"][0]["layout"]


# ----------------------------------------------------------------------------- captions in two languages

def test_caption_printed_in_chinese_and_in_english_is_one_block():
    """Every figure and table of a mainland journal has its caption twice. As two blocks, 15 papers had
    202 figures and tables too many."""
    page = [(u"1 实验", 56.0, 60.0, 100.0, 13.7, True)] + two_columns(84.0, 10)
    page += [(u"图1 引力场示意图", 398.0, 260.0, 470.0, 9.0), ("Fig. 1 Gravitational field", 376.0, 274.0, 480.0, 9.0),
             (u"表1 三种催化剂的织构性质", 100.0, 262.0, 230.0, 9.0), ("Table 1 Textural properties of the catalysts", 80.0, 276.0, 262.0, 9.0)]
    page += [(u"样品%d" % i, 70.0, 292.0 + 12.0 * i, 100.0, 9.0) for i in range(4)]
    page += [(u"12%d.5" % i, 150.0, 292.0 + 12.0 * i, 180.0, 9.0) for i in range(4)]
    page += [(u"0.3%d" % i, 230.0, 292.0 + 12.0 * i, 255.0, 9.0) for i in range(4)]
    page += two_columns(360.0, 10)
    index = index_of([page, zh_rows(56.0, 287.0, 79.0, 44) + zh_rows(308.0, 539.0, 79.0, 44, start=5)])
    figure = [b for b in index["blocks"] if b["type"] == "caption" and b.get("label") == "Figure 1"]
    table = [b for b in index["blocks"] if b["type"] == "caption" and b.get("label") == "Table 1"]
    assert len(figure) == 1 and len(table) == 1, [b["text"] for b in figure + table]
    assert figure[0]["text"] == u"图1 引力场示意图 Fig. 1 Gravitational field"
    assert [f["label"] for f in index["figures"]] == ["Figure 1"]


# ----------------------------------------------------------------------------- what is not the paper

def test_cover_sheet_of_the_publisher_site_is_left_out():
    """工程科学学报 as served by its site: page 1 is a sheet with the citation and a list '您可能感兴趣的其他文章'
    of other papers. Their titles are not this paper's."""
    cover = [(u"基于综合赋权与多维联系云模型的岩体可爆性评价方法", 36.0, 132.0, 400.0, 14.0),
             (u"在线阅读 View online: https://doi.org/10.13374/j.issn2095-9389.2026.04.04.001", 36.0, 300.0, 356.0, 9.0),
             (u"您可能感兴趣的其他文章", 36.0, 356.0, 146.0, 9.0), ("Articles you may be interested in", 36.0, 374.0, 176.0, 9.0),
             (u"基于熵权模型的露天矿边坡岩体风险分级评价及应用", 36.0, 404.0, 300.0, 9.0),
             (u"工程科学学报. 2022, 44(1): 114", 36.0, 418.0, 200.0, 9.0)]
    first = [(u"基于综合赋权与多维联系云模型的岩体可爆性评价方法", 59.0, 146.0, 541.0, 20.0),
             (u"摘 要 岩体可爆性的合理准确分级是优化爆破参数设计与降低矿山开采成本的重要前提，然而评价过程具有明显的模糊", 59.0, 311.0, 546.0, 9.5),
             (u"性和随机性，因此本文提出一种基于综合赋权与多维联系云模型的岩体可爆性评价方法，并在某矿山得到了验证。", 59.0, 325.0, 540.0, 9.5),
             (u"1 岩体可爆性评价指标体系", 48.0, 420.0, 200.0, 12.0, True)]
    first += zh_rows(48.0, 285.0, 444.0, 20) + zh_rows(302.0, 532.0, 444.0, 20, start=3)
    index = index_of([cover, first], width=592.0)
    everything = " ".join(b["text"] for b in index["blocks"])
    assert u"露天矿边坡" not in everything and u"您可能感兴趣" not in everything
    assert texts(index, "title") == [u"基于综合赋权与多维联系云模型的岩体可爆性评价方法"]
    assert block_with(index, u"岩体可爆性的合理准确分级")["type"] == "abstract"
    assert any("cover sheet" in w for w in index["documents"][0]["diag"].get("warnings") or [])


def test_pieces_without_a_character_map_are_left_out_and_reported():
    """北京化工大学学报 53(5), 10.13543/j.bhxbzr.2026.05.012: the labels of its figures are set in a font
    without a character map and arrive as runs of U+FFFD, 216 of them."""
    page = [(u"1 人工势场法", 56.0, 60.0, 150.0, 13.7, True)] + zh_rows(56.0, 287.0, 84.0, 8, last=u"引力场示意图见图1。")
    page += [(u"\ufffd\ufffd\ufffd\ufffd \ufffd\ufffd", 343.0 + 20.0 * i, 135.0 + 12.0 * i, 400.0 + 20.0 * i, 9.0) for i in range(6)]
    page += [(u"图1 引力场", 398.0, 223.0, 448.0, 9.0)]
    index = index_of([page])
    assert not any(u"\ufffd" in b["text"] for b in index["blocks"])
    assert index["documents"][0]["layout"]["undecodable_pieces"] == 6
    assert any("character map" in w for w in index["documents"][0]["diag"].get("warnings") or [])
    ornament = index_of([[(u"\ufffd\ufffd\ufffd", 60.0, 30.0, 76.0, 5.0)] + page[:9]])
    assert ornament["documents"][0]["layout"]["undecodable_pieces"] == 1
    assert not any("character map" in w for w in ornament["documents"][0]["diag"].get("warnings") or []), "one ornament needs no warning"


def test_characters_of_the_private_planes_count_as_undecodable():
    """pdftotext, 化工学报: the ornaments around the column label '研究论文' arrive as U+100903 and U+100983."""
    assert an_formats.clean_line(u"\U00100903\U00100983研究论文\U00100903") == u"\ufffd\ufffd研究论文\ufffd"


def test_title_the_file_declares_wins_over_a_larger_looking_english_title():
    """pdftotext, 化工学报 10.11949/0438-1157.20251287 p.1: the Chinese title, and further down its English
    version. Without fonts the size of a line is estimated from its box, and the English one came out
    a little larger: it was the title in six of six papers of the journal."""
    page = [(u"基于动态规划优化的模糊逻辑控制在热电联供系统中的应用研究", 82.0, 127.0, 530.0, 14.3),
            (u"宁文婧，陈黎，陶文铨", 253.0, 161.0, 358.0, 9.4),
            (u"摘要：针对质子交换膜燃料电池热电联供系统的能量管理问题，本文采用动态规划算法优化系统功率分配，", 86.0, 210.0, 526.0, 8.2),
            (u"分析了离散点数设置与多目标权重配置的影响，验证了该在线管理策略在提升系统平稳性方面的有效性。", 86.0, 224.0, 520.0, 8.2),
            ("Application research of fuzzy logic control optimized by dynamic programming", 66.0, 362.0, 541.0, 15.6),
            ("in combined heat and power system", 199.0, 381.0, 412.0, 15.6),
            (u"引 言", 65.0, 460.0, 110.0, 13.7)]
    page += zh_rows(65.0, 296.0, 484.0, 16) + zh_rows(317.0, 547.0, 484.0, 16, start=5)
    declared = {"title": u"基于动态规划优化的模糊逻辑控制在热电联供系统中的应用研究", "author": None, "toc": []}
    doc_pages = [{"page": 1, "width": 612.0, "height": 825.0, "images": 0, "ocr": False, "lines": [
        {"text": l[0], "x0": l[1], "y0": l[2], "x1": l[3], "y1": l[2] + l[4] * 1.14, "size": l[4], "smax": l[4],
         "bold": False, "blk": -1} for l in page]}]
    doc = {"file": "paper.pdf", "kind": "pdf", "extractor": "pdftotext -bbox-layout", "sha256": "0" * 64, "bytes": 1,
           "pages": doc_pages, "units": None, "page_count": 1, "paged": True, "geometry": True, "bold_info": False,
           "meta": declared, "diag": {}}
    index = an_index.build_index([doc])
    assert texts(index, "title") == [declared["title"]]


def test_undecodable_characters_in_a_few_lines_do_not_make_a_text_layer_garbled():
    """The same paper: 3.8% of the characters of its first pages are U+FFFD, all of them in formulas and
    figures. Counted against the whole text that passed the limit, and the paper was read with another
    extractor that gives no fonts."""
    def pages(bad_every):
        lines = []
        for i in range(120):
            text = ZH[i % 40:i % 40 + 22]
            if i % bad_every == 0:
                text = u"\ufffd" * 22
            lines.append({"text": text, "x0": 56.0, "y0": 60.0 + i, "x1": 287.0, "y1": 70.0 + i, "size": 10.5,
                          "bold": False, "blk": -1})
        return {"pages": [{"page": 1, "width": 595.0, "height": 842.0, "lines": lines, "images": 0, "ocr": False}]}

    few = an_extract._quality(pages(8))      # one line in eight
    assert few["garbled"] < 0.15 and few["undecoded"] >= 0.15, few
    everywhere = an_extract._quality({"pages": [{"page": 1, "width": 595.0, "height": 842.0, "images": 0, "ocr": False, "lines": [
        {"text": ZH[i:i + 8] + u"\ufffd" * 14, "x0": 56.0, "y0": 60.0 + i, "x1": 287.0, "y1": 70.0 + i, "size": 10.5,
         "bold": False, "blk": -1} for i in range(60)]}]})
    assert everywhere["garbled"] >= 0.3, everywhere


def test_what_ocr_makes_of_a_picture_is_not_running_text():
    """化工学报 10.11949/0438-1157.20251084 p.14, read by tesseract before the page was turned."""
    noise = u"fos] VOaL 张白山 Dh) LEA ant OU NIN” 宗蛇考斗之切讽 ( 长席\n、 1、长裕 (Ue 3+ our 酯 ,、 ey al OV 偃移鲱 % 干谊 we /\n0.35 M 26.2% 13.3%"
    assert not an_extract.reads_like_prose(noise)
    assert an_extract.reads_like_prose(u"\n".join(ZH[i:i + 30] for i in range(0, 120, 30)))
    assert an_extract.reads_like_prose("\n".join(EN[i:i + 80] for i in range(0, 240, 80)))


# ----------------------------------------------------------------------------- fonts with tall boxes

def test_box_of_a_run_whose_font_declares_metrics_far_beyond_its_glyphs():
    """Founder's Latin face NEU-BZ declares an ascent of 1.34 and a descent of 1.03: a 10.3 pt word has a box
    24.4 pt tall and a row that holds one overlaps the rows above and below it."""
    top, bottom = an_extract.glyph_rows(625.3, 649.7, 639.0, 10.3)
    assert 627.0 <= top <= 628.5 and 642.0 <= bottom <= 643.0, (top, bottom)
    assert an_extract.glyph_rows(630.2, 642.0, 639.0, 10.3) == (630.2, 642.0), "an ordinary box is left alone"


BBOX = u"""<page width="595.000000" height="808.000000">
<flow><block xMin="308.2" yMin="598.6" xMax="538.8" yMax="657.8">
<line xMin="308.2" yMin="598.6" xMax="538.8" yMax="610.4">
<word xMin="308.2" yMin="598.6" xMax="538.8" yMax="610.4">引入无人机与目标点的斥力场系数解决目标不可</word>
</line>
<line xMin="308.2" yMin="625.3" xMax="538.8" yMax="649.7">
<word xMin="308.2" yMin="630.2" xMax="518.2" yMax="642.0">相对速度斥力与多层次作用范围改善了传统</word>
<word xMin="520.3" yMin="625.3" xMax="538.8" yMax="649.7">APF</word>
</line>
<line xMin="308.2" yMin="653.0" xMax="538.8" yMax="677.4">
<word xMin="308.2" yMin="653.0" xMax="350.0" yMax="677.4">Journal</word>
<word xMin="352.0" yMin="653.0" xMax="364.0" yMax="677.4">of</word>
<word xMin="366.0" yMin="653.0" xMax="400.0" yMax="677.4">Beijing</word>
<word xMin="402.0" yMin="653.0" xMax="455.0" yMax="677.4">University</word>
<word xMin="457.0" yMin="653.0" xMax="469.0" yMax="677.4">of</word>
<word xMin="471.0" yMin="653.0" xMax="538.8" yMax="677.4">Technology</word>
</line>
</block></flow>
</page>
"""


SPARSE = u"""<page width="612.000000" height="825.000000">
<flow><block xMin="317.0" yMin="100.0" xMax="547.0" yMax="124.4">
<line xMin="317.0" yMin="100.0" xMax="547.0" yMax="124.4">
<word xMin="317.0" yMin="100.0" xMax="343.0" yMax="124.4">GDL</word>
<word xMin="346.0" yMin="105.0" xMax="377.0" yMax="116.8">渗透率</word>
<word xMin="430.0" yMin="100.0" xMax="474.0" yMax="124.4">6.2×10</word>
<word xMin="520.0" yMin="100.0" xMax="547.0" yMax="124.4">833</word>
</line>
</block></flow>
</page>
"""


def test_pdftotext_row_of_table_cells_is_not_large_type_because_its_cells_stand_apart():
    """pdftotext, 化工学报 10.11949/0438-1157.20250566 p.3: a table row 'GDL 渗透率 | 6.2×10 | 833' in the Latin
    face with tall boxes. Measured over the whole line the row has few characters in much room, so its
    tall boxes passed as large type and the row was a heading; its words show the type size."""
    row = an_extract._bbox_pages(SPARSE)[0]["lines"][0]
    assert row["size"] <= 11.0, row["size"]


def test_pdftotext_line_takes_its_size_from_its_width_when_its_box_is_too_tall_for_it():
    """pdftotext reports boxes and no fonts. With the Latin face of Founder typesetting a line of English
    was 20 pt 'type', the body of a Chinese paper came out as 15 or 17 pt, and 220 body lines of 15
    papers were headings."""
    lines = an_extract._bbox_pages(BBOX)[0]["lines"]
    plain, mixed, latin = lines
    assert 9.0 <= plain["size"] <= 10.5
    assert abs(mixed["size"] - plain["size"]) <= 0.6, "one Latin word does not make the line larger"
    assert mixed["y0"] >= 629.0 and mixed["y1"] <= 643.0, (mixed["y0"], mixed["y1"])
    assert latin["size"] <= 10.5, latin["size"]
    assert latin["y1"] - latin["y0"] <= 14.0


# ----------------------------------------------------------------------------- a table turned on its side

def turned_table(doc):
    fitz = fitz_or_skip()
    page = doc.new_page(width=612, height=825)
    page.insert_text((70, 60), "CIESC Journal", fontsize=9, fontname="helv")
    page.insert_text((100.0, 620.0), "Table 1 Summary of the hydrogen evolution performance of typical sulfide photocatalysts",
                     fontsize=9, fontname="hebo", rotate=90)
    starts = (760.0, 620.0, 480.0, 340.0, 200.0)   # the text runs up the page: the first cell starts lowest
    rows = [("Catalyst", "Rate (mmol/g/h)", "Light source", "Sacrificial agent", "AQY")]
    rows += [("Sample-%d" % i, "%d.%d" % (12 + i, i), "visible light", "lactic acid", "%d.%d%%" % (3 + i, i)) for i in range(1, 9)]
    x = 126.0
    for row in rows:
        for y, cell in zip(starts, row):
            page.insert_text((x, y), cell, fontsize=8, fontname="helv", rotate=90)
        x += 14.0
    return page


def test_table_turned_on_its_side_is_read_in_the_frame_of_its_text(make_case):
    """化工学报 10.11949/0438-1157.20251084 p.14: a table of 30 rows set along the page. Its lines were dropped
    as margin text, the page looked empty and went to OCR, which returned noise."""
    fitz = fitz_or_skip()
    doc = fitz.open()
    first = doc.new_page(width=612, height=825)
    first.insert_text((70, 80), "1 Introduction", fontsize=13, fontname="hebo")
    first.insert_textbox(fitz.Rect(70, 100, 540, 700), (EN * 6), fontsize=10, fontname="helv", align=3)
    turned_table(doc)
    case = make_case(paper=None)
    import os
    path = os.path.join(case.input, "materials", "paper.pdf")
    os.makedirs(os.path.dirname(path))
    doc.save(path)
    doc.close()
    code, out = case.run("prepare", "--backend", "pymupdf")
    assert code == 0, out
    index = case.index()
    caption = case.block("Summary of the hydrogen evolution performance", "caption")
    assert caption["label"] == "Table 1" and caption["page"] == 2
    assert any("Sample-3" in b["text"] and "15.3" in b["text"] for b in index["blocks"] if b["page"] == 2)
    assert index["documents"][0]["layout"]["turned_pages"] == [2]
    assert not index["documents"][0]["diag"]["ocr_pages"]
    box = caption["boxes"][0]
    assert box[3] - box[1] < 20 and box[4] - box[2] > 200, "the rectangle is that of the printed page: %s" % box
    assert index["documents"][0]["layout"]["page_size"] == [612.0, 825.0]


# ----------------------------------------------------------------------------- paragraphs around formulas and floats

def test_text_after_a_line_that_was_not_read_as_text_is_not_joined_to_the_text_before_it():
    """北京化工大学学报 53(5), 10.13543/j.bhxbzr.2026.05.012 p.2: '... 假设当前目标点的位' / a row with a formula
    in it, read as loose pieces / '对无人机的引力可表示为'. Joined past the loose pieces the index held the
    sentence '假设当前目标点的位对无人机的引力可表示为', which the paper does not have."""
    page = [(u"1.1 引力场", 56.0, 60.0, 114.0, 10.5, True)]
    page += zh_rows(56.0, 287.0, 80.0, 4, last=None)
    page[-1] = (u"值通常为零假设当前目标点的位置随着时间不断变化的位", 56.0, 128.0, 287.0, 10.5)
    page += [(u"p goal", 60.0, 146.0, 86.0, 9.0), (u"1 2", 150.0, 146.0, 165.0, 9.0), (u"（1）", 265.0, 146.0, 287.0, 9.0)]
    page += zh_rows(56.0, 287.0, 164.0, 4, first=u"对无人机的引力可表示为如下形式其中系数为常数", last=u"引力场示意图见图1。", start=13)
    index = index_of([page])
    before = block_with(index, u"假设当前目标点的位置")
    assert u"对无人机的引力可表示为" not in before["text"], before["text"][-60:]


def test_first_row_of_a_paragraph_above_a_figure_is_not_figure_text():
    """化工学报 10.11949/0438-1157.20250566 p.10: a heading, the first row of its paragraph, then a plot. The
    row is shorter than sixty cells, counted as a loose piece and was merged with the tick labels; the
    heading, with only loose pieces after it, was merged too."""
    page = zh_rows(65.0, 296.0, 79.0, 2, last=u"并保持上升趋势。")
    page += [(u"2.3 冷却液加热的影响", 65.0, 111.0, 175.0, 10.5, True),
             (u"上文提到的进气辅助加热在实际应用时需要消耗较", 86.0, 128.0, 296.0, 10.5)]
    page += [(str(275 - 5 * i), 70.0, 150.0 + 30.0 * i, 85.0, 7.0) for i in range(6)]
    page += [(u"启动成功", 150.0, 170.0, 185.0, 7.0), (u"283 K", 200.0, 200.0, 220.0, 7.0), (u"时间(s)", 177.0, 323.0, 207.0, 7.0)]
    page += [(u"图9 不同条件下电池的温度变化", 100.0, 340.0, 260.0, 8.8)]
    page += zh_rows(65.0, 296.0, 360.0, 20, first=u"多的能量而冷却液加热可以利用电堆自身的余热所以", start=17)
    page += zh_rows(317.0, 547.0, 79.0, 40, start=5)
    before = [(u"2 仿真结果分析", 65.0, 60.0, 180.0, 13.7, True), (u"2.1 低温自启动特性", 65.0, 84.0, 175.0, 10.5, True)]
    before += zh_rows(65.0, 296.0, 104.0, 14, last=u"无法成功自启动。")
    before += [(u"2.2 进气辅助加热的影响", 65.0, 340.0, 190.0, 10.5, True)] + zh_rows(65.0, 296.0, 360.0, 20)
    before += zh_rows(317.0, 547.0, 79.0, 40, start=5)
    index = index_of([before, page], width=612.0, height=825.0)
    assert u"2.3 冷却液加热的影响" in texts(index, "heading"), texts(index, "heading")
    row = block_with(index, u"上文提到的进气辅助加热")
    assert row["type"] == "para", row["type"]
    assert "275" not in row["text"]


def test_abstract_printed_without_the_word_is_the_paragraph_before_the_keywords():
    """物理学报: the abstract stands under the authors with no label, and '关键词：' follows it."""
    page = [(u"低能氘氚聚变反应截面实验测量及数据评价", 56.0, 100.0, 420.0, 18.0),
            (u"孙俊杰 邓春凤 韩子杰", 56.0, 140.0, 200.0, 12.0),
            (u"(中国工程物理研究院核物理与化学研究所, 绵阳 621900)", 56.0, 160.0, 330.0, 9.0)]
    page += zh_rows(78.0, 517.0, 190.0, 8, size=9.0, step=14.0, last=u"为聚变能源研究提供了数据支撑.")
    page += [(u"关键词: 氘氚聚变, 反应截面, 数据评价", 78.0, 310.0, 300.0, 9.0),
             (u"1 引 言", 56.0, 350.0, 110.0, 14.0, True)]
    page += two_columns(376.0, 20)
    index = index_of([page])
    assert any(text.endswith(u"为聚变能源研究提供了数据支撑.") for text in texts(index, "abstract")), [b["type"] for b in index["blocks"]][:8]


def test_body_size_is_taken_from_the_text_before_the_reference_list():
    """北京化工大学学报 53(6), 10.13543/j.bhxbzr.2026.06.001, a review: its reference list, each entry in
    Chinese and in English, takes more room than its text."""
    one = [(u"非固化橡胶沥青防水涂料研究与应用进展", 56.0, 60.0, 400.0, 18.0), (u"1 改性剂的种类及其影响", 56.0, 100.0, 200.0, 13.7, True)]
    one += two_columns(130.0, 40)
    two = two_columns(60.0, 30) + [(u"参考文献：", 56.0, 560.0, 109.0, 10.5, True)] + en_rows(56.0, 287.0, 580.0, 24, 9.0, 10.5)
    refs = en_rows(56.0, 287.0, 60.0, 70, 9.0, 10.5) + en_rows(308.0, 539.0, 60.0, 70, 9.0, 10.5)
    index = index_of([one, two, refs, refs])
    assert index["documents"][0]["layout"]["body_font_size"] == 10.5


def test_numbered_heading_is_found_though_a_formula_runs_past_the_column():
    """化工学报 10.11949/0438-1157.20251381 p.4: a formula block in the left column reaches 100 pt past it.
    Measured against that block no row 'filled its column', so the row under '1.3 压力管道膨胀计算' did not
    count as running text and the heading stayed glued to its paragraph. No bold face is reported here,
    as with an extractor that gives none."""
    page = [(u"1 数值方法", 65.0, 60.0, 130.0, 13.7), (u"1.1 守恒型流动方程", 65.0, 84.0, 170.0, 10.5)]
    page += zh_rows(65.0, 296.0, 102.0, 5, first=u"守恒型流动方程是描述管道内气体流动的基本方程", last=u"具有决定性的影响。")
    page += [(u"1.2 特征型流动方程", 65.0, 186.0, 170.0, 10.5)]
    page += zh_rows(65.0, 296.0, 204.0, 4, first=u"特征型流动方程是将管道流动方程变换为沿特征", last=u"并相加得到下式。")
    page += [(u"dR/dZ + (1/a^2) dP/dZ = q L0 / (a^3 D) + 2 f |U| U / D - g L0 sin(theta) / a^2", 112.0, 272.0, 395.0, 9.0)]
    page += [(u"1.3 压力管道膨胀计算", 65.0, 300.0, 172.7, 10.5),
             (u"对于上下游轴端固定且多处有轴向限位的支", 86.3, 317.0, 296.0, 10.5)]
    page += zh_rows(65.0, 296.0, 333.0, 6, start=9, last=u"横截面积增量如下。")
    page += zh_rows(317.0, 547.0, 430.0, 20, start=5)
    index = index_of([page], width=612.0, height=825.0)
    assert u"1.3 压力管道膨胀计算" in texts(index, "heading"), texts(index, "heading")
    assert block_with(index, u"对于上下游轴端固定")["text"].startswith(u"对于上下游轴端固定")


def test_line_in_small_capitals_under_an_unfinished_row_goes_on_with_its_paragraph():
    """arXiv:2212.10560 p.1: '... over the original model on' / 'SUPER-NATURALINSTRUCTIONS, on par with' /
    'the performance of ...'. Most of the middle line is small capitals, so its type counts as smaller
    and it arrives as a block of its own that starts with a capital; the third line was joined to the
    first and the middle one fell out of the sentence."""
    page = [("Abstract", 157.0, 214.0, 202.0, 12.0, True)]
    page += [("Large instruction-tuned language models have demonstrated", 87.0, 236.0, 273.0, 10.0),
             ("a remarkable ability to generalize to new tasks, and we", 87.0, 248.0, 273.0, 10.0),
             ("demonstrate a large improvement over the original model on", 87.0, 260.0, 273.0, 10.0),
             ("SUPER-NATURALINSTRUCTIONS, on par with", 87.0, 273.0, 272.0, 8.0, False, 10.0),
             ("the performance of a model that was trained with private", 87.0, 290.0, 273.0, 10.0),
             ("user data and human annotations.", 87.0, 302.0, 230.0, 10.0),
             ("1 Introduction", 70.0, 340.0, 153.0, 12.0, True)]
    page += [(EN[i:i + 45].strip(), 70.0, 360.0 + 12.0 * i, 290.0, 10.0) for i in range(20)]
    index = index_of([page])
    abstract = block_with(index, "demonstrate a large improvement")
    assert "the original model on SUPER-NATURALINSTRUCTIONS, on par with the performance of a model" in abstract["text"], abstract["text"]


def lines_with_words(rows):
    """Lines as an extractor with word boxes gives them: (text, x0, y0, x1, size, [[x0, x1, word], ...])."""
    out = []
    for text, x0, y0, x1, size, words in rows:
        out.append({"text": text, "x0": x0, "y0": y0, "x1": x1, "y1": y0 + size * 1.14, "size": size, "smax": size,
                    "bold": False, "blk": -1, "words": words})
    return out


def test_caption_with_a_wide_space_where_the_gutter_is_stays_one_line():
    """pdftotext, 化工学报 10.11949/0438-1157.20250566: a caption set across the page has a wide space after a
    Chinese punctuation mark, and that space falls on the gutter. It was cut there as if it were two
    rows of the two columns; a gap is the gutter only when a column edge stands at one of its sides."""
    import an_index as index_module

    column_rows = []
    for i in range(30):
        column_rows.append((ZH[i:i + 22], 65.0, 200.0 + 16.0 * i, 296.0, 10.5, [[65.0, 296.0, ZH[i:i + 22]]]))
        column_rows.append((ZH[i + 5:i + 27], 317.0, 200.0 + 16.0 * i, 547.0, 10.5, [[317.0, 547.0, ZH[i + 5:i + 27]]]))
    caption = (u"图10 在两种电流密度条件下， 带冷却液加热的燃料电池的输出电压", 120.0, 150.0, 492.0, 8.8,
               [[120.0, 300.0, u"图10 在两种电流密度条件下，"], [311.0, 492.0, u"带冷却液加热的燃料电池的输出电压"]])
    merged = (ZH[:22] + " " + ZH[30:52], 65.0, 180.0, 547.0, 10.5, [[65.0, 296.0, ZH[:22]], [317.0, 547.0, ZH[30:52]]])
    lines = lines_with_words(column_rows + [caption, merged])
    cut = index_module._cut_at_gutter(lines, 306.5)
    texts_now = [l["text"] for l in cut]
    assert u"图10 在两种电流密度条件下， 带冷却液加热的燃料电池的输出电压" in texts_now, "the caption is one line"
    assert ZH[:22] in texts_now and ZH[30:52] in texts_now, "a row of each column, joined by the extractor, is cut"


def test_figure_page_without_text_layer_is_not_filled_with_what_ocr_makes_of_it(monkeypatch, make_case):
    """A paper with a text layer and one page that is a picture: tesseract reads scraps of letters off a
    plot, and before this they went into the index as paragraphs."""
    fitz = fitz_or_skip()
    import os
    doc = fitz.open()
    first = doc.new_page(width=595, height=842)
    first.insert_text((72, 80), "1 Introduction", fontsize=13, fontname="hebo")
    first.insert_textbox(fitz.Rect(72, 100, 523, 700), EN * 6, fontsize=10, fontname="helv", align=3)
    picture = doc.new_page(width=595, height=842)
    picture.draw_rect(fitz.Rect(100, 100, 500, 500), color=(0, 0, 0), fill=(0.8, 0.8, 0.8))
    last = doc.new_page(width=595, height=842)
    last.insert_text((72, 80), "2 Results", fontsize=13, fontname="hebo")
    last.insert_textbox(fitz.Rect(72, 100, 523, 700), EN * 6, fontsize=10, fontname="helv", align=3)
    case = make_case(paper=None)
    path = os.path.join(case.input, "materials", "paper.pdf")
    os.makedirs(os.path.dirname(path))
    doc.save(path)
    doc.close()
    monkeypatch.setattr(an_extract, "ocr_tools", lambda: {"available": True, "render": "pymupdf", "tesseract": "tesseract",
                                                           "languages": ["eng"], "pdftoppm": None})
    monkeypatch.setattr(an_extract, "ocr_pdf_pages",
                        lambda path, pages, cache, budget, tools: (dict((p, u"fos] VOaL Dh) LEA ant OU NIN\n0.35 M 26.2% 13.3%\n(Ue 3+ our ey al OV") for p in pages), [], []))
    code, out = case.run("prepare", "--backend", "pymupdf")
    assert code == 0, out
    index = case.index()
    assert not any("VOaL" in b["text"] for b in index["blocks"])
    diag = index["documents"][0]["diag"]
    assert diag["ocr_pages"] == [] and any("no running text" in w for w in diag["warnings"]), diag


# ----------------------------------------------------------------------------- headings set in a heading face

def test_chinese_heading_is_bold_though_its_number_and_latin_words_are_set_in_the_latin_face():
    """化工学报 10.11949/0438-1157.20250566 p.10: '2.3 ' in the Latin companion face, '冷却液加热的影响' in 黑体.
    A third of the characters are not in the heading face, the line did not count as bold, and with one
    row of text under it before a figure the heading was dropped. Chinese characters decide where a line
    has them; digits and signs never count."""
    def span(text, font, flags=0):
        return {"text": text, "font": font, "flags": flags}

    assert an_extract.bold_share([span("2.3 ", "NEU-HZ-Regular"), span(u"冷却液加热的影响", "FZHTK--GBK1-0")]) == 1.0
    assert an_extract.bold_share([span("5.1 ", "NEU-HZ-Regular"), span(u"入口", "FZHTK--GBK1-0"), span("Reynolds ", "NEU-HZ-Regular"),
                                  span(u"数对优化前后", "FZHTK--GBK1-0"), span("Z ", "NEU-HZ-Regular"), span(u"型", "FZHTK--GBK1-0"),
                                  span("PCHE ", "NEU-HZ-Regular"), span(u"性能", "FZHTK--GBK1-0")]) == 1.0
    assert an_extract.bold_share([span("1.2 ", "Times-Roman"), span("Materials", "Times-Bold")]) == 1.0
    assert an_extract.bold_share([span("Results. ", "Times-Bold"), span("We make the following observations", "Times-Roman")]) < 0.5
    assert an_extract.bold_share([span(u"催化剂的活性组分在载体表面高度分散", "FZSSK--GBK1-0")]) == 0.0


def test_step_of_an_algorithm_in_bold_is_not_a_heading():
    """arXiv:2310.02557 p.18: '1: Make a contour', the number in plain type and the words in bold."""
    page = [("1 Introduction", 72.0, 60.0, 180.0, 12.0, True)]
    page += [(EN[:95], 72.0, 80.0 + 12.0 * i, 523.0, 10.0) for i in range(8)]
    page += [("Algorithm 2 Synthesis of an image via integration", 107.0, 200.0, 321.0, 10.0),
             ("Require: regularity, Fast Fourier Transform", 108.0, 214.0, 317.0, 10.0),
             ("1: Make a contour", 113.0, 228.0, 192.0, 10.0, True)]
    page += [("%d: Define a filter and draw a random function with uniform entries" % i, 113.0, 228.0 + 12.0 * (i - 1), 420.0, 10.0)
             for i in range(2, 6)]
    page += [(EN[20:115], 72.0, 320.0 + 12.0 * i, 523.0, 10.0) for i in range(8)]
    index = index_of([page])
    assert "1: Make a contour" not in texts(index, "heading"), texts(index, "heading")


def test_section_number_set_with_spaces_is_closed_up_whatever_the_decimals_of_the_tables_look_like():
    """北京化工大学学报 53(4), 10.13543/j.bhxbzr.2026.04.005: '2. 2 验证案例' and under it '2. 2. 1 烃类系统案例'. The
    tables of the paper write decimals as usual, so the paper did not count as one that spaces its
    decimals, both lines stayed list-like pieces and were merged into a 'table'."""
    page = [(u"2 实例验证", 56.0, 60.0, 130.0, 13.7, True), (u"2. 1 验证方案", 56.0, 84.0, 124.0, 10.5, True)]
    page += zh_rows(56.0, 287.0, 102.0, 4, last=u"相对偏差为0.25和1.75。")
    page += [(u"2. 2 验证案例", 56.0, 180.0, 124.0, 10.5, True), (u"2. 2. 1 烃类系统案例", 56.0, 196.0, 156.0, 10.5, True)]
    page += zh_rows(56.0, 287.0, 214.0, 6, last=u"摩尔分数为0.125、0.375和0.5。")
    page += [(u"表1 各组分的摩尔分数", 100.0, 330.0, 220.0, 9.0)]
    page += [(u"组分%d" % i, 70.0, 346.0 + 12.0 * i, 100.0, 9.0) for i in range(8)]
    page += [(u"0.%d25" % i, 150.0, 346.0 + 12.0 * i, 180.0, 9.0) for i in range(8)]
    page += [(u"0.%d75" % i, 230.0, 346.0 + 12.0 * i, 260.0, 9.0) for i in range(8)]
    index = index_of([page])
    headings = texts(index, "heading")
    assert u"2.1 验证方案" in headings and u"2.2 验证案例" in headings and u"2.2.1 烃类系统案例" in headings, headings
    levels = dict((b["text"], b["level"]) for b in index["blocks"] if b["type"] == "heading")
    assert (levels[u"2 实例验证"], levels[u"2.2 验证案例"], levels[u"2.2.1 烃类系统案例"]) == (1, 2, 3)


def test_english_title_and_names_after_the_references_of_a_chinese_paper_are_not_sections():
    """物理学报 75(22): after the reference list come the English title in 17.5 pt, the authors and the English
    abstract. The title and the row of names were headings and opened sections of the paper."""
    one = [(u"低能氘氚聚变反应截面实验测量及数据评价", 56.0, 60.0, 420.0, 18.0), (u"1 引 言", 56.0, 100.0, 110.0, 14.0, True)]
    one += two_columns(130.0, 40)
    two = two_columns(60.0, 10, left_last=u"具有决定性的影响.", right_last=u"与文献报道的规律一致.")
    two += [(u"参考文献", 56.0, 240.0, 101.0, 11.0, True),
            ("[1] Atzeni S, Meyer-ter-Vehn J 2004 The Physics of Inertial Fusion (Oxford: Clarendon Press) p1", 56.0, 260.0, 539.0, 8.0),
            ("[2] Bosch H S, Hale G M 1992 Nucl. Fusion 32 611", 56.0, 272.0, 300.0, 8.0),
            ("Experimental measurement and data evaluation of the low-energy", 86.0, 330.0, 510.0, 17.5, True),
            ("deuterium-tritium fusion reaction cross section", 130.0, 352.0, 465.0, 17.5, True),
            ("SUN Junjie DENG Chunfeng HAN Zijie LU Xinxin", 150.0, 384.0, 445.0, 12.0),
            ("Abstract", 278.0, 420.0, 317.0, 10.0, True)]
    two += [(EN[i:i + 100].strip(), 56.0, 440.0 + 12.0 * i, 539.0, 10.0) for i in range(12)]
    index = index_of([one, two])
    headings = texts(index, "heading")
    assert not any(h.startswith("Experimental measurement") or h.startswith("SUN Junjie") for h in headings), headings
    assert "Abstract" in headings and u"参考文献" in headings


def turned_xml():
    """A page as pdftotext reports a table turned on its side: every text line is a narrow box that runs up the
    page, except the short cells, whose boxes are wider than they are long."""
    rows = []
    x = 100.0
    for i in range(12):
        long_cell = u"催化剂体系的名称和它的制备方法说明第%d行" % i
        rows.append('<line xMin="%.1f" yMin="300.0" xMax="%.1f" yMax="700.0"><word xMin="%.1f" yMin="520.0" xMax="%.1f" '
                    'yMax="700.0">%s</word><word xMin="%.1f" yMin="300.0" xMax="%.1f" yMax="500.0">%s</word></line>'
                    % (x, x + 10.0, x, x + 10.0, long_cell, x, x + 10.0, u"可见光照射下的析氢速率明显提高并保持稳定"))
        rows.append('<line xMin="%.1f" yMin="200.0" xMax="%.1f" yMax="214.0"><word xMin="%.1f" yMin="200.0" xMax="%.1f" '
                    'yMax="214.0">%d.%d</word></line>' % (x - 4.0, x + 14.0, x - 4.0, x + 14.0, 12 + i, i))
        x += 30.0
    header = ('<line xMin="60.0" yMin="40.0" xMax="140.0" yMax="50.0"><word xMin="60.0" yMin="40.0" xMax="140.0" '
              'yMax="50.0">CIESC Journal</word></line>')
    return u'<page width="612.000000" height="825.000000"><flow><block xMin="0" yMin="0" xMax="1" yMax="1">%s%s</block></flow></page>' % (
        header, "".join(rows))


def test_pdftotext_turns_the_short_cells_of_a_turned_table_with_the_rest():
    """pdftotext, 化工学报 10.11949/0438-1157.20251084 p.14: the numbers of the table ('2.85', '59.3') are short,
    their boxes are not tall and narrow, and they counted as upright text. The long cells did not outweigh
    them three to one, so the page was not turned at all and was read from its short cells alone."""
    page = an_extract._bbox_pages(turned_xml())[0]
    assert page.get("turned") == "up" and page["width"] == 825.0 and page["height"] == 612.0
    texts_of = [line["text"] for line in page["lines"]]
    assert any(t.startswith("12.0") for t in texts_of) and any(u"第11行" in t for t in texts_of)
    assert not any("CIESC" in t for t in texts_of), "the running header of the printed page is left out"
    first = [line for line in page["lines"] if u"第0行" in line["text"]][0]
    number = [line for line in page["lines"] if line["text"] == "12.0"][0]
    assert abs(first["y0"] - number["y0"]) < 12.0, "a cell and the number of its row stand on one row of the turned page"
    assert number["x0"] > first["x0"], "and the number stands further along the row"


def test_reference_entry_starts_at_a_number_that_hangs_beside_it():
    """化工学报: the number of a reference is a piece of its own, '[3]', to the left of the entry. No line
    started with '[3] Wei ...', so entries ran into each other: 137 blocks for the 243 references of six papers."""
    page = [(u"3 结论", 65.0, 60.0, 114.0, 13.7, True)] + zh_rows(65.0, 296.0, 84.0, 4, last=u"具有决定性的影响。")
    page += [(u"参考文献", 65.0, 160.0, 107.0, 10.5, True)]
    y = 182.0
    names = ["Zeng G H, Liu M B, Lei Z X, et al. Optimal configuration of", "Shu K Y, Guan B, Zhuang Z Q, et al. Reshaping the energy",
             "Wei X Y, Sharma S, Waeber A, et al. Environmental implications", "Navinkumar T M, Bharatiraja C. Sustainable hydrogen energy"]
    for number, name in enumerate(names, 1):
        page.append(("[%d]" % number, 65.3, y, 73.7, 7.8))
        page.append((name, 85.1, y, 297.6, 7.8))
        page.append(("hydrogen energy storage in an integrated energy system[J].", 85.1, y + 12.2, 297.4, 7.8))
        page.append(("Journal of Energy Storage, 2024, 98: 11304%d." % number, 85.1, y + 24.4, 250.0, 7.8))
        y += 36.6
    index = index_of([page], width=612.0, height=825.0)
    entries = texts(index, "reference")
    assert len(entries) == 4, entries
    assert entries[2].startswith("[3] Wei X Y") and entries[2].endswith("113043.")
