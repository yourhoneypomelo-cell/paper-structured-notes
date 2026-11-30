# -*- coding: utf-8 -*-
"""R3, R4: defects that a review against page images and an independent corpus showed (T17).

Each test rebuilds, as a small PDF, the page layout of a real paper where the index went wrong. The
real pages are named in docs/reports/multimodal-review.md; the papers themselves are not in the
repository, so the layouts are redrawn here with the same pieces: where each run of text stands,
its size, and what shares a row with what.
"""
from __future__ import annotations

import json
import os

import pytest

from conftest import fitz_or_skip

from an_formats import caption_label

BODY = ("The model is trained on the full corpus and evaluated on held-out tasks under the same budget, "
        "and every run is repeated with three seeds so that the reported numbers are averages. ")


def put(page, x, y, text, size=10.0, font="helv"):
    """One run of text with its baseline at y: it arrives in the index as one piece of a row."""
    page.insert_text((x, y), text, fontsize=size, fontname=font)
    return x + fitz_or_skip().get_text_length(text, fontname=font, fontsize=size)


def box(page, rect, text, size=10.0, font="helv", align=3):
    """A justified paragraph inside rect; returns the y below its last line."""
    fitz = fitz_or_skip()
    left = page.insert_textbox(fitz.Rect(*rect), text, fontsize=size, fontname=font, align=align)
    assert left >= 0, "the text does not fit its box"
    return rect[3] - left


def new_doc():
    fitz = fitz_or_skip()
    doc = fitz.open()
    return doc, doc.new_page(width=595, height=842)


