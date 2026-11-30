# -*- coding: utf-8 -*-
"""R3, AC4: blocks carry page, section and paragraph; headings follow the paper's own order."""
from __future__ import annotations

import json
import os

import pytest
from conftest import PAPER_MD, PAPER_ZH, build_docx, build_pdf, fitz_or_skip, write_file

from an_formats import (NumberSequence, caption_label, classify_heading_text, units_from_html, units_from_json,
                        units_from_latex, units_from_text)
from an_index import split_sentences


def section_titles(case, kinds=("body",), max_level=9):
    return [s["title"] for s in case.index()["sections"] if s["kind"] in kinds and s["level"] <= max_level]


def sentences(text):
    return [text[a:b].strip() for a, b in split_sentences(text)]


# ----------------------------------------------------------------------------- sentence splitting

def test_sentences_keep_abbreviations_and_decimals_together():
    text = "We used SGD, e.g. with momentum 0.9, as in Smith et al. (2019). The rate was 0.1. Results follow."
    assert sentences(text) == ["We used SGD, e.g. with momentum 0.9, as in Smith et al. (2019).",
                               "The rate was 0.1.", "Results follow."]


def test_sentences_do_not_split_figure_references():
    text = "As shown in Fig. 3 and Eq. 2, the yield rises. Table 1 lists the values."
    assert sentences(text) == ["As shown in Fig. 3 and Eq. 2, the yield rises.", "Table 1 lists the values."]


def test_sentences_split_after_footnote_mark_but_not_inside_decimal():
    text = "It is released in the tensor2tensor library.1 Because the design is common, we omit it. F1 was 93.2 points."
    assert sentences(text) == ["It is released in the tensor2tensor library.1",
                               "Because the design is common, we omit it.", "F1 was 93.2 points."]


def test_sentences_split_chinese_punctuation():
    text = u"转化率达到 87.5%。选择性为 81.2%；甲烷选择性较低。这是最终结论吗？"
    assert sentences(text) == [u"转化率达到 87.5%。", u"选择性为 81.2%；", u"甲烷选择性较低。", u"这是最终结论吗？"]


def test_fragment_too_short_for_a_sentence_joins_the_previous_one():
    assert sentences(u"这是最终结论吗？是的。") == [u"这是最终结论吗？是的。"]
    assert sentences("The yield rose sharply. See SI.") == ["The yield rose sharply. See SI."]


def test_sentence_spans_cover_the_text_in_order():
    text = "First one. Second one! Third?"
    spans = split_sentences(text)
    assert spans[0][0] == 0 and spans[-1][1] == len(text)
    assert all(a < b for a, b in spans) and all(x[1] <= y[0] for x, y in zip(spans, spans[1:]))


# ----------------------------------------------------------------------------- heading words

@pytest.mark.parametrize("line,level", [
    ("1 Introduction", 1), ("2.1 Catalyst preparation", 2), ("3.2.1 Scaled Dot-Product Attention", 3),
    ("Abstract", 1), ("REFERENCES", 1), (u"摘要", 1), (u"一、引言", 1), (u"第二章 实验方法", 1), (u"（一）样品制备", 2),
    ("II. RELATED WORK", 1), ("Appendix A: Proofs", 1),
])
def test_heading_forms_are_recognized(line, level):
    found = classify_heading_text(line)
    assert found is not None and found[0] == level


@pytest.mark.parametrize("line", [
    "This sentence ends with a period.", "Table 2: Results on the test set", "Figure 3 shows the trend",
    "1 2 3 4", "2019 was a good year for the field of catalysis and we return to it below,",
    "The cost of increasing model alignment is modest relative to pretraining and to the alternatives we tried",
])
def test_non_headings_are_rejected(line):
    assert classify_heading_text(line) is None


def test_number_sequence_rejects_list_items():
    seq = NumberSequence()
    assert seq.accept("1") and seq.accept("2") and seq.accept("2.1") and seq.accept("2.2") and seq.accept("3")
    assert not seq.accept("1"), "a new '1.' after section 3 is a list item, not a section"
    assert not seq.accept("7"), "a jump from 3 to 7 is not the next section"
    assert seq.accept("4")


