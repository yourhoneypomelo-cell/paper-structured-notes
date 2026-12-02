# -*- coding: utf-8 -*-
"""What the steps show (T36): floats where their text is, and no step of its own for a parent without prose."""
from __future__ import annotations

import io
import json
import os
import re


def _paper():
    curve = " ".join("With %d training configurations the force error was %d.%d meV/A." % (50 * n, 30 - n, n)
                     for n in range(1, 70))
    cost = " ".join("On %d GPUs the evaluation of one structure took %d.%d ms." % (n, 10 + n, n) for n in range(1, 70))
    return ("# Higher order messages\n\n## Abstract\n\nWe propose a model that reaches 7.8 meV with two layers.\n\n"
            "## 1 Introduction\n\nMessage passing models need many layers to reach a good accuracy on molecules.\n\n"
            "## 5 Results\n\n### 5.1 Effect of higher order messages\n\n"
            "On the left panel of Figure 2, we train invariant models with increasing correlation order. " + curve + "\n\n"
            "### 5.2 Scaling and cost\n\n"
            "We report the evaluation times of all models in Table 2. " + cost + "\n\n"
            "Figure 2: Learning curve of force errors for aspirin; the slope s is -0.33 for the 2-body model.\n\n"
            "### 5.3 Benchmarks\n\nThe errors on the 3BPA set are given in Table 2 and improve by about 30%.\n\n"
            "Table 2: Root-mean-square errors and latency of the models.\n\n"
            "| model | E | latency |\n| --- | --- | --- |\n| MACE | 3.0 | 24.3 |\n| NequIP | 3.3 | 103.5 |\n\n"
            "## 6 Discussion\n\nIn summary higher order messages reduce the number of layers that are needed.\n")


def _json(case, name):
    return json.load(io.open(os.path.join(case.an, name), encoding="utf-8"))


def _sections(case):
    return dict((s["title"], s["id"]) for s in case.index()["sections"])


def _step_with(case, title):
    """Run `step` (skipping units) until the step whose heading names `title`; returns its text."""
    code, out = case.run("step")
    for _ in range(12):
        head = [line for line in out.splitlines() if line.startswith(u"===== 第")]
        if head and title in head[0]:
            return out
        code, out = case.run("step", "--skip")
    raise AssertionError("no step for %r: %s" % (title, out[:600]))


def test_a_figure_printed_in_the_next_section_is_shown_with_the_section_that_discusses_it(make_case):
    """mace v8.4: Figure 2 is discussed in 5.1 and printed in 5.2; its slopes never reached the notes of 5.1."""
    case = make_case(paper=_paper(), paper_name="paper.md")
    code, out = case.run("prepare")
    assert code == 0, out[-600:]
    caption = case.block("Figure 2: Learning curve")
    assert caption["type"] == "caption" and caption["label"] == "Figure 2", caption
    secs = _sections(case)
    assert caption["sec"] == secs["5.2 Scaling and cost"]
    out = _step_with(case, "5.1 Effect")
    first = out.index(u"5.1 Effect of higher order messages")
    assert u"本节正文提到的 Figure 2" in out and "[%s|" % caption["id"] in out[first:], out[first:first + 3000]
    out = _step_with(case, "5.2 Scaling")
    assert u"本节正文没有提到 Figure 2" in out and secs["5.1 Effect of higher order messages"] in out, out[:3000]


def test_a_table_named_by_an_earlier_section_is_shown_there_too(make_case):
    """mace: Table 2 holds the timings 5.2 reports but is printed in 5.3.2; 5.3 still shows it as its own."""
    import an_guide
    case = make_case(paper=_paper(), paper_name="paper.md")
    case.run("prepare")
    index = case.index()
    secs = _sections(case)
    table = case.block("MACE | 3.0", "table")
    noted = [sec for unit in _json(case, "guide.json")["units"] if unit["kind"] == "section" for sec in unit["secs"]]
    lines, shown, left = an_guide.unit_source({"secs": [secs["5.2 Scaling and cost"]]}, index, noted=noted)
    assert table["id"] in shown, lines
    assert any(u"本节正文提到的 Table 2" in line for line in lines), lines
    lines, shown, left = an_guide.unit_source({"secs": [secs["5.3 Benchmarks"]]}, index, noted=noted)
    assert table["id"] in shown and not any(u"没有提到 Table 2" in line for line in lines), lines


def test_an_appendix_table_is_not_taken_for_table_1():
    """zh-novelty: '附表1' names the table of appendix A, not Table 1 of the body."""
    import an_guide
    found = [(kind, number) for regex, kind in an_guide._MENTION for number in regex.findall(u"见附表1和表2，附图3给出分布。")]
    assert sorted(found) == sorted([("Appendix Table", "1"), ("Table", "2"), ("Appendix Figure", "3")]), found


def test_a_parent_without_prose_rides_with_its_first_part_and_writes_no_points(make_case, handed):
    """mace 1.5.1: '5 Results' took a step of its own, was sent back for having no points, and its one point cited
    its heading; both judges read that as no evidence."""
    case = make_case(paper=_paper(), paper_name="paper.md")
    case.run("prepare")
    secs = _sections(case)
    results, first = secs["5 Results"], secs["5.1 Effect of higher order messages"]
    baseline = dict((item["sec"], item) for item in _json(case, "baseline.json")["notes"]["sections"])
    assert baseline[results].get("_parts_only") and not baseline[results]["points"], baseline[results]
    units = [unit["secs"] for unit in _json(case, "guide.json")["units"] if unit["kind"] == "section"]
    assert [results] not in units and any(results in u and first in u for u in units), units
    out = _step_with(case, "5 Results")
    assert u"没有自己的正文" in out, out[-1500:]
    heading = case.block("5 Results", "heading")["id"]
    point = case.sentence_tag("On the left panel of Figure 2")
    handed["text"] = (u"## %s 5 Results\n要点：\n- 本节汇总三组实验 [@%s]\n概括：本节分为 5.1、5.2、5.3 三部分。\n"
                      u"作用：检验高阶消息的效果。\n承接：承接方法一节。\n"
                      u"## %s 5.1\n要点：\n- 作者用逐步增加相关阶的不变模型重做了学习曲线实验 %s\n"
                      u"概括：高阶消息改变学习曲线的斜率。\n作用：检验高阶消息。\n承接：引出成本分析。\n"
                      % (results, heading, first, point))
    code, out = case.run("step")
    assert u"%s 没有要点" % results not in out, out[-1500:]
    code, out = case.run("finalize")
    assert code == 0, out[-800:]
    text = json.dumps(case.result(), ensure_ascii=False)
    assert u"本节汇总三组实验" not in text, text[:2000]
    assert u"本节分为 5.1、5.2、5.3 三部分" in text, text[:2000]


def test_short_sections_of_a_step_are_shown_whole_next_to_a_long_one():
    """mace: '6 Discussions' next to the long appendix kept its heading only, shared by length."""
    import an_guide
    shares = an_guide._shares([800, 400, 400, 20000], 5600)
    assert shares[:3] == [800, 400, 400] and abs(sum(shares) - 5600) < 1e-6, shares
    shares = an_guide._shares([3600, 8000], 5400)
    assert shares[1] > shares[0] and abs(sum(shares) - 5400) < 1e-6, shares
    assert an_guide._shares([100, 200], 5600) == [100, 200]
