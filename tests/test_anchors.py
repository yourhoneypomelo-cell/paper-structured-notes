# -*- coding: utf-8 -*-
"""R3, AC5 and AC6: anchors resolve to verbatim quotes, and notes are checked against their evidence."""
from __future__ import annotations

import os
import re

import pytest
from conftest import good_draft

from an_draft import parse_tag_group, strip_tags
from an_verify import evidence_numbers, statement_numbers


def codes(out):
    return re.findall(r"- \[([a-z_]+)\]", out)


def paper_text(case):
    return " ".join(open(os.path.join(case.input, "paper.md"), encoding="utf-8").read().split())


# ----------------------------------------------------------------------------- tags

def test_tag_forms():
    assert parse_tag_group("@B037") == [(37, None, None)]
    assert parse_tag_group("@B037.2") == [(37, 2, 2)]
    assert parse_tag_group("@B037.2-4") == [(37, 2, 4)]
    assert parse_tag_group("@B012.1, @B040") == [(12, 1, 1), (40, None, None)]
    assert parse_tag_group("B7.3") == [(7, 3, 3)], "a tag without @ or zero padding is still read"


def test_strip_tags_leaves_the_statement():
    assert strip_tags(u"转化率 87.5% [@B013.2]，选择性 81.2%【@B013.3】") == u"转化率 87.5% ，选择性 81.2%"


# ----------------------------------------------------------------------------- numbers

def test_statement_numbers_take_values_and_skip_counts_and_references():
    found = [n for n, _ in statement_numbers(u"3 种催化剂中，9 nm 的转化率为 87.5%，240 °C，压力 2.0 MPa，见 §3.2 和 B013")]
    assert found == ["87.5", "240", "2"]


def test_statement_numbers_normalize_separators_and_zeros():
    assert [n for n, _ in statement_numbers("2,500M words and 3,600 h-1 at 2.10")] == ["2500", "3600", "2.1"]
    assert [n for n, _ in statement_numbers(u"占比 ５０％")] == ["50"], "full-width digits are normalized"


def test_statement_numbers_skip_digits_glued_to_letters():
    assert [n for n, _ in statement_numbers("CO2 over Co3O4 with v1.1 and H2/CO ratio")] == []


def test_evidence_numbers_include_number_words():
    numbers = evidence_numbers(u"results on eleven tasks at twenty degrees; 共十一项任务")
    assert "11" in numbers and "20" in numbers


def test_small_percentages_are_checked():
    assert [n for n, _ in statement_numbers(u"提升 7% 和 5 个任务")] == ["7"]


# ----------------------------------------------------------------------------- quotes (AC5)

def test_every_quote_is_copied_from_the_source(ready_case):
    code, out = ready_case.run("check")
    assert code == 0, out
    ready_case.run("finalize")
    result = ready_case.result()
    source = paper_text(ready_case)
    assert len(result["evidence"]) >= 12
    for row in result["evidence"]:
        assert " ".join(row["quote"].split()) in source, row["ref"]
        assert row["verbatim"] is True
        assert row["block"].startswith("B") and row["sentences"]


def test_evidence_rows_locate_section_paragraph_and_sentence(ready_case):
    ready_case.run("finalize")
    rows = dict((r["quote"], r) for r in ready_case.result()["evidence"])
    row = rows["At 220 °C the conversion dropped to 61.3%."]
    assert row["section"] == "3 Results" and row["paragraph"] == 1 and row["sentences"] == [3]
    # a file without pages is located by source line, section, paragraph and sentence
    assert row["locator"] == u"L%d §3 ¶1 s3" % row["source_line"]
    assert row.get("page") is None
    source_lines = open(os.path.join(ready_case.input, "paper.md"), encoding="utf-8").read().split("\n")
    assert source_lines[row["source_line"] - 1].startswith("Table 1 shows the performance"), \
        "the line is where the paragraph starts"
    assert row["numbers_check"] == "pass"
    assert "paper_card.main_findings[1]" in row["used_in"]


def test_notes_carry_resolved_references_not_raw_tags(ready_case):
    ready_case.run("finalize")
    result = ready_case.result()
    text = result["paper_card"]["main_findings"][1]
    assert "[@" not in text
    match = re.search(r"\[(E\d+) ([^\]]+)\]", text)
    assert match, text
    refs = dict((r["ref"], r) for r in result["evidence"])
    assert refs[match.group(1)]["locator"] == match.group(2)
    assert "61.3%" in refs[match.group(1)]["quote"]


def test_same_sentence_cited_twice_is_one_evidence_entry(ready_case):
    ready_case.run("finalize")
    result = ready_case.result()
    quotes = [r["quote"] for r in result["evidence"]]
    assert len(quotes) == len(set(quotes))
    shared = [r for r in result["evidence"] if len(r["used_in"]) > 1]
    assert shared, "a sentence used by several notes lists all of them"


