# -*- coding: utf-8 -*-
"""R2, R3, R4: length limits of contract fields, numbers in unanchored summaries, the status detail,
the source block file and the time line that every command prints."""
from __future__ import annotations

import json
import os
import time

from conftest import CONTRACT, good_draft

from an_verify import length_limit, measured_length

LIMITED = [
    {"name": "summary", "type": "string", "description": u"60 字以内的全文摘要"},
    {"name": "long_summary", "type": "string", "description": u"约 40 字的补充说明"},
    {"name": "status", "type": "string"},
]


def limited_case(make_case, summary, long_summary=None):
    case = make_case(contract=LIMITED)
    case.run("prepare")
    tag = case.sentence_tag("highest CO conversion")
    draft = good_draft(case)
    draft["contract"] = {"summary": summary.replace("TAG", tag),
                         "long_summary": (long_summary or u"九纳米催化剂转化率最高 TAG").replace("TAG", tag),
                         "status": "@status"}
    draft["missing"] = []
    case.draft(draft)
    return case


# ----------------------------------------------------------------------------- reading the limit

def test_limit_is_read_from_the_description():
    assert length_limit({"description": u"300 字以内的全文摘要"}) == (300, "chars", True)
    assert length_limit({"description": u"不超过 200 词"}) == (200, "words", True)
    assert length_limit({"description": "Summary of at most 150 words"}) == (150, "words", True)
    assert length_limit({"description": u"约 500 字的综述"}) == (500, "chars", False)


def test_words_that_only_look_like_a_limit_are_ignored():
    assert length_limit({"description": u"列出 20 字段的取值"}) is None
    assert length_limit({"description": u"提取 10 个知识点"}) is None
    assert length_limit({"description": u"包含 50 词汇表条目"}) is None
    assert length_limit({"description": u"全文摘要"}) is None
    assert length_limit({}) is None and length_limit(None) is None


def test_length_is_counted_without_spaces_or_by_words():
    assert measured_length(u"钴 催化剂 87.5%", "chars") == 11  # as printed: one space between words counts (D50)
    assert measured_length(u"钴   催化剂\n87.5%", "chars") == 11  # a run of spaces or a line break counts once
    assert measured_length("cobalt catalyst reached 87.5%", "words") == 4


# ----------------------------------------------------------------------------- the check

def test_field_over_a_hard_limit_is_an_error(make_case):
    case = limited_case(make_case, u"九纳米钴催化剂在二百四十摄氏度下取得最高的一氧化碳转化率 87.5%，" * 2 + "TAG")
    code, out = case.run("check")
    assert code == 1
    assert "contract_length" in out and u"不超过 60 字" in out


def test_anchors_do_not_count_toward_the_limit(make_case):
    # 55 characters of content plus three anchors: within the limit although the tags add length
    case = limited_case(make_case, u"九纳米钴催化剂在二百四十摄氏度下的一氧化碳转化率最高，为 87.5% TAGTAGTAG")
    code, out = case.run("check")
    assert code == 0, out
    assert "[contract_length]" not in out, "the error; the warning about anchors is a separate code"


def test_soft_target_only_warns_when_far_over(make_case):
    case = limited_case(make_case, u"九纳米催化剂转化率最高 TAG",
                        long_summary=u"九纳米钴催化剂在二百四十摄氏度下取得最高的一氧化碳转化率，" * 3 + "TAG")
    code, out = case.run("check")
    assert code == 0, "a rough target is a warning, not an error"
    assert "contract_length" in out and u"约 40 字" in out


def test_limited_field_gets_short_anchors_and_others_keep_full_ones(make_case):
    paper = __import__("conftest").PAPER_MD.replace("## 3 Results", "\f\n## 3 Results")  # page 2 starts here
    case = make_case(contract=LIMITED + [{"name": "detail", "type": "string"}], paper=paper, paper_name="paper.txt")
    case.run("prepare")
    tag = case.sentence_tag("highest CO conversion")
    case.draft({"contract": {"summary": u"九纳米催化剂转化率最高，为 87.5% " + tag,
                             "long_summary": u"九纳米催化剂转化率最高 " + tag,
                             "detail": u"九纳米催化剂转化率最高，为 87.5% " + tag, "status": "@status"}})
    case.run("finalize")
    result = case.result()
    assert result["summary"].endswith("[E1 p.2]"), result["summary"]
    assert "[E1 p.2 " in result["detail"] and u"¶" in result["detail"], result["detail"]
    assert result["evidence"][0]["locator"].startswith("p.2 ")


