# -*- coding: utf-8 -*-
"""R2, R3, R4: what blind run 4 showed about the reading copy and the guidance (T13).

A stand-in agent ran the Skill on a 37-page Traditional Chinese review whose text layer had lost
most of its punctuation. The result fitted the contract, but the copy it had to read from showed
powers as plain digits ('105' for 10 to the 5th), sentences of 700 characters, list items cut at
page breaks, captions typed as text and prose typed as formulas. Each test pins one of the fixes.
The run is described in docs/reports/blind-runs.md.
"""
from __future__ import annotations

import io
import os

from conftest import SUBMISSION, build_pdf
from test_zh_papers import BODY_A, BODY_B, BODY_C, BODY_D, full, headings, manuscript, prepare, sections

import an_index
from an_formats import caption_label
from an_index import split_sentences
from an_verify import evidence_numbers, statement_numbers

TITLE = u"钴颗粒尺寸对费托合成性能的影响规律研究"


# ----------------------------------------------------------------------------- raised text

def raised_case(make_case):
    row1 = [(u"吸收系数为1.07×10", 12.0, 0.0), (u"5", 7.0, 5.0), (u"cm", 12.0, 0.0), (u"-1", 7.0, 5.0),
            (u"，转化率达到87.5%", 12.0, 0.0), (u"12", 7.0, 5.0), (u"，优于文献", 12.0, 0.0),
            (u"[18-20]", 7.0, 5.0), (u"。", 12.0, 0.0)]
    row2 = [(u"通讯作者张伟", 12.0, 0.0), (u"*", 7.0, 5.0), (u"的研究组完成了实验。", 12.0, 0.0)]
    pages = [[(54.0, 72.0, 40, [("center", TITLE), ("row", u"1 引言"), ("para", BODY_A), ("mixed", row1, 24.0),
                                ("mixed", row2), ("row", u"2 结论"), ("para", BODY_C)])]]
    return prepare(make_case, manuscript, pages)


def test_raised_digits_and_signs_are_marked_in_the_reading_copy(make_case):
    case = raised_case(make_case)
    text = case.block(u"吸收系数")["text"]
    assert u"1.07×10^5cm^-1" in text, "a power and a unit exponent are not glued to the digits before them"
    assert u"87.5%^12" in text, "a citation mark after a number is told apart from the number"


def test_raised_brackets_and_footnote_signs_get_no_mark(make_case):
    case = raised_case(make_case)
    text = case.block(u"吸收系数")["text"]
    assert u"优于文献[18-20]。" in text, "a bracketed citation cannot be read as part of a number"
    assert u"张伟*的研究组" in text
    assert text.count("^") == 3


def test_number_check_reads_a_power_the_way_it_is_written():
    assert statement_numbers(u"吸收系数 1.07×10⁵ cm⁻¹") == [("1.07", "1.07")], "10 and 5 are a base and an exponent"
    assert statement_numbers(u"吸收系数 1.07×10^5 cm^-1") == [("1.07", "1.07")]
    assert [n for n, _ in statement_numbers(u"阿伏伽德罗常数 6.02×10²³")] == ["6.02", "23"]
    evidence = evidence_numbers(u"吸收系数为1.07×10^5cm^-1，转化率达到87.5%^12")
    assert set(["1.07", "10", "5", "87.5", "12"]) <= evidence
    assert "105" not in evidence, "the corrupted reading is not in the evidence any more"
    assert "23" in evidence_numbers(u"6.02 × 10^23 mol^−1")


def test_note_that_writes_the_power_passes_and_the_glued_digits_fail(make_case):
    case = raised_case(make_case)
    tag = case.sentence_tag(u"吸收系数")
    for summary, ok in ((u"吸收系数为 1.07×10⁵ cm⁻¹，转化率 87.5% ", True), (u"吸收系数为 1.07×10^5 cm^-1 ", True),
                        (u"吸收系数为 1.07×105 ", False)):
        case.draft({"contract": {"summary": summary + tag, "status": "@status"},
                    "missing": [{"field": f, "kind": "not_reported", "note": u"示例未填", "searched": [u"资助"]}
                                for f in ("section_summaries", "paper_card", "knowledge_points", "funding")]})
        code, out = case.run("check")
        assert (code == 0) is ok, out
        if not ok:
            assert "number_not_in" in out and "105" in out