def test_caption_label_tells_captions_from_sentences():
    assert caption_label("Table 2: Results") == ("Table", "2")
    assert caption_label("Fig. 3. Schematic of the reactor") == ("Figure", "3")
    assert caption_label(u"图 4 反应器示意图") == ("Figure", "4")
    assert caption_label(u"表1 催化剂性能") == ("Table", "1")
    assert caption_label("Supplementary Figure S2: XRD patterns") == ("Supplementary Figure", "S2")
    assert caption_label("Table 2 shows the results of the runs") is None
    assert caption_label(u"图 3 给出了转化率随温度的变化") is None


# ----------------------------------------------------------------------------- Markdown and text (AC4)

def test_markdown_sections_follow_the_paper(make_case):
    case = make_case()
    code, out = case.run("prepare")
    assert code == 0
    assert section_titles(case, max_level=1) == ["1 Introduction", "2 Methods", "3 Results", "4 Discussion",
                                                 "5 Conclusion"]
    assert section_titles(case, kinds=("abstract",)) == ["Abstract"]
    assert section_titles(case, kinds=("references",)) == ["References"]
    doc = case.index()["documents"][0]
    assert doc["title"] == "Cobalt Catalysts for Low-Temperature Fischer-Tropsch Synthesis"
    assert doc["language"] == "en"


def test_markdown_subsections_are_nested(make_case):
    case = make_case()
    case.run("prepare")
    sections = dict((s["title"], s) for s in case.index()["sections"])
    methods = sections["2 Methods"]
    assert sections["2.1 Catalyst preparation"]["parent"] == methods["id"]
    assert sections["2.2 Reaction tests"]["level"] == 2
    assert methods["first"] <= sections["2.1 Catalyst preparation"]["first"] <= methods["last"]


def test_blocks_carry_section_paragraph_and_sentences(make_case):
    case = make_case()
    case.run("prepare")
    block = case.block("dropped to 61.3%")
    sections = dict((s["id"], s) for s in case.index()["sections"])
    assert sections[block["sec"]]["title"] == "3 Results"
    assert block["para"] == 1 and block["type"] == "para"
    assert len(block["sents"]) == 4
    start, end = block["sents"][2]
    assert block["text"][start:end].strip() == "At 220 °C the conversion dropped to 61.3%."
    assert block["line"] is not None, "a file without pages keeps the source line"


def test_table_caption_and_references_are_typed(make_case):
    case = make_case()
    case.run("prepare")
    index = case.index()
    types = dict((b["id"], b["type"]) for b in index["blocks"])
    table = case.block("Co-9 | 9 | 87.5", "table")
    assert len(table["sents"]) == 4, "each table row can be cited on its own"
    assert [t["label"] for t in index["tables"]] == ["Table 1"]
    assert [f["label"] for f in index["figures"]] == ["Figure 1"]
    assert sum(1 for t in types.values() if t == "reference") == 2


def test_abbreviations_stated_by_the_paper_are_listed(make_case):
    case = make_case()
    case.run("prepare")
    abbr = dict((a["abbr"], a["full"]) for a in case.index()["abbreviations"])
    assert abbr["FTS"].lower().replace("-", " ") == "fischer tropsch synthesis"


def test_chinese_paper_sections_and_language(make_case):
    case = make_case(paper=PAPER_ZH)
    case.run("prepare")
    assert section_titles(case) == [u"一、引言", u"二、实验方法", u"三、结果与讨论", u"四、结论"]
    assert case.index()["documents"][0]["language"] == "zh"
    assert len(case.block(u"温度降至")["sents"]) >= 2


def test_plain_text_with_page_breaks_gets_page_numbers(make_case):
    text = ("A Study of Things\n\nAbstract\n\nWe study things. The yield was 55.5% under the stated conditions "
            "and the paper explains why in the sections below, at some length, so that the block is long.\n\n"
            "1 Introduction\n\nThings matter because they are everywhere and affect many other things in practice.\n"
            "\f"
            "2 Methods\n\nWe measured things at 300 K using a calibrated instrument over a period of ten days.\n\n"
            "3 Results\n\nThe yield was 55.5% and the error was small across all of the repeated measurements.\n")
    case = make_case(paper=text, paper_name="paper.txt")
    case.run("prepare")
    assert section_titles(case) == ["1 Introduction", "2 Methods", "3 Results"]
    assert case.block("Things matter")["page"] == 1
    assert case.block("We measured things")["page"] == 2
    assert case.index()["documents"][0]["paged"] is True