# ----------------------------------------------------------------------------- numbers in summaries

def section_case(make_case, summary):
    case = make_case()
    case.run("prepare")
    draft = good_draft(case)
    draft["notes"]["sections"][2]["summary"] = summary  # "3 Results"
    case.draft(draft)
    return case


def test_summary_number_from_its_own_section_passes(make_case):
    case = section_case(make_case, u"9 nm 催化剂在 240 °C 下转化率最高，为 87.5%；220 °C 时为 61.3%。")
    code, out = case.run("check")
    assert code == 0, out


def test_summary_number_absent_from_the_section_is_an_error(make_case):
    case = section_case(make_case, u"9 nm 催化剂在 240 °C 下转化率最高，为 91.7%。")
    code, out = case.run("check")
    assert code == 1
    assert "summary_number_unsupported" in out and "91.7%" in out
    assert u"原文没有这个数" in out


def test_summary_number_from_another_section_names_where_it_is(make_case):
    # 15 wt% is stated in the Methods section, not in Results
    case = section_case(make_case, u"钴负载量 15 wt% 的催化剂中 9 nm 的转化率最高。")
    code, out = case.run("check")
    assert code == 1
    block = case.block("cobalt loading of 15 wt%")
    assert "summary_number_unsupported" in out and block["id"] in out


def test_cross_references_in_a_summary_are_not_data(make_case):
    case = section_case(make_case, u"对应第 2.2 节的反应条件，见 Table 13 与式 (25)；三种催化剂性能对比。")
    code, out = case.run("check")
    assert code == 0, out


def test_derived_number_in_a_summary_is_left_to_the_reader(make_case):
    case = section_case(make_case, u"两个温度下转化率相差 26.2 个百分点（推算）。")
    code, out = case.run("check")
    assert code == 0, out


# ----------------------------------------------------------------------------- status detail

def test_status_is_the_state_word_unless_the_contract_asks_for_an_object(ready_case, make_case):
    # a contract that only names the field: the word in status, the reasons in status_detail
    ready_case.run("finalize")
    result = ready_case.result()
    assert result["status"] == "success"
    assert result["status_detail"]["state"] == "success" and result["status_detail"]["reasons"]
    # a contract that types status as a string: the same
    case = limited_case(make_case, u"九纳米催化剂转化率最高，为 87.5% TAG")
    case.run("finalize")
    result = case.result()
    assert result["status"] == "success"
    assert result["status_detail"]["label"] == u"成功" and result["status_detail"]["reasons"]
    # a contract that asks for an object under status gets the object, and no second copy
    case = make_case(contract=[{"name": "summary", "type": "string"}, {"name": "status", "type": "object"}])
    case.run("prepare")
    tag = case.sentence_tag("highest CO conversion")
    case.draft({"contract": {"summary": u"9 nm 催化剂在 240 °C 下 CO 转化率最高，为 87.5% " + tag, "status": "@status"}})
    case.run("finalize")
    result = case.result()
    assert result["status"]["state"] == "success" and result["status"]["reasons"]
    assert "status_detail" not in result, "status is already the full object"