# ----------------------------------------------------------------------------- sentences

def test_sentence_ends_before_a_raised_citation_mark():
    text = "We evaluate on the GLUE benchmark.^12 The results are shown in Table 1.^3,4 We then discuss them."
    parts = [text[a:b].strip() for a, b in split_sentences(text)]
    assert parts == ["We evaluate on the GLUE benchmark.^12", "The results are shown in Table 1.^3,4",
                     "We then discuss them."]


def test_run_on_chinese_sentence_is_cut_into_citable_pieces():
    clause = u"推拉型分子通过给体与受体之间的电荷转移降低激发能 使吸收向长波方向移动， "
    text = clause * 16 + u"其合成路线也最为成熟。"
    assert len(text) > 600
    spans = split_sentences(text)
    sizes = [b - a for a, b in spans]
    assert len(spans) >= 5 and max(sizes) <= 260 and min(sizes) >= 40, sizes
    assert "".join(text[a:b] for a, b in spans) == text, "nothing is lost or reordered"
    assert all(text[b - 1] in u"， 。" for a, b in spans), "pieces end at a clause boundary"


def test_sentences_of_ordinary_length_are_left_whole():
    zh = u"费托合成是把合成气转化为液体烃类燃料的重要途径，钴基催化剂因其高活性、高链增长能力和低水煤气变换活性，成为低温费托合成的首选体系。"
    assert split_sentences(zh * 2) == [[0, len(zh)], [len(zh), 2 * len(zh)]]
    en = ("The conversion rises with the temperature for every catalyst in this study, and the selectivity to heavy "
          "hydrocarbons stays above eighty percent over the whole range that was tested here, which is why the "
          "authors conclude that the optimum particle size does not depend on the temperature in this window, "
          "at least for the alumina support that was used throughout the work described in this section.")
    assert len(en) > 300 and split_sentences(en) == [[0, len(en)]], "a long English sentence is not cut"


# ----------------------------------------------------------------------------- lists and paragraphs

def hanging(text, first=38, later=36):
    """Rows of a list item: the first at the bullet, the later ones further in."""
    rows = [("mixed", [(text[:first], 12.0, 0.0)], 18.0)]
    rest = text[first:]
    while rest:
        rows.append(("mixed", [(rest[:later], 12.0, 0.0)], 42.0))
        rest = rest[later:]
    return rows


def test_list_item_cut_by_a_page_break_is_one_block(make_case):
    item = u"(d) " + full(BODY_C, 53, rows=2, indent=0)   # 4 + 106 glyphs: three full rows, the last one open
    assert len(item) == 110 and item[-1] not in u"。，；、"
    rest = u"件中适度的电荷转移可以产生预极化的激子，从而促进界面上的电荷分离。"
    page1 = [("center", TITLE), ("row", u"1 引言"), ("para", BODY_A)] + hanging(item)
    page2 = [("mixed", [(rest, 12.0, 0.0)], 42.0), ("row", u"2 结论"), ("para", BODY_D)]
    case = prepare(make_case, manuscript, [[(54.0, 72.0, 40, page1)], [(54.0, 72.0, 40, page2)]])
    block = case.block(u"(d) ")
    assert block["type"] == "list"
    assert block["text"].replace(" ", "").endswith(rest), "the rows on the next page belong to the item"
    assert block["page"] == 1 and block["page_end"] == 2
    assert headings(case) == [u"1 引言", u"2 结论"]


def test_closing_bracket_at_a_line_end_does_not_end_the_paragraph(make_case):
    first = (u"(a) 合成策略相对简单：分子骨架可透过多种合成手段实现共轭基团之间的耦合反应或者其他反应")[:34] + u"（偶联）"
    assert len(first) == 38
    item = first + u"或缩合，典型的方法包括过渡金属催化的交叉偶联反应以及芳香环的氧化偶联反应等。"
    page = [("center", TITLE), ("row", u"1 引言"), ("para", BODY_A)] + hanging(item) + [("row", u"2 结论"),
                                                                                       ("para", BODY_D)]
    case = prepare(make_case, manuscript, [[(54.0, 72.0, 40, page)]])
    block = case.block(u"(a) 合成策略")
    assert u"或缩合" in block["text"], "the row after '（偶联）' is still the same list item"


