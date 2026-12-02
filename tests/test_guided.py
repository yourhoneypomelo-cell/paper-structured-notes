# -*- coding: utf-8 -*-
"""R12: guided mode. The program keeps a complete draft of its own and leads the model through one unit at a time.

What is tested is what a weak model needs: a result that is complete and saved at every moment, one command
per step that carries a few plain lines (no JSON, no second tool), a check of that unit alone with at most
one retry, a plan that fits the time, an end that says to stop, and a status that says whose choice the
notes are. The hand-written JSON draft must behave as before (docs/specs/guided-mode/design.md, 'Keep').
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import time

import pytest

import an_guide
import anchornote
from conftest import PAPER_ZH, good_draft

END = an_guide.END_MARK

ZH_OTHERS = u"""# 基于知识重组的论文新颖性测度

张三，李四

## 摘要

本文提出一种基于参考文献的知识离心度指标，用于在论文发表时测度新颖性。结果表明，团队规模越大新颖性越低，回归系数为 -0.005。

## 1 引言

Wu 等基于引文网络提出了颠覆性指数，认为后续引用越集中新颖性越强[14]。现有方法依赖引用数据的积累，难以及时评价。

## 2 数据与方法

本研究采用 OpenAlex 数据库中的 20184 篇论文作为样本。指标的计算在参考文献数量不少于 5 篇的条件下进行。

## 3 结论

综上，知识离心度可以在论文发表时测度新颖性。本研究的局限在于只使用了两种期刊的数据，结论有待在更多期刊上检验。

## 参考文献

[14] Wu L, Wang D, Evans J A. Large teams develop and small teams disrupt science and technology. Nature, 2019.
"""


def many_sections(count, paragraphs=2, length=60):
    """A paper with `count` numbered sections of plain sentences, each sentence with a number of its own."""
    parts = [u"# 多节论文\n\n## 摘要\n\n本文研究了多节论文的笔记方法。结果表明方法有效，准确率达到 91.5%。\n"]
    for number in range(1, count + 1):
        parts.append(u"\n## %d 第%d节的标题\n" % (number, number))
        for para in range(paragraphs):
            filler = u"这一段继续说明第%d节的做法和条件" % number
            parts.append(u"\n本节第 %d 段给出的测量值为 %d.%d 单位。%s。\n" % (
                para + 1, number * 10 + para, para, (filler + u"，") * max(1, length // 16) + filler))
    parts.append(u"\n## 参考文献\n\n[1] 某人. 某文. 某刊, 2020.\n")
    return u"".join(parts)


def command_body(out):
    """The content of the unit inside the command a step prints last (between the two end marks)."""
    head = out.rindex(u"<<'%s'" % END)
    body = out[head:].split("\n", 1)[1]
    assert ("\n" + END) in ("\n" + body), "the command is closed by the end mark"
    return ("\n" + body).split("\n" + END, 1)[0].lstrip("\n") + "\n"


def as_a_model_would(case, body, kind):
    """Rewrite the proposed content the way a careful model does: own words, same anchors, empty lines filled."""
    lines = []
    for line in body.split("\n"):
        stripped = line.strip()
        if stripped in (u"概括：", u"承接："):
            line = stripped + (u"这一节的总括。" if stripped.startswith(u"概括") else u"承上启下。")
        elif stripped == "-" and kind == "terms":
            line = u"- 费托合成 | FTS, Fischer-Tropsch synthesis | method | 把合成气转化为液体烃 " + case.sentence_tag(u"费托合成可将合成气转化为液体烃")
        elif stripped.startswith("- ") and kind == "terms" and "|" in stripped:
            columns = stripped.split("|")
            columns[-1] = u" 换一种说法：" + columns[-1].strip()
            line = "|".join(columns)
        elif stripped.startswith("- ") and kind in ("section", "card") and u"未报告" not in stripped:
            line = u"- 换一种说法：" + stripped[2:]
        elif kind == "fields" and stripped == u"summary：":
            line = u"summary：本文研究氧化铝负载钴基催化剂的费托合成性能 " + case.sentence_tag(u"本文研究了氧化铝负载钴基催化剂")
        elif kind == "fields" and stripped == u"funding：":
            line = u"funding：未报告（查过：经费、资助）"
        lines.append(line)
    return "\n".join(lines).rstrip("\n") + "\n"


def hand_in(case, handed, text, *flags):
    handed["text"] = text
    return case.run("step", *flags)


def walk(case, handed, skip=(), echo=()):
    """Run `step` to the end, handing in every unit the way a model would. Returns the outputs of the steps.

    `skip` names units left to the program, `echo` units sent back exactly as the program proposed them.
    """
    outputs = []
    code, out = case.run("step")
    for _ in range(60):
        assert code == 0, out[-600:]
        outputs.append(out)
        if "ALL UNITS DONE" in out or u"时间不够再做一步" in out:
            return outputs
        if u"只这一次机会" in out:
            # sent back: a model that looked and stands by what it wrote runs the returned command as it is
            code, out = hand_in(case, handed, command_body(out))
            continue
        found = re.findall(u"步（(\\w+)）", out)
        assert found, "no unit is open after: %s" % out[:700]
        unit = found[-1]
        if unit in skip:
            code, out = case.run("step", "--skip")
            continue
        body = command_body(out)
        kind = "section" if unit.startswith("u") else unit
        code, out = hand_in(case, handed, body if unit in echo else as_a_model_would(case, body, kind))
    raise AssertionError("the steps did not end: %s" % outputs[-1][-400:])


def guide_of(case):
    return json.load(io.open(os.path.join(case.an, "guide.json"), encoding="utf-8"))


def set_clock(case, seconds_ago):
    """Move the start of the case's clock back."""
    path = os.path.join(case.an, "state.json")
    state = json.load(io.open(path, encoding="utf-8"))
    state["clock_start"] = time.time() - seconds_ago
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(state, ensure_ascii=False))


