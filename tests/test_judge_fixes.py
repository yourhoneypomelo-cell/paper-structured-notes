# -*- coding: utf-8 -*-
"""What the blind judges found on zh-novelty (T33): the base run of the same model was judged better."""
from __future__ import annotations

import io
import json
import os

PAPER = u"""# 论文新颖性测度指标研究

## 摘要

本文提出知识离心度指标测度论文新颖性。结果表明团队规模越大新颖性越低，回归系数为 -0.005。

## 1 引言

现有基于引用的指标需要时间积累，本文针对及时评价的问题提出新的指标。

## 2 数据与方法

本研究采用 OpenAlex 数据库中的 20184 篇论文作为样本，在参考文献不少于 5 篇的条件下计算指标。

## 3 结论

综上，知识离心度可以在论文发表时测度新颖性。

## 参考文献

[1] Uzzi B. Atypical combinations and scientific impact. Science, 2013.

## 附录A 样本构成

荣誉组共有 10008 篇论文，影响力组共有 7077 篇论文，零被引组共有 2939 篇论文，三组合计用于对比分析。
"""


def _json(case, name):
    return json.load(io.open(os.path.join(case.an, name), encoding="utf-8"))


def test_a_latin_label_is_compared_by_whole_words():
    """c007: domain=chemical_eng on a paper about stochastic differential equations was not flagged ('eng' in 'length')."""
    from an_case import label_mismatches
    paper = ("We study one-dimensional non-autonomous stochastic differential equations. The length of the "
             "interval and the strength of the noise decide whether a solution exists; models of interest rates follow.")
    flagged = label_mismatches([{"key": "domain", "value": "chemical_eng"}], paper)
    assert [m["value"] for m in flagged] == ["chemical_eng"], flagged
    kept = label_mismatches([{"key": "domain", "value": "stochastic_analysis"}], paper)
    assert kept == [], kept


def test_a_long_section_gets_more_proposed_points_and_the_rules_ask_for_more(make_case):
    """zh-novelty: the judge found the Skill's notes thinner than the base run's (31 points to 52, 8 terms)."""
    import anchornote
    sentences = u"".join(u"在第 %d 组实验中，样本数量为 %d 篇，测得的知识离心度均值为 0.%d。" % (n, 100 + n, 500 + n) for n in range(1, 46))
    paper = PAPER.replace(u"本研究采用 OpenAlex 数据库中的 20184 篇论文作为样本", sentences + u"本研究采用 OpenAlex 数据库中的 20184 篇论文作为样本")
    case = make_case(paper=paper, paper_name="paper.md")
    case.run("prepare")
    by_title = dict((item["title"], item) for item in _json(case, "baseline.json")["notes"]["sections"])
    assert len(by_title[u"2 数据与方法"]["points"]) >= 4, by_title[u"2 数据与方法"]["points"]
    rules = u" ".join(anchornote.RULES["zh"]["section"] + anchornote.RULES["zh"]["terms"])
    assert u"2 到 4 条" not in rules and u"5 到 8 条" not in rules, rules


TABLE_APPENDIX = u"""

## 附录B 分组样本量

表2 三组论文的样本量与多样性

| 组别 | 样本量 | 香农指数 |
| --- | --- | --- |
| 荣誉组 | 10008 | 1.099 |
| 影响力组 | 7077 | 1.231 |
| 零被引组 | 2939 | 1.305 |
"""


def test_an_appendix_of_a_table_alone_is_planned_with_its_rows(make_case):
    """zh-novelty: appendices A and B held only a caption and a table, so no sentence was picked and no unit came."""
    case = make_case(paper=PAPER + TABLE_APPENDIX, paper_name="paper.md")
    code, out = case.run("prepare")
    assert code == 0, out[-600:]
    titles = dict((s["id"], s["title"]) for s in case.index()["sections"])
    table_sec = [sid for sid, title in titles.items() if title.startswith(u"附录B")]
    assert table_sec, titles
    planned = [sec for unit in _json(case, "guide.json")["units"] if unit["kind"] == "section" for sec in unit["secs"]]
    assert table_sec[0] in planned, planned
    noted = dict((item["sec"], item) for item in _json(case, "baseline.json")["notes"]["sections"])
    assert any(u"10008" in point for point in noted[table_sec[0]]["points"]), noted[table_sec[0]]


