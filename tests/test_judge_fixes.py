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
    result = case.result()
    found = [u for u in result["uncertainty"] if u["kind"] == "conflict" and u"20024" in u["detail"]]
    assert found and "[@" not in found[0]["detail"], result["uncertainty"]
    # (D64: the place is an entry of the evidence table, with block and page, like every other anchor)
    import re as _re
    ref = _re.search(r"\[(E\d+) ", found[0]["detail"])
    rows = dict((row["ref"], row) for row in result["evidence"])
    row = rows[ref.group(1)] if ref else {}
    assert row.get("block") == case.block(u"20184")["id"] and (row.get("page") or row.get("source_line")), (found, row)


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
    assert gaps and gaps[0]["kind"] == "not_reported" and u"查过：截至" in gaps[0]["note"], draft["missing"]
    import anchornote
    rules = u" ".join(anchornote.RULES["zh"]["card"])
    assert u"未交代" in rules and u"差多少" in rules, rules


LATEX_PAPER = (u"\\documentclass{article}\\begin{document}\\title{Index}\\maketitle\n"
               u"\\section{Method}\nThe index is computed as follows and reaches 0.5 in the samples we studied here.\n"
               u"\\[KE = 1 - \\sqrt[3]{2L/(N(N-1))}\\]\n"
               u"\\section{Conclusion}\nIn summary the index measures novelty at publication time.\n\\end{document}\n")


def _cited_row(make_case, paper, name, kind, row_number=None):
    case = make_case(paper=paper, paper_name=name)
    case.run("prepare", "--manual")
    block = [b["id"] for b in case.index()["blocks"] if b["type"] == kind][0]
    tag = u"[@%s.%d]" % (block, row_number) if row_number else u"[@%s]" % block
    case.draft({"contract": {"summary": u"见原文 " + tag}})
    code, out = case.run("finalize")
    assert code == 0, out[-600:]
    rows = dict((row["block"], row) for row in case.result()["evidence"])
    return rows[block], rows


def test_rows_of_formulas_and_tables_do_not_claim_to_be_word_for_word(make_case):
    """Judges on zh-novelty v6: E11 and E32 said verbatim=true over a formula whose text layer was rearranged."""
    row, _ = _cited_row(make_case, PAPER + TABLE_APPENDIX, "paper.md", "table", 2)
    assert row["verbatim"] is False and row.get("quote_note"), row
    row, rows = _cited_row(make_case, LATEX_PAPER, "paper.tex", "equation")
    assert row["verbatim"] is False and row.get("quote_note"), row


def test_result_json_names_no_local_paths_and_counts_case_id(make_case):
    """Judges: skill_report leaked local Windows paths, and 'required 9' read against a contract of ten."""
    contract = {"required": ["case_id", "summary", "status"],
                "fields": {"summary": u"全文概述", "status": u"success、partial、cannot_determine 或 refused"}}
    case = make_case(paper=PAPER, paper_name="paper.md", contract=contract)
    case.run("prepare")
    case.run("finalize")
    result = case.result()
    assert "paths" not in result["skill_report"]
    assert case.an.replace("\\", "/").split("/work")[0] not in json.dumps(result, ensure_ascii=False).replace("\\\\", "/")
    assert result["status_detail"]["contract"]["required"] == 3, result["status_detail"]["contract"]


def test_unstated_items_keep_their_words_in_the_note_and_ask_for_no_review():
    """v6: '未交代' items carried searched words that stand in the paper, and the program flagged its own items."""
    import an_guide
    content, _ = an_guide.parse_unit(u"未交代：\n- Top1%高被引的分位口径未说明（查过：分位、口径）\n", CARD_UNIT)
    draft = an_guide.compose({"contract": {}, "missing": [], "notes": {"card": {}, "sections": [], "knowledge_points": []}},
                             [CARD_UNIT], {"card": content}, {"card": "model"})
    gaps = [m for m in draft["missing"] if m["field"] == an_guide.UNSTATED_FIELD]
    assert gaps and not gaps[0].get("searched") and u"查过：分位" in gaps[0]["note"], gaps


SUBSECTION_PAPER = u"""# 小节测试论文

## 摘要

本文研究小节的笔记写法，结果表明每个小节都要有要点。

## 1 方法

本章说明数据与模型。

### 1.1 数据

本研究采用 OpenAlex 数据库中的 20184 篇论文作为样本。

### 1.2 研究思路

以高被引论文和零被引论文的对比说明新颖性与影响力的关系。

## 2 结论

综上，每个小节都有要点时笔记更完整。
"""


