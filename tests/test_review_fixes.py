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
    row = case.lean_result()["evidence"][0]
    assert row["page"] == 1 and "bbox" not in row, "D64: the rectangles stay out of result.json"
    full = json.load(open(os.path.join(case.out, "notes.json"), encoding="utf-8"))["evidence"][0]
    assert full["bbox"] == case.block("conversion reached 87.5%")["boxes"], "the rectangle of the block the quote is in"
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


def step_to(case, unit_id):
    """Guided mode: leave the units before `unit_id` to the program and return the output that opens it."""
    code, out = case.run("step")
    for _ in range(30):
        if u"步（%s）" % unit_id in out:
            return out
        code, out = case.run("step", "--skip")
    raise AssertionError("unit %s was not reached: %s" % (unit_id, out[-300:]))


def test_review_article_gets_the_meaning_of_the_card_fields_for_a_review(make_case):
    case = make_case(paper=REVIEW_MD)
    code, out = case.run("prepare")
    assert code == 0
    kind = case.index()["paper_kind"]
    assert kind["kind"] == "review" and any(u"进展" in s or u"综述" in s for s in kind["signals"])
    line = [l for l in out.splitlines() if l.startswith("PAPER KIND")]
    assert line and u"综述" in line[0]
    # a rule is printed where it applies: with the card step in guided mode, with prepare for a hand-written draft
    assert u"不要把“没有做实验”写成局限" in step_to(case, "card"), "what does not fit a review is not a gap of the review"
    code, manual = make_case(paper=REVIEW_MD).run("prepare", "--manual")
    assert u"不要把“没有做实验”写成局限" in manual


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
    assert out.count("FORMULAS:") == 1
    # how to note a formula is said in the step that shows one, and by prepare for a hand-written draft
    code, step = case.run("step")
    # (D65: a formula whose structure is lost is described in words, not handed over as a reconstruction)
    assert "equation" in step and u"写出公式本体" in step and u"精确形式需看原文版面" in step
    code, manual = case.run("prepare", "--manual")
    assert manual.count("FORMULAS:") == 1 and u"公式本体" in manual and u"精确形式需看原文版面" in manual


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


# ============================================================================= found by the independent page judges
# (docs/reports/page-judges/V1.md and V2.md: 33 pages of 12 papers read against their pictures)

# ----------------------------------------------------------------------------- Symbol-font characters

def test_symbol_font_characters_are_read_as_what_they_show():
    """arXiv:2512.24678 p.3 shows M⁻¹cm⁻¹; the text layer holds U+F02D (Symbol font, private use) for
    the minus sign, which no reader can see, so the quote read 'M1cm1'. Word sets Greek letters and
    operators this way: 0xF000 plus the code of the character in the Symbol font."""
    from an_formats import clean_line

    assert clean_line(u"M\uf02d1 cm\uf02d1") == u"M−1 cm−1"
    assert clean_line(u"\uf077是角频率，\uf067表示退相干率") == u"ω是角频率，γ表示退相干率"
    assert clean_line(u"\uf070→\uf070*") == u"π→π*"
    assert clean_line(u"\uf057 = 2\uf070 \uf0b4 6 MHz, \uf044 \uf0b3 0, \uf0b1 0.5") == u"Ω = 2π × 6 MHz, Δ ≥ 0, ± 0.5"


def test_private_use_characters_outside_the_symbol_font_range_are_left_alone():
    from an_formats import clean_line

    # bracket pieces of a TeX extension font and an unassigned code: not Symbol-font codes
    assert clean_line(u"a \uf8f4 b \ue123 c") == u"a \uf8f4 b \ue123 c"


def test_list_bullet_is_a_bullet_and_a_greek_letter_at_a_line_start_stays_a_letter():
    """Without the font name only those dingbat bullets can be told that are no letter in the Symbol font."""
    from an_formats import clean_line

    assert clean_line(u"\uf0a7 first item of the list") == u"\u2022 first item of the list"
    assert clean_line(u"\uf0b7 second item") == u"\u2022 second item"
    # '... the wavelength' / 'λ of the probe field': a wrapped sentence, not a list
    assert clean_line(u"\uf06c of the probe field is 795 nm") == u"\u03bb of the probe field is 795 nm"


def test_raised_greek_letter_and_raised_minus_get_the_caret():
    """arXiv:2206.07697 p.6: S with a raised ν read 'Sν'."""
    import an_extract

    assert an_extract._RAISED_RUN.match(u"ν")
    assert an_extract._RAISED_RUN.match(u"−1")
    assert not an_extract._RAISED_RUN.match(u"[18-20]")


# ----------------------------------------------------------------------------- a paragraph goes on in its own type