def save(doc, case, name="paper.pdf"):
    path = os.path.join(case.input, "materials", name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc.save(path)
    doc.close()
    return path


def prepared(make_case, doc):
    case = make_case(paper=None)
    save(doc, case)
    code, out = case.run("prepare")
    assert code == 0, out
    return case


def texts(case, btype=None):
    return [b["text"] for b in case.index()["blocks"] if btype is None or b["type"] == btype]


# ----------------------------------------------------------------------------- captions and sentences about figures

def test_sentence_that_starts_with_a_figure_reference_is_not_a_caption():
    # arXiv:2304.02643 p.11: 'Fig. 13 (left) plots SAM's performance ...' is running text
    assert caption_label(u"Fig. 13 (left) plots SAM\u2019s performance when trained on cumulative data") is None
    assert caption_label("Figure 2 (a) shows the training loss of both models") is None
    assert caption_label("Table 3 (top) reports the results on the unseen tasks") is None
    assert caption_label(u"图 3（a）给出了反应器在不同温度下的转化率") is None


def test_captions_with_panel_marks_stay_captions():
    assert caption_label("Figure 13: Ablation studies of our data engine stages") == ("Figure", "13")
    assert caption_label("Figure 3 (a) Training loss; (b) test loss") == ("Figure", "3")
    assert caption_label(u"图3（a）反应器示意图；（b）温度分布") == ("Figure", "3")
    assert caption_label("Fig. 4 (left) Ground truth, (right) prediction") == ("Figure", "4")


def index_from_lines(pages, width=595.0, height=842.0):
    """The index of a paper given as its line pieces: (text, x0, y0, x1, size[, bold]) per page.

    PyMuPDF decides by itself which runs of a row it reports as one piece, so a layout that depends
    on the pieces (a few small capitals at a row end, two halves of one row) is given here directly,
    with the numbers the real page has.
    """
    import an_index

    doc_pages = []
    for number, lines in enumerate(pages, 1):
        doc_pages.append({"page": number, "width": width, "height": height, "images": 0, "ocr": False, "lines": [
            {"text": l[0], "x0": l[1], "y0": l[2], "x1": l[3], "y1": l[2] + l[4], "size": l[4], "smax": l[4],
             "bold": bool(l[5]) if len(l) > 5 else False, "blk": -1} for l in lines]})
    doc = {"file": "paper.pdf", "kind": "pdf", "extractor": "lines", "sha256": "0" * 64, "bytes": 1,
           "pages": doc_pages, "units": None, "page_count": len(doc_pages), "paged": True, "geometry": True,
           "bold_info": True, "meta": {"title": None, "author": None, "toc": []}, "diag": {}}
    return an_index.build_index([doc])


WORDS = ("the model is trained on the full corpus and evaluated on held out tasks under the same budget and "
         "every run is repeated with three seeds so that the reported numbers are averages over all runs ").split()


def column(x0, x1, y, rows, size=10.0, step=12.0, first=None, last=None):
    """Rows of running text that fill a column; `first` opens it and `last` is its closing row."""
    out = []
    per_row = max(4, int((x1 - x0) / (0.5 * size) / 6))
    for i in range(rows):
        words = " ".join(WORDS[(i * per_row + k) % len(WORDS)] for k in range(per_row))
        if i == 0 and first:
            words = first
        closing = i == rows - 1 and last is not None
        out.append((last if closing else words, x0, y + i * step, x1 if not closing or last.endswith("-") else x0 + 0.6 * (x1 - x0), size))
    return out


def block_with(index, needle, btype=None):
    for block in index["blocks"]:
        if needle in block["text"] and (btype is None or block["type"] == btype):
            return block
    raise AssertionError("no block contains %r" % needle)


def test_caption_whose_row_ends_in_small_capitals_stays_whole():
    """arXiv:2212.10560 p.6, Table 3: the row '... we see that' ends in the piece 'SELF-' set in small
    capitals. The caption was cut there, and its other rows were joined to the paragraph of the left
    column, which ends in a hyphen. Coordinates and sizes are those of the page."""
    lines = [("Evaluation of instruction tuning", 70.0, 30.0, 300.0, 14.0, True),
             ("1 Experimental results", 70.0, 52.0, 200.0, 12.0, True)]
    lines += column(70.0, 290.0, 70.0, 26, 11.0, 13.4, first="Results. We make the following observations from",
                    last="the model does not stop and often generates irrele-")
    y = 70.0
    for row in (("Model", "# Params", "ROUGE-L"), ("T5-LM", "11B", "25.7"), ("GPT3", "175B", "6.8"),
                ("T0", "11B", "33.1"), ("GPT3 + T0 Training", "175B", "37.9"), ("GPT3 SELF-INST (Ours)", "175B", "39.9"),
                ("InstructGPT001", "175B", "40.8"), ("Tk-INSTRUCT", "11B", "46.0")):
        lines += [(row[0], 328.0, y, 328.0 + 5.0 * len(row[0]), 9.0), (row[1], 462.0, y, 478.0, 9.0),
                  (row[2], 498.0, y, 514.0, 9.0)]
        y += 12.0
    lines += [
        ("Table 3: Evaluation results on unseen tasks from SU-", 305.8, 222.1, 526.0, 10.1),
        (u"PERNI (§4.3). From the results, we see that", 306.1, 234.1, 485.7, 10.1),
        (u"①SELF-", 488.6, 235.7, 526.0, 8.0),
        ("INSTRUCT can boost GPT3 performance by a large mar-", 306.1, 246.1, 526.1, 9.9),
        ("gin (+33.1%) and", 306.1, 258.0, 375.0, 9.9),
        (u"②nearly matches the performance of", 377.3, 258.0, 524.4, 9.9),
        ("InstructGPT001. Additionally,", 306.1, 270.0, 424.0, 9.9),
        (u"③it can further improve", 426.5, 270.0, 524.4, 9.9),
        ("the performance even when a large amount of labeled", 306.1, 281.9, 524.4, 10.1),
        ("instruction data is present.", 306.1, 293.9, 411.0, 10.0),
    ]
    lines += column(306.0, 526.0, 328.0, 12, 11.0, 13.4, first="vant and repetitive text, and does not know when",
                    last="which takes tremendous human labeling efforts.")
    index = index_from_lines([lines])
    caption = block_with(index, "Table 3: Evaluation results", "caption")
    assert "INSTRUCT can boost GPT3 performance" in caption["text"], caption["text"]
    assert caption["text"].endswith("instruction data is present.")
    assert u"gin (+33.1%) and ②nearly matches" in caption["text"], "two pieces of one row, in reading order"
    paragraph = block_with(index, "often generates")
    assert "irrelevant and repetitive text" in paragraph["text"], "the word cut at the column end is joined"
    assert "boost GPT3" not in paragraph["text"]


def test_caption_keeps_its_last_line_when_that_line_is_a_formula_and_a_word():
    """arXiv:1506.02640 p.2, Figure 2: '... These predictions are encoded as an' / 'S x S x (B * 5 + C) tensor.'"""
    lines = [("You Only Look Once", 50.0, 40.0, 300.0, 14.0, True)]
    lines += column(50.0, 286.0, 70.0, 22, 10.0, 12.0, last="experiments with the released code.")
    lines += [
        ("Figure 2: The Model. Our system models detection as a regres-", 308.0, 70.0, 545.0, 9.0),
        (u"sion problem. It divides the image into an S × S grid and for each", 308.0, 81.0, 545.0, 9.0),
        ("grid cell predicts B bounding boxes, confidence for those boxes,", 308.0, 92.0, 545.0, 9.0),
        ("and C class probabilities. These predictions are encoded as an", 308.0, 103.0, 545.0, 9.0),
        (u"S × S × (B ∗5 + C) tensor.", 308.0, 114.0, 412.0, 9.0),
    ]
    lines += column(308.0, 545.0, 140.0, 16, 10.0, 12.0, last="that enclose the object in the image.")
    index = index_from_lines([lines])
    caption = block_with(index, "Figure 2: The Model", "caption")
    assert caption["text"].endswith("tensor."), caption["text"][-70:]
    assert "equation" not in [b["type"] for b in index["blocks"]]


def test_caption_with_a_bold_first_sentence_and_lettered_parts_is_one_block():
    """arXiv:2404.02905 p.2, Figure 2: a bold sentence, then '(a) AR applied to language: ...'."""
    lines = column(108.0, 504.0, 72.0, 10, 10.0, 11.0, last="as shown in the figure below.")
    lines += [
        ("Figure 2: Standard autoregressive modeling (AR) vs. our proposed visual autoregressive modeling (VAR).",
         108.0, 219.2, 505.6, 8.9, True),
        ("(a) AR applied to language: sequential text token generation from left to right, word by word; (b) AR applied",
         107.7, 229.1, 504.0, 9.0),
        ("to images: sequential visual token generation in a raster-scan order, from left to right, top to bottom; (c) VAR",
         108.0, 239.1, 504.0, 9.0),
        ("for images: multi-scale token maps are autoregressively generated from coarse to fine scales (lower to higher",
         108.0, 249.0, 504.2, 9.0),
        ("resolutions), with parallel token generation within each scale. VAR requires a multi-scale VQVAE to work.",
         108.0, 259.1, 492.7, 9.0),
        ("1", 108.0, 283.3, 114.0, 12.0, True), ("Introduction", 125.9, 283.3, 190.8, 12.0, True),
    ]
    lines += column(108.0, 504.0, 305.0, 12, 10.0, 11.0, last="encapsulating the essence of the approach.")
    index = index_from_lines([lines], width=612.0, height=792.0)
    caption = block_with(index, "Figure 2: Standard autoregressive", "caption")
    assert "(a) AR applied to language" in caption["text"] and caption["text"].endswith("VQVAE to work.")
    assert block_with(index, "Introduction", "heading")["text"] == "1 Introduction"


# ----------------------------------------------------------------------------- text beside a float

def test_text_that_wraps_around_a_figure_is_not_mixed_with_its_caption(make_case):
    """arXiv:2404.02905 p.2, Figure 3: a narrow column of running text with a figure and its caption
    beside it. Row by row the two were read as one line, so the caption was lost in the paragraph."""
    fitz = fitz_or_skip()
    doc, page = new_doc()
    put(page, 72, 80, "1 Introduction", 13, "hebo")
    y = box(page, (72, 95, 523, 200), BODY * 2, 10)
    left_words = ("Autoregressive modeling requires defining the order of data. Our work reconsiders how to "
                  "order an image: humans typically perceive or create images in a hierarchical manner, first "
                  "capturing the global structure and then local details. This multi-scale, coarse-to-fine nature "
                  "suggests an order for images. Also inspired by the widespread multi-scale designs, we define "
                  "autoregressive learning for images as next-scale prediction, diverging from the conventional "
                  "next-token prediction. Our approach begins by encoding an image into multi-scale token maps.")
    top = y + 14
    bottom = box(page, (72, top, 300, top + 220), left_words, 10)
    # the figure: a few labels inside the plot, then the caption, all to the right of the text
    for label, x, dy in (("ADM", 470, 10), ("MaskGIT", 345, 34), ("RCG", 400, 58), ("DiT", 500, 82)):
        put(page, x, top + dy, label, 7)
    cy = top + 112
    for line in ("Figure 3: Scaling behavior of different model families",
                 "on the ImageNet generation benchmark. The validation",
                 "FID serves as a reference lower bound (1.78). VAR",
                 "reaches an FID of 1.73 with 2B parameters."):
        put(page, 318, cy, line, 9)
        cy += 11
    box(page, (72, max(bottom, cy) + 14, 523, max(bottom, cy) + 120), BODY * 2, 10)
    case = prepared(make_case, doc)
    caption = case.block("Figure 3: Scaling behavior", "caption")
    assert caption["label"] == "Figure 3"
    assert "reference lower bound (1.78)" in caption["text"] and "2B parameters." in caption["text"]
    assert "hierarchical" not in caption["text"]
    paragraph = case.block("Autoregressive modeling requires defining")
    for phrase in ("order of data. Our work reconsiders", "first capturing the global structure",
                   "next-scale prediction, diverging from"):
        assert phrase in paragraph["text"].replace("- ", ""), phrase
    assert "Scaling behavior" not in paragraph["text"] and "MaskGIT" not in paragraph["text"]


def test_two_blocks_of_text_side_by_side_are_read_one_after_the_other(make_case):
    """arXiv:2404.02905 p.6: Algorithm 1 and Algorithm 2 stand side by side on a single-column page."""
    doc, page = new_doc()
    put(page, 72, 80, "3 Method", 13, "hebo")
    y = box(page, (72, 95, 523, 190), BODY * 2, 10) + 16
    left = ["Algorithm 1: Multi-scale encoding", "Inputs: raw image im;", "Hyperparameters: steps K, resolutions;",
            "f = E(im), R = [];", "for k = 1 to K do", "  r = Q(interpolate(f, h, w));", "  R = queue_push(R, r);",
            "Return: multi-scale tokens R;"]
    right = ["Algorithm 2: Multi-scale reconstruction", "Inputs: multi-scale token maps R;",
             "Hyperparameters: steps K, resolutions;", "f = 0;", "for k = 1 to K do", "  r = queue_pop(R);",
             "  z = lookup(Z, r);", "Return: reconstructed image im;"]
    for i, (a, b) in enumerate(zip(left, right)):
        put(page, 72, y + 12 * i, a, 9, "hebo" if i == 0 else "helv")
        put(page, 305, y + 12 * i, b, 9, "hebo" if i == 0 else "helv")
    box(page, (72, y + 120, 523, y + 220), BODY * 2, 10)
    case = prepared(make_case, doc)
    blocks = case.index()["blocks"]
    order = [b["id"] for b in blocks]
    one = case.block("Algorithm 1: Multi-scale encoding")
    two = case.block("Algorithm 2: Multi-scale reconstruction")
    assert "Algorithm 2" not in one["text"] and "Algorithm 1" not in two["text"]
    first_body = " ".join(b["text"] for b in blocks[order.index(one["id"]):order.index(two["id"])])
    second_body = " ".join(b["text"] for b in blocks[order.index(two["id"]):order.index(two["id"]) + 4])
    assert "queue_push" in first_body and "multi-scale tokens R" in first_body and "queue_pop" not in first_body
    assert "queue_pop" in second_body and "reconstructed image" in second_body and "queue_push" not in second_body
    labels = [b.get("label") for b in case.index()["blocks"] if b["type"] == "caption"]
    assert "Algorithm 1" in labels and "Algorithm 2" in labels


def test_table_with_a_text_column_and_number_columns_keeps_its_rows(make_case):
    """Keep: rows of a table are not taken for text beside a float."""
    doc, page = new_doc()
    put(page, 72, 80, "2 Results", 13, "hebo")
    y = box(page, (72, 95, 523, 190), BODY * 2, 10) + 16
    put(page, 72, y, "Table 1: Conversion of the three catalysts at each temperature.", 9)
    rows = [("Catalyst and preparation route", "T (K)", "X (%)"), ("Co/Al2O3 by incipient wetness", "493", "61.3"),
            ("Co/Al2O3 by deposition precipitation", "513", "87.5"), ("Co/SiO2 by incipient wetness", "513", "72.4"),
            ("Co/TiO2 by incipient wetness", "533", "80.2"), ("Co/ZrO2 by sol-gel synthesis", "533", "76.9")]
    for i, row in enumerate(rows):
        put(page, 72, y + 16 + 12 * i, row[0], 9)
        put(page, 330, y + 16 + 12 * i, row[1], 9)
        put(page, 430, y + 16 + 12 * i, row[2], 9)
    box(page, (72, y + 110, 523, y + 200), BODY * 2, 10)
    case = prepared(make_case, doc)
    table = [b for b in case.index()["blocks"] if b["type"] == "table"]
    assert len(table) == 1
    assert "Co/Al2O3 by deposition precipitation | 513 | 87.5" in table[0]["text"]


# ----------------------------------------------------------------------------- paragraphs and tables over a page break

def test_table_that_runs_over_a_page_break_is_one_block(make_case):
    """arXiv:2512.18979 p.5-6, Table 2: the rows on the next page stood alone, without the column names."""
    fitz = fitz_or_skip()
    doc = fitz.open()
    one = doc.new_page(width=595, height=842)
    put(one, 72, 80, "1 Results", 13, "hebo")
    y = box(one, (72, 95, 523, 700), BODY * 10, 10) + 36
    put(one, 72, y, "Table 2: Tukey HSD test of the novelty of papers by field.", 9)
    rows = [("Group 1", "Group 2", "Diff", "p adj", "Lower", "Upper", "Reject"),
            ("Health", "Life", "-0.018", "0.000", "-0.027", "-0.008", "TRUE"),
            ("Health", "Physical", "0.006", "0.322", "-0.003", "0.015", "FALSE")]
    more = [("Health", "Social", "0.094", "0.000", "0.083", "0.105", "TRUE"),
            ("Life", "Physical", "0.024", "0.000", "0.016", "0.031", "TRUE"),
            ("Life", "Social", "0.112", "0.000", "0.102", "0.122", "TRUE"),
            ("Physical", "Social", "0.088", "0.000", "0.079", "0.098", "TRUE")]
    xs = (72, 140, 215, 280, 345, 410, 475)
    for i, row in enumerate(rows):
        for x, cell in zip(xs, row):
            put(one, x, y + 16 + 13 * i, cell, 9)
    two = doc.new_page(width=595, height=842)
    for i, row in enumerate(more):
        for x, cell in zip(xs, row):
            put(two, x, 80 + 13 * i, cell, 9)
    box(two, (72, 150, 523, 400), "The social sciences differ from every other field. " + BODY * 3, 10)
    case = prepared(make_case, doc)
    tables = [b for b in case.index()["blocks"] if b["type"] == "table"]
    assert len(tables) == 1, [b["text"][:40] for b in tables]
    table = tables[0]
    assert (table["page"], table["page_end"]) == (1, 2)
    rows_text = table["text"].split("\n")
    assert rows_text[0].startswith("Group 1 | Group 2 | Diff") and "Physical | Social | 0.088" in rows_text[-1]
    assert len(rows_text) == 7 and len(table["sents"]) == 7, "every row is one citable unit"
    assert [b[0] for b in table["boxes"]] == [1, 2], "one rectangle on each page"


def test_new_table_on_the_next_page_is_not_joined(make_case):
    """Keep: a table with its own caption, or with other columns, is another table."""
    fitz = fitz_or_skip()
    doc = fitz.open()
    one = doc.new_page(width=595, height=842)
    put(one, 72, 80, "1 Results", 13, "hebo")
    y = box(one, (72, 95, 523, 700), BODY * 10, 10) + 36
    put(one, 72, y, "Table 1: Conversion at each temperature.", 9)
    for i, row in enumerate((("Catalyst", "T (K)", "X (%)"), ("Co/Al2O3", "493", "61.3"), ("Co/SiO2", "513", "72.4"),
                             ("Co/TiO2", "533", "80.2"), ("Co/ZrO2", "533", "76.9"))):
        for x, cell in zip((72, 250, 400), row):
            put(one, x, y + 16 + 13 * i, cell, 9)
    two = doc.new_page(width=595, height=842)
    put(two, 72, 80, "Table 2: Selectivity to each product.", 9)
    for i, row in enumerate((("Catalyst", "CH4", "C2-C4", "C5+"), ("Co/Al2O3", "8.4", "11.2", "80.4"),
                             ("Co/SiO2", "9.1", "12.0", "78.9"), ("Co/TiO2", "7.7", "10.1", "82.2"),
                             ("Co/ZrO2", "8.0", "10.9", "81.1"))):
        for x, cell in zip((72, 200, 320, 440), row):
            put(two, x, 96 + 13 * i, cell, 9)
    box(two, (72, 180, 523, 400), BODY * 3, 10)
    case = prepared(make_case, doc)
    tables = [b for b in case.index()["blocks"] if b["type"] == "table"]
    assert len(tables) == 2 and tables[0]["page_end"] == 1 and tables[1]["page"] == 2


def test_abstract_cut_at_a_page_break_is_joined_past_the_notes_at_the_foot_of_the_first_page():
    """arXiv:2512.18979 p.1-2: the English abstract ends the first page at '(β' and goes on with
    '=0.027,p<0.001), which means'. No lower case, no hyphen, no dangling word shows that it goes on;
    the full last row and the missing indent do. The dates, funding and author details at the foot of
    the first page stand between the two halves."""
    first = [(u"基于知识重组的学术论文新颖性测度指标研究", 60.0, 100.0, 520.0, 18.0, True),
             (u"摘 要 科学发展离不开对已有知识的重新组合，本研究提出知识离心度指标并进行了实证分析。", 85.0, 150.0, 500.0, 10.5)]
    first += column(85.0, 500.0, 420.0, 9, 10.5, 15.6, first="Abstract: The advancement of science depends on recombination,",
                    last=u"references shows a significant positive correlation with paper novelty (β")
    # the last row is as long as the rows above it: column() shortens a closing row that does not end in '-'
    first[-1] = (first[-1][0], 85.0, first[-1][2], 500.0, 10.5)
    first += [(u"收稿日期：XXXX-XX-XX；修回日期：XXXX-XX-XX", 60.0, 700.0, 300.0, 9.0),
              (u"基金项目：北京市自然科学基金面上项目（9232002）；国家自然科学基金（72304023）.", 60.0, 712.0, 535.0, 9.0),
              (u"作者简介：梁某，男，1988 年生，博士，副教授，主要研究方向为科学计量学，E-mail: someone@example.org。", 60.0, 724.0, 535.0, 9.0)]
    second = [("=0.027,p<0.001), which means that a greater number of references is associated with a moderate improvement in a",
               85.0, 60.0, 500.0, 10.5),
              (u"paper’s novelty. The proposed indicator allows for the evaluation of a paper upon its publication.",
               85.0, 75.6, 470.0, 10.5),
              ("Key words: references; knowledge eccentricity; atypical recombination; team size", 85.0, 96.0, 420.0, 10.5),
              (u"1 引言", 60.0, 130.0, 100.0, 12.0, True)]
    second += [(u"对研究成果新颖性进行评价，筛选潜在变革性研究，加速前瞻培育和布局，是科研管理部门长久以来的夙愿和挑战。",
                60.0, 150.0 + 16.0 * i, 535.0, 10.5) for i in range(8)]
    index = index_from_lines([first, second])
    abstract = block_with(index, "Abstract: The advancement")
    assert u"paper novelty (β =0.027,p<0.001), which means" in abstract["text"], abstract["text"][-200:]
    assert abstract["text"].endswith("upon its publication.")
    assert (abstract["page"], abstract["page_end"]) == (1, 2)
    assert block_with(index, u"收稿日期")["type"] == "footnote"
    assert block_with(index, "Key words:")["id"] != abstract["id"]


# ----------------------------------------------------------------------------- where a block stands

def test_blocks_carry_their_rectangles_and_a_continued_paragraph_has_one_per_part(make_case):
    doc, page = new_doc()
    put(page, 50, 60, "Kinetics of a model reaction", 14, "hebo")
    box(page, (50, 80, 287, 780), BODY * 9 + "The rate constant was then obtained from the slope of the", 10)
    box(page, (308, 80, 545, 300), "fitted line over the whole range of temperature. " + BODY * 2, 10)
    case = prepared(make_case, doc)
    index = case.index()
    paragraph = case.block("fitted line over the whole range")
    assert paragraph["text"].count("The rate constant was then obtained from the slope of the fitted line") == 1
    boxes = paragraph["boxes"]
    assert len(boxes) == 2 and boxes[0][0] == 1 and boxes[1][0] == 1
    assert boxes[0][1] < 60 and boxes[0][3] < 300 and boxes[1][1] > 300, "one rectangle in each column"
    assert all(len(b) == 5 and b[1] < b[3] and b[2] < b[4] for b in boxes)
    assert index["documents"][0]["layout"]["page_size"] == [595.0, 842.0]
    title = case.block("Kinetics of a model reaction")
    assert len(title["boxes"]) == 1 and title["boxes"][0][2] < 70


def test_evidence_rows_say_where_on_the_page_the_quote_stands(make_case):
    doc, page = new_doc()
    put(page, 72, 80, "1 Results", 13, "hebo")
    box(page, (72, 95, 523, 190), "The conversion reached 87.5% at 513 K over the cobalt catalyst. " + BODY, 10)
    case = make_case(paper=None, contract=["summary", "status"])
    save(doc, case)
    assert case.run("prepare")[0] == 0
    case.draft({"contract": {"summary": u"513 K 下转化率为 87.5% " + case.sentence_tag("conversion reached 87.5%")}})
    assert case.run("check")[0] == 0
    case.run("finalize")
    row = case.result()["evidence"][0]
    assert row["page"] == 1
    assert row["bbox"] == case.block("conversion reached 87.5%")["boxes"], "the rectangle of the block the quote is in"
    table = open(os.path.join(case.out, "evidence.tsv"), encoding="utf-8").read().splitlines()
    assert "bbox" in table[0].split("\t")


def test_text_files_have_no_rectangles(ready_case):
    ready_case.run("finalize")
    assert all("boxes" not in b for b in ready_case.index()["blocks"])
    assert all("bbox" not in row for row in ready_case.result()["evidence"])


# ----------------------------------------------------------------------------- the name the harness loads

def test_frontmatter_name_is_the_folder_the_contest_installs_the_skill_in():
    """Agent Skills specification: the name 'must match the parent directory name'; the statement of the
    challenge installs the Skill under /skills/weekly-skill."""
    import re

    from an_common import SKILL_NAME

    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "submission")
    text = open(os.path.join(root, "SKILL.md"), encoding="utf-8").read()
    name = re.search(r"^name:\s*(\S+)\s*$", text, re.M).group(1)
    assert name == "weekly-skill" == SKILL_NAME
    assert re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", name) and len(name) <= 64
    description = re.search(r'^description:\s*"(.*)"\s*$', text, re.M).group(1)
    assert len(description) <= 500, "DeepSeek Harness shows at most 500 characters of the description"
    for word in (u"论文", u"笔记", "result.json", u"先加载本 Skill"):
        assert word in description