def test_a_step_over_a_section_with_subsections_asks_for_a_point_in_each(make_case):
    """v6: '1.2 研究思路' under section 2 got no point of its own."""
    case = make_case(paper=SUBSECTION_PAPER, paper_name="paper.md")
    case.run("prepare")
    code, out = case.run("step")
    assert code == 0, out[-600:]
    line = [l for l in out.splitlines() if u"每个小节" in l]
    assert line and u"1.1" in line[0] and u"1.2" in line[0], out[:1500]


def test_rules_for_tables_and_terms():
    import anchornote
    assert u"表注" in anchornote.RULES["zh"]["table"] and "note" in anchornote.RULES["en"]["table"]
    assert u"10 到 15 条" in u" ".join(anchornote.RULES["zh"]["terms"])
    import an_guide
    assert an_guide.MAX_TERMS >= 15


def test_a_length_limit_counts_spaces_the_way_a_reader_does(make_case):
    """mace: the judges counted 328 characters, spaces and English included, against '300 字以内'."""
    contract = [{"name": "summary", "type": "string", "description": u"300 字以内的全文摘要"}, {"name": "status"}]
    case = make_case(contract=contract)
    case.run("prepare", "--manual")
    text = u"MACE uses higher order messages and reaches the accuracy " * 6
    assert len(text.replace(" ", "")) < 300 < len(" ".join(text.split()))
    case.draft({"contract": {"summary": text.strip()}})
    code, out = case.run("check")
    assert "contract_length" in out, out[-800:]


def _english_paper():
    filler = " ".join("In run %d the model reached an error of %d.%d meV on the held-out set." % (n, 10 + n, n)
                      for n in range(1, 70))
    return ("# Higher order messages\n\n## Abstract\n\nWe propose a model that reaches 7.8 meV with two layers.\n\n"
            "## 1 Introduction\n\nMessage passing models need many layers to reach a good accuracy on molecules.\n\n"
            "## 5 Results\n\n### 5.1 Effect of higher order messages\n\n" + filler + "\n\n"
            "### 5.2 Scaling and cost\n\n" + filler.replace("error", "latency") + "\n\n"
            "## 6 Discussion\n\nIn summary higher order messages reduce the number of layers that are needed.\n\n"
            "## 7 Reproducibility Statements\n\nThe code and the trained models are available in a public repository "
            "together with the scripts that reproduce every table of the paper.\n\n"
            "## 8 Acknowledgement\n\nWe thank the computing centre for the allocation of time on its cluster.\n")


def test_a_parent_without_prose_does_not_repeat_the_points_of_its_subsections(make_case):
    """mace: '5 Results' and 5.1/5.2 carried the same evidence rows (E52, E53, E25, E4, E28)."""
    case = make_case(paper=_english_paper(), paper_name="paper.md")
    case.run("prepare")
    noted = _json(case, "baseline.json")["notes"]["sections"]
    titles = dict((s["id"], s["title"]) for s in case.index()["sections"])
    by_title = dict((titles[item["sec"]], item) for item in noted)
    assert "5.1 Effect of higher order messages" in by_title, list(by_title)
    # (an evidence row is one sentence: 1.5.3 guides a parent's reader to its parts with their own sentences)
    import an_guide
    parent = an_guide._cited(by_title["5 Results"].get("points") or [])
    children = an_guide._cited(by_title["5.1 Effect of higher order messages"]["points"]
                               + by_title["5.2 Scaling and cost"]["points"])
    assert not parent & children, (parent, children)
    assert by_title["5 Results"].get("summary") or by_title["5 Results"].get("points"), by_title["5 Results"]


def test_statement_sections_after_the_body_are_noted_and_acknowledgements_are_not(make_case):
    """mace: §7 Reproducibility and §8 Ethical Statements were missing from the skeleton."""
    case = make_case(paper=_english_paper(), paper_name="paper.md")
    case.run("prepare")
    titles = dict((s["id"], s["title"]) for s in case.index()["sections"])
    noted = [titles[item["sec"]] for item in _json(case, "baseline.json")["notes"]["sections"]]
    assert "7 Reproducibility Statements" in noted, noted
    assert "8 Acknowledgement" not in noted, noted