def test_numbered_list_in_body_is_not_a_heading():
    text = ("1 Introduction\n\nWe draw three lessons from this work.\n\n1. The cost is modest relative to training.\n\n"
            "2. The model generalizes to new settings.\n\n2 Methods\n\nWe did the work carefully.\n")
    units, _ = units_from_text(text)
    headings = [u["text"] for u in units if u["type"] == "heading"]
    assert headings == ["1 Introduction", "2 Methods"]


# ----------------------------------------------------------------------------- HTML, LaTeX, JSON, DOCX

def test_html_units_keep_headings_and_skip_scripts():
    html = ("<html><head><title>Site</title><script>var x = 1;</script></head><body><nav>menu</nav>"
            "<h1>Paper Title</h1><h2>Abstract</h2><p>We study things.</p><h2>1 Introduction</h2>"
            "<p>Things matter a lot.</p><figure><figcaption>Figure 1: A thing.</figcaption></figure>"
            "<table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table></body></html>")
    units, _ = units_from_html(html)
    kinds = [(u["type"], u["text"]) for u in units]
    assert ("heading", "Paper Title") in kinds and ("heading", "1 Introduction") in kinds
    assert ("para", "We study things.") in kinds
    assert ("caption", "Figure 1: A thing.") in kinds
    assert ("table", "A | B\n1 | 2") in kinds
    assert not any("var x" in text or "menu" in text for _, text in kinds)


def test_html_paper_is_indexed_with_title_and_sections(make_case):
    html = ("<html><body><h1>Paper Title</h1><h2>Abstract</h2><p>We study things at length in this paper and "
            "report what we find in the sections that follow, with numbers.</p><h2>1 Introduction</h2><p>Things "
            "matter because they are common in the field and affect results.</p><h2>2 Results</h2><p>The yield "
            "was 55.5% under the conditions described above and stayed stable.</p></body></html>")
    case = make_case(paper=html, paper_name="paper.html")
    case.run("prepare")
    assert case.index()["documents"][0]["title"] == "Paper Title"
    assert section_titles(case) == ["1 Introduction", "2 Results"]


def test_latex_units_number_figures_and_equations():
    tex = (r"\documentclass{article}\title{A \textbf{Bold} Title}\begin{document}\maketitle"
           r"\begin{abstract}We study things.\end{abstract}"
           r"\section{Introduction}Things matter~\cite{smith2019}. See Fig.~\ref{fig:a}."
           r"\subsection{Scope}Only things."
           r"\begin{figure}\includegraphics{a.png}\caption{A thing.}\label{fig:a}\end{figure}"
           r"\begin{equation}E = mc^2\label{eq:e}\end{equation}"
           r"\begin{thebibliography}{9}\bibitem{smith2019} Smith, J. Things. 2019.\end{thebibliography}"
           r"\end{document}")
    units, _ = units_from_latex(tex)
    kinds = [(u["type"], u["text"]) for u in units]
    assert ("title", "A Bold Title") in kinds
    assert ("heading", "Introduction") in kinds and ("heading", "Scope") in kinds
    assert ("caption", "Figure 1: A thing.") in kinds
    assert any(t == "equation" and "E = mc^2" in text and "(1)" in text for t, text in kinds)
    assert any(t == "reference" and "Smith" in text for t, text in kinds)
    assert any(t == "para" and "[cite: smith2019]" in text for t, text in kinds)


def test_json_units_read_pages_and_sections():
    obj = {"title": "Paper", "pages": [
        {"page": 1, "blocks": [{"type": "heading", "text": "1 Introduction"}, {"type": "text", "text": "Things matter."}]},
        {"page": 2, "blocks": [{"type": "heading", "text": "2 Results"}, {"type": "text", "text": "Yield 55.5%."}]}]}
    units, info = units_from_json(obj)
    assert [(u["type"], u["text"], u["page"]) for u in units if u["type"] != "title"] == [
        ("heading", "1 Introduction", 1), ("para", "Things matter.", 1),
        ("heading", "2 Results", 2), ("para", "Yield 55.5%.", 2)]
    assert info["paged"] is True


def test_json_material_is_indexed_when_named_as_paper(make_case):
    obj = {"sections": [{"heading": "1 Introduction", "text": "Things matter because they are common. " * 8},
                        {"heading": "2 Results", "text": "The yield was 55.5% under the stated conditions. " * 8}]}
    case = make_case(paper=None, case_extra={"paper": "parsed.json"})
    case.add("parsed.json", json.dumps(obj))
    code, _ = case.run("prepare")
    assert code == 0
    assert section_titles(case) == ["1 Introduction", "2 Results"]


