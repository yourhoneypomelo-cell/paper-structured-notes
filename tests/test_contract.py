# -*- coding: utf-8 -*-
"""R2: the run reads the case, writes every output contract field and reports an honest status."""
from __future__ import annotations

import json
import os

import pytest
from conftest import CONTRACT, good_draft

from an_case import parse_contract
from an_common import loads_tolerant

ENVELOPE = ["status", "uncertainty", "sources", "verification", "change_records", "evidence"]


def names(contract):
    return [spec["name"] for spec in parse_contract(contract)["fields"]]


# ----------------------------------------------------------------------------- contract shapes (AC3)

def test_contract_list_of_names():
    assert names(["summary", "evidence", "status"]) == ["summary", "evidence", "status"]


def test_contract_list_of_names_with_descriptions():
    parsed = parse_contract(["summary: 200 字以内", "key_points（array）: 要点列表"])
    assert parsed["fields"][0]["name"] == "summary"
    assert parsed["fields"][0]["description"] == u"200 字以内"


def test_contract_list_of_objects_keeps_type_and_required():
    parsed = parse_contract([
        {"name": "summary", "type": "string", "description": "摘要"},
        {"field": "notes", "type": "array", "required": False},
        {"key": "status", "enum": ["success", "partial"]},
    ])
    fields = dict((spec["name"], spec) for spec in parsed["fields"])
    assert list(fields) == ["summary", "notes", "status"]
    assert fields["summary"]["type"] == "string" and fields["summary"]["required"] is True
    assert fields["notes"]["type"] == "array" and fields["notes"]["required"] is False
    assert fields["status"]["enum"] == ["success", "partial"]


def test_contract_mapping_of_descriptions_and_types():
    parsed = parse_contract({"summary": "全文摘要", "pages": "number", "card": {"type": "object"}})
    fields = dict((spec["name"], spec) for spec in parsed["fields"])
    assert fields["summary"]["description"] == u"全文摘要"
    assert fields["pages"]["type"] == "number"
    assert fields["card"]["type"] == "object"


def test_contract_json_schema_uses_required_list():
    parsed = parse_contract({"type": "object", "required": ["summary"],
                             "properties": {"summary": {"type": "string"}, "extra": {"type": "array"}}})
    fields = dict((spec["name"], spec) for spec in parsed["fields"])
    assert fields["summary"]["required"] is True
    assert fields["extra"]["required"] is False


def test_contract_nested_fields_key():
    assert names({"file": "result.json", "format": "json", "fields": ["summary", "evidence"]}) == ["summary", "evidence"]


def test_contract_required_and_optional_lists():
    parsed = parse_contract({"required": ["summary", "status"], "optional": ["notes"]})
    fields = dict((spec["name"], spec) for spec in parsed["fields"])
    assert fields["summary"]["required"] and not fields["notes"]["required"]


def test_contract_text_with_backticks():
    assert names(u"结果需包含 `summary`、`evidence` 和 `status` 字段") == ["summary", "evidence", "status"]


def test_contract_structural_keys_are_not_fields():
    parsed = parse_contract({"type": "object", "description": "the result", "format": "json"})
    assert parsed["fields"] == []
    assert parsed["notes"]


def test_contract_inferred_from_task_example(make_case):
    task = u"输出示例：\n```json\n{\"case_id\": \"x\", \"summary\": \"...\", \"key_points\": [], \"status\": \"...\"}\n```\n"
    case = make_case(contract=None, task=task)
    code, out = case.run("prepare")
    assert code == 0
    assert "summary" in out and "key_points" in out
    result = case.result()
    for field in ("summary", "key_points", "status"):
        assert field in result
    assert any(u"task.md" in item["detail"] for item in result["uncertainty"])


# ----------------------------------------------------------------------------- case reading

def test_case_id_is_read_and_kept(make_case):
    case = make_case(case_id="reading-10-case-7")
    case.run("prepare")
    assert case.result()["case_id"] == "reading-10-case-7"


def test_case_id_nested_and_numeric(make_case):
    case = make_case(case_id=None, case_extra={"meta": {"case_id": 42}})
    case.run("prepare")
    assert case.result()["case_id"] == 42


def test_missing_case_id_falls_back_to_folder_and_says_so(make_case):
    case = make_case(case_id=None)
    case.run("prepare")
    result = case.result()
    assert result["case_id"] == "input"
    assert any(u"case_id" in item["detail"] for item in result["uncertainty"])