def test_the_role_rule_asks_for_the_section_s_own_function():
    """mace: 'purpose' read like a template ('提出问题并交代背景', '展开论述') in every section."""
    import anchornote
    rule = u" ".join(anchornote.RULES["zh"]["section"])
    assert u"可以不改" not in rule and u"通用" in rule, rule
    assert "may stay" not in u" ".join(anchornote.RULES["en"]["section"])


def test_a_results_section_keeps_up_to_ten_points():
    """mace: the Skill runs stopped at 57 or 58 points, six per section, while the base runs wrote the table values."""
    import an_guide
    unit = {"id": "u03", "kind": "section", "secs": ["S9"]}
    text = u"要点：\n" + u"".join(u"- 第 %d 组的误差为 %d.%d meV [@B0%02d]\n" % (n, 10 + n, n, 40 + n) for n in range(1, 11))
    content, remarks = an_guide.parse_unit(text, unit)
    assert len(content["sections"]["S9"]["points"]) == 10, (content, remarks)
    import anchornote
    assert u"10 条" in u" ".join(anchornote.RULES["zh"]["section"])


def test_a_field_still_over_its_limit_is_cut_at_a_sentence_end_not_dropped():
    """mace v8: the summary was over 300 twice, the repair dropped it, and the result went partial without one."""
    import an_guide
    from an_verify import measured_length, strip_tags
    text = (u"第一句说明研究问题和动机 [@B009.3]。第二句说明方法与高阶消息的构造方式 [@B049.6]。"
            u"第三句给出基准上的主要结果和训练耗时，这一句比较长，放不进上限 [@B075.8]。")
    cut = an_guide.fit_to_limit(text, 50, "chars")
    assert cut.endswith(u"[@B049.6]。") and u"第三句" not in cut, cut
    assert measured_length(strip_tags(cut), "chars") <= 50
    assert an_guide.fit_to_limit(u"一句话就超过了上限的整段文字没有任何句号可以切分" * 3, 20, "chars") is None


def test_check_warnings_stay_in_verification_not_in_uncertainty(make_case):
    """mace v8.1: a false 'direction' warning stood in uncertainty, which the contract keeps for gaps and conflicts."""
    case = make_case(paper=PAPER, paper_name="paper.md")
    case.run("prepare", "--manual")
    case.draft({"missing": [{"field": "funding", "kind": "not_reported", "note": u"未报告",
                             "searched": [u"OpenAlex"]}]})
    code, out = case.run("finalize")
    assert code == 0, out[-600:]
    result = case.result()
    assert not [u for u in result["uncertainty"] if u["kind"] == "needs_review"], result["uncertainty"]
    assert "OpenAlex" in json.dumps(result["verification"], ensure_ascii=False)


OUTLINE_CONTRACT = {"required": ["case_id", "overview", "outline_notes", "status"],
                    "fields": {"overview": u"200 字以内的全文概述，说明研究问题、做法和主要结论",
                               "outline_notes": u"按论文原有章节顺序的笔记；每节含 title、gist 和 points，points 每条带原文出处",
                               "status": u"success、partial、cannot_determine 或 refused"}}


def test_every_section_note_has_a_gist(make_case):
    """GLM on zh-novelty left two gists empty, against a contract that asks each section for title, gist and points."""
    case = make_case(paper=PAPER, paper_name="paper.md", contract=OUTLINE_CONTRACT)
    case.run("prepare")
    code, out = case.run("finalize")
    assert code == 0, out[-600:]
    notes = case.result()["outline_notes"]
    assert notes and all((item.get("gist") or "").strip() for item in notes), notes
    assert all("[@" not in item["gist"] for item in notes)


def test_the_early_result_has_an_overview_when_the_abstract_is_typed_as_paragraphs(make_case):
    """Ling on mace stopped after one step; the early result had no summary, because the abstract paragraphs
    of 'Abstract' are typed para (own-run pattern P01)."""
    case = make_case(paper=_english_paper(), paper_name="paper.md", contract=OUTLINE_CONTRACT)
    code, out = case.run("prepare")
    assert code == 0, out[-600:]
    assert (case.result().get("overview") or "").strip(), case.result().get("overview")


def test_rules_ask_for_every_item_of_an_overview_and_a_step_asks_not_to_stop(make_case):
    """GLM's overview left out the main conclusions; Ling answered in words after the first step and the run ended."""
    import anchornote
    assert u"说明里列出的每一项" in u" ".join(anchornote.RULES["zh"]["fields"])
    case = make_case(paper=PAPER, paper_name="paper.md")
    case.run("prepare")
    code, out = case.run("step")
    assert u"不要只用文字回复" in out, out[-800:]