def two_column_pages_with_notes():
    """arXiv:2012.07436 p.7-8: the last paragraph of page 7 ends its page with a full row ('... gets OOM').
    Page 8 opens with a table, two notes under it in small type, its caption; the paragraph goes on
    further down the left column ('in extreme cases ...')."""
    one = [("Informer", 54.0, 40.0, 200.0, 14.0, True)]
    one += column(54.0, 292.0, 70.0, 40, 10.0, 11.0, last="which is reported in the first table of this section.")
    one += column(320.0, 558.0, 70.0, 40, 10.0, 11.0, first="The performance of the sparse attention is compared here.",
                  last="with a longer input than its counterparts. The LogTrans gets OOM")
    one[-1] = (one[-1][0], 320.0, one[-1][2], 558.0, 10.0)      # the last row fills its column
    two = []
    y = 57.0
    for row in (("Prediction length", "336", "480", "720", "960"), ("Informer", "0.249", "0.208", "0.225", "0.199"),
                ("Informer-dagger", "0.229", "0.215", "0.204", "-"), ("LogTrans", "0.263", "0.277", "0.280", "-"),
                ("Reformer", "1.875", "1.865", "1.861", "1.862")):
        two += [(row[0], 113.0, y, 113.0 + 5.2 * len(row[0]), 9.0)]
        two += [(cell, 250.0 + 60.0 * k, y, 250.0 + 60.0 * k + 24.0, 9.0) for k, cell in enumerate(row[1:])]
        y += 12.0
    two += [("1 Informer-dagger removes the self-attention distilling from Informer.", 113.0, 132.0, 344.0, 7.5),
            ("2 The - indicates failure for the out-of-memory.", 113.0, 142.0, 300.0, 7.5),
            ("Table 5: Ablation study of the self-attention distilling.", 199.0, 162.0, 413.0, 9.0)]
    two += column(54.0, 292.0, 200.0, 20, 10.0, 11.0, first="in extreme cases because its public implementation is the mask of the",
                  last="and reaches smaller memory usage.")
    two += column(320.0, 558.0, 200.0, 20, 10.0, 11.0, first="Performance of the decoder is evaluated in the same setting.",
                  last="The decoder achieves better results on every horizon.")
    return [one, two]


def test_paragraph_does_not_go_on_in_notes_set_in_smaller_type():
    index = index_from_lines(two_column_pages_with_notes(), width=612.0, height=792.0)
    paragraph = block_with(index, "The LogTrans gets OOM")
    assert "removes the self-attention distilling" not in paragraph["text"], "table notes are not the rest of a paragraph"
    assert "gets OOM in extreme cases because its public implementation" in paragraph["text"]
    assert (paragraph["page"], paragraph["page_end"]) == (1, 2)
    assert block_with(index, "removes the self-attention distilling")["id"] != paragraph["id"]


def test_paragraph_does_not_take_in_a_short_row_of_table_headers():
    """arXiv:2403.03206 p.7: the paragraph at the foot of the left column goes on in the right column
    below a small table; the row of column names above the table was put into the sentence."""
    lines = [("Scaling rectified flow", 55.0, 30.0, 300.0, 14.0, True),
             ("1 Improved captions", 55.0, 52.0, 200.0, 12.0, True)]   # (5.2.2 on the page; a table needs a section to stand in)
    lines += column(55.0, 291.0, 70.0, 56, 10.0, 11.5, first="Betker et al. demonstrated that synthetic captions improve models.",
                    last="generated captions can greatly improve text-to-image models trained at scale since the")
    lines[-1] = (lines[-1][0], 55.0, lines[-1][2], 291.0, 10.0)
    lines += [("success rate [%]", 396.0, 86.0, 456.0, 9.0), ("success rate [%]", 468.0, 86.0, 528.0, 9.0)]
    y = 100.0
    for row in (("Color Attribution", "11.75", "24.75"), ("Colors", "71.54", "68.09"), ("Position", "6.50", "18.00"),
                ("Counting", "33.44", "41.56"), ("Overall score", "43.27", "49.78")):
        lines += [(row[0], 319.0, y, 319.0 + 5.0 * len(row[0]), 9.0), (row[1], 420.0, y, 444.0, 9.0), (row[2], 484.0, y, 508.0, 9.0)]
        y += 12.0
    lines += column(307.0, 543.0, 253.0, 30, 10.0, 11.5, first="captions are simplistic and lack detail, we use a vision-language model to",
                    last="we use a ratio of 50 % original and 50 % synthetic captions.")
    index = index_from_lines([lines], width=612.0, height=792.0)
    paragraph = block_with(index, "captions are simplistic and lack detail")
    assert "trained at scale since the captions are simplistic and lack detail" in paragraph["text"]
    assert "success rate" not in paragraph["text"]


def test_column_paragraph_does_not_go_on_in_a_block_that_spans_the_page():
    """arXiv:2403.03206 p.7-8: '... with one' at the foot of a column was joined to the prompts printed
    across the whole width under the pictures of the next page."""
    one = [("Scaling rectified flow", 55.0, 40.0, 300.0, 14.0, True)]
    one += column(55.0, 291.0, 70.0, 56, 10.0, 11.5, last="is shown in the table on the right.")
    one += column(307.0, 543.0, 70.0, 56, 10.0, 11.5, first="In this section, we compare the performance of existing backbones.",
                  last="we compare three variants of the architecture and train each of them with one")
    one[-1] = (one[-1][0], 307.0, one[-1][2], 543.0, 10.0)
    two = [("an old rusted robot wearing pants and a jacket riding skis in a supermarket. smiling cartoon dog sits at a table,",
            87.0, 378.0, 539.0, 10.0),
           ("coffee mug on hand, as a room goes up in flames.", 87.0, 390.0, 300.0, 10.0)]
    two += column(55.0, 291.0, 420.0, 26, 10.0, 11.5, first="text encoder and report the validation loss of each.",
                  last="The largest model reaches the lowest loss.")
    two += column(307.0, 543.0, 420.0, 26, 10.0, 11.5, first="Further details are given in the appendix.",
                  last="We release the evaluation prompts.")
    index = index_from_lines([one, two], width=612.0, height=792.0)
    paragraph = block_with(index, "train each of them with one")
    assert "rusted robot" not in paragraph["text"]
    assert "with one text encoder and report the validation loss" in paragraph["text"]


# ----------------------------------------------------------------------------- a text layer without full stops

def chinese_page(sentence_end):
    body = (u"全光譜吸收材料被視為提升太陽能利用率的關鍵策略"
            u"，其吸收範圍涵蓋紫外光可見光與近紅外光區域" + sentence_end)
    lines = [(u"一 全光譜吸收簡介", 72.0, 60.0, 200.0, 12.0, True)]
    lines += [(body, 72.0, 80.0 + 16.0 * i, 523.0, 10.5) for i in range(44)]
    return lines


