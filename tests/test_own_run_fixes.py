# -*- coding: utf-8 -*-
"""Regressions found by the 100 own runs (T27)."""
from __future__ import annotations

import io
import os

from an_formats import units_from_html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_void_meta_and_link_do_not_drop_the_article_body():
    html = (
        "<html><head><title>Lead-free relaxors</title>"
        '<meta charset="utf-8"><link rel="stylesheet" href="a.css">'
        "</head><body><h2>Introduction</h2>"
        "<p>The energy-storage density reached 10.5 J/cm3 under the stated field.</p>"
        "</body></html>"
    )
    units, _ = units_from_html(html)
    texts = [u["text"] for u in units]
    assert any("10.5" in text for text in texts), texts


def test_jats_caption_title_is_not_a_section():
    html = (
        "<article><body><sec><title>Methods</title>"
        "<p>We measured 12 samples under the stated field.</p>"
        "<supplementary-material><caption><title>S1 Table. Extra counts.</title></caption>"
        "</supplementary-material></sec></body></article>"
    )
    units, _ = units_from_html(html)
    headings = [u["text"] for u in units if u["type"] == "heading"]
    assert headings == ["Methods"], headings
    assert any(u["type"] == "caption" and "S1 Table" in u["text"] for u in units)


def test_orcid_block_is_not_a_section():
    html = (
        "<html><body><h2>ORCID iDs</h2>"
        "<p>Jane Doe https://orcid.org/0000-0002-1825-0097</p>"
        "<h2>References</h2><p>A real reference sentence that stays a section.</p></body></html>"
    )
    units, _ = units_from_html(html)
    headings = [u["text"] for u in units if u["type"] == "heading"]
    assert "ORCID iDs" not in headings, headings
    assert "References" in headings


def test_article_body_drops_chrome_outside_it():
    html = (
        "<html><body><h2>Search</h2><p>Search the site for papers and authors now.</p>"
        '<div class="c-article-body"><h2>Introduction</h2>'
        "<p>The density reached 10.5 in this experiment.</p></div>"
        "<h2>About this article</h2><p>Publisher chrome after the body.</p></body></html>"
    )
    units, _ = units_from_html(html)
    headings = [u["text"] for u in units if u["type"] == "heading"]
    texts = " ".join(u["text"] for u in units)
    assert headings == ["Introduction"], headings
    assert "10.5" in texts and "Search the site" not in texts


def test_nested_ethics_does_not_swallow_the_methods(make_case):
    html = (
        "<article><body><sec><title>Materials and methods</title>"
        "<p>The sample was 120 people and the questionnaire asked about reading time.</p>"
        "<sec><title>Ethics statement</title>"
        "<p>The board approved the protocol before any response was collected.</p></sec>"
        "<sec><title>Analyses</title>"
        "<p>We fit a negative binomial model to the minutes each participant reported.</p></sec>"
        "</sec></body></article>"
    )
    case = make_case(paper=html, paper_name="paper.html")
    case.run("prepare")
    by_title = dict((s["title"], s) for s in case.index()["sections"])
    assert by_title["Materials and methods"]["kind"] == "body"
    assert by_title["Ethics statement"]["kind"] == "back"
    assert by_title["Analyses"]["kind"] == "body"
    assert by_title["Analyses"]["parent"] == by_title["Materials and methods"]["id"]


def test_contents_row_is_not_a_heading_line():
    from an_formats import toc_row
    assert toc_row("2 Stochastic interpolant framework 9")
    assert toc_row("3.1 Planning .... 14")
    assert not toc_row("2 Methods")
    assert not toc_row("The yield was 55.5% on page 9.")
    assert toc_row("4 Scaling the Harness: Multi-Agent Orchestration over Code 34 4.1 Improved "
                   "Coding Support . . . . . . . . . . 35")
    from an_formats import orcid_heading
    assert orcid_heading("ORCID® iDs")
    assert not orcid_heading("References")


def _show_to_end(case):
    out = ""
    for _ in range(12):
        code, out = case.run("show")
        assert code == 0, out[-600:]
        if "END of selection" in out:
            return out
    raise AssertionError("show did not reach END: " + out[-400:])


def test_show_in_a_guided_step_points_back_to_the_open_step(make_case):
    """c002, c006: show ended with the hand-written flow and pulled the model out of the steps."""
    from conftest import PAPER_ZH
    case = make_case(paper=PAPER_ZH)
    case.run("prepare")
    code, step_out = case.run("step")
    assert code == 0, step_out[-600:]
    tail = _show_to_end(case).split("END of selection", 1)[1]
    assert "draft.json" not in tail and "finalize" not in tail, tail
    assert " step" in tail and "u01" in tail, tail


def test_show_before_the_first_step_points_to_step(make_case):
    from conftest import PAPER_ZH
    case = make_case(paper=PAPER_ZH)
    case.run("prepare")
    tail = _show_to_end(case).split("END of selection", 1)[1]
    assert "draft.json" not in tail and " step" in tail, tail


def test_show_after_a_manual_prepare_keeps_the_draft_instruction(make_case):
    from conftest import PAPER_ZH
    case = make_case(paper=PAPER_ZH)
    case.run("prepare", "--manual")
    tail = _show_to_end(case).split("END of selection", 1)[1]
    assert "draft.json" in tail, tail


