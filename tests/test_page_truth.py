# -*- coding: utf-8 -*-
"""R10: what the index makes of real pages, checked against what a reader sees on them.

Every expectation below was written down while looking at a rendering of the page, with the blocks
of the index drawn on it (tools/page_overlay.py), not copied from the output of the program. The
kinds of expectation follow the unit tests of olmOCR-Bench (present, absent, order, table cell) and
the expectation files of DeepPaperNote (labels, starts and ends of captions).

The three papers are those of the bench cases. They are not stored in the repository: fetch them
with `python bench/fetch_papers.py`. A test is skipped, by name, when its paper is not there.
What the review found and could not fix is in docs/reports/multimodal-review.md, "Known gaps".
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
from contextlib import redirect_stdout

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAPERS = {
    "mace": "bench/cases/mace/input/materials/mace.pdf",                 # arXiv:2206.07697v2, English, one column
    "novelty": "bench/cases/zh-novelty/input/materials/paper.pdf",       # arXiv:2512.18979v1, Chinese journal template
    "review": "bench/cases/zh-review/input/materials/review.pdf",        # arXiv:2512.24678v1, Traditional Chinese review
}
_CACHE = {}


def squeeze(text):
    return re.sub(r"\s+", "", text or "")


def index_of(name, tmp_path_factory):
    """The index of one paper, built once per test session through the command line of the Skill."""
    if name in _CACHE:
        return _CACHE[name]
    pdf = os.path.join(ROOT, PAPERS[name].replace("/", os.sep))
    if not os.path.isfile(pdf):
        pytest.skip("%s is not here; run python bench/fetch_papers.py" % PAPERS[name])
    pytest.importorskip("fitz")
    import anchornote

    folder = str(tmp_path_factory.mktemp("truth-" + name))
    materials = os.path.join(folder, "input", "materials")
    os.makedirs(materials)
    shutil.copyfile(pdf, os.path.join(materials, os.path.basename(pdf)))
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
        index = json.load(fh)
    _CACHE[name] = (index, sink.getvalue())
    return _CACHE[name]


@pytest.fixture
def mace(tmp_path_factory):
    return index_of("mace", tmp_path_factory)[0]


@pytest.fixture
def novelty(tmp_path_factory):
    return index_of("novelty", tmp_path_factory)[0]


@pytest.fixture
def review(tmp_path_factory):
    return index_of("review", tmp_path_factory)[0]


def find(index, needle, page=None, btype=None):
    """The first block that holds `needle` (white space ignored), optionally on a page and of a type."""
    wanted = squeeze(needle)
    for block in index["blocks"]:
        if wanted in squeeze(block["text"]) and (page is None or block["page"] <= page <= block["page_end"]) \
                and (btype is None or block["type"] == btype):
            return block
    raise AssertionError("no %s block%s holds %r" % (btype or "", (" on page %d" % page) if page else "", needle))


def position(index, needle):
    """(number of the block, offset in it) of the first place where `needle` stands."""
    wanted = squeeze(needle)
    for number, block in enumerate(index["blocks"]):
        at = squeeze(block["text"]).find(wanted)
        if at >= 0:
            return number, at
    raise AssertionError("nothing holds %r" % needle)


def in_order(index, *needles):
    places = [position(index, n) for n in needles]
    assert places == sorted(places), list(zip(needles, places))


def rows_of(block):
    return [[squeeze(cell) for cell in row.split(" | ")] for row in block["text"].split("\n")]


def has_row(block, *cells):
    wanted = [squeeze(c) for c in cells]
    assert wanted in rows_of(block), "no row %s in %s" % (wanted, block["id"])


# ============================================================================= MACE, arXiv:2206.07697v2

def test_mace_page_4_headings_and_reading_order(mace):
    heading = find(mace, "The MACE Architecture", page=4, btype="heading")
    assert heading["text"] == "4 The MACE Architecture" and heading["level"] == 1
    in_order(mace, "Our MACE model follows the general framework", "where the u functions are learnable",
             "Message Construction", "This simplified operation is much cheaper",
             "The key operation of MACE is the efficient construction")


def test_mace_page_4_has_four_numbered_formulas(mace):
    labels = [b.get("label") for b in mace["blocks"] if b["type"] == "equation" and b["page"] == 4]
    assert labels == ["Eq. (7)", "Eq. (8)", "Eq. (9)", "Eq. (10)"]
    assert not [b for b in mace["blocks"] if b["type"] == "table" and b["page"] == 4], "equation (8) is not a table"


def test_mace_paragraph_with_tall_inline_formulas_is_whole(mace):
    paragraph = find(mace, "where the coupling coefficients", page=4)
    assert paragraph["type"] == "para"
    for part in ("(details in A.3) ensuring that", "(k) of", "is a given correlation order"):
        assert squeeze(part) in squeeze(paragraph["text"]), part
    # it goes on at the top of page 5 and ends with the sentence about the equations it absorbs
    assert paragraph["page_end"] == 5 and paragraph["text"].rstrip().endswith("(9) and (8).")


def test_mace_page_8_captions_are_complete(mace):
    one = find(mace, "Table 1: Mean absolute errors on the rMD17 dataset", page=8, btype="caption")
    assert one["label"] == "Table 1" and one["text"].rstrip().endswith("trained on just 50 configurations.")
    two = find(mace, "Table 2: Root-mean-square errors on the 3BPA dataset", page=8, btype="caption")
    assert two["label"] == "Table 2" and two["text"].rstrip().endswith("custom implementations.")
    heading = find(mace, "3BPA: Extrapolation to Out-of-domain Data", page=8, btype="heading")
    assert heading["text"].startswith("5.3.2") and heading["level"] == 3


def test_mace_table_2_cell_by_cell(mace):
    table = find(mace, "Allegro (L=3)", page=8, btype="table")
    has_row(table, "", "", "Allegro (L=3)", "NequIP (L=3)", "NequIP (L=3)", "BOTNet (L=3)", "MACE (L=0)", "MACE (L=1)", "MACE (L=2)")
    has_row(table, "Code", "", "allegro [36]", "nequip [5]", "mace", "mace", "mace", "mace", "mace")
    has_row(table, "300 K", "E", "3.84 (0.08)", "3.3 (0.1)", "3.1 (0.1)", "3.1 (0.13)", "4.5 (0.25)", "3.4 (0.2)", "3.0 (0.2)")
    has_row(table, "", "F", "12.98 (0.17)", "10.8 (0.2)", "11.3 (0.2)", "11.0 (0.14)", "14.6 (0.5)", "10.3 (0.3)", "8.8 (0.3)")
    has_row(table, "1200 K", "E", "42.57 (1.46)", "38.5 (1.6)", "40.8 (1.3)", "39.1 (1.1)", "37.1 (0.8)", "31.7 (0.5)", "29.8 (1.0)")
    has_row(table, "", "F", "82.96 (1.77)", "76.2 (1.1)", "86.4 (1.5)", "81.1 (1.5)", "81.6 (3.89)", "67.8 (1.8)", "62.0 (0.7)")
    # the two models without a value keep their place: the cells hold a dash, the columns do not shift
    has_row(table, "Dihedral Slices", "E", "-", "-", "23.2", "16.3 (1.5)", "12.3 (0.8)", "11.5 (0.6)", "7.8 (0.6)")
    has_row(table, "Time latency [ms]", "", "-", "-", "103.5", "101.2", "10.5", "17.5", "24.3")
    assert len(rows_of(table)) == 11 and len(table["sents"]) == 11, "one citable row per row of the table"


def test_mace_paragraph_runs_over_the_page_break_and_page_numbers_are_gone(mace):
    paragraph = find(mace, "the state of the art for some molecules, particularly those with the highest errors", page=8)
    assert (paragraph["page"], paragraph["page_end"]) == (7, 8) and len(paragraph["boxes"]) == 2
    assert paragraph["text"].rstrip().endswith("MACE outperformed NequIP for most molecules.")
    assert not [b for b in mace["blocks"] if b["text"].strip() in ("4", "8")], "page numbers are furniture"


def test_mace_paragraph_runs_past_the_chart_at_the_top_of_page_6(mace):
    """Page 5 ends '... We observe that the increase in body' and page 6 opens with the chart of Figure 1,
    whose tick labels read like a formula; the paragraph goes on under the caption with 'order through
    non-linearities ...'."""
    paragraph = find(mace, "Furthermore, we compare BOTNet", page=5)
    assert (paragraph["page"], paragraph["page_end"]) == (5, 6)
    assert "the increase in body order through non-linearities within the update" in paragraph["text"]