TERMS_CONTRACT = {"required": ["case_id", "overview", "key_terms", "status"],
                  "fields": {"overview": u"200 字以内的全文概述，说明研究问题、做法和主要结论",
                             "key_terms": u"术语、缩写、同义表述及其定义，去重，带出处",
                             "status": u"success、partial、cannot_determine 或 refused"}}


def test_terms_come_before_sections_when_a_contract_field_holds_them(make_case):
    """Qwen v8.3 on zh-novelty: the clock left out the terms unit, and key_terms were the program's fragments."""
    import anchornote
    case = make_case(paper=PAPER, paper_name="paper.md", contract=TERMS_CONTRACT)
    case.run("prepare")
    baseline = _json(case, "baseline.json")
    assert "terms" in anchornote._must_kinds(baseline), anchornote._must_kinds(baseline)
    plain = make_case(paper=PAPER, paper_name="paper.md", contract=OUTLINE_CONTRACT)
    plain.run("prepare")
    assert "terms" not in anchornote._must_kinds(_json(plain, "baseline.json"))


def _block(block_id, kind, text):
    return {"id": block_id, "type": kind, "text": text, "sents": [(0, len(text))], "sec": "S1"}


def test_program_terms_do_not_open_with_a_function_word():
    """'即知识离心度' and '并采用方差膨胀因子' stood as terms in key_terms."""
    import an_guide
    text = [u"本文提出新的指标，即知识离心度（Knowledge Eccentricity, KE），用于测度论文在发表时的新颖性。",
            u"回归分析中并采用方差膨胀因子（VIF）检验了自变量之间的多重共线性问题，结果表明共线性较轻。"]
    index = {"documents": [{"language": "zh"}], "abbreviations": [],
             "blocks": [_block("B0%02d" % (n + 10), "para", t) for n, t in enumerate(text)]}
    terms = [p["term"] for p in an_guide.knowledge_candidates(index, 10)]
    assert u"知识离心度" in terms and u"方差膨胀因子" in terms, terms
    assert not [t for t in terms if t[:1] in u"即并"], terms


def _open_unit(out):
    import re as _re
    found = _re.findall(u"步（(\\w+)）", out)
    return found[-1] if found else None


def test_a_field_with_one_bad_sentence_keeps_its_good_sentences(make_case, handed):
    """DeepSeek v8.3: the repaired overview was dropped whole, the result fell back to clipped abstract sentences,
    and the model then rewrote result.json itself."""
    case = make_case(paper=PAPER, paper_name="paper.md", contract=TERMS_CONTRACT)
    case.run("prepare")
    good = case.sentence_tag(u"本研究采用 OpenAlex")
    bad = case.sentence_tag(u"回归系数为 -0.005")
    text = (u"overview：本研究以 OpenAlex 数据库中的 20184 篇论文为样本测度新颖性 %s。"
            u"团队规模越大新颖性越低，回归系数为 -0.009 %s。\n" % (good, bad))
    code, out = case.run("step")
    for _ in range(12):
        unit = _open_unit(out)
        if unit == "fields":
            break
        code, out = case.run("step", "--skip")
    assert _open_unit(out) == "fields", out[-600:]
    hand_in = lambda: (handed.__setitem__("text", text), case.run("step"))[1]
    hand_in()
    code, out = hand_in()
    overview = case.result()["overview"]
    assert u"20184" in overview and u"-0.009" not in overview, (overview, out[-800:])


def test_the_program_overview_ends_at_a_full_stop(make_case):
    """v8.3: the program's overview ended in '；' when the next clause did not fit."""
    assert u"本文提出知识离心度指标测度论文新颖性。" in PAPER
    paper = PAPER.replace(u"本文提出知识离心度指标测度论文新颖性。",
                          u"本文提出知识离心度指标，用参考文献之间的引用关系测度论文的新颖性，发表时即可计算；"
                          u"结果表明团队规模越大新颖性越低，参考文献量越多新颖性越高，这一结论在控制领域和年份后仍然成立。")
    contract = {"required": ["case_id", "overview", "status"],
                "fields": {"overview": u"60 字以内的全文概述", "status": u"success、partial、cannot_determine 或 refused"}}
    case = make_case(paper=paper, paper_name="paper.md", contract=contract)
    case.run("prepare")
    overview = (case.result().get("overview") or u"").strip()
    import re as _re
    assert overview and not _re.search(u"；\\s*(\\[|$)", overview), overview
    assert _re.search(u"。\\s*(\\[[^\\]]*\\])?$", overview), overview