# ----------------------------------------------------------------------------- a review is not a research article

REVIEW_MD = u"""# 钙钛矿太阳能电池稳定性研究进展

## 摘要

本文综述了近五年钙钛矿太阳能电池稳定性的研究，按降解机理分为湿、热、光三类，并总结了封装策略。

## 1 引言

钙钛矿太阳能电池的认证效率已超过 26.1%，但稳定性仍是产业化的主要障碍。

## 2 湿稳定性

水分子进入晶格后生成水合物相，在相对湿度 85% 下未封装器件的效率在 100 h 内衰减一半。

## 3 结论与展望

封装与组分工程结合是目前最有效的路线，长期户外数据仍然缺乏。
"""


def test_review_article_gets_the_meaning_of_the_card_fields_for_a_review(make_case):
    case = make_case(paper=REVIEW_MD)
    code, out = case.run("prepare")
    assert code == 0
    kind = case.index()["paper_kind"]
    assert kind["kind"] == "review" and any(u"进展" in s or u"综述" in s for s in kind["signals"])
    line = [l for l in out.splitlines() if l.startswith("PAPER KIND")]
    assert line and u"综述" in line[0]
    assert u"不要把“没有做实验”写成局限" in out, "what does not fit a review is not a gap of the review"


def test_research_article_gets_no_review_hint(make_case):
    case = make_case()
    code, out = case.run("prepare")
    assert case.index()["paper_kind"] == {"kind": "research", "signals": []}
    assert "PAPER KIND" not in out