@pytest.fixture
def zh_case(make_case):
    case = make_case(paper=PAPER_ZH)
    code, out = case.run("prepare")
    assert code == 0, out[-600:]
    case.prepared = out
    return case


# ----------------------------------------------------------------------------- after prepare

def test_prepare_plans_units_and_points_to_step(zh_case):
    out = zh_case.prepared
    assert u"PLAN" in out and "DRAFT TEMPLATE" not in out
    last = out.rstrip().split("\n")
    assert last[-4].startswith(u"先通读全文：") and " show" in last[-4], out[-500:]
    assert last[-3].startswith(u"读完再运行：") and " step" in last[-3], out[-500:]
    guide = guide_of(zh_case)
    kinds = [unit["kind"] for unit in guide["units"]]
    assert kinds[-3:] == ["fields", "card", "terms"] and 4 <= kinds.count("section") <= an_guide.MAX_SECTION_UNITS, kinds
    assert guide["units"][-3]["names"] == ["summary", "funding"], "fields the program cannot fill are left to the model"
    assert os.path.isfile(os.path.join(zh_case.an, "draft.auto.json"))


def test_prepare_in_guided_mode_prints_the_case_in_brief(zh_case, make_case):
    """Every line a weak model reads and does not need is one more thing it may act on."""
    out = zh_case.prepared
    for unwanted in ("CASE.JSON", "OUTLINE", "draft.json 的 contract", "missing 里声明"):
        assert unwanted not in out, unwanted
    assert "OUTPUT CONTRACT" in out and u"钴基催化剂低温费托合成性能研究" in out
    manual = make_case(paper=PAPER_ZH)
    code, long_out = manual.run("prepare", "--manual")
    assert len(out) < 0.75 * len(long_out), (len(out), len(long_out))


def test_prepare_manual_prints_the_guidance_for_a_hand_written_draft(make_case):
    case = make_case(paper=PAPER_ZH)
    code, out = case.run("prepare", "--manual")
    assert code == 0 and "DRAFT TEMPLATE" in out and u"写草稿" in out and "PLAN" not in out


def test_finalize_right_after_prepare_is_complete_and_says_whose_choice_it_is(zh_case):
    """A model that does nothing after prepare still leaves section notes, a card and terms, all anchored,
    and the status says that no step was written by the model."""
    code, out = zh_case.run("finalize")
    assert code == 0, out
    result = zh_case.result()
    assert result["status"] == "partial"
    assert u"没有写任何一步" in result["status_detail"]["reasons"][0]
    assert result["status_detail"]["anchors"]["unresolved"] == 0 and result["status_detail"]["anchors"]["references"] >= 8
    assert len(result["section_summaries"]) >= 4 and all(item["points"] for item in result["section_summaries"])
    assert result["paper_card"]["main_findings"], result["paper_card"]
    guided = result["skill_report"]["guided"]
    assert guided["written_by_model"] == [] and guided["program_choice"] == guided["units"]
    assert "funding" in result["status_detail"]["contract"]["unfilled"], "what the program cannot fill is not declared away"


