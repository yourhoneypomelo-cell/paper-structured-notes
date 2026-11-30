# -*- coding: utf-8 -*-
"""R3, R4: page layout cases that decide whether notes can follow the paper's own sections.

Chinese journal pages (headings without bold, two columns under a full-width title and abstract),
a last page with few lines, running headers in short papers, italic sub-headings, bookmarks that
share words with table cells, and appendix headings after the reference list.
"""
from __future__ import annotations

import os

from conftest import CJK_PLAIN_STYLE, ITALIC_SUB_STYLE, build_pdf

from an_extract import is_bold_font
from an_index import _vis_len

ZH_TITLE = u"钴颗粒尺寸对氧化铝负载钴基催化剂低温费托合成性能的影响规律研究"
ZH_P1 = (u"费托合成是把合成气转化为液体烃类燃料的重要途径。钴基催化剂因其高活性、高链增长能力和低水煤气变换活性，"
         u"成为低温费托合成的首选体系。已有研究表明，钴颗粒尺寸对反应活性有显著影响，但在相近条件下报道的转化率"
         u"普遍偏低。")
ZH_P2 = (u"本文的研究问题是：减小钴颗粒尺寸能否在不损失选择性的前提下提高转化率。为此制备了三种不同粒径的"
         u"氧化铝负载钴催化剂，并在固定床反应器中考察其性能。")
ZH_P3 = (u"催化剂采用等体积浸渍法制备，钴负载量为15 wt%。样品在120 ℃干燥12 h，随后在350 ℃空气中焙烧4 h。"
         u"通过改变焙烧气氛得到粒径分别为6 nm、9 nm和14 nm的三种催化剂。")
ZH_P4 = (u"反应评价在固定床反应器中进行。反应压力为2.0 MPa，空速为3600 h-1，氢碳摩尔比为2.1。"
         u"每次运行持续120 h，产物用在线气相色谱分析。")
ZH_P5 = (u"三种催化剂中，9 nm催化剂的转化率最高，在240 ℃下达到87.5%。温度降至220 ℃时，"
         u"转化率降为61.3%。甲烷选择性始终低于8.4%。")
ZH_P6 = (u"最优粒径与文献报道的钴催化剂结构敏感性一致。本研究的局限在于稳定性只考察了120 h，"
         u"更长时间下的失活行为尚不清楚。此外，结论仅适用于氧化铝载体。")
ZH_P7 = u"钴颗粒尺寸为9 nm时，转化率在240 ℃下达到最大值87.5%，同时选择性保持在80%以上。"
ZH_ABSTRACT = (u"摘要：研究了氧化铝负载钴基催化剂的费托合成性能，考察了钴颗粒尺寸对转化率和选择性的影响。"
               u"最佳催化剂在240 ℃下转化率达到87.5%，重质烃选择性为81.2%，为催化剂设计提供了依据。")
ZH_HEADINGS = [u"1 引言", u"2 实验部分", u"2.1 催化剂制备", u"2.2 催化剂的性能评价", u"3 结果与讨论",
               u"3.1 粒径对转化率的影响", u"3.2 结构敏感性与局限", u"4 结论", u"参考文献"]

EN_LEFT = ("Fischer-Tropsch synthesis converts synthesis gas into liquid hydrocarbons over cobalt catalysts. "
           "The reaction is sensitive to the size of the metal particles, and several groups have reported an "
           "optimum between six and ten nanometres for alumina supports. ")
EN_RIGHT = ("Reaction tests were run in a fixed-bed reactor at two megapascal with a hydrogen to carbon monoxide "
            "ratio near two. Each run lasted more than one hundred hours and the products were analysed on line "
            "by gas chromatography with two detectors. ")


def prepared(make_case, pages, **kwargs):
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), pages, **kwargs)
    code, out = case.run("prepare")
    assert code == 0, out
    return case


def headings(case):
    return [b["text"] for b in case.index()["blocks"] if b["type"] == "heading"]


def zh_case(make_case):
    pages = [
        {"top": [("title", ZH_TITLE), ("small", u"张伟，李娜，王强"), ("small", ZH_ABSTRACT),
                 ("small", u"关键词：费托合成；钴基催化剂；颗粒尺寸")],
         "left": [("h1", ZH_HEADINGS[0]), ("p", ZH_P1), ("p", ZH_P2), ("h1", ZH_HEADINGS[1]),
                  ("h2", ZH_HEADINGS[2]), ("p", ZH_P3)],
         "right": [("h2", ZH_HEADINGS[3]), ("p", ZH_P4), ("h1", ZH_HEADINGS[4]), ("h2", ZH_HEADINGS[5]),
                   ("p", ZH_P5)]},
        {"left": [("h2", ZH_HEADINGS[6]), ("p", ZH_P6), ("h1", ZH_HEADINGS[7]), ("p", ZH_P7)],
         "right": [("h1", ZH_HEADINGS[8]),
                   ("small", u"[1] 王强, 刘洋. 钴基费托合成催化剂研究进展[J]. 化工学报, 2020, 71(1): 1-10."),
                   ("small", u"[2] 李明, 赵磊. 费托合成反应器研究[J]. 化工进展, 2021, 40(2): 11-20.")]},
    ]
    return prepared(make_case, pages, header=u"化工学报  2026年  第77卷", style=CJK_PLAIN_STYLE)