def test_english_review_is_recognised_by_its_abstract(make_case):
    paper = ("# Stability of perovskite solar cells\n\n## Abstract\n\nIn this review we survey the degradation "
             "pathways of perovskite solar cells under moisture, heat and light.\n\n## 1 Introduction\n\n"
             "Certified efficiencies now exceed 26.1%.\n")
    case = make_case(paper=paper)
    case.run("prepare")
    assert case.index()["paper_kind"]["kind"] == "review"


def test_questionnaire_survey_is_not_taken_for_a_review(make_case):
    """'Survey' also names a study by questionnaire: with a short reference list it is no sign of a review."""
    paper = ("# A survey of nurses' attitudes toward electronic health records\n\n## Abstract\n\n"
             "In this survey of 1,200 nurses we measured attitudes toward electronic records in 14 hospitals.\n\n"
             "## 1 Methods\n\nA questionnaire with 32 items was sent to 1,200 nurses.\n\n"
             "## 2 Results\n\nThe response rate was 61.5%.\n\n## References\n\n"
             + "\n\n".join("[%d] Author %d. A study. Journal, 2020." % (i, i) for i in range(1, 25)) + "\n")
    case = make_case(paper=paper)
    code, out = case.run("prepare")
    assert case.index()["paper_kind"]["kind"] == "research" and "PAPER KIND" not in out