def test_text_layer_without_full_stops_is_reported():
    """arXiv:2512.24678: the page shows full stops and enumeration commas; the text layer has none. Quotes
    are the text layer as it is, so the result must say that their punctuation is not the page's."""
    index = index_from_lines([chinese_page(u" "), chinese_page(u" ")])
    diag = index["documents"][0]["diag"]
    assert any("full stop" in w for w in diag.get("warnings") or []), diag
    assert any("punctuation" in t for t in diag.get("human_takeover") or [])
    assert index["documents"][0]["layout"].get("punctuation_unreliable") is True


def test_chinese_text_with_its_full_stops_is_not_reported():
    index = index_from_lines([chinese_page(u"。"), chinese_page(u"。")])
    diag = index["documents"][0]["diag"]
    assert not any("full stop" in w for w in diag.get("warnings") or [])
    assert "punctuation_unreliable" not in index["documents"][0]["layout"]


# ----------------------------------------------------------------------------- found by the helper readers

def test_title_with_the_word_review_and_an_abstract_that_claims_a_result_is_research(make_case):
    """DeepPaperNote tests this very title (tests/test_common.py): a method paper named 'A Review of ...'."""
    paper = ("# A Review of Optimizer Stability\n\n## Abstract\n\nWe propose a new optimizer that stays stable "
             "at a learning rate of 0.1.\n\n## 1 Method\n\nThe update rule clips the second moment.\n")
    case = make_case(paper=paper)
    code, out = case.run("prepare")
    assert case.index()["paper_kind"]["kind"] == "research" and "PAPER KIND" not in out


def test_duplicate_keys_of_a_draft_are_merged_and_reported():
    """A model that writes "points" twice in one section lost the first list without a word."""
    from an_common import loads_tolerant

    obj, repairs, err = loads_tolerant(u'{"sec": "S2", "points": ["a [@B001]"], "points": ["b [@B002]"], "role": "x", "role": "y"}')
    assert err is None
    assert obj["points"] == ["a [@B001]", "b [@B002]"], "two lists under one key are joined"
    assert obj["role"] == "y"
    assert any("points" in r and "merged" in r for r in repairs)
    assert any("role" in r and "dropped" in r for r in repairs)


def test_draft_without_duplicate_keys_reports_nothing():
    from an_common import loads_tolerant

    obj, repairs, err = loads_tolerant(u'{"a": {"b": [1]}, "c": "d"}')
    assert err is None and repairs == [] and obj == {"a": {"b": [1]}, "c": "d"}


# ----------------------------------------------------------------------------- a table across both columns

def spanning_table_page(caption_below=True):
    """arXiv:1512.03385 p.5, Table 1: a table set across both columns of a two-column page."""
    lines = [("1 Experiments", 50.0, 40.0, 150.0, 12.0, True)]
    xs = (60.0, 130.0, 210.0, 300.0, 390.0, 470.0)
    rows = [("layer name", "output size", "18-layer", "34-layer", "50-layer", "101-layer"),
            ("conv1", "112x112", "7x7, 64", "7x7, 64", "7x7, 64", "7x7, 64"),
            ("conv2_x", "56x56", "3x3, 64", "3x3, 64", "1x1, 256", "1x1, 256"),
            ("conv3_x", "28x28", "3x3, 128", "3x3, 128", "1x1, 512", "1x1, 512"),
            ("conv4_x", "14x14", "3x3, 256", "3x3, 256", "1x1, 1024", "1x1, 1024")]
    # the table of the paper holds more than a hundred pieces; a small one is put right by another rule,
    # which lays loose table pieces out again as one grid
    rows += [("block%d" % k, "%dx%d" % (k, k), "3x3, %d" % k, "3x3, %d" % (2 * k), "1x1, %d" % (4 * k), "1x1, %d" % (8 * k))
             for k in range(5, 31)]
    rows += [("FLOPs", "", "1.8x10^9", "3.6x10^9", "3.8x10^9", "7.6x10^9")]
    caption = [("Table 1. Architectures for ImageNet. Building blocks are shown in brackets, with the numbers of blocks stacked.",
                50.0, 0.0, 545.0, 9.0)]
    top = 70.0 if caption_below else 90.0
    for i, row in enumerate(rows):
        lines += [(cell, x, top + 10.0 * i, x + 5.0 * len(cell), 8.0) for x, cell in zip(xs, row) if cell]
    y = top + 10.0 * len(rows) + 4.0 if caption_below else 72.0
    lines += [(caption[0][0], 50.0, y, 545.0, 9.0)]
    below = top + 10.0 * len(rows) + 40.0
    lines += column(50.0, 287.0, below, 24, 10.0, 12.0, first="We argue that this optimization difficulty is unlikely to be caused by",
                    last="which impact the reducing of the training error.")
    lines += column(308.0, 545.0, below, 24, 10.0, 12.0, first="Residual Networks. Next we evaluate 18-layer and 34-layer residual nets.",
                    last="and we manage to obtain accuracy gains from increased depth.")
    return lines