def test_plan_has_at_most_six_section_units_and_a_merged_unit_shows_each_of_its_sections(make_case):
    """Every unit is a model request: nine sections are noted in six steps, neighbours sharing a step."""
    case = make_case(paper=many_sections(9))
    case.run("prepare")
    units = [unit for unit in guide_of(case)["units"] if unit["kind"] == "section"]
    assert len(units) == an_guide.MAX_SECTION_UNITS
    noted = [sec for unit in units for sec in unit["secs"]]
    assert len(noted) >= 9 and noted == sorted(noted, key=lambda sec: int(sec[1:])), "every section, in the order of the paper"
    merged = next(unit for unit in units if len(unit["secs"]) > 1)
    for _ in range(units.index(merged)):
        case.run("step")
        case.run("step", "--skip")
    code, out = case.run("step")
    body = command_body(out)
    for sec in merged["secs"]:
        assert u"--- %s " % sec in out, "the source of %s is shown" % sec
        assert u"## %s " % sec in body, "the unit has a part for %s" % sec
    cited = an_guide.cited_blocks(body.split("\n"))
    assert cited and all(u"[%s|" % block in out for block in cited), "every anchor the proposal holds points at text that is shown"


# ----------------------------------------------------------------------------- the steps

def test_step_shows_one_unit_with_its_source_and_ends_with_the_command_to_run(zh_case):
    code, out = zh_case.run("step")
    assert code == 0 and u"第 1/" in out
    body = command_body(out)
    assert out.rstrip().endswith("\n" + END), "the last line of a step is the end of the command to run"
    assert re.search(u"anchornote\\.py step .*<<'%s'" % END, out), out[-600:]
    assert re.search(u"^- .+\\[@B\\d+", body, re.M), body
    first = guide_of(zh_case)["units"][0]["secs"][0]
    section = next(s for s in zh_case.index()["sections"] if s["id"] == first)
    assert u"[%s|" % section["first"] in out, "the source blocks of the unit are printed"
    assert out.count(u"步（") == 1, "one unit at a time"


def test_points_come_before_what_is_said_about_them(zh_case):
    """Evidence first: the anchored points are written before summary, role and link."""
    code, out = zh_case.run("step")
    keys = [line.split(u"：")[0] for line in command_body(out).split("\n") if u"：" in line and not line.startswith("- ")]
    assert keys == [u"要点", u"概括", u"作用", u"承接"], keys


def test_a_step_stays_under_the_size_a_harness_keeps(make_case):
    """DeepSeek Harness prunes tool results above 8,192 characters when it compacts: a step stays below."""
    case = make_case(paper=many_sections(3, paragraphs=30, length=280))
    case.run("prepare")
    code, out = case.run("step")
    assert len(out) <= 8100, len(out)
    assert u"块原文没显示" in out and out.rstrip().endswith(END)


def test_walk_through_every_unit_ends_in_success(zh_case, handed):
    outputs = walk(zh_case, handed)
    assert "ALL UNITS DONE" in outputs[-1] and "finalize" in outputs[-1]
    code, out = zh_case.run("finalize")
    result = zh_case.result()
    assert result["status"] == "success", result["status_detail"]["reasons"]
    guided = result["skill_report"]["guided"]
    assert guided["program_choice"] == [] and guided["written_by_model"] == guided["units"]
    assert all(u"换一种说法" in point for item in result["section_summaries"] for point in item["points"])
    assert u"这一节的总括" in json.dumps(result["section_summaries"], ensure_ascii=False)
    assert u"本文研究氧化铝负载钴基催化剂" in result["summary"]
    declared = [d for d in result["status_detail"]["human_takeover"] if "funding" in d]
    assert declared, "the field the model declared as not reported is listed for a person to check"


def test_result_on_disk_follows_every_unit(zh_case, handed):
    """A run that ends before finalize (a lost tool call, the request limit) delivers what was written so far."""
    code, out = zh_case.run("step")
    code, out = hand_in(zh_case, handed, as_a_model_would(zh_case, command_body(out), "section"))
    assert "UNIT u01 OK" in out and "SAVED" in out and u"第 2/" in out, out[:400]
    result = zh_case.result()
    assert result["skill_report"]["guided"]["written_by_model"] == ["u01"]
    assert u"换一种说法" in json.dumps(result["section_summaries"][0], ensure_ascii=False)
    assert result["status"] == "partial" and any(u"程序按原句选取" in r for r in result["status_detail"]["reasons"])