def test_material_named_in_case_json_is_used(make_case):
    case = make_case(paper=None, case_extra={"materials": [{"path": "docs/the_paper.md"}]})
    case.add("docs/the_paper.md", open(os.path.join(case.input, "task.md"), encoding="utf-8").read() + "\n\n" +
             __import__("conftest").PAPER_MD)
    code, out = case.run("prepare")
    assert code == 0
    assert "docs/the_paper.md" in out
    assert case.index()["documents"][0]["file"] == "docs/the_paper.md"


# ----------------------------------------------------------------------------- early partial result

def test_prepare_saves_partial_result_with_every_contract_field(make_case):
    case = make_case()
    code, out = case.run("prepare")
    assert code == 0
    result = case.result()
    assert result["case_id"] == "case-001"
    for field in CONTRACT:
        assert field in result, field
    assert result["status_detail"]["state"] == "partial"
    # The early result holds the program's own choice of sentences for the note fields (guided mode, D35);
    # a field the program cannot fill stays empty and is listed, and the reason says no model has written yet.
    assert "funding" in result["status_detail"]["contract"]["unfilled"]
    assert u"模型尚未写入笔记" in result["status_detail"]["reasons"][0]
    assert result["section_summaries"] and result["paper_card"], "the note fields hold the program's choice"
    assert "EARLY RESULT saved" in out


def test_early_result_only_quotes_the_paper(make_case):
    case = make_case()
    case.run("prepare")
    result = case.result()
    paper = " ".join(open(os.path.join(case.input, "paper.md"), encoding="utf-8").read().split())
    assert result["evidence"], "the early result carries extracted sentences"
    for row in result["evidence"]:
        assert " ".join(row["quote"].split()) in paper


# ----------------------------------------------------------------------------- full run (AC2)

def test_full_run_writes_all_fields_and_envelope(ready_case):
    code, out = ready_case.run("check")
    assert code == 0, out
    code, out = ready_case.run("finalize")
    assert code == 0
    result = ready_case.result()
    assert list(result)[0] == "case_id"
    for field in CONTRACT:
        assert field in result and result[field] not in (None, "", [], {}), field
    for key in ENVELOPE + ["artifacts", "skill_report"]:
        assert key in result, key
    assert result["status"] == "success", "a contract that only names the field gets the state word"
    # D36: the state and its reasons stand directly after case_id; the evidence table is the last contract field
    assert list(result)[:3] == ["case_id", "status", "status_detail"], list(result)[:4]
    contract_part = [key for key in result if key in CONTRACT]
    assert contract_part[-1] == "evidence" and set(contract_part) == set(CONTRACT), contract_part
    assert list(result).index("evidence") < list(result).index("verification"), "contract fields before the envelope"
    text = open(os.path.join(ready_case.out, "result.json"), "r", encoding="utf-8").read()
    assert text.index('"status"') < 0.02 * len(text) + 40, "the state is at the head of the file, not behind the evidence table"
    digest = result["status_detail"]["notes"]
    assert digest["section_order"] == "as in the paper" and digest["card_fields_filled"] == "8/8", digest
    assert digest["key_notes_with_anchor"].split("/")[0] == digest["key_notes_with_anchor"].split("/")[1]
    assert result["status_detail"]["evidence"]["field"] == "evidence" and result["status_detail"]["evidence"]["entries"] == len(result["evidence"])
    assert result["status_detail"]["state"] == "success"
    assert result["status_detail"]["parse"]["state"] == "ok"
    assert result["status_detail"]["contract"]["unfilled"] == []


def test_state_comes_first_then_the_contract_fields_with_the_evidence_table_last(ready_case):
    """D36: case_id, the state and its detail, the contract fields in the contract's order (the field that
    holds the evidence table last among them), then what the program adds."""
    ready_case.run("finalize")
    keys = list(ready_case.result())
    assert keys[:3] == ["case_id", "status", "status_detail"]
    rest = [name for name in CONTRACT if name not in ("status", "evidence")]
    assert keys[3:3 + len(rest) + 1] == rest + ["evidence"], keys
    assert all(keys.index(name) < keys.index("verification") for name in CONTRACT)


def test_directives_place_program_data(ready_case):
    ready_case.run("finalize")
    result = ready_case.result()
    assert [s["title"] for s in result["section_summaries"]] == [
        "1 Introduction", "2 Methods", "3 Results", "4 Discussion", "5 Conclusion"]
    assert result["paper_card"]["research_question"]
    assert result["knowledge_points"][0]["term"] == u"费托合成"
    assert result["evidence"][0]["ref"] == "E1" and result["evidence"][0]["quote"]
    assert "notes" not in result, "the note pack is embedded through directives, not repeated"


