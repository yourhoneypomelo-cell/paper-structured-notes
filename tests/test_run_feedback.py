# -*- coding: utf-8 -*-
"""R2, R3, R4: what blind run 3 showed (T12).

A stand-in agent ran the Skill on a Chinese paper with a contract given as field -> description.
The run ended with status success, yet the result did not fit the contract in two fields, some
declarations were lost without a word, and two tables could be misread. Each test fixes one finding.
The run itself is described in docs/reports/blind-runs.md.
"""
from __future__ import annotations

import json
import os

import anchornote
from conftest import build_pdf, good_draft

import an_index

SUMMARY = u"9 nm 催化剂在 240 °C 下 CO 转化率最高，为 87.5% "
LOCATIONS = u"每条关键笔记的原文位置：页码、章节、段落或图表"


def finalized(make_case, contract, missing=None, extra=None, case_extra=None):
    case = make_case(contract=contract, case_extra=case_extra)
    code, out = case.run("prepare")
    assert code == 0, out
    fields = {"summary": SUMMARY + case.sentence_tag("highest CO conversion")}
    fields.update(extra or {})
    case.draft({"contract": fields, "missing": missing or []})
    code, out = case.run("check")
    assert code == 0, out
    case.run("finalize")
    return case


# ----------------------------------------------------------------------------- sources

def test_sources_asked_as_note_locations_holds_the_evidence_table(make_case):
    contract = {"required": ["case_id", "summary", "sources", "status"],
                "fields": {"summary": u"全文概述", "sources": LOCATIONS, "status": u"success 或 partial"}}
    case = make_case(contract=contract)
    code, out = case.run("prepare")
    template = json.load(open(os.path.join(case.an, "draft.template.json"), encoding="utf-8"))
    assert template["contract"]["sources"] == "@evidence", "the template follows the field's description"
    case.draft({"contract": {"summary": SUMMARY + case.sentence_tag("highest CO conversion")}})
    assert case.run("check")[0] == 0
    case.run("finalize")
    result = case.result()
    row = result["sources"][0]
    assert row["ref"] == "E1" and row["locator"] and "87.5%" in row["quote"], "where the note comes from"
    documents = result["source_documents"]
    assert documents[0]["file"] == "paper.md" and documents[0]["sha256"], "the list of input files keeps a name"
    keys = list(result)
    assert keys.index("source_documents") > keys.index("status")


def test_sources_beside_an_evidence_field_stays_the_list_of_files(make_case):
    contract = [{"name": "summary"}, {"name": "evidence"}, {"name": "sources"}, {"name": "status"}]
    result = finalized(make_case, contract).result()
    assert result["sources"][0]["file"] == "paper.md" and result["sources"][0]["sha256"]
    assert result["evidence"][0]["ref"] == "E1"
    assert "source_documents" not in result


def test_sources_described_as_files_stays_the_list_of_files(make_case):
    contract = [{"name": "summary"}, {"name": "sources", "description": u"输入材料清单：文件名与哈希"}, {"name": "status"}]
    result = finalized(make_case, contract).result()
    assert result["sources"][0]["file"] == "paper.md"
    assert "source_documents" not in result


def test_sources_alone_and_undescribed_holds_the_evidence_table(make_case):
    result = finalized(make_case, ["summary", "sources", "status"]).result()
    assert result["sources"][0]["quote"]
    assert result["source_documents"][0]["file"] == "paper.md"


# ----------------------------------------------------------------------------- missing declarations

def test_several_declarations_for_one_field_are_all_kept(make_case):
    missing = [{"field": "funding", "kind": "not_reported", "note": u"全文未见资助说明", "searched": ["funding", "grant"]},
               {"field": "funding", "kind": "cannot_determine", "note": u"致谢部分没有被提取到，无法确认"}]
    case = finalized(make_case, ["summary", "funding", "uncertainty", "status"], missing=missing)
    result = case.result()
    assert u"全文未见资助说明" in result["funding"] and u"无法确认" in result["funding"]
    about = [u for u in result["uncertainty"] if u.get("field") == "funding"]
    assert [u["kind"] for u in about] == ["not_reported", "cannot_determine"], "neither declaration was dropped"
    assert about[0]["searched"][0] == {"term": "funding", "hits": 0}
    assert result["status"] == "success" and result["status_detail"]["contract"]["declared_missing"] == 1