# ============================================================================= arXiv:2512.18979v1 (Chinese journal)

def test_novelty_front_matter(novelty):
    assert novelty["documents"][0]["title"] == u"基于知识“非常规重组”的学术论文新颖性测度指标研究"
    abstract = find(novelty, "Abstract: The advancement of science")
    # the abstract ends page 1 at '(β' and goes on at the top of page 2
    assert (abstract["page"], abstract["page_end"]) == (1, 2)
    assert squeeze(u"(β=0.027,p<0.001), which means that a greater number of references") in squeeze(abstract["text"])
    assert find(novelty, u"收稿日期", page=1)["type"] == "footnote"
    assert find(novelty, "Key words: references")["id"] != abstract["id"]
    for furniture in (u"作者等：标题", u"情报学报第xx卷"):
        assert not [b for b in novelty["blocks"] if squeeze(furniture) in squeeze(b["text"]) and b["page"] > 1], furniture


def test_novelty_headings_as_printed(novelty):
    """The paper numbers its sections 1, 2, 2.1, 1.2, 2, 2.1 ...: the index keeps what is printed."""
    headings = [b["text"] for b in novelty["blocks"] if b["type"] == "heading" and b["page"] <= 5]
    assert headings == [u"1 引言", u"2 新颖性指标设计与研究思路", u"2.1 指标设计", u"1.2 研究思路", u"2 研究结果",
                        u"2.1 时间与分组对论文新颖性的影响", u"2.2 研究领域对论文新颖性的影响"]