LIMITED = [{"name": "summary", "type": "string", "description": u"60 字以内的全文摘要"}, {"name": "status"}]


def test_limited_field_over_its_limit_with_anchors_is_delivered_without_inline_anchors(make_case):
    """zh-novelty, both models: the overview held 228 and 232 characters with anchors for '200 字以内'."""
    import re
    case = make_case(contract=LIMITED)
    case.run("prepare", "--manual")
    tag = case.sentence_tag("highest CO conversion")
    text = u"九纳米钴催化剂在二百四十摄氏度下取得最高的一氧化碳转化率，数值为 87.5%，此时重质烃选择性仍保持较高水平且十分稳定"
    assert len(re.sub(r"\s+", "", text)) == 58
    case.draft({"contract": {"summary": text + " " + tag}})
    code, out = case.run("finalize")
    assert code == 0, out[-600:]
    result = case.result()
    delivered = result["summary"]
    assert len(re.sub(r"\s+", "", delivered)) <= 60, delivered
    assert "[E" not in delivered and "87.5%" in delivered
    rows = [row for row in result.get("evidence") or [] if "summary" in (row.get("used_in") or [])]
    assert rows, "the anchor stays in the evidence table"


def test_limited_field_that_fits_with_anchors_keeps_them(make_case):
    case = make_case(contract=LIMITED)
    case.run("prepare", "--manual")
    tag = case.sentence_tag("highest CO conversion")
    case.draft({"contract": {"summary": u"九纳米催化剂转化率最高，为 87.5% " + tag}})
    code, out = case.run("finalize")
    assert code == 0, out[-600:]
    assert "[E1" in case.result()["summary"]


def _block(block_id, kind, text):
    return {"id": block_id, "type": kind, "text": text, "sents": [(0, len(text))], "sec": "S1"}


def test_funding_in_a_first_page_footnote_is_offered_for_the_field():
    """c006 and 24 more: 基金项目 stood in a footnote block and the program proposed 未报告."""
    import an_guide
    index = {"documents": [{"language": "zh"}], "blocks": [
        _block("B014", "para", u"本文研究了冷启动过程中燃料电池的温度分布与电压变化规律。"),
        _block("B015", "footnote", u"基金项目：国家重点研发计划项目（2023YFB3408303）；安徽省自然科学基金项目（2208085ME141）"),
    ]}
    spec = {"name": "funding", "description": u"基金或资助信息"}
    terms, found = an_guide.field_candidates(spec, index)
    assert [ref for ref, _ in found] == ["B015"], (terms, found)


def test_funding_label_in_english_is_found():
    import an_guide
    index = {"documents": [{"language": "en"}], "blocks": [
        _block("B040", "para", "Funding: This work was supported by the National Science Foundation under award 2211.")]}
    terms, found = an_guide.field_candidates({"name": "funding", "description": "funding sources"}, index)
    assert found and found[0][0] == "B040", found


LIMITS_ZH = u"""# 燃料电池冷启动的温度场研究

## 摘要

本文研究了质子交换膜燃料电池在零下二十摄氏度冷启动时的温度分布，结果表明预热功率提高后启动时间缩短 35.2%。

## 1 引言

冷启动是燃料电池车辆在寒冷地区使用的主要障碍，本文针对这一问题建立了三维传热模型。

## 2 方法

本研究采用三维非稳态传热模型，在环境温度为零下二十摄氏度的条件下计算电堆的温度场。

## 3 结果与讨论

预热功率由 200 W 提高到 400 W 时，启动时间由 125 s 缩短到 81 s。

## 4 结论

综上，提高预热功率可以显著缩短冷启动时间。需要指出的是，本文尚未考虑膜内水分结冰对传热的影响，相关结论仍需在更多工况下验证。受限于实验条件，模型只在单一电堆上进行了校核。
"""


def _baseline(case):
    import json
    return json.load(io.open(os.path.join(case.an, "baseline.json"), encoding="utf-8"))


def test_limits_phrased_without_the_word_limit_reach_the_card(make_case):
    """c011, c010 and 21 more: the authors' limits were phrased 需要指出的是 … 尚未 …, 受限于 … and the card said 未报告."""
    case = make_case(paper=LIMITS_ZH, paper_name="paper.md")
    case.run("prepare")
    card = _baseline(case)["notes"]["card"]
    limits = u" ".join(card["limitations"])
    assert u"尚未考虑膜内水分结冰" in limits and u"受限于实验条件" in limits, limits
    assert u"受限于" not in card["conclusions"] and u"综上" in card["conclusions"], card["conclusions"]
    assert any(u"125 s" in point for point in card["main_findings"]), card["main_findings"]


def test_nature_html_fixture_keeps_more_than_the_title():
    path = os.path.join(ROOT, "bench", "corpus", "cases", "c085", "input", "materials", "paper.html")
    html = io.open(path, encoding="utf-8", errors="replace").read()
    units, _ = units_from_html(html)
    paras = [u for u in units if u["type"] == "para" and len(u["text"]) > 80]
    assert len(paras) >= 20, len(units)