def test_declaration_for_part_of_a_filled_field_reaches_uncertainty(make_case):
    missing = [{"field": "summary.sample_size", "kind": "conflict", "note": u"正文与附表的样本量不一致"}]
    result = finalized(make_case, ["summary", "uncertainty", "status"], missing=missing).result()
    assert any(u.get("field") == "summary.sample_size" and u["kind"] == "conflict" for u in result["uncertainty"])
    assert result["summary"].startswith(u"9 nm"), "the field keeps its content"


# ----------------------------------------------------------------------------- label conflict

def conflicts(result):
    return [u for u in result["uncertainty"] if u["kind"] == "conflict"]


def test_label_conflict_is_recorded_by_the_program(make_case):
    case = finalized(make_case, ["summary", "uncertainty", "status"], case_extra={"domain": "polymer membranes"})
    found = conflicts(case.result())
    assert len(found) == 1 and found[0]["field"] == "domain" and "polymer membranes" in found[0]["detail"]


def test_label_conflict_stated_in_the_draft_is_listed_once(make_case):
    note = u"标签写的是 polymer membranes，论文实际研究钴基费托合成催化剂"
    case = finalized(make_case, ["summary", "uncertainty", "status"], case_extra={"domain": "polymer membranes"},
                     missing=[{"field": "domain", "kind": "conflict", "note": note}])
    found = conflicts(case.result())
    assert len(found) == 1 and found[0]["detail"] == note, "the draft's own words, not a second entry"


def test_prepare_names_the_field_to_use_for_a_label_conflict(make_case):
    case = make_case(case_extra={"domain": "polymer membranes"})
    code, out = case.run("prepare", "--manual")
    assert "LABEL CHECK" in out
    assert '{"field": "domain", "kind": "conflict"' in out


def test_guided_run_records_a_label_conflict_without_the_model(make_case):
    """In guided mode the program records the conflict itself; the model is not asked to write a declaration."""
    case = make_case(case_extra={"domain": "polymer membranes"})
    code, out = case.run("prepare")
    assert "LABEL CHECK" in out and u"程序会在结果里记为材料冲突" in out and '"kind": "conflict"' not in out
    case.run("finalize")
    found = conflicts(case.result())
    assert len(found) == 1 and "polymer membranes" in found[0]["detail"]


# ----------------------------------------------------------------------------- what prepare explains

def test_prepare_says_what_each_directive_puts_into_the_result(make_case):
    case = make_case()
    code, out = case.run("prepare", "--manual")
    lines = dict((l.split()[0], l) for l in out.splitlines() if l.strip().startswith("@"))
    assert u"证据表" in lines["@evidence"] and u"定位" in lines["@evidence"]
    assert u"输入材料清单" in lines["@sources"]
    assert u"状态词" in lines["@status"] and "status_detail" in lines["@status"]
    assert u"字段映射改键名" in out and u"研究问题" in out, "a field map may write Chinese key names"


def test_field_map_writes_the_key_names_the_contract_uses(make_case):
    contract = {"fields": {"summary": u"概述", "paper_card": u"研究问题、方法、主要发现、局限", "status": u"状态"}}
    case = make_case(contract=contract)
    case.run("prepare")
    draft = good_draft(case)
    draft["contract"] = {"summary": draft["contract"]["summary"],
                         "paper_card": {"@notes.card": {u"研究问题": "research_question", u"方法": "methods",
                                                        u"主要发现": "main_findings", u"局限": "limitations"}}}
    draft["missing"] = []
    case.draft(draft)
    assert case.run("check")[0] == 0
    case.run("finalize")
    card = case.result()["paper_card"]
    # the names of the contract first; the other card fields of the draft follow under Chinese names (D21)
    assert list(card)[:4] == [u"研究问题", u"方法", u"主要发现", u"局限"]
    assert u"钴颗粒" in card[u"研究问题"] and card[u"局限"][0].startswith(u"【作者自述】")