# ----------------------------------------------------------------------------- Chinese journal page

def test_chinese_headings_without_bold_are_found_in_order(make_case):
    case = zh_case(make_case)
    assert headings(case) == ZH_HEADINGS
    sections = dict((s["title"], s) for s in case.index()["sections"])
    assert sections[u"2.1 催化剂制备"]["level"] == 2 and sections[u"2.1 催化剂制备"]["parent"] == sections[u"2 实验部分"]["id"]
    assert sections[u"4 结论"]["level"] == 1 and sections[u"4 结论"]["kind"] == "body"
    assert sections[u"参考文献"]["kind"] == "references"


def test_chinese_title_wrapped_onto_a_second_line_is_whole(make_case):
    case = zh_case(make_case)
    index = case.index()
    assert index["documents"][0]["title"] == ZH_TITLE
    titles = [b for b in index["blocks"] if b["type"] == "title"]
    assert len(titles) == 1 and titles[0]["text"] == ZH_TITLE


def test_full_width_abstract_above_two_columns_is_one_block(make_case):
    case = zh_case(make_case)
    block = case.block(u"摘要：研究了")
    assert block["type"] == "abstract"
    assert block["text"].replace(" ", "") == ZH_ABSTRACT.replace(" ", ""), "its short last line was not cut off"


def test_running_header_of_a_two_page_paper_is_removed(make_case):
    case = zh_case(make_case)
    index = case.index()
    assert not [b for b in index["blocks"] if u"化工学报" in b["text"] and u"第77卷" in b["text"]]
    removed = index["documents"][0]["layout"]["furniture_removed"]
    assert removed, "the removed header is reported"


def test_last_page_with_few_lines_is_read_by_columns(make_case):
    case = zh_case(make_case)
    index = case.index()
    assert index["documents"][0]["layout"]["two_column_pages"] == [1, 2]
    order = [b["id"] for b in index["blocks"]]
    conclusion = case.block(u"达到最大值87.5%")
    limitation = case.block(u"稳定性只考察了120 h")
    reference = case.block(u"钴基费托合成催化剂研究进展")
    assert order.index(limitation["id"]) < order.index(conclusion["id"]) < order.index(reference["id"])
    assert reference["type"] == "reference"
    sections = dict((s["id"], s["title"]) for s in index["sections"])
    assert sections[conclusion["sec"]] == u"4 结论"
    assert sections[limitation["sec"]] == u"3.2 结构敏感性与局限"


def test_chinese_prose_full_of_figures_is_not_a_table(make_case):
    case = zh_case(make_case)
    block = case.block(u"钴负载量为15 wt%")
    assert block["type"] == "para"
    assert u"三种催化剂" in block["text"], "the paragraph is whole"
    assert not [b for b in case.index()["blocks"] if b["type"] == "table"]


def test_chinese_pdf_runs_end_to_end(make_case):
    case = zh_case(make_case)
    tag = case.sentence_tag(u"达到最大值87.5%")
    case.draft({"contract": {"summary": u"9 nm 钴颗粒在 240 ℃下转化率最高，为 87.5% " + tag, "status": "@status"},
                "missing": [{"field": f, "kind": "not_reported", "note": u"示例未填", "searched": [u"资助"]}
                            for f in ("section_summaries", "paper_card", "knowledge_points", "funding")]})
    code, out = case.run("check")
    assert code == 0, out
    case.run("finalize")
    row = case.result()["evidence"][0]
    assert row["section"] == u"4 结论" and row["page"] == 2
    assert u"87.5%" in row["quote"] and row["locator"].startswith(u"p.2 §4")


# ----------------------------------------------------------------------------- Latin pages

def test_short_last_line_of_a_full_width_paragraph_stays_with_it(make_case):
    abstract = ("Abstract. We study cobalt catalysts on alumina for low temperature synthesis and report how the "
                "particle size changes the conversion and the selectivity of the reaction. The best sample "
                "reached a conversion of 87.5 percent, which closes the gap.")
    pages = [{"top": [("title", "Cobalt Particle Size and Fischer-Tropsch Activity"), ("p", abstract)],
              "left": [("h1", "1 Introduction"), ("p", EN_LEFT * 3)],
              "right": [("p", EN_RIGHT * 3), ("h1", "2 Methods"), ("p", EN_RIGHT)]}]
    case = prepared(make_case, pages)
    assert case.index()["documents"][0]["layout"]["two_column_pages"] == [1]
    block = case.block("We study cobalt catalysts")
    assert block["text"].startswith("Abstract.") and block["text"].endswith("which closes the gap.")
    assert headings(case) == ["1 Introduction", "2 Methods"]