@pytest.mark.parametrize("caption_below", [True, False])
def test_table_across_both_columns_is_read_row_by_row(caption_below):
    index = index_from_lines([spanning_table_page(caption_below)])
    assert index["documents"][0]["layout"]["two_column_pages"] == [1]
    tables = [b for b in index["blocks"] if b["type"] == "table"]
    assert len(tables) == 1, [b["text"][:60] for b in tables]
    rows = [[cell.strip() for cell in row.split(" | ")] for row in tables[0]["text"].split("\n")]
    assert rows[0] == ["layer name", "output size", "18-layer", "34-layer", "50-layer", "101-layer"]
    assert rows[2] == ["conv2_x", "56x56", "3x3, 64", "3x3, 64", "1x1, 256", "1x1, 256"], "the row name stands with all its values"
    assert rows[-1][0] == "FLOPs" and rows[-1][-1] == "7.6x10^9"
    assert len(rows) == 32 and ["block17", "17x17", "3x3, 17", "3x3, 34", "1x1, 68", "1x1, 136"] in rows
    caption = block_with(index, "Table 1. Architectures for ImageNet", "caption")
    assert caption["label"] == "Table 1"
    # the two columns under the table are still read one after the other
    left = block_with(index, "We argue that this optimization difficulty")
    right = block_with(index, "Residual Networks. Next we evaluate")
    assert "Residual Networks" not in left["text"] and left["id"] < right["id"]


def test_table_inside_one_column_of_a_two_column_page_is_left_alone():
    """Keep: the caption of a table inside one column does not cross the gutter."""
    lines = [("1 Experiments", 50.0, 40.0, 150.0, 12.0, True)]
    lines += column(50.0, 287.0, 70.0, 20, 10.0, 12.0, last="as the comparison in the table below shows.")
    y = 330.0
    for i, row in enumerate((("", "plain", "ResNet"), ("18 layers", "27.94", "27.88"), ("34 layers", "28.54", "25.03"),
                             ("50 layers", "24.70", "22.85"))):
        lines += [(cell, x, y + 12.0 * i, x + 5.0 * len(cell), 9.0) for x, cell in zip((70.0, 150.0, 220.0), row) if cell]
    lines += [("Table 2. Top-1 error on ImageNet validation.", 50.0, 384.0, 250.0, 9.0)]
    lines += column(50.0, 287.0, 410.0, 20, 10.0, 12.0, last="than the plain network.")
    lines += column(308.0, 545.0, 70.0, 50, 10.0, 12.0, first="Residual Networks. Next we evaluate 18-layer and 34-layer residual nets.",
                    last="and we manage to obtain accuracy gains from increased depth.")
    index = index_from_lines([lines])
    table = [b for b in index["blocks"] if b["type"] == "table"]
    assert len(table) == 1 and "34 layers | 28.54 | 25.03" in table[0]["text"]
    assert "Residual" not in table[0]["text"]


def test_caption_above_a_table_across_both_columns_does_not_swallow_the_table():
    """A Chinese LaTeX paper (.tmp sample zh_cv, p.5): caption in plain type, a bold header row of five names
    set close together right under it, all of it across both columns."""
    lines = [(u"1 实验", 50.0, 40.0, 100.0, 12.0, True)]
    lines += [(u"表1: 半合成测试集上的定量比较。最佳结果以粗体高亮显示。", 160.4, 66.5, 434.9, 10.0)]
    header = ((u"方法", 143.5, 163.4), ("PSNR", 269.1, 300.8), ("SSIM", 312.8, 340.7), ("DSC", 354.0, 377.5), ("HD95 (mm)", 390.8, 451.8))
    lines += [(text, x0, 80.0, x1, 10.0, True) for text, x0, x1 in header]
    data = ((u"3D 插值", "22.45", "0.682", "0.714", "1.85"), (u"标准3D-MAE", "28.12", "0.815", "0.842", "0.92"),
            (u"Dense-Unet (从头训练)", "29.88", "0.854", "0.865", "0.78"), (u"Dense-MAE (本文方法)", "32.45", "0.912", "0.905", "0.54"))
    for i, row in enumerate(data):
        y = 96.0 + 15.5 * i
        lines += [(row[0], 143.5, y, 143.5 + 9.0 * len(row[0]), 10.0)]
        lines += [(cell, x, y, x + 22.7, 10.0) for cell, x in zip(row[1:], (273.6, 315.4, 354.4, 412.4))]
    zh = u"为了严格评估模型，我们将患者划分为训练集、验证集和测试集"
    lines += [(zh, 49.7, 176.0 + 15.5 * i, 292.7, 10.0) for i in range(30)]
    lines += [(zh, 309.8, 176.0 + 15.5 * i, 552.8, 10.0) for i in range(30)]
    index = index_from_lines([lines], width=612.0, height=792.0)
    caption = block_with(index, u"表1: 半合成", "caption")
    assert caption["text"].endswith(u"显示。"), caption["text"][-40:]
    table = [b for b in index["blocks"] if b["type"] == "table"]
    assert len(table) == 1
    rows = [[c.strip() for c in row.split(" | ")] for row in table[0]["text"].split("\n")]
    assert rows[0] == [u"方法", "PSNR", "SSIM", "DSC", "HD95 (mm)"]
    assert rows[2] == [u"标准3D-MAE", "28.12", "0.815", "0.842", "0.92"]


# ----------------------------------------------------------------------------- a footer set above the margin band

def pages_with_footer(repeat_on):
    pages = []
    for number in range(1, 7):
        lines = [("1 Method" if number == 1 else "Section text continues", 54.0, 60.0, 200.0, 12.0, number == 1)]
        lines += column(54.0, 558.0, 90.0, 40, 10.0, 15.0, first="Page %d opens with a sentence of its own about the method." % number,
                        last="and this closes the paragraph of page %d." % number)
        if number in repeat_on:
            # at 0.895 of the page height: above the band of 0.915 where footers are looked for first
            lines += [("ACM Trans. Graph., Vol. 42, No. 4, Article 1. Publication date: August 2023.", 54.0, 708.8, 320.0, 7.0)]
        pages.append(lines)
    return pages


def test_footer_that_repeats_at_one_height_is_dropped_though_it_stands_above_the_margin_band():
    """arXiv:2308.04079 (ACM layout): the journal line stood on every page as a paragraph of the paper."""
    index = index_from_lines(pages_with_footer(range(1, 7)), width=612.0, height=792.0)
    assert not [b for b in index["blocks"] if "ACM Trans. Graph." in b["text"]]
    assert block_with(index, "Page 4 opens with a sentence")["type"] == "para"