CARD_UNIT = {"id": "card", "kind": "card"}


def test_the_card_unit_takes_conflicts_the_model_found():
    """zh-novelty: 20184 in the text against 20024 summed over the groups; guided mode had no place to say so."""
    import an_guide
    text = (u"研究问题：如何及时测度新颖性 [@B003]\n存疑与冲突：\n"
            u"- 正文样本合计 20184 篇，附录三组之和为 20024 篇，两处不一致 [@B007][@B020.2]\n")
    content, _ = an_guide.parse_unit(text, CARD_UNIT)
    assert content["conflicts"] == [u"正文样本合计 20184 篇，附录三组之和为 20024 篇，两处不一致 [@B007][@B020.2]"], content
    assert content["card"]["research_question"].startswith(u"如何及时")
    none, _ = an_guide.parse_unit(u"存疑与冲突：\n- 无\n", CARD_UNIT)
    assert none.get("conflicts") == [], none


def test_conflicts_of_the_card_unit_become_conflict_declarations():
    import an_guide
    baseline = {"contract": {}, "missing": [], "notes": {"card": {}, "sections": [], "knowledge_points": []}}
    accepted = {"card": {"card": {}, "missing": {}, "conflicts": [u"表 3 的 N=20184 与 2.3 节子样本 20158 不一致 [@B050.1]"]}}
    draft = an_guide.compose(baseline, [CARD_UNIT], accepted, {"card": "model"})
    conflicts = [m for m in draft["missing"] if m["kind"] == "conflict"]
    assert len(conflicts) == 1 and u"20158" in conflicts[0]["note"], draft["missing"]


def test_card_template_offers_the_conflict_line(make_case):
    import an_guide
    case = make_case(paper=PAPER, paper_name="paper.md")
    case.run("prepare")
    baseline = _json(case, "baseline.json")
    lines = an_guide.unit_template(CARD_UNIT, baseline, None, "zh", case.index())
    assert u"存疑与冲突：" in lines and lines[lines.index(u"存疑与冲突：") + 1] == u"- 无", lines[-4:]


def test_a_conflict_in_the_result_names_block_and_page(make_case):
    case = make_case(paper=PAPER, paper_name="paper.md")
    case.run("prepare", "--manual")
    tag = case.sentence_tag(u"20184")
    case.draft({"missing": [{"field": "notes.conflicts", "kind": "conflict",
                             "note": u"正文合计 20184 篇与附录三组之和 20024 篇不一致 " + tag}]})
    code, out = case.run("finalize")
    assert code == 0, out[-600:]
    found = [u for u in case.result()["uncertainty"] if u["kind"] == "conflict" and u"20024" in u["detail"]]
    assert found and "[@" not in found[0]["detail"] and u"B0" in found[0]["detail"], case.result()["uncertainty"]


def test_the_formula_rule_asks_for_the_formula():
    """Three judges faulted notes that named 'the formula on p.3' instead of writing it."""
    import anchornote
    for lang in ("zh", "en"):
        rule = anchornote.RULES[lang]["equation"]
        assert (u"写出公式本体" in rule) if lang == "zh" else ("Write the formula itself" in rule), rule
        assert u"不要照 equation 块重写公式" not in rule and "do not rewrite the formula" not in rule


def test_reading_the_whole_paper_before_the_steps_leaves_no_coverage_gap(make_case):
    """zh-novelty: 65% of the readable blocks were shown, and the result said success beside that gap."""
    case = make_case(paper=PAPER + TABLE_APPENDIX, paper_name="paper.md")
    code, out = case.run("prepare")
    assert u"先通读全文" in out
    for _ in range(10):
        code, out = case.run("show")
        if "END of selection" in out:
            break
    code, out = case.run("finalize")
    assert code == 0, out[-600:]
    kinds = [u["kind"] for u in case.result()["uncertainty"]]
    assert "reading_coverage" not in kinds, case.result()["uncertainty"]