def test_italic_numbered_subheadings_are_headings_and_list_items_are_not(make_case):
    steps = [("p", "1. Wash the support with water"), ("p", "2. Dry the support in air"),
             ("p", "3. Calcine the support at 350 degrees")]
    pages = [[("title", "Catalyst Preparation Routes"),
              ("h1", "1. Introduction"), ("p", EN_LEFT * 2),
              ("h1", "2. Methods"), ("h2", "2.1. Materials"), ("p", EN_RIGHT * 2)] + steps +
             [("p", EN_LEFT), ("h2", "2.2. Reaction tests"), ("p", EN_RIGHT * 2),
              ("h1", "3. Results"), ("p", EN_LEFT * 2)]]
    case = prepared(make_case, pages, style=ITALIC_SUB_STYLE)
    assert headings(case) == ["1. Introduction", "2. Methods", "2.1. Materials", "2.2. Reaction tests", "3. Results"]
    sections = dict((s["title"], s) for s in case.index()["sections"])
    assert sections["2.1. Materials"]["level"] == 2
    for needle in ("Wash the support", "Dry the support", "Calcine the support"):
        assert case.block(needle)["type"] in ("list", "para"), needle
    assert sections[case.index()["sections"][-1]["title"]]["title"] == "3. Results"


def test_table_cell_sharing_words_with_a_bookmark_is_not_a_heading(make_case):
    toc = [[1, "1 Introduction", 1], [1, "2 Dataset", 1], [1, "3 Methods", 1], [1, "4 Results", 1],
           [1, "5 Conclusion", 1]]
    pages = [[("title", "A Paper With Bookmarks"),
              ("h1", "1 Introduction"), ("p", EN_LEFT * 2),
              ("h1", "2 Dataset"), ("p", EN_RIGHT * 2),
              ("h1", "3 Methods"), ("p", EN_LEFT),
              ("h2", "7 Dataset"), ("p", EN_RIGHT * 2),
              ("h1", "4 Results"), ("p", EN_LEFT),
              ("h1", "5 Conclusion"), ("p", EN_RIGHT)]]
    case = prepared(make_case, pages, toc=toc)
    assert headings(case) == ["1 Introduction", "2 Dataset", "3 Methods", "4 Results", "5 Conclusion"]
    assert case.block("7 Dataset")["type"] != "heading"


def test_appendix_headings_after_the_references_keep_their_text_out_of_the_reference_list(make_case):
    pages = [[("title", "A Paper With An Appendix"),
              ("h1", "1 Introduction"), ("p", EN_LEFT * 2),
              ("h1", "2 Results"), ("p", EN_RIGHT * 2),
              ("h1", "References"),
              ("p", "[1] Smith J, Lee K. Cobalt particle size effects. J. Catal. 2019, 370, 1-10."),
              ("p", "[2] Lee K. Fischer-Tropsch reactors. Chem. Eng. J. 2020, 400, 125-140."),
              ("h1", "A Additional Details"),
              ("h2", "A.1 Catalyst Characterization"),
              ("p", "The samples were characterized by nitrogen physisorption."),
              ("h2", "A.2 Reactor Setup"),
              ("p", EN_RIGHT)]]
    case = prepared(make_case, pages)
    found = headings(case)
    for title in ("A Additional Details", "A.1 Catalyst Characterization", "A.2 Reactor Setup"):
        assert title in found, title
    sections = dict((s["id"], s) for s in case.index()["sections"])
    detail = case.block("characterized by nitrogen physisorption")
    assert detail["type"] == "para", "appendix text is not filed as a reference entry"
    assert sections[detail["sec"]]["kind"] == "appendix"
    assert sections[detail["sec"]]["title"] == "A.1 Catalyst Characterization"
    assert case.block("Cobalt particle size effects")["type"] == "reference"


# ----------------------------------------------------------------------------- small rules

def test_heading_typefaces_count_as_bold():
    for name in ("ABCDEF+SimHei", "STHeiti-Regular", "FZHei-B01S", "HYHeiTi", u"方正黑体简体", "Times-Bold", "CMBX10"):
        assert is_bold_font(name), name
    for name in ("SimSun", "ABCDEF+STSong", "MicrosoftYaHei", "Helvetica", "TimesNewRomanPSMT", "KaiTi", None):
        assert not is_bold_font(name), name


def test_visual_length_counts_chinese_characters_double():
    assert _vis_len(u"催化剂") == 6
    assert _vis_len("catalyst") == 8
    assert _vis_len(u"Co-9 催化剂") == 11