def test_novelty_page_3_figure_formula_and_footnote(novelty):
    caption = find(novelty, u"图1 三种不同类型的知识组合情况", page=3, btype="caption")
    assert caption["label"] == "Figure 1" and squeeze(u"不存在引用行为(KEv=1)。") in squeeze(caption["text"])
    assert find(novelty, u"KE 指标在线计算", page=3)["type"] == "footnote"
    formula = [b for b in novelty["blocks"] if b["type"] == "equation" and b["page"] == 3]
    assert len(formula) == 1 and "KE" in formula[0]["text"] and "2L" in formula[0]["text"]
    in_order(novelty, u"其中，L 表示论文v 的参考文献之间存在引用关系的数量", u"图1 三种不同类型的知识组合情况", u"1.2 研究思路",
             u"Science 和Nature 两本期刊在学术界具有较高的名望")


def test_novelty_table_1_cell_by_cell(novelty):
    caption = find(novelty, u"表1 不同学科论文新颖性的基本情况", page=5, btype="caption")
    assert caption["label"] == "Table 1"
    table = find(novelty, u"样本量", page=5, btype="table")
    assert rows_of(table) == [[squeeze(c) for c in row] for row in (
        (u"研究领域", u"样本量", u"均值", u"标准差", u"中位数", u"下四分位", u"上四分位"),
        (u"物理科学", "8509", "0.561", "0.157", "0.558", "0.482", "0.637"),
        (u"生命科学", "5101", "0.538", "0.118", "0.544", "0.471", "0.610"),
        (u"健康科学", "3511", "0.555", "0.161", "0.557", "0.478", "0.638"),
        (u"社会科学", "2903", "0.649", "0.264", "0.646", "0.545", "0.793"))]