def test_block_only_anchor_picks_the_matching_sentence(ready_case):
    draft = good_draft(ready_case)
    block = ready_case.block("dropped to 61.3%")
    draft["notes"]["card"]["main_findings"] = [u"220 °C 时转化率降至 61.3% [@" + block["id"] + "]"]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 0, out
    ready_case.run("finalize")
    row = [r for r in ready_case.result()["evidence"] if "paper_card.main_findings[0]" in r["used_in"]][0]
    assert row["quote"] == "At 220 °C the conversion dropped to 61.3%."
    assert row["sentence_selected_by"] == "auto"


def test_sentence_range_and_table_row_anchors(ready_case):
    draft = good_draft(ready_case)
    block = ready_case.block("dropped to 61.3%")
    table = ready_case.block("Co-9 | 9 | 87.5", "table")
    draft["notes"]["card"]["main_findings"] = [
        u"240 °C 时 87.5%，220 °C 时 61.3% [@" + block["id"] + ".2-3]",
        u"Co-9 的 C5+ 选择性为 81.2% [@" + table["id"] + ".3]"]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 0, out
    ready_case.run("finalize")
    rows = ready_case.result()["evidence"]
    first = [r for r in rows if "paper_card.main_findings[0]" in r["used_in"]][0]
    assert first["sentences"] == [2, 3] and "87.5%" in first["quote"] and "61.3%" in first["quote"]
    second = [r for r in rows if "paper_card.main_findings[1]" in r["used_in"]][0]
    assert second["quote"] == "Co-9 | 9 | 87.5 | 81.2" and second["type"] == "table"
    assert "row3" in second["locator"]


# ----------------------------------------------------------------------------- failed anchors (AC5)

def test_unknown_block_is_an_error_and_not_kept_as_verified(ready_case):
    draft = good_draft(ready_case)
    draft["notes"]["card"]["conclusions"] = u"结论见原文 [@B999]"
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "anchor_unknown_block" in codes(out)
    ready_case.run("finalize")
    result = ready_case.result()
    assert result["status_detail"]["state"] == "partial"
    assert u"未核实锚点" in result["paper_card"]["conclusions"]
    assert result["status_detail"]["anchors"]["unresolved"] == 1
    assert any(u["kind"] == "unverified" and "B999" in u["detail"] for u in result["uncertainty"])
    assert [c for c in result["verification"]["checks"] if c["check"] == "anchors_resolve"][0]["result"] == "fail"


def test_sentence_number_out_of_range_is_an_error(ready_case):
    draft = good_draft(ready_case)
    block = ready_case.block("dropped to 61.3%")
    draft["notes"]["card"]["conclusions"] = u"结论 [@%s.9]" % block["id"]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "anchor_sentence_range" in codes(out)


def test_key_note_without_anchor_is_reported(ready_case):
    draft = good_draft(ready_case)
    draft["notes"]["card"]["conclusions"] = u"9 nm 粒径最优"
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "key_note_unanchored" in codes(out)


# ----------------------------------------------------------------------------- numbers against evidence (AC6)

def test_wrong_number_fails_and_names_where_the_right_one_is(ready_case):
    draft = good_draft(ready_case)
    tag = ready_case.sentence_tag("highest CO conversion")
    draft["notes"]["card"]["main_findings"][0] = u"9 nm 催化剂在 240 °C 下 CO 转化率为 78.5% " + tag
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "number_not_in_source" in codes(out)
    ready_case.run("finalize")
    result = ready_case.result()
    assert result["status_detail"]["state"] == "partial", "a result with a number the source does not contain is not success"
    assert result["status_detail"]["anchors"]["numbers_failed"] == 1
    assert [c for c in result["verification"]["checks"] if c["check"] == "numbers_in_evidence"][0]["result"] == "fail"


def test_number_cited_from_the_wrong_place_points_to_the_right_block(ready_case):
    draft = good_draft(ready_case)
    wrong = ready_case.sentence_tag("research question of this work")
    draft["notes"]["card"]["main_findings"][0] = u"CO 转化率 61.3% " + wrong
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "number_not_in_evidence" in codes(out)
    assert ready_case.block("dropped to 61.3%")["id"] in out, "the hint names the block that holds the number"


def test_number_in_neighbouring_sentence_extends_the_anchor_and_is_recorded(ready_case):
    draft = good_draft(ready_case)
    block = ready_case.block("dropped to 61.3%")
    draft["notes"]["card"]["main_findings"] = [u"240 °C 时转化率 87.5%，220 °C 时降至 61.3% [@" + block["id"] + ".3]"]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 0, out
    ready_case.run("finalize")
    result = ready_case.result()
    row = [r for r in result["evidence"] if "paper_card.main_findings[0]" in r["used_in"]][0]
    assert row["sentences"] == [2, 3]
    assert any(c["action"] == "anchor_extended" for c in result["change_records"])