def test_finalize_says_result_json_is_the_program_s(make_case):
    """DeepSeek v8.3 edited result.json with its own script after finalize."""
    case = make_case(paper=PAPER, paper_name="paper.md")
    case.run("prepare")
    code, out = case.run("finalize")
    assert u"不要自己改 result.json" in out, out[-600:]


def test_a_paper_kept_under_environment_is_found_through_resources_yaml(make_case):
    """Statement read again (T35): 'Resource entry point: environment/resources.yaml'; the Harbor rules keep an
    Agent-visible paper at environment/reference/paper.pdf. The Skill looked under /input only."""
    import glob
    import shutil
    case = make_case(paper=PAPER, paper_name="paper.md")
    found = [p for p in glob.glob(os.path.join(case.input, "**", "paper.md"), recursive=True)]
    assert found
    root = os.path.dirname(os.path.abspath(case.input))
    env = os.path.join(root, "environment")
    os.makedirs(os.path.join(env, "reference"))
    shutil.move(found[0], os.path.join(env, "reference", "paper.md"))
    with io.open(os.path.join(env, "resources.yaml"), "w", encoding="utf-8") as handle:
        handle.write(u"resources:\n  - name: paper\n    path: reference/paper.md\n    description: the paper of the case\n")
    code, out = case.run("prepare")
    assert code == 0, out[-600:]
    text = u" ".join(b["text"] for b in case.index()["blocks"])
    assert u"知识离心度" in text, out[-800:]
    assert "resources.yaml" in out, out[-800:]


def test_an_environment_file_case_json_does_not_name_is_not_taken(make_case):
    """A case whose material is missing must say so, not take an example paper of the image."""
    case = make_case(paper=PAPER, paper_name="paper.md")
    import glob
    for path in glob.glob(os.path.join(case.input, "**", "paper.md"), recursive=True):
        os.remove(path)
    env = os.path.join(os.path.dirname(os.path.abspath(case.input)), "environment", "examples")
    os.makedirs(env)
    with io.open(os.path.join(env, "example-paper.md"), "w", encoding="utf-8") as handle:
        handle.write(PAPER)
    code, out = case.run("prepare")
    assert not [b for b in case.index()["blocks"] if u"知识离心度" in b["text"]], out[-600:]


def _english_paper_with_intro():
    return _english_paper().replace("## 5 Results\n\n", "## 5 Results\n\nThis section reports the learning curves "
                                    "and the cost of the model on the benchmarks we used for all experiments.\n\n")


def test_a_step_over_a_parent_whose_parts_are_noted_says_not_to_repeat(make_case):
    """mace v8.4: '5 Results' repeated the points of 5.1 and 5.2 (E107, E105) in both places."""
    case = make_case(paper=_english_paper_with_intro(), paper_name="paper.md")
    case.run("prepare")
    code, out = case.run("step")
    for _ in range(10):
        head = [l for l in out.splitlines() if l.startswith(u"===== 第")]
        if head and "5 Results" in head[0]:
            break
        code, out = case.run("step", "--skip")
    assert head and "5 Results" in head[0], out[:800]
    assert u"同一事实只写一次" in out or "only once" in out, out[:1500]


def test_rules_ask_for_arabic_digits():
    """mace v8.4: 'two 次消息传递迭代', 'five or six 次迭代' in Chinese notes."""
    import anchornote
    assert u"阿拉伯数字" in u" ".join(anchornote.RULES["zh"]["section"])


def test_an_abstract_section_opens_the_outline_and_is_not_required(make_case):
    """Judges on mace and zh-novelty: the outline had no entry for the abstract."""
    case = make_case(paper=_english_paper(), paper_name="paper.md")
    case.run("prepare")
    titles = dict((s["id"], s["title"]) for s in case.index()["sections"])
    noted = [titles[item["sec"]] for item in _json(case, "baseline.json")["notes"]["sections"]]
    assert noted and noted[0] == "Abstract", noted
    import an_index
    assert "Abstract" not in [s["title"] for s in an_index.note_sections(case.index())]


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