def test_novelty_table_2_runs_over_the_page_break_with_its_header(novelty):
    caption = find(novelty, u"表2 不同领域论文新颖性的Tukey HSD 检验", page=5, btype="caption")
    assert caption["label"] == "Table 2"
    table = find(novelty, u"拒绝原假设", page=5, btype="table")
    assert (table["page"], table["page_end"]) == (5, 6), "the rows on page 6 belong to the table that starts on page 5"
    rows = rows_of(table)
    assert rows[0] == [squeeze(c) for c in (u"组1", u"组2", u"均差*", u"校正p", u"下限", u"上限", u"拒绝原假设")]
    assert rows[1] == [squeeze(c) for c in (u"健康科学", u"生命科学", "-0.018", "0.000", "-0.027", "-0.008", "TRUE")]
    assert all(len(row) == 7 for row in rows[:7]), "every row has the seven columns of the header"


def test_novelty_paper_is_told_about_its_formula(tmp_path_factory):
    out = index_of("novelty", tmp_path_factory)[1]
    assert "FORMULAS:" in out, "the cube root of this formula is lost in the text layer: prepare must say so"


# ============================================================================= arXiv:2512.24678v1 (Traditional Chinese review)

def test_review_is_recognised_as_a_review(review):
    kind = review["paper_kind"]
    assert kind["kind"] == "review" and kind["signals"]


def test_review_page_7_paragraphs(review):
    """The needles are runs of characters without symbols or marks: in this file the text layer writes
    the Greek letters as mathematical italics and its punctuation differs from what the page shows."""
    first = find(review, u"為莫耳消光係數", page=7)
    assert first["type"] == "para"
    in_order(review, u"為莫耳消光係數", u"指的是吸收係數", u"另一個重要的太陽能電池參數", u"由上述說明可知")
    last = find(review, u"材料分子的吸光性質與光收成效率", page=7)
    assert (last["page"], last["page_end"]) == (7, 8), "the paragraph goes on at the top of page 8"


# ============================================================================= seen by the independent page judges
# (docs/reports/page-judges/V2.md; each line below was a finding there before it was fixed)

def test_mace_raised_greek_letter_keeps_its_caret(mace):
    paragraph = find(mace, "A significant limitation of existing atomic environment representations", page=6)
    assert u"correlation order ν as S^ν." in paragraph["text"], "the page shows S with a raised ν, not 'Sν'"


def test_mace_page_17_table_of_tensor_shapes_is_a_table(mace):
    blocks = [b for b in mace["blocks"] if b["page"] == 17 and "[N_edges, N_channels, N_basis]" in b["text"]]
    assert len(blocks) == 1 and blocks[0]["type"] == "table", [(b["id"], b["type"], b.get("label")) for b in blocks]
    rows = rows_of(blocks[0])
    assert rows[0][0] == "Tensor" and "Shapes" in rows[0] and rows[0][-1] == "Equation"
    assert ["R(t)", "[N_edges,N_channels,N_basis]", "(8)"] in rows
    assert not [b for b in mace["blocks"] if b["page"] == 17 and b["type"] == "equation" and b.get("label") == "Eq. (10)"]


def test_review_units_keep_their_minus_signs(review):
    """Page 3 shows 10⁵ M⁻¹ cm⁻¹. The minus signs are set in the Symbol font; the text layer holds a
    private-use code for them, which read as 'M1 cm1'."""
    paragraph = find(review, u"其性能皆取決於吸光材料能否有效覆蓋此能量範圍", page=3)
    assert u"10^5 M^−1 cm^−1" in paragraph["text"], paragraph["text"][200:330]
    text = "".join(b["text"] for b in review["blocks"])
    assert not re.search(u"[\uf020-\uf0ff]", text), "no Symbol-font code is left unread"


def test_review_says_that_its_punctuation_is_not_that_of_the_page(review):
    """Pages 3, 5, 12, 20 and 28 show full stops and enumeration commas throughout; the text layer of this
    file has almost none. The program cannot put them back, so it has to say so."""
    document = review["documents"][0]
    assert document["layout"].get("punctuation_unreliable") is True
    assert any("full stop" in w for w in document["diag"]["warnings"])
    assert any("punctuation" in t for t in document["diag"]["human_takeover"])


def test_novelty_keeps_its_full_stops(novelty):
    """Keep: a Chinese paper whose text layer is sound gets no such warning."""
    document = novelty["documents"][0]
    assert "punctuation_unreliable" not in document["layout"]
    assert not any("full stop" in w for w in document["diag"].get("warnings") or [])