def test_citation_number_at_a_line_start_is_not_a_reference_entry(make_case):
    row1 = (u"典型的设计平台包括紫质、硼二吡咯甲烷等发色团，它们都可以从分子设计上调控轨域能阶，详见下面")[:36] + u"（见下）"
    assert len(row1) == 40
    para = row1 + u"[43]，二酮吡咯并吡咯和苯并噻二唑也属于这一类，可以实现吸收光谱的红移与展宽。"
    refs = [("row", u"参考文献"),
            ("flush", u"[1] 王强, 刘洋. 钴基费托合成催化剂研究进展[J]. 化工学报, 2020. https://doi.org/10.1000/abc"),
            ("flush", u"[2] 李明, 赵磊. 费托合成反应器研究[J]. 化工进展, 2021, 40(2): 11-20.")]
    page = [("center", TITLE), ("row", u"1 引言"), ("flush", para), ("row", u"2 结论"), ("para", BODY_D)] + refs
    case = prepare(make_case, manuscript, [[(54.0, 72.0, 40, page)]])
    block = case.block(u"典型的设计平台")
    assert u"[43]，二酮吡咯并吡咯" in block["text"] and block["type"] == "para"
    entries = [b for b in case.index()["blocks"] if b["type"] == "reference"]
    assert len(entries) == 2, "an entry that ends in a link still ends where the next number starts"
    assert entries[0]["text"].startswith("[1]") and entries[1]["text"].startswith("[2]")


# ----------------------------------------------------------------------------- captions

def test_caption_with_a_comma_after_its_number():
    assert caption_label(u"圖二， 有機及無機半導體材料的能階圖") == ("Figure", "2")
    assert caption_label(u"图3，实验装置示意图") == ("Figure", "3")
    assert caption_label(u"表2、不同催化剂的反应性能") == ("Table", "2")
    assert caption_label("Table 2, Summary of the reaction results") == ("Table", "2")


def test_sentences_that_start_with_a_figure_number_stay_text():
    assert caption_label(u"图3，给出了不同温度下的转化率") is None
    assert caption_label(u"图2、图3 给出了两种催化剂的结果") is None
    assert caption_label("Figure 2, 3 and 5 show the results for the three catalysts") is None
    assert caption_label("Table 2, shows the results") is None


def test_caption_with_comma_is_listed_among_the_figures(make_case):
    page = [("center", TITLE), ("row", u"1 结果"), ("para", BODY_A),
            ("center", u"图二，有机及无机半导体材料的能阶图"), ("para", BODY_B), ("row", u"2 结论"), ("para", BODY_C)]
    case = prepare(make_case, manuscript, [[(54.0, 72.0, 40, page)]])
    block = case.block(u"图二，")
    assert block["type"] == "caption" and block["label"] == "Figure 2"
    assert [f["label"] for f in case.index()["figures"]] == ["Figure 2"]


# ----------------------------------------------------------------------------- formula or prose

def test_what_counts_as_formula_material():
    mathy = an_index._mathy
    for prose in ("F1 score of 91.0%.", "et al., 2013).", u"as Ti ∈R^H.", u"造成吸收峰的消光係數（ε）下降", "(a) (b)",
                  "i.e., 3072 for the H = 768 and 4096 for the H = 1024."):
        assert not mathy(prose), prose
    for formula in (u"KEv = 1 − 3", "x = 2y + 1", u"σ(t) = Wx + b", u"∑ w = 1"):
        assert mathy(formula), formula


def test_sentence_that_leads_up_to_its_formula_is_text(make_case):
    lead = u"这里A指的是吸光度，在分子溶液状态下，吸光度可依照比尔定律来表示，如下式：A = kbc (6)"
    page = [("center", TITLE), ("row", u"1 原理"), ("para", BODY_A), ("para", lead), ("para", BODY_B),
            ("row", u"2 结论"), ("para", BODY_C)]
    case = prepare(make_case, manuscript, [[(54.0, 72.0, 40, page)]])
    block = case.block(u"比尔定律")
    assert block["type"] == "para", "prose with a formula at its end is read as prose"
    assert "kbc" in block["text"] and "(6)" in block["text"]


def raw(kind, text, page=1, **extra):
    entry = {"type": kind, "text": text, "page": page, "level": None, "label": None}
    entry.update(extra)
    return entry