def test_docx_headings_and_paragraphs(make_case):
    case = make_case(paper=None)
    build_docx(os.path.join(case.input, "paper.docx"), [
        ("Title", "A Study of Things"), ("Heading1", "1 Introduction"),
        (None, "Things matter because they are common in the field and they affect many results in practice."),
        ("Heading1", "2 Results"), ("Heading2", "2.1 Yield"),
        (None, "The yield was 55.5% under the stated conditions and it stayed stable across the ten repeated runs."),
        (None, "Table 1: Yields of the three runs.")])
    code, _ = case.run("prepare")
    assert code == 0
    assert case.index()["documents"][0]["title"] == "A Study of Things"
    assert section_titles(case) == ["1 Introduction", "2 Results", "2.1 Yield"]
    assert case.block("Yields of the three runs")["type"] == "caption"


# ----------------------------------------------------------------------------- PDF layout

LEFT = [("h1", "1 Introduction"),
        ("p", "Catalysis matters for the chemical industry and has been studied for a very long time in many places. "
              "Cobalt is the preferred metal for low temperature operation and it is used in slurry reactors."),
        ("h1", "2 Methods"),
        ("p", "Catalysts were prepared by impregnation with a cobalt loading of 15 wt% and then calcined in air. "
              "The samples were dried overnight before the reaction tests were started in the reactor.")]
RIGHT = [("p", "Reaction tests were run in a fixed-bed reactor at 2.0 MPa for a total of 120 hours on stream. "
               "The gas hourly space velocity was kept constant during every one of the runs that we report."),
         ("h1", "3 Results"),
         ("p", "The best catalyst reached a CO conversion of 87.5% at 240 degrees and it was stable over time. "
               "The selectivity to heavy hydrocarbons was 81.2% for the same catalyst under these conditions.")]
TOP = [("title", "Cobalt Catalysts for Fischer-Tropsch Synthesis"),
       ("p", "Jane Doe and Wei Zhang, Institute of Catalysis"),
       ("h1", "Abstract"),
       ("p", "We study cobalt catalysts supported on alumina and report their performance in synthesis gas conversion.")]


def test_pdf_two_columns_are_read_left_then_right(make_case):
    fitz_or_skip()
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), [{"top": TOP, "left": LEFT, "right": RIGHT}],
              header="Journal of Catalysis 2024")
    code, out = case.run("prepare")
    assert code == 0, out
    index = case.index()
    order = [b["text"][:22] for b in index["blocks"] if b["type"] in ("para", "heading")]
    intro = next(i for i, t in enumerate(order) if t.startswith("Catalysis matters"))
    methods = next(i for i, t in enumerate(order) if t.startswith("Catalysts were prepare"))
    tests = next(i for i, t in enumerate(order) if t.startswith("Reaction tests were ru"))
    best = next(i for i, t in enumerate(order) if t.startswith("The best catalyst reac"))
    assert intro < methods < tests < best, "the left column is read to its end before the right column"
    assert index["documents"][0]["layout"]["two_column_pages"] == [1]
    assert section_titles(case) == ["1 Introduction", "2 Methods", "3 Results"]
    assert index["documents"][0]["title"] == "Cobalt Catalysts for Fischer-Tropsch Synthesis"


def test_pdf_lines_of_one_paragraph_are_joined_without_mixing_columns(make_case):
    fitz_or_skip()
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), [{"top": TOP, "left": LEFT, "right": RIGHT}])
    case.run("prepare")
    block = case.block("Catalysis matters")
    assert "slurry reactors." in block["text"], "the paragraph is one block across its wrapped lines"
    assert "Reaction tests" not in block["text"], "text of the other column is not mixed in"


def test_pdf_headers_footers_and_page_numbers_are_removed(make_case):
    fitz_or_skip()
    case = make_case(paper=None)
    pages = []
    for n in range(1, 5):
        pages.append([("h1", "%d Section number %d" % (n, n)),
                      ("p", "This is the body text of section %d and it is long enough to count as a paragraph. "
                            "It carries the value %d.5 that belongs to this page only and to no other." % (n, n))])
    build_pdf(os.path.join(case.input, "paper.pdf"), pages, header="Journal of Catalysis 2024, 15, 100-110")
    case.run("prepare")
    index = case.index()
    texts = [b["text"] for b in index["blocks"]]
    assert not any("Journal of Catalysis" in t for t in texts), "the running header is not part of the body"
    assert not any(t.strip() in ("1", "2", "3", "4") for t in texts), "page numbers are not blocks"
    assert [case.block("value %d.5" % n)["page"] for n in range(1, 5)] == [1, 2, 3, 4]
    assert index["documents"][0]["layout"]["furniture_removed"]