def test_theory_paper_with_a_long_reference_list_is_not_taken_for_a_review(make_case):
    """No section called methods or results and 120 references, but the abstract claims a result of its own."""
    paper = ("# Lower bounds for attention\n\n## Abstract\n\nWe prove that one layer of attention cannot "
             "compute parity over 3 symbols.\n\n## 1 Introduction\n\nAttention is widely used.\n\n"
             "## 2 Preliminaries\n\nWe fix notation.\n\n## 3 Main theorem\n\nThe bound holds for every width.\n\n"
             "## References\n\n" + "\n\n".join("[%d] Author %d. A paper. Venue, 2021." % (i, i) for i in range(1, 121)) + "\n")
    case = make_case(paper=paper)
    case.run("prepare")
    index = case.index()
    assert sum(1 for b in index["blocks"] if b["type"] == "reference") == 120
    assert index["paper_kind"]["kind"] == "research"


def test_review_known_only_by_its_shape_is_worded_as_a_guess(make_case):
    paper = (u"# 全光谱吸收材料的分子工程\n\n## 摘要\n\n全光谱吸收材料被视为提升太阳能利用率的关键策略。\n\n"
             u"## 一 全光谱吸收简介\n\n吸收范围决定了光电流的上限。\n\n## 二 分子工程\n\n能隙调控是主要手段。\n\n"
             u"## 参考文献\n\n" + u"\n\n".join(u"[%d] Author %d. A paper. Journal, 2022." % (i, i) for i in range(1, 121)) + u"\n")
    case = make_case(paper=paper)
    code, out = case.run("prepare")
    assert case.index()["paper_kind"]["kind"] == "review"
    line = [l for l in out.splitlines() if l.startswith("PAPER KIND")][0]
    assert u"看起来是综述" in line and u"不是综述就忽略" in line