def test_loose_pieces_next_to_a_table_caption_are_the_table():
    """Table 4 of the BERT paper: rows with few letters looked like formula pieces."""
    blocks = [raw("para", "The results on the development set are given below for all of the systems that we compare " * 2),
              raw("table", "System | Dev | Test\nESIM+GloVe | 51.9 52.7\nESIM+ELMo | 59.1 59.2\nOpenAI GPT | - | 78.0"),
              raw("table", u"Human (expert)† | - | 85.0\nHuman (5 annotations)† | - | 88.0"),
              raw("caption", "Table 4: SWAG Dev and Test accuracies.", label="Table 4")]
    out = an_index._postprocess_raw(blocks)
    assert [b["type"] for b in out] == ["para", "table", "caption"]
    assert "ESIM+GloVe" in out[1]["text"] and "Human (expert)" in out[1]["text"]


def test_loose_pieces_that_hold_a_numbered_formula_are_one_equation():
    blocks = [raw("para", u"其中各项的含义见上文，电子注入的速率可以写成下面的形式，它决定了开路电压的大小。"),
              raw("para", u"𝐽𝑖𝑛𝑗 = 𝑘𝑟𝑒𝑐"), raw("table", u"−]) (9)"), raw("para", u"𝑛𝑐,0[𝐼3"),
              raw("para", u"由此可见，降低复合速率常数是提高开路电压的直接途径，这一点在后面的分子设计中反复出现。")]
    out = an_index._postprocess_raw(blocks)
    assert [b["type"] for b in out] == ["para", "equation", "para"]
    assert out[1]["label"] == "Eq. (9)"


# ----------------------------------------------------------------------------- headings

def test_heading_with_a_raised_run_and_its_bookmark():
    assert an_index.toc_key("A.4 S^2 ACTIVATION") == an_index.toc_key("A.4 S2 Activation")
    assert an_index._NOT_IN_HEADING.search("3.3 Separable S^2 activation") is None
    assert an_index._NOT_IN_HEADING.search(u"S A ,2 ( 0, \uf077 ) \uf07b") is not None, "undecoded glyphs: a formula"


def test_keyword_label_on_its_own_row_opens_the_keyword_part(make_case):
    page = [("center", TITLE), ("row", u"摘要"), ("para", BODY_A), ("row", u"关键词"),
            ("row", u"费托合成 钴基催化剂 颗粒尺寸 结构敏感性"), ("row", u"一 引言"), ("para", BODY_B),
            ("row", u"二 结论"), ("para", BODY_C)]
    case = prepare(make_case, manuscript, [[(54.0, 72.0, 40, page)]])
    found = sections(case)
    assert found[u"关键词"]["kind"] == "front"
    assert case.block(u"结构敏感性")["text"].startswith(u"费托合成"), "the label is not glued to the keywords"
    assert found[u"摘要"]["kind"] == "abstract" and found[u"一 引言"]["kind"] == "body"


def test_title_of_a_printed_mail_is_not_taken_for_the_paper_title():
    usable = an_index._usable_meta_title
    assert usable(u"靜宜大學G-mail 郵件 - [化學季刊] 稿件接受刊登通知_chem.202512_83(4).008") is None
    assert usable("Re: your manuscript") is None and usable(u"转发：稿件修改意见") is None
    assert usable("Email Classification with Transformers") == "Email Classification with Transformers"


# ----------------------------------------------------------------------------- what the commands print

LONG_EN = ("The catalyst was tested for more than one hundred hours in the fixed-bed reactor and the conversion of "
           "carbon monoxide stayed close to its initial value while the selectivity to heavy hydrocarbons did not "
           "change within the error of the analysis, and this held for every temperature that was tried, ") * 4 + \
          "which is why the authors call the catalyst stable under the conditions of this study."