def test_pdf_paragraph_continues_across_a_page_break(make_case):
    fitz_or_skip()
    case = make_case(paper=None)
    first = [("h1", "1 Introduction"),
             ("p", "The first page ends in the middle of a sentence that is long enough to be a real paragraph and "
                   "that keeps going without any final punctuation at the bottom of the page so it must continue")]
    second = [("p", "on the second page where the very same sentence finally comes to its end with a period."),
              ("h1", "2 Methods"),
              ("p", "A new paragraph starts here with its own content and it stands apart from the one before it.")]
    build_pdf(os.path.join(case.input, "paper.pdf"), [first, second])
    case.run("prepare")
    block = case.block("The first page ends")
    assert "finally comes to its end with a period." in block["text"]
    assert block["page"] == 1 and block["page_end"] == 2


def test_pdf_caption_and_missing_figure_are_reported(make_case):
    fitz_or_skip()
    case = make_case(paper=None)
    page = [("h1", "1 Results"),
            ("p", "Figure 1 shows the conversion as a function of temperature for all of the catalysts we tested. "
                  "Figure 2 shows the selectivity, which follows a different trend over the same range."),
            ("cap", "Figure 1: CO conversion as a function of temperature."),
            ("p", "The values in the figure agree with the table and with the text of the section above it.")]
    build_pdf(os.path.join(case.input, "paper.pdf"), [page])
    code, out = case.run("prepare")
    index = case.index()
    assert [f["label"] for f in index["figures"]] == ["Figure 1"]
    assert index["missing_refs"] == {"Figure": [2]}
    assert "REFERRED TO BUT NOT EXTRACTED" in out


def test_reading_copy_marks_blocks_pages_and_sentences(make_case):
    case = make_case()
    case.run("prepare")
    copy = open(os.path.join(case.an, "paper.txt"), encoding="utf-8").read()
    block = case.block("dropped to 61.3%")
    line = [l for l in copy.split("\n") if l.startswith("[%s|" % block["id"])][0]
    assert "{2}" in line and "{3}At 220 °C the conversion dropped to 61.3%." in line
    assert "== S" in copy and "3 Results" in copy


def test_show_pages_through_the_whole_paper(make_case):
    paper = PAPER_MD + "\n\n## 6 Extra\n\n" + "\n\n".join(
        "Paragraph %d of the long section repeats a plain statement about the catalyst many times over. " % i * 6
        for i in range(60))
    case = make_case(paper=paper)
    case.run("prepare")
    seen = []
    for _ in range(12):
        code, out = case.run("show", "--max-chars", "6000")
        assert code == 0
        assert len(out) < 9000
        seen.append(out)
        if "END of selection" in out:
            break
    assert "END of selection" in seen[-1] and len(seen) >= 3
    joined = "\n".join(seen)
    readable = [b["id"] for b in case.index()["blocks"] if b["type"] != "reference"]
    assert all("[%s|" % b in joined or "[%s]" % b in joined for b in readable), "every readable block was shown once"
    assert "NEXT:" in seen[0] and "continues at" in seen[0]


def test_show_output_stays_under_the_harness_limits(make_case):
    paper = u"# 长文\n\n## 一、引言\n\n" + u"\n\n".join(u"这是第 %d 段，内容是关于催化剂性能的中文叙述，用来检验字节预算是否生效。" % i * 12
                                                 for i in range(200))
    case = make_case(paper=paper)
    case.run("prepare")
    code, out = case.run("show")
    assert len(out.encode("utf-8")) <= 64000, "command output above 64000 bytes is cut by the harness"
    assert len(out) / 4.0 <= 12500, "a tool result above 12500 estimated tokens is spilled by the harness"
    assert "NEXT:" in out


def test_find_reports_hits_with_sentence_refs(make_case):
    case = make_case()
    case.run("prepare")
    code, out = case.run("find", "87.5%|no-such-term")
    assert code == 0
    assert "87.5%=" in out and "no-such-term=0" in out
    block = case.block("highest CO conversion")
    assert "[%s." % block["id"] in out
    code, out = case.run("find", "funding|grant")
    assert "0 sentence(s)" in out and "not_reported" in out
