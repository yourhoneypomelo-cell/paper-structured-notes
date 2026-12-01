# -*- coding: utf-8 -*-
"""R2, R3: the result fits the contract's own key names without dropping what the notes hold (T14).

Blind run 4 fitted its contract only after the agent wrote one field by hand: a knowledge point had
no key for its place in the paper, three card fields it had written did not reach result.json, and
the template left the model to work out every field map. Each test pins one of the changes.
"""
from __future__ import annotations

import json
import os

from conftest import good_draft

from an_draft import map_fields, named_keys, pack_directive

SUMMARY = u"9 nm 催化剂在 240 °C 下 CO 转化率最高，为 87.5% "


def spec(name, description=None, ftype=None):
    out = {"name": name}
    if description is not None:
        out["description"] = description
    if ftype:
        out["type"] = ftype
    return out


def template_of(case):
    with open(os.path.join(case.an, "draft.template.json"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def run_with(make_case, contract, fields):
    """Prepare a case, write the standard notes with the given contract fields, check and finalize."""
    case = make_case(contract=contract)
    assert case.run("prepare")[0] == 0
    draft = good_draft(case)
    draft["contract"] = dict(summary=draft["contract"]["summary"], **fields)
    draft["missing"] = []
    case.draft(draft)
    code, out = case.run("check")
    assert code == 0, out
    case.run("finalize")
    return case, out


# ----------------------------------------------------------------------------- names in a description

def test_names_after_an_introducing_word():
    names, explicit = named_keys(u"按论文原有章节顺序的笔记；每节含 title、gist 和 points，points 每条带原文出处")
    assert [n for n, _ in names] == ["title", "gist", "points"] and explicit
    names, explicit = named_keys(u"按综述原有章节顺序；每项含 section、purpose、key_points（每条带出处）")
    assert [n for n, _ in names] == ["section", "purpose", "key_points"], "a remark in brackets is not part of a name"
    names, explicit = named_keys("List of sections, each with title, summary and key_points")
    assert [n for n, _ in names] == ["title", "summary", "key_points"] and explicit


def test_description_that_is_a_list_of_names():
    names, explicit = named_keys(u"研究问题、数据来源、方法、关键条件、主要发现、局限、结论成立的前提")
    assert [n for n, _ in names] == [u"研究问题", u"数据来源", u"方法", u"关键条件", u"主要发现", u"局限", u"结论成立的前提"]
    assert not explicit, "关键条件 holds the character 键 and is not the word that introduces a list"


def test_instructions_in_a_list_are_not_names():
    names, _ = named_keys(u"术语、缩写、同义表述及其定义，去重，带出处")
    assert [n for n, _ in names] == [u"术语", u"缩写", u"同义表述及其定义", u"出处"]
    assert names[-1][1] is True, "带出处 asks for a place in the paper where the pack has such a key"


def test_prose_is_not_a_list_of_names():
    for text in (u"300 字以内的全文摘要", u"论文目录", u"每条含义清楚的术语表", u"可检索的知识点，合并同义表述，去重", ""):
        assert named_keys(text) == ([], False), text


# ----------------------------------------------------------------------------- what the template proposes

def test_section_field_with_named_keys_gets_a_field_map():
    value, unmatched = pack_directive(spec("outline_notes", u"每节含 title、gist 和 points，points 每条带原文出处"))
    assert value == {"@notes.sections": {"title": "title", "gist": "summary", "points": "points"}} and not unmatched
    value, _ = pack_directive(spec("section_notes", u"每项含 section_title、purpose、key_points，key_points 每条带原文定位", "array"))
    assert value == {"@notes.sections": {"section_title": "title", "purpose": "role", "key_points": "points"}}


def test_card_field_with_chinese_names_gets_a_field_map_in_those_names():
    value, unmatched = pack_directive(spec("paper_card", u"研究问题、数据、方法、方法条件、主要发现、局限", "object"))
    assert not unmatched
    assert value == {"@notes.card": {u"研究问题": "research_question", u"数据": "data_materials", u"方法": "methods",
                                     u"方法条件": "key_conditions", u"主要发现": "main_findings", u"局限": "limitations"}}
    assert list(value["@notes.card"]) == [u"研究问题", u"数据", u"方法", u"方法条件", u"主要发现", u"局限"], "contract order"


def test_knowledge_point_field_can_ask_for_the_place_in_the_paper():
    value, unmatched = pack_directive(spec("knowledge_points", u"术语、缩写与同义写法、定义、出处", "array"))
    assert value == {"@notes.knowledge_points": {u"术语": "term", u"缩写与同义写法": "aliases", u"定义": "statement",
                                                 u"出处": "locator"}} and not unmatched
    value, _ = pack_directive(spec("knowledge_points", u"术语、缩写与同义写法、定义和出处", "array"))
    assert value["@notes.knowledge_points"][u"出处"] == "locator", "定义和出处 names two keys"


def test_name_without_a_counterpart_gives_the_plain_directive_and_says_so(make_case):
    description = u"综述要回答的问题、覆盖范围、组织方式、主要结论、局限"
    value, unmatched = pack_directive(spec("paper_card", description, "object"))
    assert value == "@notes.card" and unmatched == [u"覆盖范围", u"组织方式"]
    case = make_case(contract=[{"name": "summary"}, {"name": "paper_card", "type": "object", "description": description},
                               {"name": "status"}])
    code, out = case.run("prepare", "--manual")
    assert template_of(case)["contract"]["paper_card"] == "@notes.card"
    line = [l for l in out.splitlines() if l.strip().startswith("paper_card")][0]
    assert u"覆盖范围、组织方式" in line and u"没有对应的键" in line


def test_two_names_for_one_key_give_the_plain_directive_without_a_complaint():
    value, unmatched = pack_directive(spec("key_terms", u"术语、缩写、同义表述及其定义，去重，带出处"))
    assert value == "@notes.knowledge_points" and unmatched == []


def test_fields_that_are_not_part_of_the_note_pack_are_left_to_the_model():
    for item in (spec("summary", u"300 字以内的全文摘要", "string"), spec("outline", u"论文目录"),
                 spec("design_strategies", u"每条含 name、principle、limitation，带出处", "array"),
                 spec("paper_card", u"论文卡片", "string"), spec("funding")):
        assert pack_directive(item) == (None, []), item["name"]


def test_field_named_by_its_description_only():
    assert pack_directive(spec("notes", u"按章节的笔记，每节给出要点，带原文出处", "array")) == ("@notes.sections", [])
    assert pack_directive(spec("glossary", u"每条含义清楚的术语表", "array")) == ("@notes.knowledge_points", [])


def test_template_is_prefilled_and_prepare_lists_the_readable_keys(make_case):
    contract = {"fields": {
        "summary": u"全文概述",
        "section_notes": u"按论文原有章节顺序；每项含 section、purpose、key_points（每条带出处）",
        "paper_card": u"研究问题、数据、方法、主要发现、局限",
        "knowledge_points": u"术语、缩写与同义写法、定义、出处",
        "status": u"success 或 partial"}}
    case = make_case(contract=contract)
    code, out = case.run("prepare", "--manual")
    assert code == 0
    fields = template_of(case)["contract"]
    assert fields["section_notes"] == {"@notes.sections": {"section": "title", "purpose": "role", "key_points": "points"}}
    assert list(fields["paper_card"]["@notes.card"].values()) == ["research_question", "data_materials", "methods",
                                                                   "main_findings", "limitations"]
    assert fields["knowledge_points"]["@notes.knowledge_points"][u"出处"] == "locator"
    assert fields["summary"] == "" and fields["status"] == "@status"
    assert u"可读的键" in out and "term, aliases, type, statement, locator" in out


# ----------------------------------------------------------------------------- what reaches the result

def test_knowledge_points_carry_the_place_of_their_statement(make_case):
    case, _ = run_with(make_case, ["summary", "knowledge_points", "status"],
                       {"knowledge_points": {"@notes.knowledge_points": {u"术语": "term", u"定义": "statement",
                                                                         u"出处": "locator"}}})
    point = case.result()["knowledge_points"][0]
    assert list(point)[:3] == [u"术语", u"定义", u"出处"]
    assert point[u"术语"] == u"费托合成"
    assert point[u"出处"].startswith("E") and u"§" in point[u"出处"], "the same locator the statement shows"
    assert point[u"出处"] in point[u"定义"]
    table = open(os.path.join(case.out, "knowledge_points.tsv"), encoding="utf-8").read().splitlines()
    assert table[0].split("\t")[-1] == "locator" and table[1].split("\t")[-1] == point[u"出处"]


def test_field_map_keeps_the_other_content_of_a_note(make_case):
    case, out = run_with(make_case, ["summary", "section_notes", "paper_card", "status"], {
        "section_notes": {"@notes.sections": {"section": "title", "purpose": "role", "key_points": "points"}},
        "paper_card": {"@notes.card": {u"研究问题": "research_question", u"方法": "methods", u"局限": "limitations"}}})
    result = case.result()
    first = result["section_notes"][0]
    assert list(first) == ["section", "purpose", "key_points", "summary", "link"], "mapped keys first, then the rest"
    assert first["summary"] and first["link"]
    card = result["paper_card"]
    assert list(card)[:3] == [u"研究问题", u"方法", u"局限"]
    assert set(list(card)[3:]) == set([u"数据与材料", u"方法条件", u"主要发现", u"结论", u"结论成立的前提"])
    assert u"87.5%" in card[u"主要发现"][0], "a field the map does not name still reaches the result"
    assert "notes" not in result, "nothing is left out, so the pack is not written a second time"
    assert "note:" in out and u"已附在映射键之后" in out, "check says what was added"
    records = [c for c in result["change_records"] if c["action"] == "field_map_extra_keys"]
    assert len(records) == 2 and "summary" in records[0]["detail"]


def test_empty_content_is_not_added_and_program_data_is_not_content():
    notes = [{"sec": "S2", "title": "1 Introduction", "pages": "1", "blocks": "B003-B005", "role": u"提出问题",
              "summary": "", "points": [u"要点 [E1 p.1]"], "link": None}]
    out = map_fields(notes, {"title": "title", "points": "points"}, ["role", "summary", "points", "link"])
    assert out == [{"title": "1 Introduction", "points": [u"要点 [E1 p.1]"], "role": u"提出问题"}]
    assert map_fields(notes, {"title": "title"}) == [{"title": "1 Introduction"}], "without content keys: the map alone"


def test_evidence_table_is_written_once(make_case):
    # the contract asks for the place of each note under `sources`: the table is there and nowhere else
    contract = {"fields": {"summary": u"全文概述", "sources": u"每条关键笔记的原文位置：页码、章节、段落或图表",
                           "status": u"success 或 partial"}}
    case = make_case(contract=contract)
    case.run("prepare")
    case.draft({"contract": {"summary": SUMMARY + case.sentence_tag("highest CO conversion")}})
    assert case.run("check")[0] == 0
    case.run("finalize")
    result = case.result()
    assert result["sources"][0]["ref"] == "E1" and result["sources"][0]["quote"]
    assert "evidence" not in result, "the same rows are not written a second time"
    assert result["skill_report"]["evidence_field"] == "sources"
    assert u"E 编号对应 sources 表" in result["skill_report"]["anchor_format"]
    text = open(os.path.join(case.out, "result.json"), encoding="utf-8").read()
    assert text.count(result["sources"][0]["quote"][:40]) == 1


def test_evidence_table_keeps_its_own_name_when_no_field_asks_for_it(make_case):
    case = make_case(contract=["summary", "status"])
    case.run("prepare")
    case.draft({"contract": {"summary": SUMMARY + case.sentence_tag("highest CO conversion")}})
    case.run("finalize")
    result = case.result()
    assert result["evidence"][0]["ref"] == "E1"
    assert result["skill_report"]["evidence_field"] == "evidence"


def test_evidence_field_without_numbers_or_quotes_does_not_replace_the_table(make_case):
    contract = [{"name": "summary"}, {"name": "pages_cited", "type": "array"}, {"name": "status"}]
    case = make_case(contract=contract)
    case.run("prepare")
    case.draft({"contract": {"summary": SUMMARY + case.sentence_tag("highest CO conversion"),
                             "pages_cited": {"@evidence": {"where": "locator"}}}})
    assert case.run("check")[0] == 0
    case.run("finalize")
    result = case.result()
    assert result["pages_cited"] == [{"where": result["evidence"][0]["locator"]}]
    assert result["evidence"][0]["quote"], "the rows with numbers and quotes are still in the result"