def test_quote_cut_for_length_says_so(make_case):
    paper = u"# A Stability Study\n\n## 1 Results\n\n" + LONG_EN + u"\n\nThe conversion was 87.5% at 240 degrees.\n"
    case = make_case(contract=["summary", "evidence", "status"], paper=paper)
    case.run("prepare")
    long_block = case.block("which is why the authors")
    short_tag = case.sentence_tag("87.5%")
    assert len(long_block["text"]) > 700 and len(long_block["sents"]) == 1
    case.draft({"contract": {"summary": u"催化剂在本研究条件下稳定 [@%s]；转化率 87.5%% %s" % (long_block["id"], short_tag)}})
    assert case.run("check")[0] == 0
    case.run("finalize")
    rows = dict((r["block"], r) for r in case.result()["evidence"])
    cut = rows[long_block["id"]]
    assert cut["quote_truncated"] is True and cut["quote_chars"] == len(long_block["text"])
    assert cut["quote"].endswith(u"…") and long_block["text"].startswith(cut["quote"][:-1])
    whole = [r for r in rows.values() if r is not cut][0]
    assert "quote_truncated" not in whole and whole["verbatim"] is True


def test_check_counts_every_missing_declaration(ready_case):
    code, out = ready_case.run("check")
    assert code == 0
    assert "left to a missing declaration: 1" in out and "missing declarations in all: 1" in out


def test_show_keeps_a_reduced_size_and_ends_with_the_drafting_rule(make_case):
    case = make_case()
    case.run("prepare", "--manual")
    code, out = case.run("show", "--max-chars", "600")
    assert "NEXT:" in out and "--max-chars 600" in out, "the continuation keeps the size the host can take"
    code, out = case.run("show", "--from", "B001")
    assert "END of selection" in out
    assert u"每次 write 不超过四千字" in out and "draft.part2.json" in out


def test_manual_page_states_the_write_limit_and_the_raised_mark():
    """These rules belong to the hand-written draft; the guided steps print theirs where they apply."""
    text = io.open(os.path.join(SUBMISSION, "references", "manual-draft.md"), encoding="utf-8").read()
    assert u"每次 write 不超过四千字" in text and "16384" in text
    assert "draft.part2.json" in text and "draft.part3.json" in text
    assert u"`^` 表示后面的字符在原文里是上标" in text
    assert "CASE LABELS" in text and "LABEL CHECK" not in text
    assert "16384" in io.open(os.path.join(SUBMISSION, "SKILL.md"), encoding="utf-8").read()


def test_guided_step_explains_the_raised_mark_and_table_rows_where_the_source_has_them(make_case):
    paper = (u"# 表与上标\n\n## 摘要\n\n本文测量了三种样品的面积。\n\n## 1 结果\n\n样品的比表面积为 215 m^2/g，孔径分布见下表。\n\n"
             u"| 样品 | 面积 |\n| --- | --- |\n| A | 215 |\n| B | 190 |\n\n面积越大活性越高。\n\n## 参考文献\n\n[1] 某人. 某文. 2020.\n")
    case = make_case(paper=paper)
    case.run("prepare")
    code, out = case.run("step")
    assert "table" in out and u"| 分隔单元格" in out, out[:600]
    if "^" in out.split(u"这一步怎么写")[0]:
        assert u"^ 表示后面的字符在原文里是上标" in out
    plain = make_case(paper=u"# 朴素的论文\n\n## 摘要\n\n本文研究了一个问题。\n\n## 1 结果\n\n转化率达到 87.5%。温度降低时转化率下降。\n\n"
                            u"## 参考文献\n\n[1] 某人. 某文. 2020.\n")
    plain.run("prepare")
    code, out = plain.run("step")
    assert u"| 分隔单元格" not in out and u"是上标" not in out, "a rule is printed only where the source needs it"


def test_source_blocks_file_explains_the_raised_mark(make_case):
    case = make_case()
    case.run("prepare")
    case.draft({"contract": {"summary": u"9 nm 催化剂转化率最高，为 87.5% " + case.sentence_tag("highest CO conversion")}})
    case.run("finalize")
    head = io.open(os.path.join(case.out, "source_blocks.txt"), encoding="utf-8").read(600)
    assert "^" in head and u"上标" in head


def test_page_without_raised_text_gets_no_mark(make_case):
    text = ("The conversion rises with the temperature for every catalyst in this study, and the selectivity "
            "to heavy hydrocarbons stays above eighty percent over the whole range that was tested here. ")
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"),
              [[("title", "Cobalt Particle Size and Activity"), ("h1", "1 Introduction"), ("p", text * 2),
                ("h1", "2 Conclusion"), ("p", text)]])
    assert case.run("prepare")[0] == 0
    assert headings(case) == ["1 Introduction", "2 Conclusion"]
    assert "^" not in " ".join(b["text"] for b in case.index()["blocks"])