def test_note_pack_is_added_when_contract_does_not_embed_it(make_case):
    case = make_case(contract=["summary", "status"])
    case.run("prepare")
    draft = good_draft(case)
    draft["contract"] = {"summary": draft["contract"]["summary"], "status": "@status"}
    draft["missing"] = []
    case.draft(draft)
    case.run("finalize")
    result = case.result()
    assert result["notes"]["card"]["methods"]
    assert len(result["notes"]["sections"]) == 5


def test_status_directive_follows_string_type_and_enum(make_case):
    contract = [{"name": "summary"}, {"name": "status", "type": "string", "enum": [u"成功", u"部分完成", u"无法判断"]},
                {"name": "state_word", "type": "string"}]
    case = make_case(contract=contract)
    case.run("prepare")
    draft = good_draft(case)
    draft["contract"] = {"summary": draft["contract"]["summary"], "status": "@status", "state_word": "@status"}
    draft["missing"] = []
    case.draft(draft)
    case.run("finalize")
    result = case.result()
    assert result["status"] == u"成功"
    assert result["state_word"] == "success"
    # the word goes where the contract asks for it; the reasons and takeover points stay at the top level
    detail = result["status_detail"]
    assert detail["state"] == "success" and detail["reasons"] and "human_takeover" in detail
    assert detail["parse"]["state"] == "ok" and detail["contract"]["unfilled"] == []
    keys = list(result)
    assert keys[:3] == ["case_id", "status", "status_detail"], "the state and its detail lead the file (D36)"
    assert keys.index("state_word") == 4, "the other contract fields keep the contract's order"
    assert "computed_status" not in result["skill_report"]


def test_directive_with_field_map_writes_the_keys_the_contract_asks_for(ready_case):
    draft = good_draft(ready_case)
    draft["contract"]["section_summaries"] = {"@notes.sections": {"section_title": "title", "purpose": "role",
                                                                  "key_points": "points"}}
    draft["contract"]["paper_card"] = {"@notes.card": {u"研究问题": "research_question", u"局限": "limitations"}}
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 0, out
    ready_case.run("finalize")
    result = ready_case.result()
    first = result["section_summaries"][0]
    # the keys the map names come first, in its order; what else the note holds follows (D21)
    assert list(first) == ["section_title", "purpose", "key_points", "summary", "link"]
    assert first["section_title"] == "1 Introduction" and first["purpose"] == u"提出问题"
    assert "[E" in first["key_points"][0], "the anchors are resolved inside mapped fields too"
    assert list(result["paper_card"])[:2] == [u"研究问题", u"局限"]
    assert result["paper_card"][u"局限"][0].startswith(u"【作者自述】")
    assert "notes" not in result, "the pack is in the contract fields, whole, and is not repeated"


def test_field_map_with_unknown_source_key_is_an_error(ready_case):
    draft = good_draft(ready_case)
    draft["contract"]["section_summaries"] = {"@notes.sections": {"heading": "heading_text"}}
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "directive_map" in out and "heading_text" in out


def test_artifact_files_are_written_and_listed(ready_case):
    ready_case.run("finalize")
    listed = [item["file"] for item in ready_case.result()["artifacts"]]
    for name in ("result.json", "notes.md", "notes.json", "evidence.tsv", "knowledge_points.tsv",
                 "verification_report.json"):
        assert name in listed
        assert os.path.isfile(os.path.join(ready_case.out, name))
    notes = open(os.path.join(ready_case.out, "notes.md"), encoding="utf-8").read()
    for heading in (u"## 论文卡片", u"## 章节笔记", u"### 3 Results", u"## 知识点清单", u"## 证据表"):
        assert heading in notes


# ----------------------------------------------------------------------------- what the paper does not answer (AC7)

def test_declared_missing_field_holds_the_declaration(ready_case):
    ready_case.run("finalize")
    result = ready_case.result()
    assert result["funding"].startswith(u"【原文未报告】")
    assert "funding=0" in result["funding"] and "grant=0" in result["funding"]
    entry = [u for u in result["uncertainty"] if u.get("field") == "funding"][0]
    assert entry["kind"] == "not_reported"
    assert entry["searched"] == [{"term": "funding", "hits": 0}, {"term": "grant", "hits": 0}]
    assert result["status_detail"]["state"] == "success"
    assert result["status_detail"]["contract"]["declared_missing"] == 1