def test_status_described_in_words_is_the_state_word(make_case):
    """Blind run 3: a contract given as field -> description, with no types at all."""
    contract = {"required": ["case_id", "summary", "status"],
                "fields": {"summary": u"全文概述", "status": u"success、partial、cannot_determine 或 refused"}}
    case = make_case(contract=contract)
    case.run("prepare")
    tag = case.sentence_tag("highest CO conversion")
    case.draft({"contract": {"summary": u"9 nm 催化剂在 240 °C 下 CO 转化率最高，为 87.5% " + tag, "status": "@status"}})
    case.run("finalize")
    result = case.result()
    assert result["status"] == "success"
    assert result["status_detail"]["contract"]["unfilled"] == []
    # states listed in Chinese: the Chinese word
    contract["fields"]["status"] = u"成功、部分完成、无法判断 或 拒答"
    case = make_case(contract=contract)
    case.run("prepare")
    tag = case.sentence_tag("highest CO conversion")
    case.draft({"contract": {"summary": u"9 nm 催化剂在 240 °C 下 CO 转化率最高，为 87.5% " + tag, "status": "@status"}})
    case.run("finalize")
    assert case.result()["status"] == u"成功"


def test_failed_parse_keeps_reasons_visible_beside_a_status_word(make_case):
    case = make_case(contract=LIMITED, paper=None)
    case.add("paper.pdf", b"%PDF-1.4\nthis is not a real pdf\n")
    case.run("prepare")
    result = case.result()
    assert isinstance(result["status"], str) and result["status"] != "success"
    detail = result["status_detail"]
    assert detail["parse"]["state"] == "failed" and detail["reasons"] and detail["human_takeover"]


# ----------------------------------------------------------------------------- source blocks file

def test_source_blocks_file_lets_an_anchor_be_resolved_without_the_skill(ready_case):
    ready_case.run("finalize")
    result = ready_case.result()
    assert "source_blocks.txt" in [item["file"] for item in result["artifacts"]]
    text = open(os.path.join(ready_case.out, "source_blocks.txt"), encoding="utf-8").read()
    for row in result["evidence"]:
        # the block named by every evidence row is in the file, and so are the first words of its quote
        assert "[%s|" % row["block"] in text or "[%s]" % row["block"] in text, row["block"]
        assert row["quote"].split("\n")[0][:25] in text.replace("{", " {"), row["ref"]


def test_no_source_blocks_file_when_nothing_was_readable(make_case):
    case = make_case(paper=None)
    case.run("prepare")
    assert not os.path.exists(os.path.join(case.out, "source_blocks.txt"))


# ----------------------------------------------------------------------------- time line

def state_of(case):
    with open(os.path.join(case.an, "state.json"), encoding="utf-8") as fh:
        return json.load(fh)


def set_clock(case, seconds_ago):
    state = state_of(case)
    state["clock_start"] = time.time() - seconds_ago
    with open(os.path.join(case.an, "state.json"), "w", encoding="utf-8") as fh:
        json.dump(state, fh)


def test_every_command_prints_the_time_used(ready_case):
    for command in (["show"], ["check"], ["finalize"]):
        code, out = ready_case.run(*command)
        assert u"TIME 已用约" in out and u"整轮预算 900 秒" in out, command
        assert u"时间充裕" in out


def test_prepare_prints_the_time_line_and_keeps_the_first_start(make_case):
    case = make_case()
    code, out = case.run("prepare")
    assert u"TIME 已用约" in out
    first = state_of(case)["clock_start"]
    time.sleep(0.05)
    case.run("prepare")
    assert state_of(case)["clock_start"] == first, "a second prepare on the same paper does not restart the clock"


def test_clock_restarts_for_a_different_paper(make_case):
    case = make_case()
    case.run("prepare")
    first = state_of(case)["clock_start"]
    case.add("paper.md", __import__("conftest").PAPER_ZH)
    time.sleep(0.05)
    case.run("prepare")
    assert state_of(case)["clock_start"] > first


def test_advice_tightens_as_the_budget_runs_down(ready_case):
    set_clock(ready_case, 500)
    code, out = ready_case.run("check")
    assert u"时间过半" in out and u"立即 finalize" in out
    set_clock(ready_case, 700)
    code, out = ready_case.run("check")
    assert u"时间紧" in out and u"现在就运行 finalize" in out


def test_time_line_does_not_change_the_result(ready_case):
    ready_case.run("finalize")
    first = ready_case.result()
    set_clock(ready_case, 800)
    ready_case.run("finalize")
    second = ready_case.result()
    for key in CONTRACT:
        assert first[key] == second[key], key
    assert first["evidence"] == second["evidence"]