# ----------------------------------------------------------------------------- time line

def test_find_prints_the_time_line(ready_case):
    code, out = ready_case.run("find", "conversion")
    assert code == 0 and "FIND" in out
    assert u"TIME 已用约" in out


def test_time_line_after_finalize_does_not_ask_for_finalize(ready_case, monkeypatch):
    monkeypatch.setattr(anchornote, "TIME_HALF", -2)
    monkeypatch.setattr(anchornote, "TIME_TIGHT", -1)
    code, out = ready_case.run("check")
    line = [l for l in out.splitlines() if l.startswith("TIME")][0]
    assert u"现在就运行 finalize" in line
    code, out = ready_case.run("finalize")
    line = [l for l in out.splitlines() if l.startswith("TIME")][0]
    assert u"结果已写出" in line and u"运行 finalize" not in line
    assert "status_detail.human_takeover" in out, "the list is where the output says it is"
    assert ready_case.result()["status_detail"]["human_takeover"]


# ----------------------------------------------------------------------------- length with anchors

def test_field_inside_its_limit_but_over_it_with_anchors_gets_a_warning(make_case):
    contract = [{"name": "summary", "type": "string", "description": u"60 字以内的全文摘要"}, {"name": "status"}]
    case = make_case(contract=contract)
    case.run("prepare")
    tag = case.sentence_tag("highest CO conversion")
    text = u"九纳米钴催化剂在二百四十摄氏度下取得最高的一氧化碳转化率，数值为 87.5%，此时重质烃选择性仍保持较高水平"
    assert 50 <= len(text.replace(" ", "")) <= 60
    case.draft({"contract": {"summary": text + " " + tag}})
    code, out = case.run("check")
    assert code == 0, "inside the limit without anchors: not an error"
    assert "contract_length_with_anchors" in out
    case.draft({"contract": {"summary": u"九纳米催化剂转化率最高，为 87.5% " + tag}})
    code, out = case.run("check")
    assert "contract_length_with_anchors" not in out


# ----------------------------------------------------------------------------- tables

def cell(text, x0, y0, width=None, height=10.0):
    width = width if width is not None else 6.0 * len(text)
    return {"text": text, "x0": float(x0), "x1": float(x0) + width, "y0": float(y0), "y1": float(y0) + height}


def test_table_row_with_empty_first_cells_keeps_its_values_under_their_columns():
    """Table 3 of the run: a variable that enters only in models 2 to 4."""
    columns = (230, 292, 360, 427)
    pieces = [cell(u"模型%d" % (n + 1), x, 156) for n, x in enumerate(columns)]
    pieces += [cell(u"被引次数", 151, 176)] + [cell(v, x, 170) for v, x in zip(("0.004**", "0.001", "0.002", "0.002"), columns)]
    pieces += [cell(v, x, 182) for v, x in zip(("(0.002)", "(0.321)", "(0.195)", "(0.179)"), columns)]
    pieces += [cell(u"参考文献量", 151, 198)] + [cell(v, x, 192) for v, x in zip(("0.027***", "0.028***", "0.028***"), columns[1:])]
    pieces += [cell("N", 158, 277)] + [cell("20184", x, 277) for x in columns]
    pieces += [cell(u"*控制变量为研究领域、发表年份", 151, 300, width=320)]
    rows = an_index._rows_text(pieces).split("\n")
    assert rows == [
        u" | 模型1 | 模型2 | 模型3 | 模型4",
        u"被引次数 | 0.004** | 0.001 | 0.002 | 0.002",
        u" | (0.002) | (0.321) | (0.195) | (0.179)",
        u"参考文献量 |  | 0.027*** | 0.028*** | 0.028***",
        u"N | 20184 | 20184 | 20184 | 20184",
        u"*控制变量为研究领域、发表年份",
    ]