def test_bad_anchor_gets_one_retry_then_only_the_valid_points_are_kept(zh_case, handed):
    code, out = zh_case.run("step")
    good = [line for line in command_body(out).split("\n") if line.startswith("- ")][0]
    text = u"要点：\n" + good.replace(u"- ", u"- 换一种说法：", 1) + u"\n- 原文没有的一条 99.9% [@B9999.1]\n概括：一句总括。\n作用：提出问题\n承接：无\n"
    code, out = hand_in(zh_case, handed, text)
    assert code == 0 and u"要改" in out and u"第 2 条要点" in out and "B9999" in out, out
    assert u"第 2/" not in out, "the next unit is not shown while this one is open"
    again = command_body(out)
    marked = [line for line in again.split("\n") if line.endswith(an_guide.FIX_MARK.strip())]
    assert len(marked) == 1 and "B9999" in marked[0], "the unit comes back as a command, the faulty line marked"
    assert u"换一种说法" in again and u"一句总括" in again, "what the model wrote is in the command it gets back"
    code, out = hand_in(zh_case, handed, again)
    assert code == 0 and u"去掉了 1 处" in out and u"第 2/" in out, out
    guide = guide_of(zh_case)
    assert guide["source"]["u01"] == "model-repaired"
    points = list(guide["accepted"]["u01"]["sections"].values())[0]["points"]
    assert len(points) == 1 and u"这一行要改" not in points[0]


def test_a_unit_sent_back_and_not_handed_in_again_keeps_its_valid_part(zh_case, handed):
    """A bare `step` after a unit was sent back means 'no change': the valid points are kept, the run goes on."""
    code, out = zh_case.run("step")
    good = [line for line in command_body(out).split("\n") if line.startswith("- ")][0]
    hand_in(zh_case, handed, u"要点：\n" + good.replace(u"- ", u"- 换一种说法：", 1) + u"\n- 没有出处的一条\n概括：一句。\n")
    code, out = zh_case.run("step")
    assert code == 0 and u"去掉了 1 处" in out and u"第 2/" in out, out[:500]


def test_unit_never_handed_in_keeps_the_program_choice_after_two_calls(zh_case):
    zh_case.run("step")
    code, out = zh_case.run("step")
    assert code == 0 and u"没有收到这一步的内容" in out and u"第 1/" in out and out.rstrip().endswith(END)
    code, out = zh_case.run("step")
    assert code == 0 and u"保留程序的选择" in out and u"第 2/" in out
    assert guide_of(zh_case)["source"]["u01"] == "program"


def test_points_without_an_anchor_are_sent_back(zh_case, handed):
    zh_case.run("step")
    code, out = hand_in(zh_case, handed, u"要点：\n- 一条没有出处的要点\n概括：一句。\n作用：提出问题\n承接：无\n")
    assert code == 0 and u"要改" in out and u"[@" in out, out


def test_unit_handed_back_unchanged_is_still_the_program_choice(zh_case, handed):
    """A weak model may send the proposal back as it stands: the result must not call that the model's notes."""
    outputs = walk(zh_case, handed, echo=("u01", "card"))
    zh_case.run("finalize")
    result = zh_case.result()
    guided = result["skill_report"]["guided"]
    assert guided["handed_back_unchanged"] == ["u01", "card"]
    assert "u01" in guided["program_choice"] and "u01" not in guided["written_by_model"]
    assert result["status"] == "partial", "a card of the program's sentences is not a finished card"
    assert any(u"收到的和程序填的原句一样" in out for out in outputs)