def test_derived_value_must_be_marked(ready_case):
    draft = good_draft(ready_case)
    tag = ready_case.sentence_tag("dropped to 61.3%")
    draft["notes"]["card"]["main_findings"][1] = u"温度降低 20 °C 使转化率下降 26.2 个百分点（推算）" + tag
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 0, out
    assert "number_derived" in codes(out)
    ready_case.run("finalize")
    assert any(u["kind"] == "needs_review" and "26.2" in u["detail"] for u in ready_case.result()["uncertainty"])


def test_number_words_in_the_source_match_digits_in_the_note(make_case):
    paper = ("# A Study\n\n## 1 Results\n\nWe evaluate the model on eleven tasks and report the scores for every one "
             "of them in the table that follows this paragraph, together with the baselines.\n")
    case = make_case(contract=["summary", "status"], paper=paper)
    case.run("prepare")
    block = case.block("eleven tasks")
    case.draft({"contract": {"summary": u"在 11 项任务上评测 [@%s]" % block["id"], "status": "@status"}})
    code, out = case.run("check")
    assert code == 0, out


# ----------------------------------------------------------------------------- sections and knowledge points

def test_sections_out_of_order_are_an_error(ready_case):
    draft = good_draft(ready_case)
    draft["notes"]["sections"].reverse()
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "section_order" in codes(out)


def test_missing_main_section_is_an_error_when_the_contract_embeds_the_notes(ready_case):
    draft = good_draft(ready_case)
    del draft["notes"]["sections"][2]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "section_missing" in codes(out) and "3 Results" in out


def test_section_can_be_named_by_number_or_title(ready_case):
    draft = good_draft(ready_case)
    draft["notes"]["sections"][0]["sec"] = "1"
    draft["notes"]["sections"][1]["sec"] = "2 Methods"
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 0, out


def test_unknown_section_is_an_error(ready_case):
    draft = good_draft(ready_case)
    draft["notes"]["sections"][0]["sec"] = "S99"
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 1 and "section_unknown" in codes(out)


def test_subsection_notes_cover_their_parent(ready_case):
    draft = good_draft(ready_case)
    sections = dict((s["title"], s["id"]) for s in ready_case.index()["sections"])
    methods = draft["notes"]["sections"][1]
    first = dict(methods, sec=sections["2.1 Catalyst preparation"], points=[methods["points"][0]])
    second = dict(methods, sec=sections["2.2 Reaction tests"], points=[methods["points"][1]])
    draft["notes"]["sections"][1:2] = [first, second]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert code == 0, out


def test_duplicate_knowledge_point_is_reported(ready_case):
    draft = good_draft(ready_case)
    tag = ready_case.sentence_tag("converts synthesis gas")
    draft["notes"]["knowledge_points"].append({"term": "FTS", "aliases": [], "type": "method",
                                               "statement": u"费托合成的缩写 " + tag})
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert "kp_duplicate" in codes(out)
    ready_case.run("finalize")
    result = ready_case.result()
    check = [c for c in result["verification"]["checks"] if c["check"] == "knowledge_points_unique"][0]
    assert check["result"] == "warn"


def test_searched_term_that_occurs_in_the_paper_is_flagged(ready_case):
    draft = good_draft(ready_case)
    draft["missing"] = [{"field": "funding", "kind": "not_reported", "note": u"未见", "searched": ["cobalt"]}]
    ready_case.draft(draft)
    code, out = ready_case.run("check")
    assert "searched_term_found" in codes(out)
    ready_case.run("finalize")
    entry = [u for u in ready_case.result()["uncertainty"] if u.get("field") == "funding"][0]
    assert entry["searched"][0]["term"] == "cobalt" and entry["searched"][0]["hits"] > 0


def test_blocks_cited_without_being_shown_are_reported_once(ready_case):
    code, out = ready_case.run("check")
    assert out.count("cited_unread_block") == 1
    ready_case.run("show")
    code, out = ready_case.run("check")
    assert "cited_unread_block" not in out
    ready_case.run("finalize")
    reading = ready_case.result()["skill_report"]["reading"]
    assert reading["share"] == 1.0 and reading["cited_not_shown"] == []


def test_language_mismatch_is_flagged(make_case):
    case = make_case(task="Read the paper and write structured notes. Answer in English.")
    case.run("prepare")
    case.draft(good_draft(case))
    code, out = case.run("check")
    assert "language" in codes(out)