def test_table_with_full_rows_is_written_as_before():
    pieces = [cell(t, x, y) for y, row in ((100, (u"催化剂", u"粒径", u"转化率")), (114, ("Co-6", "6.1", "74.2")),
                                           (128, ("Co-9", "9.3", "87.5")))
              for t, x in zip(row, (70, 170, 270))]
    assert an_index._rows_text(pieces) == u"催化剂 | 粒径 | 转化率\nCo-6 | 6.1 | 74.2\nCo-9 | 9.3 | 87.5"


def test_appendix_caption_that_reuses_a_number_says_so(make_case):
    text = ("The conversion rises with the temperature for every catalyst in this study, and the selectivity "
            "to heavy hydrocarbons stays above eighty percent over the whole range that was tested here. ")
    pages = [[("title", "Cobalt Particle Size and Activity"), ("h1", "1 Introduction"), ("p", text * 2),
              ("cap", "Table 1: Conversion of the three catalysts at 240 degrees."), ("p", text),
              ("h1", "2 Conclusion"), ("p", text), ("h1", "References"),
              ("p", "[1] Smith J, Lee K. Cobalt particle size effects. J. Catal. 2019, 370, 1-10."),
              ("h1", "A Additional Results"), ("p", text),
              ("cap", "Table 1: Conversion of the three catalysts at 220 degrees."), ("p", text)]]
    case = make_case(paper=None)
    build_pdf(os.path.join(case.input, "paper.pdf"), pages)
    assert case.run("prepare")[0] == 0
    labels = [t["label"] for t in case.index()["tables"]]
    assert labels == ["Table 1", "Appendix Table 1"]
    assert case.block("at 220 degrees")["label"] == "Appendix Table 1"


# ----------------------------------------------------------------------------- note skeleton

LONG_ZH = u"费托合成是把合成气转化为液体烃类燃料的重要途径，钴基催化剂因其高活性和高链增长能力成为低温费托合成的首选体系。"


def zh_paper(body_repeat):
    return u"\n\n".join([
        u"# 钴基催化剂研究", u"## 1 引言", LONG_ZH * 3,
        u"## 2 研究结果", u"### 2.1 时间的影响", LONG_ZH * body_repeat, u"### 2.2 领域的影响", LONG_ZH * body_repeat,
        u"## 3 结论", LONG_ZH * 2])


def test_skeleton_lists_the_subsections_of_a_long_chinese_section(make_case):
    case = make_case(paper=zh_paper(30))
    case.run("prepare")
    index = case.index()
    results = [s for s in index["sections"] if s["title"] == u"2 研究结果"][0]
    assert 3000 <= results["chars"] < 9000, "long for Chinese text, short of the limit used for Latin text"
    titles = [s["title"] for s in an_index.note_sections(index)]
    assert titles == [u"1 引言", u"2 研究结果", u"2.1 时间的影响", u"2.2 领域的影响", u"3 结论"]


def test_skeleton_keeps_a_section_of_tiny_parts_whole_and_lists_parts_of_some_length(make_case):
    # (D63: judges marked zh-novelty '2.1 指标设计' and '1.2 研究思路' noted as one; parts of a line or two stay whole)
    case = make_case(paper=zh_paper(2))
    case.run("prepare")
    titles = [s["title"] for s in an_index.note_sections(case.index())]
    assert titles == [u"1 引言", u"2 研究结果", u"3 结论"]
    case = make_case(paper=zh_paper(5))
    case.run("prepare")
    titles = [s["title"] for s in an_index.note_sections(case.index())]
    assert titles == [u"1 引言", u"2 研究结果", u"2.1 时间的影响", u"2.2 领域的影响", u"3 结论"]