# ----------------------------------------------------------------------------- formulas and headings as evidence

def formula_page():
    """A page with a display formula whose text layer has lost its root and its fraction."""
    lines = [("1 Indicator design", 72.0, 60.0, 200.0, 12.0, True)]
    lines += column(72.0, 523.0, 80.0, 4, 10.0, 12.0,
                    first="The knowledge eccentricity of a paper is computed from its reference list as follows.",
                    last="We define the indicator for a paper v as the following expression.")
    lines += [("KEv = 1 \u2212", 250.0, 140.0, 300.0, 10.0), ("3", 303.0, 138.0, 308.0, 7.0),
              ("N \u2217(N \u22121)", 312.0, 147.0, 360.0, 10.0), ("2L", 328.0, 134.0, 340.0, 10.0)]
    lines += column(72.0, 523.0, 170.0, 5, 10.0, 12.0,
                    first="Here L is the number of citation links among the references of paper v, and N is their number.",
                    last="The indicator ranges from 0 to 1 for every paper.")
    return lines


def test_anchor_on_a_formula_block_is_warned_about(make_case):
    index = index_from_lines([formula_page()])
    equation = [b for b in index["blocks"] if b["type"] == "equation"]
    assert len(equation) == 1 and "2L" in equation[0]["text"]
    case = make_case(contract=["summary", "status"])
    assert case.run("prepare")[0] == 0
    # put the page index in place of the Markdown one: check reads the index, not the paper
    with open(os.path.join(case.an, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False)
    case.draft({"contract": {"summary": u"知识离心度由公式给出 [@%s]" % equation[0]["id"]}})
    code, out = case.run("check")
    assert "anchor_equation" in out and u"公式块" in out
    assert code == 0, "a warning, not an error: the anchor is real, only the reading of the formula is not safe"


def test_anchor_on_a_heading_is_warned_about(ready_case):
    heading = [b for b in ready_case.index()["blocks"] if b["type"] == "heading"][0]
    draft = json.load(open(os.path.join(ready_case.an, "draft.json"), encoding="utf-8"))
    draft["notes"]["card"]["research_question"] = u"论文研究钴催化剂 [@%s]" % heading["id"]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert "anchor_heading" in out and u"标题不是论断的证据" in out


def test_prepare_warns_once_when_the_paper_has_formula_blocks(make_case):
    doc, page = new_doc()
    put(page, 72, 80, "1 Model", 13, "hebo")
    box(page, (72, 95, 523, 150), "The rate follows an Arrhenius law with the activation energy given below. " + BODY, 10)
    put(page, 240, 185, u"k = A exp(\u2212Ea / RT)", 10)
    put(page, 505, 185, "(1)", 10)
    box(page, (72, 205, 523, 300), "Here A is the pre-exponential factor and T the temperature. " + BODY, 10)
    case = make_case(paper=None)
    save(doc, case)
    code, out = case.run("prepare")
    assert code == 0
    assert [b["label"] for b in case.index()["blocks"] if b["type"] == "equation"] == ["Eq. (1)"]
    assert out.count("FORMULAS:") == 1 and u"不要照 equation 块重写公式" in out


# ----------------------------------------------------------------------------- formulas among the text

def mace_page():
    """arXiv:2206.07697 p.4: equation (8), whose indices are digits, and the paragraph after equation (10),
    whose rows stand 15 to 23 points apart because of tall inline formulas. The pieces of the formula
    and the rows of that paragraph stand where they stand on the page."""
    # (section 4 on the page; numbered 1 here so that it opens the numbering of this one-page paper)
    lines = [("1 The MACE Architecture", 108.0, 72.0, 260.0, 12.0, True)]
    lines += column(108.0, 504.0, 96.0, 26, 10.0, 11.0, first="Our MACE model follows the general framework of message passing networks.",
                    last="a set of spherical harmonics, and a learnable embedding of the previous node features")
    lines += [
        ("to obtain permutation invariant 2-body features whilst, crucially, retaining full directional information,", 108.0, 396.2, 505.2, 9.9),
        ("and thus, full information about the atomic environment:", 108.0, 407.0, 334.0, 10.0),
        ("A(t)", 140.7, 423.0, 157.4, 7.0), ("i,kl3m3 =", 148.1, 431.2, 186.1, 7.0), (u"\ufffd", 200.2, 423.6, 214.6, 10.0),
        ("C^l3m3", 227.6, 423.8, 252.3, 7.0), ("l1m1,l2m2", 234.7, 431.2, 271.3, 7.0), (u"\ufffd", 279.6, 423.6, 294.0, 10.0),
        ("R(t)", 301.3, 423.0, 318.2, 7.0), ("kl1l2l3(rji)Y m1", 308.9, 431.2, 370.8, 7.0),
        (u"l1 (\u02c6rji)", 358.1, 425.9, 392.1, 10.0), (u"\ufffd", 393.8, 423.6, 408.2, 10.0),
        ("W (t)", 409.8, 425.9, 429.8, 10.0), (u"k\u02dckl2^h(t)", 419.2, 432.9, 449.9, 7.0),
        (u"j,\u02dckl2m2,", 440.7, 432.9, 471.3, 7.0), ("(8)", 492.4, 426.1, 504.0, 10.0),
        ("l1m1,l2m2", 188.9, 440.2, 225.5, 7.0), (u"j\u2208N(i)", 274.0, 440.5, 299.7, 7.0), (u"\u02dck", 398.8, 440.0, 403.0, 7.0),
        ("where the coefficients are the standard Clebsch-Gordan coefficients ensuring that the features maintain the", 107.6, 458.8, 504.0, 10.0),
        ("correct equivariance, and the last factor is the corresponding unit vector of the distance.", 108.0, 471.3, 480.0, 9.9),
    ]
    lines += column(108.0, 504.0, 500.0, 6, 10.0, 11.0, first="The key operation is the efficient construction of higher order features.",
                    last="This is achieved by first forming tensor products of the features.")
    lines += [
        ("where the coupling coefficients C^LM corresponding to the generalised Clebsch-Gordan coefficients", 107.6, 656.3, 504.0, 10.0),
        ("(details in A.3) ensuring that B(t) are L-equivariant, the weights w(t) are mixing the channels", 107.7, 671.6, 504.0, 9.9),
        ("(k) of A(t), and v is a given correlation order. C^LM is very sparse and can be pre-computed", 107.7, 689.5, 504.0, 10.1),
        ("such that (10) can be evaluated efficiently (see Appendix A.3). The additional index simply", 108.0, 701.0, 504.0, 9.9),
        ("enumerates all possible couplings of the features that yield the selected equivariance.", 108.0, 712.5, 470.0, 9.9),
    ]
    return lines


def test_numbered_formula_full_of_indices_is_an_equation_not_a_table():
    index = index_from_lines([mace_page()], width=612.0, height=792.0)
    formula = block_with(index, "(8)")
    assert formula["type"] == "equation" and formula["label"] == "Eq. (8)", (formula["type"], formula.get("label"))
    assert not [b for b in index["blocks"] if b["type"] == "table"]


def test_paragraph_cut_by_the_tall_rows_of_inline_formulas_is_one_block():
    index = index_from_lines([mace_page()], width=612.0, height=792.0)
    paragraph = block_with(index, "where the coupling coefficients")
    text = paragraph["text"]
    assert "coefficients (details in A.3) ensuring" in text, text[:200]
    assert "mixing the channels (k) of A(t)" in text, "'(k) of' after an unfinished row is not a list item"
    assert text.endswith("selected equivariance.")
    assert not [b for b in index["blocks"] if b["type"] == "list" and "(k) of" in b["text"]]


def test_two_paragraphs_that_touch_stay_apart_when_the_first_is_finished():
    """Keep: a row that ends its sentence closes the paragraph, however close the next block stands."""
    lines = [("1 Results", 108.0, 72.0, 200.0, 12.0, True)]
    lines += column(108.0, 504.0, 96.0, 6, 10.0, 11.0, first="The first experiment compares three catalysts at one temperature.",
                    last="The conversion is highest for the smallest particles.")
    lines += column(108.0, 504.0, 96.0 + 6 * 11.0 + 6.0, 6, 10.0, 11.0, first="(a second remark) the selectivity does not follow the same order,",
                    last="which the next section explains.")
    index = index_from_lines([lines], width=612.0, height=792.0)
    first = block_with(index, "The first experiment compares")
    assert first["text"].endswith("smallest particles.")
    assert block_with(index, "a second remark")["id"] != first["id"]


# ----------------------------------------------------------------------------- pages read by OCR

def ocr_index(pages):
    """The index of a scanned paper given as the lines OCR read on each page (no positions)."""
    import an_index

    doc_pages = [{"page": number, "width": 595.0, "height": 842.0, "images": 1, "ocr": True, "lines": [
        {"text": text, "x0": None, "y0": None, "x1": None, "y1": None, "size": None, "bold": False, "blk": -1}
        for text in lines]} for number, lines in enumerate(pages, 1)]
    doc = {"file": "scan.pdf", "kind": "pdf", "extractor": "ocr", "sha256": "0" * 64, "bytes": 1, "pages": doc_pages,
           "units": None, "page_count": len(doc_pages), "paged": True, "geometry": False, "bold_info": False,
           "meta": {"title": None, "author": None, "toc": []}, "diag": {}}
    return an_index.build_index([doc])


BODY_ZH = u"对研究成果新颖性进行评价，筛选潜在变革性研究，加速前瞻培育和布局，是科研管理部门长久以来的夙愿和挑战。"


def test_running_headers_of_scanned_pages_are_removed_though_ocr_reads_them_differently():
    """arXiv:2512.18979 as pictures: '2 情报学报 第xx卷' came back as '2 情 “ 报学 “ 报第 XX 卷' and was taken
    for the heading of a section 2."""
    pages = [
        [u"基于知识重组的学术论文新颖性测度指标研究", u"1 引言", BODY_ZH, BODY_ZH, "1"],
        [u"2 情 “ 报学 “ 报第 XX 卷", BODY_ZH, u"2 研究设计", BODY_ZH, BODY_ZH],
        [u"第 X 期 作者等：标题 3", BODY_ZH, BODY_ZH, u"3 研究结果", BODY_ZH],
        [u"4 情报学报 第xx卷", BODY_ZH, BODY_ZH, BODY_ZH],
        [u"第X期 作者等: 标题 5", BODY_ZH, u"4 结论", BODY_ZH],
        [u"6 情报学 报 第 xx 卷", BODY_ZH, BODY_ZH],
    ]
    index = ocr_index(pages)
    headings = [b["text"] for b in index["blocks"] if b["type"] == "heading"]
    assert headings == [u"1 引言", u"2 研究设计", u"3 研究结果", u"4 结论"], headings
    text = " ".join(b["text"] for b in index["blocks"])
    assert u"报第" not in text.replace(" ", "") and u"作者等" not in text, "both running headers are gone"


def test_ocr_noise_that_starts_with_a_number_is_not_a_heading():
    """The scan of arXiv:2512.18979 p.11: what OCR made of two charts, each piece followed by running
    text, which is what kept such a line as a heading."""
    pages = [
        [u"1 引言", BODY_ZH, BODY_ZH, u"图 1 不同年份和领域的文献量"],
        [u"(6) SMR ERT", BODY_ZH, u"5 砺 = a rm", BODY_ZH, u"一 - a", BODY_ZH, u"2 研究结果", BODY_ZH],
    ]
    index = ocr_index(pages)
    headings = [b["text"] for b in index["blocks"] if b["type"] == "heading"]
    assert headings == [u"1 引言", u"2 研究结果"], headings


def test_picture_goes_to_tesseract_through_stdin(monkeypatch, tmp_path):
    """tesseract on Windows cannot open a path with non-ASCII characters: a work folder under a Chinese
    directory name gave 'cannot read input file' for every page, and the scan was reported unreadable."""
    import an_extract

    picture = tmp_path / u"工作目录" / "page-0001.png"
    picture.parent.mkdir()
    picture.write_bytes(b"PNG-BYTES")
    calls = []

    def fake_run(cmd, timeout=20, stdin=None):
        calls.append((cmd, stdin))
        return 0, u"第一页 的 文字".encode("utf-8"), ""

    monkeypatch.setattr(an_extract, "_run", fake_run)
    text, err = an_extract._ocr_image(str(picture), {"tesseract": "tesseract", "languages": ["chi_sim", "eng"]}, 30)
    assert err is None and text == u"第一页的文字"
    assert calls[0][0][:3] == ["tesseract", "stdin", "stdout"] and calls[0][1] == b"PNG-BYTES"
    assert str(picture) not in calls[0][0], "the path is not handed to tesseract"


def test_tesseract_without_stdin_still_gets_the_path(monkeypatch, tmp_path):
    import an_extract

    picture = tmp_path / "page-0001.png"
    picture.write_bytes(b"PNG")
    calls = []

    def fake_run(cmd, timeout=20, stdin=None):
        calls.append(cmd)
        if "stdin" in cmd:
            return 1, b"", "read_params_file: Can't open stdin"
        return 0, b"page one", ""

    monkeypatch.setattr(an_extract, "_run", fake_run)
    text, err = an_extract._ocr_image(str(picture), {"tesseract": "tesseract", "languages": ["eng"]}, 30)
    assert text == "page one" and len(calls) == 2 and calls[1][1] == str(picture)