def test_unit_file_is_the_fallback_when_nothing_is_handed_in_with_the_command(zh_case):
    """A model that writes the unit to its file with a write tool and then runs a bare `step` is served too."""
    code, out = zh_case.run("step")
    path = os.path.join(zh_case.an, "units", "u01.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(as_a_model_would(zh_case, command_body(out), "section"))
    code, out = zh_case.run("step")
    assert "UNIT u01 OK" in out, out[:300]


def test_card_left_to_the_program_makes_the_result_partial(zh_case, handed):
    walk(zh_case, handed, skip=("card",))
    zh_case.run("finalize")
    result = zh_case.result()
    assert result["status"] == "partial"
    assert any("card" in reason for reason in result["status_detail"]["reasons"]), result["status_detail"]["reasons"]
    assert result["skill_report"]["guided"]["program_choice"] == ["card"]


# ----------------------------------------------------------------------------- "not reported" as the easy, checked path

def test_card_field_without_a_sentence_is_proposed_as_not_reported_with_the_words_looked_for(zh_case, handed):
    """A weak model fills a field that is absent; so the true answer is the one that needs no work."""
    outputs = walk(zh_case, handed, skip=tuple(u["id"] for u in guide_of(zh_case)["units"] if u["id"] not in ("card",)))
    card_step = next(out for out in outputs if u"步（card）" in out)
    body = command_body(card_step)
    assert re.search(u"成立前提：\n- 未报告（查过：假设、前提、适用、assum）", body), body
    zh_case.run("finalize")
    result = zh_case.result()
    assert result["paper_card"]["preconditions"] in ([], u"", None) or u"未报告" in json.dumps(result["paper_card"]["preconditions"], ensure_ascii=False)
    declared = [u for u in result["uncertainty"] if "preconditions" in json.dumps(u, ensure_ascii=False)]
    assert declared and u"前提" in json.dumps(declared, ensure_ascii=False), "the declaration carries the words that were searched"


def test_not_reported_is_sent_back_once_when_a_searched_word_stands_in_the_paper(zh_case, handed):
    """'前提' occurs in the paper ('在不损失选择性的前提下'): the model is shown the sentence and decides once."""
    units = [u["id"] for u in guide_of(zh_case)["units"]]
    for _ in units[:units.index("card")]:
        zh_case.run("step")
        code, out = zh_case.run("step", "--skip")
    assert u"步（card）" in out
    code, out = hand_in(zh_case, handed, as_a_model_would(zh_case, command_body(out), "card"))
    assert u"要核对" in out and u"成立前提" in out and u"前提下" in out, out[:900]
    assert u"保持“未报告（查过：…）”原样" in out and u"步（terms）" not in out
    marked = [line for line in command_body(out).split("\n") if line.endswith(an_guide.CHECK_MARK.strip())]
    assert marked == [u"- 未报告（查过：假设、前提、适用、assum）" + an_guide.CHECK_MARK], marked
    code, out = hand_in(zh_case, handed, command_body(out))
    assert "UNIT card OK" in out and u"步（terms）" in out, out[:400]
    assert guide_of(zh_case)["source"]["card"] == "model"


PAPER_EN = u"""# Cobalt catalysts for low-temperature Fischer-Tropsch synthesis

Wei Zhang, Na Li

## Abstract

We study alumina-supported cobalt catalysts for Fischer-Tropsch synthesis (FTS). The best catalyst reaches a CO conversion of 87.5% at 240 °C. The C5+ selectivity is 81.2%.

## 1 Introduction

Fischer-Tropsch synthesis converts syngas into liquid hydrocarbons. Recently, several groups have reported conversions below 70% under similar conditions. We ask whether smaller cobalt particles raise the conversion without a loss of selectivity.

## 2 Methods

The catalysts were prepared by incipient wetness impregnation with a cobalt loading of 15 wt%. The samples were calcined at 350 °C for 4 h. The reaction ran in a fixed-bed reactor at 2.0 MPa and a space velocity of 3600 h-1.

## 3 Results

The 9 nm catalyst gives the highest CO conversion, 87.5% at 240 °C. At 220 °C the conversion falls to 61.3%. A limitation of this study is that stability was followed for 120 h only.

## 4 Conclusion

A cobalt particle size of 9 nm gives the highest conversion while the C5+ selectivity stays above 80%.

## References

[1] Q. Wang. Progress in cobalt catalysts. J. Chem. Eng., 2020.
"""


def test_core_card_fields_get_a_candidate_and_are_never_proposed_as_not_reported(make_case):
    """Question, methods, findings and conclusions are what a paper is made of. A weak model keeps what it is
    shown, so 'not reported' is proposed only for what a paper may truly lack."""
    case = make_case(paper=PAPER_EN)
    case.run("prepare")
    card = json.load(io.open(os.path.join(case.an, "baseline.json"), encoding="utf-8"))["notes"]["card"]
    assert "incipient wetness" in card["methods"], card["methods"]
    assert "calcined" in card["data_materials"] or "catalysts" in card["data_materials"], card["data_materials"]
    assert "2.0 MPa" in card["key_conditions"], card["key_conditions"]
    assert card["main_findings"] and all("Recently" not in item for item in card["main_findings"])
    assert any("stability was followed" in item for item in card["limitations"])
    bare = make_case(paper=u"# 一篇很短的文章\n\n## 摘要\n\n这里只有一句话，没有任何线索词可以用来判断。\n\n## 1 正文\n\n第二句话同样平平无奇，什么也看不出来。\n")
    bare.run("prepare")
    code, out = bare.run("step")
    for _ in range(8):
        if u"步（card）" in out:
            break
        code, out = bare.run("step", "--skip")
    body = command_body(out)
    for label in (u"方法", u"主要发现"):
        line = next(l for l in body.split("\n") if l.startswith(label + u"："))
        assert u"未报告" not in line, line
    assert re.search(u"局限：\n- 未报告（查过：", body), body


def test_core_card_field_declared_not_reported_keeps_the_result_from_success(zh_case, handed):
    units = [u["id"] for u in guide_of(zh_case)["units"]]
    code, out = zh_case.run("step")
    for unit in units:
        body = as_a_model_would(zh_case, command_body(out), "section" if unit.startswith("u") else unit)
        if unit == "card":
            body = re.sub(u"(?m)^方法：.*$", u"方法：未报告（查过：方法、采用）", body)
        code, out = hand_in(zh_case, handed, body)
        if u"只这一次机会" in out:
            code, out = hand_in(zh_case, handed, command_body(out))
    zh_case.run("finalize")
    result = zh_case.result()
    assert result["status"] == "partial"
    assert any(u"核心字段（methods）" in reason for reason in result["status_detail"]["reasons"]), result["status_detail"]["reasons"]


def test_english_notes_get_english_keys_and_colons(make_case, handed):
    case = make_case(paper=PAPER_EN, task=u"Read the paper and write structured notes. Answer in English.")
    case.run("prepare")
    code, out = case.run("step")
    body = command_body(out)
    keys = [line.split(":")[0] for line in body.split("\n") if re.match(r"^[a-z ]+:", line)]
    assert keys == ["points", "summary", "role", "link"], body
    assert "'points:'" in out and "'summary'" in out, "the rules speak of the keys the command holds"
    text = body.replace("summary: ", "summary: The section states the problem.").replace("- ", "- Reworded: ")
    code, out = hand_in(case, handed, text)
    assert "UNIT u01 OK" in out, out[:300]


# ----------------------------------------------------------------------------- time

def test_no_new_unit_when_time_does_not_reach_for_one_more(zh_case):
    set_clock(zh_case, 770)
    code, out = zh_case.run("step")
    assert code == 0 and u"时间不够再做一步" in out and "finalize" in out and u"第 1/" not in out


def test_contract_fields_and_card_come_first_when_time_will_not_reach_for_all(zh_case, handed):
    """Eight units at 45 seconds do not fit in what is left: the units that decide the result are done first."""
    set_clock(zh_case, 560)
    code, out = zh_case.run("step")
    assert u"步（fields）" in out and u"先做最要紧的" in out, out[:400]
    guide = guide_of(zh_case)
    guide["clock"]["opened"]["fields"] = time.time() - 50      # the step took fifty seconds
    with io.open(os.path.join(zh_case.an, "guide.json"), "w", encoding="utf-8") as handle:
        handle.write(json.dumps(guide, ensure_ascii=False))
    code, out = hand_in(zh_case, handed, as_a_model_would(zh_case, command_body(out), "fields"))
    assert "UNIT fields OK" in out and u"步（card）" in out, out[:400]


def test_pace_is_measured_from_the_steps_done(zh_case, handed):
    """A model that needs 200 seconds a step is not handed a step it cannot finish."""
    code, out = zh_case.run("step")
    guide = guide_of(zh_case)
    guide["clock"]["opened"]["u01"] = time.time() - 200
    with io.open(os.path.join(zh_case.an, "guide.json"), "w", encoding="utf-8") as handle:
        handle.write(json.dumps(guide, ensure_ascii=False))
    set_clock(zh_case, 620)
    code, out = hand_in(zh_case, handed, as_a_model_would(zh_case, command_body(out), "section"))
    assert "UNIT u01 OK" in out and u"时间不够再做一步" in out and u"第 2/" not in out, out[:500]


def test_one_prepare_call_stays_inside_the_foreground_time_of_a_harness():
    """DeepSeek Harness moves a command to a background job after 60 seconds (headless profile, read in the
    composed configuration) or 120 (the default of its bash tool): the reading stops well before."""
    args = anchornote.build_parser().parse_args(["prepare"])
    assert args.time_budget <= 45


# ----------------------------------------------------------------------------- the end of a run

def test_finalize_ends_with_a_report_to_copy_and_step_then_says_to_stop(zh_case, handed):
    walk(zh_case, handed)
    code, out = zh_case.run("finalize")
    tail = out.split(u"===== REPORT", 1)[1]
    assert u"然后结束" in tail and u"状态：success" in tail and "result.json" in tail and u"到此结束" in out.rstrip().split("\n")[-1]
    code, out = zh_case.run("step")
    assert code == 0 and u"已经定稿" in out and u"步（" not in out and "ALL UNITS DONE" not in out


# ----------------------------------------------------------------------------- handing in on standard input, for real

SCRIPT = os.path.abspath(anchornote.__file__)


def run_real(case, *args, **kwargs):
    env = dict(os.environ, ANCHORNOTE_HANDIN="stdin", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    return subprocess.Popen([sys.executable, SCRIPT] + list(args) + ["--work", case.work], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)


def test_here_document_hands_a_unit_in_and_brings_the_next(zh_case):
    proc = run_real(zh_case, "step", stdin=subprocess.DEVNULL)
    first = proc.communicate(timeout=60)[0].decode("utf-8")
    assert u"第 1/" in first
    proc = run_real(zh_case, "step", stdin=subprocess.PIPE)
    out = proc.communicate(as_a_model_would(zh_case, command_body(first), "section").encode("utf-8"), timeout=60)[0].decode("utf-8")
    assert "UNIT u01 OK" in out and u"第 2/" in out, out[:400]


def test_step_does_not_hang_on_an_input_that_stays_open_and_silent(zh_case):
    """A harness may leave standard input open: the command gives the read up and goes on."""
    proc = run_real(zh_case, "step", stdin=subprocess.PIPE)
    started = time.time()
    out = proc.stdout.read().decode("utf-8")     # (no communicate: it would close the input)
    proc.wait(timeout=30)
    proc.stdin.close()
    assert u"第 1/" in out and time.time() - started < 20


# ----------------------------------------------------------------------------- the unit text

SECTION_UNIT = {"id": "u01", "kind": "section", "secs": ["S3"]}


def test_unit_text_is_read_leniently():
    text = u"```\nRole: states the problem\nsummary： one line\nPoints:\n1. first fact [@B012.2]\n* second fact [@B013]\nthird fact without a bullet [@B014.1]\nlink: leads to S4\n```\n"
    content, remarks = an_guide.parse_unit(text, SECTION_UNIT)
    section = content["sections"]["S3"]
    assert section["role"] == "states the problem" and section["summary"] == "one line" and section["link"] == "leads to S4"
    assert section["points"] == ["first fact [@B012.2]", "second fact [@B013]", "third fact without a bullet [@B014.1]"]
    assert remarks == []


def test_unit_text_with_several_sections_is_cut_at_their_numbers():
    unit = {"id": "u02", "kind": "section", "secs": ["S5", "S6"]}
    text = u"## S5 方法\n要点：\n- 一 [@B020]\n作用：甲\n## S6 结果\n要点：\n- 二 [@B030]\n作用：乙\n"
    content, _ = an_guide.parse_unit(text, unit)
    assert list(content["sections"]) == ["S5", "S6"]
    assert content["sections"]["S6"]["points"] == [u"二 [@B030]"] and content["sections"]["S5"]["role"] == u"甲"


def test_runaway_unit_text_is_read_once_and_capped():
    """A weak model that runs away repeats lines until the response is cut: each line counts once."""
    line = u"- 同一条要点重复了很多次，这是失控的输出 [@B012.2]\n"
    many = u"".join(u"- 第 %d 条各不相同的要点，句子足够长 [@B012.%d]\n" % (k, k) for k in range(1, 12))
    content, remarks = an_guide.parse_unit(u"要点：\n" + line * 40 + many + u"概括：一句\n" + END + u"\n", SECTION_UNIT)
    points = content["sections"]["S3"]["points"]
    assert len(points) == an_guide.MAX_POINTS and points[0].startswith(u"同一条") and points[1].startswith(u"第 1 条")
    assert any(u"重复" in remark for remark in remarks) and content["sections"]["S3"]["summary"] == u"一句"


def test_card_text_reads_lists_and_not_reported():
    text = (u"研究问题：减小颗粒能否提高转化率 [@B007.3]\n主要发现：\n- 9 nm 最高 [@B012.1]\n- 220 °C 降到 61.3% [@B012.2]\n"
            u"局限：未报告（查过：局限、不足）\n成立前提：\n- 只对氧化铝载体成立 [@B015]\n")
    content, _ = an_guide.parse_unit(text, {"id": "card", "kind": "card"})
    assert content["card"]["research_question"].startswith(u"减小颗粒")
    assert len(content["card"]["main_findings"]) == 2 and content["card"]["preconditions"] == [u"只对氧化铝载体成立 [@B015]"]
    assert content["card"]["limitations"] == [] and u"查过" in content["missing"]["limitations"]


def test_terms_text_reads_two_three_or_four_columns():
    text = u"- FTS | Fischer-Tropsch synthesis, 费托合成 | method | 把合成气转化为液体烃 [@B006.1]\n- 空速 | variable | 3600 h-1 [@B010.2]\n- 转化率 | CO 转化的比例 [@B012.1]\n"
    points = an_guide.parse_unit(text, {"id": "terms", "kind": "terms"})[0]["knowledge_points"]
    assert [p["term"] for p in points] == ["FTS", u"空速", u"转化率"]
    assert points[0]["aliases"] == ["Fischer-Tropsch synthesis", u"费托合成"] and points[0]["type"] == "method"
    assert points[1]["type"] == "variable" and points[1]["aliases"] == [] and points[2]["type"] == "concept"


# ----------------------------------------------------------------------------- the program's choice

def test_program_does_not_take_the_work_of_others_for_this_paper(make_case):
    """bench case zh-novelty: 'Wu 等基于引文网络，提出 ... [14]' was chosen as the method of the paper."""
    case = make_case(paper=ZH_OTHERS)
    case.run("prepare")
    card = json.load(io.open(os.path.join(case.an, "baseline.json"), encoding="utf-8"))["notes"]["card"]
    for name in ("research_question", "methods", "data_materials"):
        assert u"Wu 等" not in card[name], (name, card[name])
    assert u"知识离心度" in card["research_question"]
    assert u"20184" in card["data_materials"]
    assert any(u"局限在于只使用了两种期刊" in item for item in card["limitations"]), card["limitations"]
    assert not any(u"难以及时评价" in item for item in card["limitations"]), "a limit of earlier work is not this paper's"


def test_program_choice_passes_the_check_except_for_what_only_the_model_can_write(zh_case):
    code, out = zh_case.run("check")
    assert "draft.auto.json" in out
    report = json.load(io.open(os.path.join(zh_case.an, "check_report.json"), encoding="utf-8"))
    codes = set(issue["code"] for issue in report["errors"])
    assert codes <= set(["contract_field_empty", "card_field_empty"]), report["errors"]
    # the summary now starts from the paragraphs of the 摘要 section (a model still writes it: it is a model field)
    assert sorted(i["path"] for i in report["errors"] if i["code"] == "contract_field_empty") == ["contract.funding"]
    assert "summary" in [u for u in guide_of(zh_case)["units"] if u["kind"] == "fields"][0]["names"]


def test_a_new_paper_starts_without_the_units_written_for_the_last_one(make_case, handed):
    case = make_case(paper=PAPER_ZH)
    case.run("prepare")
    code, out = case.run("step")
    hand_in(case, handed, as_a_model_would(case, command_body(out), "section"))
    assert os.path.isfile(os.path.join(case.an, "units", "u01.txt"))
    with io.open(os.path.join(case.input, "materials", "paper.md") if os.path.isdir(os.path.join(case.input, "materials"))
                 else os.path.join(case.input, "paper.md"), "w", encoding="utf-8") as handle:
        handle.write(ZH_OTHERS)
    case.run("prepare")
    assert not os.path.isfile(os.path.join(case.an, "units", "u01.txt"))
    code, out = case.run("step")
    code, out = case.run("step")
    assert u"没有收到这一步的内容" in out, "the unit of the earlier paper is not taken for this one"


# ----------------------------------------------------------------------------- the hand-written draft

def test_hand_written_draft_stands_alone_as_before(make_case):
    case = make_case()
    case.run("prepare")
    case.draft(good_draft(case))
    code, out = case.run("check")
    assert code == 0 and "[draft files: draft.json]" in out, out[:300]
    case.run("finalize")
    result = case.result()
    assert result["status"] == "success" and "guided" not in result["skill_report"]