def test_line_low_on_two_pages_only_is_text():
    """Keep: the last line of a column is in the same band; it stays unless it repeats on half of the pages."""
    index = index_from_lines(pages_with_footer([2, 5]), width=612.0, height=792.0)
    assert len([b for b in index["blocks"] if "ACM Trans. Graph." in b["text"]]) == 2


# ============================================================================= from the helper readers' reports
# (docs/reports/oss-notes/S1-paper-notes.md and S2-skill-authoring.md)

def draft_of(case):
    with open(os.path.join(case.an, "draft.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_card_that_rests_on_the_abstract_alone_is_warned_about(ready_case):
    """A card whose every anchor points into the abstract was written from the abstract."""
    draft = draft_of(ready_case)
    index = ready_case.index()
    in_abstract = set(s["id"] for s in index["sections"] if s["kind"] == "abstract")
    abstract = [b for b in index["blocks"] if b["sec"] in in_abstract and b["type"] in ("abstract", "para")][0]
    tag = "[@%s]" % abstract["id"]
    draft["notes"]["card"] = {
        "research_question": u"研究钴催化剂的粒径效应 " + tag, "data_materials": u"三种催化剂 " + tag,
        "methods": u"固定床评价 " + tag, "key_conditions": u"费托合成条件 " + tag,
        "main_findings": [u"存在最优粒径 " + tag], "conclusions": u"粒径影响转化率 " + tag,
        "limitations": [u"【读者推断】只有摘要层面的信息 " + tag], "preconditions": [u"氧化铝载体 " + tag]}
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert "card_abstract_only" in out and u"全部出自摘要" in out


def test_card_that_cites_the_body_is_not_warned_about(ready_case):
    code, out = ready_case.run("check")
    assert "card_abstract_only" not in out and "findings_without_numbers" not in out
    assert "term_not_in_source" not in out and "searched_other_script" not in out


def test_findings_without_any_number_are_warned_about_when_their_evidence_has_numbers(ready_case):
    draft = draft_of(ready_case)
    t = ready_case.sentence_tag
    draft["notes"]["card"]["main_findings"] = [u"小粒径催化剂的转化率最高 " + t("highest CO conversion"),
                                               u"温度降低时转化率明显下降 " + t("dropped to 61.3%")]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert "findings_without_numbers" in out and "87.5%" in out
    assert code == 0, "a warning: the statements are true, they are only not usable for a comparison"


def test_knowledge_point_whose_wording_the_paper_never_uses_is_warned_about(ready_case):
    draft = draft_of(ready_case)
    t = ready_case.sentence_tag
    draft["notes"]["knowledge_points"].append(
        {"term": u"克努森扩散", "aliases": ["Knudsen diffusion"], "type": "concept",
         "statement": u"孔内扩散的一种机制 " + t("converts synthesis gas")})
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert "term_not_in_source" in out and u"克努森扩散" in out


def test_translated_term_with_the_papers_wording_among_its_aliases_is_fine(ready_case):
    """The first knowledge point of the fixture is a Chinese term for an English paper, with 'FTS' and
    'Fischer-Tropsch synthesis' as aliases: that is how a translated term should be written."""
    code, out = ready_case.run("check")
    assert "term_not_in_source" not in out


def test_term_that_paraphrases_the_paper_word_by_word_is_fine():
    """The bundled example: alias 'mass transfer limitation' for a paper that says 'limited by mass transfer'."""
    import an_verify

    index = {"blocks": [{"type": "para", "text": "The plateau indicates that the reaction is no longer limited by mass transfer."},
                        {"type": "para", "text": u"传质限制在高转速下消失，产率不再随搅拌速度变化。"}]}
    assert an_verify._in_paper("mass transfer limitation", index)
    assert an_verify._in_paper("Mass-Transfer", index)
    assert an_verify._in_paper(u"传质限制的消失", index)
    assert not an_verify._in_paper("Knudsen diffusion", index)
    assert not an_verify._in_paper(u"克努森扩散", index)


def test_not_reported_searched_only_in_another_script_is_warned_about(ready_case):
    """The paper of the fixture is English: Chinese search words cannot hit, so zero hits prove nothing."""
    draft = draft_of(ready_case)
    draft["missing"] = [{"field": "funding", "kind": "not_reported", "note": u"全文未见资助说明", "searched": [u"资助", u"基金"]}]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert "searched_other_script" in out and u"用论文的语言再 find 一次" in out


def test_not_reported_searched_in_the_papers_language_is_not_warned_about(ready_case):
    code, out = ready_case.run("check")           # the fixture searches 'funding' and 'grant'
    assert "searched_other_script" not in out


def test_unknown_directive_lists_the_directives_instead_of_pointing_at_a_file(ready_case):
    draft = draft_of(ready_case)
    draft["contract"]["evidence"] = "@evidences"
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert "directive_unknown" in out and "@evidence" in out and "@notes.sections" in out
    assert "SKILL.md" not in out.split("directive_unknown", 1)[1].split("\n", 1)[0]


def test_prepare_says_what_to_do_when_no_section_was_recognised(make_case):
    paper = "Cobalt particles of 9 nm give the highest conversion, 87.5% at 513 K.\n\nThe run lasted 120 h.\n"
    case = make_case(paper=paper, paper_name="paper.txt")
    code, out = case.run("prepare")
    assert code == 0
    nxt = out.split("===== NEXT =====", 1)[1]
    assert u"目录里没有 [body] 章节" in nxt and "cannot_determine" in nxt


def test_crash_of_check_tells_the_model_to_go_on(make_case, monkeypatch, capsys):
    import anchornote

    case = make_case()
    assert case.run("prepare")[0] == 0

    def boom(args):
        raise RuntimeError("boom")

    monkeypatch.setattr(anchornote, "cmd_check", boom, raising=False)
    parser = anchornote.build_parser()
    monkeypatch.setattr(anchornote, "build_parser", lambda: _with_func(parser, "check", boom))
    code = anchornote.main(["check", "--work", case.work])
    out = capsys.readouterr().out
    assert code == 2 and "ERROR in check" in out
    assert u"跳过 check" in out and "finalize" in out
    assert case.result()["status"] == "partial", "the early result is still there: nothing was overwritten"


def _with_func(parser, command, func):
    """The parser of the command line with one subcommand bound to another function."""
    class Wrapped(object):
        def parse_args(self, argv=None):
            args = parser.parse_args(argv)
            if args.command == command:
                args.func = func
            return args

        def print_help(self):
            parser.print_help()
    return Wrapped()


def test_skill_md_first_step_is_a_command_that_can_be_copied():
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "submission")
    text = open(os.path.join(root, "SKILL.md"), encoding="utf-8").read()
    assert "python3 /skills/weekly-skill/scripts/anchornote.py prepare" in text
    assert "SK/scripts" not in text, "no placeholder the model would have to replace"
    # the guided loop: what ends a unit, what ends the steps, what ends the run
    for word in ("AN_END", "ALL UNITS DONE", "REPORT"):
        assert word in text, "SKILL.md names what the commands print: " + word
    # the hand-written draft has its own page, with the marks of its commands
    manual = open(os.path.join(root, "references", "manual-draft.md"), encoding="utf-8").read()
    for word in ("===== NEXT =====", "CHECK PASSED", "FINALIZE: status="):
        assert word in manual, "the step names what its command prints when it is done: " + word


# ----------------------------------------------------------------------------- hyphens at line ends

def test_hyphen_at_a_line_end_is_kept_when_the_paper_writes_the_word_with_it():
    """The judge of the Latin pages counted 22 words such as 'selfattention' on 15 pages: the hyphen of a
    compound that happens to stand at a line end was dropped like the hyphen of a divided word."""
    import an_formats

    an_formats.learn_words(["The self-attention mechanism is efficient.", "We need more information about it.",
                            "A long-range dependency is hard to model."])
    assert an_formats.join_lines(["with the canonical self-", "attention of the encoder"]) == "with the canonical self-attention of the encoder"
    assert an_formats.join_lines(["this gives more infor-", "mation to the decoder"]) == "this gives more information to the decoder"
    assert an_formats.join_lines(["captures the long-", "range dependency well"]) == "captures the long-range dependency well"
    # a word the paper writes both ways is joined as before: the plain form wins
    an_formats.learn_words(["A non-linear layer.", "The nonlinear layer."])
    assert an_formats.join_lines(["after the non-", "linear layer"]) == "after the nonlinear layer"
    an_formats.learn_words([])
    assert an_formats.join_lines(["with the canonical self-", "attention"]) == "with the canonical selfattention", \
        "nothing learned: the old rule"


def test_compound_cut_at_a_line_end_reads_as_the_paper_writes_it():
    lines = [("1 Method", 54.0, 60.0, 150.0, 12.0, True),
             ("The canonical self-attention is defined on tuple inputs, and its cost is quadratic in the", 54.0, 80.0, 558.0, 10.0),
             ("length of the sequence. To reduce it, we replace the canonical self-", 54.0, 92.0, 558.0, 10.0),
             ("attention by a sparse variant that keeps the dominant queries only.", 54.0, 104.0, 400.0, 10.0)]
    index = index_from_lines([lines], width=612.0, height=792.0)
    paragraph = block_with(index, "The canonical self-attention is defined")
    assert "replace the canonical self-attention by a sparse variant" in paragraph["text"]


# ----------------------------------------------------------------------------- three findings on the Chinese pages

def test_table_whose_last_column_names_equations_is_a_table():
    """arXiv:2206.07697 p.17: 'Tensor | Shapes | Equation' with (8), (10), (11) in the last column was an
    equation block labelled Eq. (10)."""
    lines = [("1 Tensor shapes", 108.0, 60.0, 220.0, 12.0, True),
             ("A glossary of the shapes of the various tensors in the architecture is given below for reference.", 108.0, 80.0, 504.0, 10.0)]
    rows = (("Tensor", "Shapes", "Equation"), ("h(t) i,kl2m2", "[N_atoms, N_channels, (l_max + 1)^2]", "(8)"),
            ("R(t) kl1l2l3(rji)", "[N_edges, N_channels, N_basis]", "(8)"), ("A(t) i,kl3m3", "[N_atoms, N_channels, (l_max + 1)^2]", "(8)"),
            ("B(t) i,nkLM", "[N_atoms, N_channels, N_path, (2 x L + 1)]", "(10)"), ("W zikL,n", "[N_channels, N_elements, N_path]", "(10)"),
            ("m(t) i,kLM", "[N_atoms, N_channels, (L + 1)^2]", "(11)"))
    for i, row in enumerate(rows):
        y = 104.0 + 13.0 * i
        lines += [(row[0], 150.0, y, 150.0 + 5.0 * len(row[0]), 10.0), (row[1], 250.0, y, 250.0 + 4.6 * len(row[1]), 10.0),
                  (row[2], 440.0, y, 440.0 + 5.0 * len(row[2]), 10.0)]
    lines += column(108.0, 504.0, 210.0, 6, 10.0, 11.0, last="The shapes are the same for every layer.")
    index = index_from_lines([lines], width=612.0, height=792.0)
    assert not [b for b in index["blocks"] if b["type"] == "equation"]
    table = [b for b in index["blocks"] if b["type"] == "table"]
    assert len(table) == 1 and "Tensor | Shapes | Equation" in table[0]["text"]
    assert "m(t) i,kLM | [N_atoms, N_channels, (L + 1)^2] | (11)" in table[0]["text"]


def test_block_of_several_numbered_formulas_says_so_in_its_label():
    """A Chinese physics article (.tmp sample zh_optics, p.3): equations (4) to (8) set as one aligned group
    carried the label of one of them."""
    lines = [("1 Model", 72.0, 60.0, 150.0, 12.0, True)]
    lines += column(72.0, 523.0, 80.0, 4, 10.0, 12.0, last="The amplitudes obey the following equations:")
    for i, number in enumerate(("4", "5", "6")):
        y = 140.0 + 22.0 * i
        lines += [(u"∂a%s/∂t = −γ a%s + g b%s" % (number, number, number), 230.0, y, 360.0, 10.0),
                  ("(%s)" % number, 505.0, y, 523.0, 10.0)]
    lines += column(72.0, 523.0, 220.0, 4, 10.0, 12.0, first="Here g is the coupling constant of the probe field.",
                    last="The decay rate is the same for all three levels.")
    index = index_from_lines([lines])
    equations = [b for b in index["blocks"] if b["type"] == "equation"]
    assert equations and all(b["label"] for b in equations)
    labels = [b["label"] for b in equations]
    assert labels in (["Eq. (4)-(6)"], ["Eq. (4)", "Eq. (5)", "Eq. (6)"]), labels


def test_list_item_goes_on_after_a_full_stop_at_its_hanging_indent():
    """A Chinese LaTeX paper (.tmp sample zh_cv, p.2): the second sentence of item 4 stood as a paragraph."""
    zh1 = u"验证了无监督预训练的有效性：实验表明，该模型通"
    lines = [(u"1 介绍", 49.7, 30.0, 100.0, 12.0, True),
             (u"3. 引入了解剖一致性约束：我们在预训练阶段引入了边缘", 49.7, 57.9, 292.7, 10.0),
             (u"损失函数，确保恢复的血管在解剖学上是合理的。", 62.4, 74.2, 250.0, 10.0),
             (u"4. " + zh1, 49.7, 145.8, 292.7, 10.0),
             (u"过在健康血管片段上进行自监督学习（未接触任何钙", 62.4, 162.2, 292.7, 10.0),
             (u"化数据），成功学会了正常管腔应该是什么样子。", 62.4, 177.7, 299.1, 10.0),
             (u"这种先验知识使得模型在面对严重钙化伪影", 62.4, 193.2, 292.6, 10.0),
             (u"时，能够准确修复血管管腔。", 62.4, 208.8, 200.0, 10.0),
             (u"以下是相关工作章节的内容，保持了术语的准确性和连贯性。", 42.5, 252.1, 292.7, 10.0)]
    index = index_from_lines([lines], width=612.0, height=792.0)
    item = block_with(index, zh1)
    assert item["type"] == "list"
    assert item["text"].endswith(u"能够准确修复血管管腔。"), item["text"][-30:]
    third = block_with(index, u"引入了解剖一致性约束")
    assert third["id"] != item["id"], "the item before stays its own block"
    assert block_with(index, u"以下是相关工作")["id"] != item["id"], "the paragraph at the column edge is not part of the item"


# ============================================================================= found by the judges in their second pass
# (docs/reports/page-judges/V1-round2.md, V2-round2.md)

def test_column_that_starts_one_row_higher_than_the_other_keeps_its_first_row():
    """arXiv:2308.04079 p.6: the left column opens with a figure, so the right column starts higher. Its
    first row, a full row of running text, was taken for a leftover of full-width text and read first:
    the paragraph that ends page 5 then took it in ('every N = 3000 number of tiles they overlap ...')."""
    one = [("3D Gaussians", 51.0, 40.0, 200.0, 14.0, True), ("1 Optimization", 51.0, 60.0, 160.0, 11.0, True)]
    one += column(51.0, 294.0, 80.0, 50, 9.0, 11.0, last="as described in the next section.")
    one += column(317.0, 560.0, 80.0, 50, 9.0, 11.0, first="In the first case we detect and treat the need for increasing the volume.",
                  last="An effective way to moderate the increase is to set the value close to zero every 3000")
    one[-1] = (one[-1][0], 317.0, one[-1][2], 560.0, 9.0)
    two = [("Clone", 80.0, 95.0, 100.0, 7.0), ("Optimization", 130.0, 95.0, 170.0, 7.0), ("Continues", 200.0, 95.0, 232.0, 7.0),
           ("Split", 80.0, 120.0, 96.0, 7.0), ("Optimization", 130.0, 120.0, 170.0, 7.0), ("Continues", 200.0, 120.0, 232.0, 7.0),
           ("Fig. 4. Our adaptive densification scheme. Top row: when small-scale", 51.0, 150.0, 294.0, 8.0),
           ("geometry is insufficiently covered we clone the respective Gaussian.", 51.0, 160.0, 280.0, 8.0)]
    two += column(51.0, 294.0, 185.0, 12, 9.0, 11.0, first="iterations. The optimization then increases the value where this is needed,",
                  last="for distant or large Gaussians.")
    two += column(51.0, 294.0, 185.0 + 12 * 11.0 + 6.0, 26, 9.0, 11.0, first="   Our method starts by splitting the screen into tiles of equal size,",
                  last="and we instantiate each Gaussian according to the")
    two[-1] = (two[-1][0], 51.0, two[-1][2], 294.0, 9.0)
    two[-26] = (two[-26][0].strip(), 60.0, two[-26][2], 294.0, 9.0)       # first-line indent of the second paragraph
    two += [("number of tiles they overlap and assign each instance a key that", 317.0, 84.0, 560.0, 9.0)]
    two += column(317.0, 560.0, 95.0, 48, 9.0, 11.0, first="combines view space depth and tile ID. We then sort Gaussians based",
                  last="which we will describe in the following.")
    index = index_from_lines([one, two], width=612.0, height=792.0)
    first = block_with(index, "An effective way to moderate the increase")
    assert "close to zero every 3000 iterations. The optimization then increases" in first["text"]
    assert first["text"].endswith("for distant or large Gaussians.") and "number of tiles" not in first["text"]
    second = block_with(index, "Our method starts by splitting the screen")
    assert "according to the number of tiles they overlap and assign each instance a key that combines view space depth" in second["text"]
    assert second["id"] != first["id"]


def test_short_last_row_of_full_width_text_above_the_columns_is_still_full_width():
    """Keep: the last, short row of an abstract set across the page belongs to the abstract."""
    lines = [("A two-column paper with a full-width abstract", 51.0, 40.0, 400.0, 14.0, True)]
    lines += [("Abstract. We study a simple model and report three results on its behaviour in the limit of large", 51.0, 70.0, 560.0, 9.0),
              ("systems, with a comparison against two earlier models from the literature on the same data and the", 51.0, 81.0, 560.0, 9.0),
              ("same budget.", 51.0, 92.0, 110.0, 9.0)]
    lines += column(51.0, 294.0, 120.0, 50, 9.0, 11.0, first="The first section introduces the model and its assumptions.",
                    last="as described in the next section.")
    lines += column(317.0, 560.0, 120.0, 50, 9.0, 11.0, first="The second column continues with the related work of the field.",
                    last="which closes the section.")
    index = index_from_lines([lines], width=612.0, height=792.0)
    abstract = block_with(index, "Abstract. We study a simple model")
    assert abstract["text"].endswith("same budget."), abstract["text"][-60:]


def test_last_row_of_a_full_width_caption_stays_with_it_though_it_reaches_the_column_edge():
    """arXiv:2403.03206 p.5, Figure 2: the last row of a caption set across both columns ends where the left
    column ends. It is the last row of the caption, not the first row of the column."""
    lines = [("1 Architecture", 55.0, 40.0, 200.0, 12.0, True)]
    lines += [("Figure 2. Our model architecture. Concatenation is indicated by a circle and element-wise multiplication by a star. The norm for Q and K", 55.0, 300.0, 541.0, 9.0),
              ("can be added to stabilize training runs. Best viewed zoomed in.", 55.0, 311.0, 290.0, 9.0)]
    lines += column(55.0, 291.0, 335.0, 30, 10.0, 12.0, first="Since text and image embeddings are conceptually quite different, we use",
                    last="yet take the other one into account.")
    lines += column(307.0, 543.0, 335.0, 30, 10.0, 12.0, first="For our scaling experiments, we parameterize the size of the model",
                    last="equal to the depth of the model.")
    index = index_from_lines([lines], width=612.0, height=792.0)
    caption = block_with(index, "Figure 2. Our model architecture", "caption")
    assert caption["text"].endswith("Best viewed zoomed in."), caption["text"][-70:]


def test_line_that_is_mostly_subscripts_is_body_text_for_the_paragraph_it_continues():
    """arXiv:2206.07697 p.16: a row of the algorithm's caption holds so many subscripts that its dominant
    glyph size is that of the subscripts. It was held to be small type, the rest of its sentence was
    passed over, and a formula fragment further down was joined to it instead."""
    lines = [("1 Loop tensor contractions", 108.0, 60.0, 300.0, 12.0, True)]
    lines += column(108.0, 504.0, 80.0, 4, 10.0, 11.0, last="We give here a brief reminder of the shapes.")
    row = {"text": "of size [Ncoupling] x [(lmax + 1)2], and weights W of size [Nelements, Nchannels, Ncoupling] for",
           "x0": 108.0, "y0": 140.0, "x1": 504.0, "y1": 147.0, "size": 7.0, "smax": 10.0, "bold": False, "blk": -1}
    after = column(108.0, 504.0, 148.0, 3, 10.0, 11.0, first="a given correlation order. The highest symmetry order of the features is fixed,",
                   last="and in practice we vectorize over all values.")
    code = [("i,l1m1,...,lv-1mv-1 <- c i,l1m1,...,lvmv A i,klvmv lvmv", 145.0, 200.0, 400.0, 7.0)]
    index = _index_with_raw_lines([lines, [row], after, code])
    paragraph = block_with(index, "of size [Ncoupling]")
    assert "Ncoupling] for a given correlation order. The highest symmetry order" in paragraph["text"]
    assert "<- c i,l1m1" not in paragraph["text"]


def _index_with_raw_lines(groups):
    """Like index_from_lines for one page, but a group may hold ready-made line records (with their own smax)."""
    import an_index

    lines = []
    for group in groups:
        for item in ([group] if isinstance(group, dict) else group):
            if isinstance(item, dict):
                lines.append(item)
            else:
                lines.append({"text": item[0], "x0": item[1], "y0": item[2], "x1": item[3], "y1": item[2] + item[4],
                              "size": item[4], "smax": item[4], "bold": bool(item[5]) if len(item) > 5 else False, "blk": -1})
    page = {"page": 1, "width": 612.0, "height": 792.0, "images": 0, "ocr": False, "lines": lines}
    doc = {"file": "paper.pdf", "kind": "pdf", "extractor": "lines", "sha256": "0" * 64, "bytes": 1, "pages": [page],
           "units": None, "page_count": 1, "paged": True, "geometry": True, "bold_info": True,
           "meta": {"title": None, "author": None, "toc": []}, "diag": {}}
    return an_index.build_index([doc])