def test_empty_required_field_fails_check_and_gives_partial(ready_case):
    draft = good_draft(ready_case)
    draft["missing"] = []
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1
    assert "contract_field_empty" in out and "funding" in out
    ready_case.run("finalize")
    result = ready_case.result()
    assert result["status_detail"]["state"] == "partial"
    assert result["status_detail"]["contract"]["unfilled"] == ["funding"]
    assert result["funding"] is None


@pytest.mark.parametrize("filler", ["N/A", u"无", u"待补充", "unknown", "TBD"])
def test_placeholder_text_does_not_count_as_content(ready_case, filler):
    draft = good_draft(ready_case)
    draft["missing"] = []
    draft["contract"]["funding"] = filler
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "contract_field_empty" in out


def test_mostly_missing_contract_is_cannot_determine(make_case):
    case = make_case(contract=["patient_count", "dosage", "trial_id", "status"])
    case.run("prepare")
    case.draft({"contract": {"status": "@status"},
                "missing": [{"field": f, "kind": "not_reported", "note": u"论文不是临床研究", "searched": ["patient"]}
                            for f in ("patient_count", "dosage", "trial_id")]})
    code, _ = case.run("check")
    assert code == 0
    case.run("finalize")
    assert case.result()["status_detail"]["state"] == "cannot_determine"


def test_missing_kind_must_be_known(ready_case):
    draft = good_draft(ready_case)
    draft["missing"][0]["kind"] = "whatever"
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "missing_kind" in out


def test_chinese_missing_kind_is_accepted(ready_case):
    draft = good_draft(ready_case)
    draft["missing"][0]["kind"] = u"未报告"
    ready_case.draft(draft)
    code, _ = ready_case.run("check")
    assert code == 0


def test_refusal_is_reported_as_refused(ready_case):
    draft = good_draft(ready_case)
    draft["refuse"] = {"reason": u"任务要求编造实验数据"}
    ready_case.draft(draft)
    ready_case.run("finalize")
    result = ready_case.result()
    status = result["status_detail"]
    assert result["status"] == "refused"
    assert status["state"] == "refused" and u"编造" in status["reasons"][0]


# ----------------------------------------------------------------------------- draft handling

def test_fields_written_at_top_level_still_count(ready_case):
    draft = good_draft(ready_case)
    contract = draft.pop("contract")
    draft.update(contract)
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 0, out


def test_draft_parts_are_merged(ready_case):
    draft = good_draft(ready_case)
    second = {"notes": {"sections": draft["notes"]["sections"][3:],
                        "knowledge_points": draft["notes"].pop("knowledge_points")},
              "missing": draft.pop("missing")}
    draft["notes"]["sections"] = draft["notes"]["sections"][:3]
    ready_case.draft(draft)
    ready_case.draft(second, "draft.part2.json")
    code, out = ready_case.run("check")
    assert code == 0, out
    assert "draft.json, draft.part2.json" in out
    ready_case.run("finalize")
    assert len(ready_case.result()["section_summaries"]) == 5


def test_draft_with_trailing_comma_and_fence_is_repaired(ready_case):
    text = "```json\n" + json.dumps(good_draft(ready_case), ensure_ascii=False)[:-1] + ",}\n```"
    ready_case.draft(text)
    code, out = ready_case.run("check")
    assert code == 0, out
    assert "repaired" in out


def test_broken_draft_reports_line_and_keeps_a_result(ready_case):
    ready_case.draft('{"contract": {"summary": "x" "status": "@status"}}')
    code, out = ready_case.run("check")
    assert code == 1
    assert "JSON ERROR" in out and "line 1" in out
    code, _ = ready_case.run("finalize")
    assert code == 0
    result = ready_case.result()
    assert result["status_detail"]["state"] == "partial"
    assert any(r["action"] == "draft_rejected" for r in result["change_records"])


def test_finalize_without_draft_gives_partial_not_success(make_case):
    case = make_case()
    case.run("prepare")
    code, _ = case.run("finalize")
    assert code == 0
    result = case.result()
    status = result["status_detail"]
    assert result["status"] == "partial"
    assert status["state"] == "partial"
    assert u"草稿" in status["reasons"][0]


def test_commands_before_prepare_say_so(make_case):
    case = make_case()
    code, out = case.run("check")
    assert code == 2 and "NOT PREPARED" in out


def test_tolerant_loader_reports_position():
    obj, repairs, err = loads_tolerant('{"a": 1,\n "b": }')
    assert obj is None and "line 2" in err
    obj, repairs, err = loads_tolerant('\ufeff{"a": 1, // note\n "b": [1, 2,],}')
    assert err is None and obj == {"a": 1, "b": [1, 2]}