def test_used_in_names_the_fields_of_result_json(make_case):
    """A judge found used_in pointing at notes.sections[i] and notes.card.* while result.json says outline_notes and paper_card."""
    import json as _j
    contract = {"required": ["case_id", "outline_notes", "paper_card", "summary", "sources", "status"],
                "fields": {"outline_notes": u"按论文原有章节顺序的笔记；每节含 title、gist 和 points，points 每条带原文出处",
                           "paper_card": u"研究问题、数据来源、方法、主要发现、局限",
                           "summary": u"全文概述", "sources": u"每条关键笔记的原文位置：页码、章节、段落",
                           "status": u"success、partial、cannot_determine 或 refused"}}
    case = make_case(paper=PAPER, paper_name="paper.md", contract=contract)
    code, out = case.run("prepare")
    assert code == 0, out[-600:]
    code, out = case.run("finalize")
    assert code == 0, out[-600:]
    result = case.result()
    uses = [use for row in result["sources"] if isinstance(row, dict) for use in row.get("used_in") or []]
    assert uses, result["sources"][:2]
    assert not [u for u in uses if u.startswith(("notes.", "contract."))], uses
    for use in uses:
        head = use.split(".")[0].split("[")[0]
        assert head in result, (use, list(result))


FIGURE_APPENDIX = u"""

## 附录C

图3 随机森林特征重要性
"""


def test_an_appendix_of_one_figure_is_planned(make_case):
    """zh-novelty v5: appendix C held one figure and 27 characters, and the judges missed it."""
    case = make_case(paper=PAPER + FIGURE_APPENDIX, paper_name="paper.md")
    case.run("prepare")
    titles = dict((s["id"], s["title"]) for s in case.index()["sections"])
    figure_sec = [sid for sid, title in titles.items() if title.startswith(u"附录C")]
    planned = [sec for unit in _json(case, "guide.json")["units"] if unit["kind"] == "section" for sec in unit["secs"]]
    assert figure_sec and figure_sec[0] in planned, (titles, planned)


def test_status_detail_names_case_id_and_lists_each_takeover_point_once(make_case):
    case = make_case(paper=PAPER, paper_name="paper.md")
    case.run("prepare")
    case.run("finalize")
    detail = case.result()["status_detail"]
    assert detail["contract"]["case_id"] == "written", detail["contract"]
    points = detail["human_takeover"]
    assert len(points) == len(set(points)), points


def test_the_card_unit_takes_what_the_paper_leaves_unstated():
    """Judges asked for the unstated: how Top1% was drawn, the date of the citation snapshot, the software."""
    import an_guide
    text = (u"存疑与冲突：\n- 无\n未交代：\n- 零被引的判定时点未说明（查过：截至、快照、检索时间）\n")
    content, _ = an_guide.parse_unit(text, CARD_UNIT)
    assert content["unstated"] == [u"零被引的判定时点未说明（查过：截至、快照、检索时间）"], content
    draft = an_guide.compose({"contract": {}, "missing": [], "notes": {"card": {}, "sections": [], "knowledge_points": []}},
                             [CARD_UNIT], {"card": content}, {"card": "model"})
    gaps = [m for m in draft["missing"] if m["field"] == an_guide.UNSTATED_FIELD]
    assert gaps and gaps[0]["kind"] == "not_reported" and gaps[0]["searched"][:1] == [u"截至"], draft["missing"]
    import anchornote
    rules = u" ".join(anchornote.RULES["zh"]["card"])
    assert u"未交代" in rules and u"差多少" in rules, rules


def test_an_appendix_with_content_is_planned_and_noted_but_not_required(make_case):
    """zh-novelty: appendices A to C held the group sizes; no unit showed them and coverage was 65%."""
    case = make_case(paper=PAPER, paper_name="paper.md")
    code, out = case.run("prepare")
    assert code == 0, out[-600:]
    titles = dict((s["id"], s["title"]) for s in case.index()["sections"])
    appendix = [sid for sid, title in titles.items() if title.startswith(u"附录A")]
    assert appendix, titles
    planned = [sec for unit in _json(case, "guide.json")["units"] if unit["kind"] == "section" for sec in unit["secs"]]
    assert appendix[0] in planned, planned
    noted = [item["sec"] for item in _json(case, "baseline.json")["notes"]["sections"]]
    assert appendix[0] in noted and noted[-1] == appendix[0], noted
    import an_index
    assert appendix[0] not in [s["id"] for s in an_index.note_sections(case.index())], "the body alone is required"
