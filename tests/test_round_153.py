# -*- coding: utf-8 -*-
"""What the 1.5.2 judgements on luna, DeepSeek and Hy found (T37), and what 1.5.3 does about it."""
from __future__ import annotations

import io
import json
import os


def _index(sections, blocks, language="en"):
    return {"documents": [{"doc": 1, "language": language}], "sections": sections, "blocks": blocks}


def _sec(sid, title, parent=None, kind="body", level=1):
    return {"id": sid, "title": title, "parent": parent, "kind": kind, "level": level, "doc": 1}


def _blk(bid, sec, text, kind="para"):
    return {"id": bid, "type": kind, "text": text, "sents": [[0, len(text)]], "sec": sec, "doc": 1}


def test_leads_name_a_wrong_cross_reference_and_twice_used_section_numbers():
    """mace: 'For details, see Appendix 5.3.3' while the appendices are A.1 to A.5; zh-novelty: two sections '2'."""
    import an_guide
    sections = [_sec("S1", "2 Data"), _sec("S2", "2 Results"), _sec("S3", "1.2 Plan", parent="S1", level=2),
                _sec("S4", "A Appendix", kind="appendix"), _sec("S5", "A.1 Extra runs", parent="S4", kind="appendix", level=2)]
    blocks = [_blk("B010", "S2", "For details, see Appendix 5.3.3 and Section A.1."),
              _blk("B011", "S2", "Training details are in Appendix A.1.")]
    leads = an_guide.conflict_candidates(_index(sections, blocks))
    text = u"\n".join(leads)
    assert u"Appendix 5.3.3" in text and "[@B010]" in text, leads
    assert u"A.1" not in text.replace(u"Appendix 5.3.3", u""), leads
    assert any(u"“2”" in line for line in leads), leads
    assert any(u"1.2 Plan" in line for line in leads), leads


def test_numbers_that_restart_under_each_part_of_a_review_are_no_lead():
    """zh-review: '1. 推-拉型分子設計' under 三 and '1. 半導體導帶工程' under 四 is how the review counts."""
    import an_guide
    sections = [_sec("S1", u"三 材料"), _sec("S2", u"四 应用"),
                _sec("S3", u"1. 推拉型分子", parent="S1", level=2), _sec("S4", u"1. 导带工程", parent="S2", level=2)]
    leads = an_guide.conflict_candidates(_index(sections, [], language="zh"))
    assert not leads, leads


def test_a_sum_of_group_counts_near_a_total_stated_elsewhere_is_a_lead():
    """zh-novelty: 10008 + 7077 + 2939 = 20024 papers in the groups, 20184 papers in the text."""
    import an_guide
    sections = [_sec("S1", u"2 数据"), _sec("S2", u"附录A", kind="appendix")]
    blocks = [_blk("B020", "S1", u"删除参考文献为0的论文后共20184篇论文。"),
              _blk("B030", "S2", u"荣誉组共有10008篇，影响力组共有7077篇，零被引组共有2939篇。")]
    leads = an_guide.conflict_candidates(_index(sections, blocks, language="zh"))
    assert any(u"20024" in line and u"20184" in line and u"160" in line for line in leads), leads


def test_result_json_leaves_the_run_s_own_record_to_the_verification_report(make_case):
    """Every 1.5.2 judgement: self-reported counts and process blocks in result.json read as noise (D62)."""
    case = make_case()
    case.run("prepare")
    case.run("finalize")
    lean = case.lean_result()
    for key in ("verification", "skill_report", "artifacts", "change_records"):
        assert key not in lean, key
    detail = lean["status_detail"]
    # (a judge sees result.json alone: a file it cannot open read as an unsupported claim, zh-novelty 1.5.3)
    assert "anchors" not in detail and "effort" not in detail and u"verification_report.json" not in detail["check"], detail
    assert u"机械核对" in detail["check"] and u"没有核对转述是否忠实" in detail["check"]
    assert not [r for r in detail["reasons"] if u"锚点全部解析" in r], detail["reasons"]
    with io.open(os.path.join(case.out, "verification_report.json"), encoding="utf-8") as handle:
        record = json.load(handle)["result_record"]
    assert "verification" in record and "skill_report" in record and "anchors" in record["status_detail"], list(record)


def test_result_json_keeps_a_short_evidence_row_on_one_line(ready_case):
    """1.5.4 on mace: 151 KB, the evidence table 81% of it; a judge given the head saw it cut and the JSON broken (D66)."""
    case = ready_case
    case.run("finalize")
    raw = io.open(os.path.join(case.out, "result.json"), encoding="utf-8").read()
    lean = case.lean_result()
    rows = lean["evidence"]
    assert rows and all(set(r) <= set(["ref", "locator", "document", "page", "source_line", "block", "quote", "used_in",
                                        "quote_truncated", "verbatim", "quote_note"]) for r in rows), rows[0]
    assert all(len(r["quote"]) <= 301 for r in rows)
    assert all(u'  {"ref": "%s"' % r["ref"] in raw for r in rows), "one row per line"
    full = json.load(io.open(os.path.join(case.out, "notes.json"), encoding="utf-8"))["evidence"]
    assert "sentence_selected_by" in full[0] and "section" in full[0], "the whole row stays in notes.json"


def test_anchors_written_as_see_or_bare_become_standard_anchors():
    """mace 1.5.4: the summary kept '[见 @B009.3]', which nothing resolved."""
    import an_guide
    line = u"概述：做法见下 [见 @B009.3]，结果（见 @B044.2-3）；另见 @B216.1，已有 [@B010; @B011.2] 不动。"
    out = an_guide._standard_tags(line)
    assert u"[@B009.3]" in out and u"[@B044.2-3]" in out and u"[@B216.1]" in out, out
    assert u"[@B010; @B011.2]" in out and u"[[@" not in out, out


def test_a_declared_search_reads_as_something_the_paper_can_confirm():
    """zh-novelty 1.5.3: '未报告（查过：GitHub、代码仓库…）' read as a search the judge could not verify."""
    from an_result import _checkable_searches
    index = {"blocks": [{"text": u"本文提供在线计算工具 http://ke.example.org，供读者计算知识离心度。"}]}
    out = _checkable_searches({"code": u"未报告（查过：GitHub、代码仓库）", "tool": u"未报告（查过：在线、GitHub）",
                               "evidence": [{"quote": u"（查过：x）"}]}, index)
    assert out["code"] == u"未报告（全文未出现：GitHub、代码仓库）", out
    assert out["tool"] == u"未报告", "a word the paper has proves the search said nothing"
    assert out["evidence"][0]["quote"] == u"（查过：x）"


def test_leads_check_a_column_of_group_sizes_and_a_percentage_against_its_table():
    """zh-novelty: appendix A gives 10008, 7077, 2939 (20024) in a table; mace 5.3.2: 'by 40%' against Table 2."""
    import an_guide
    table = u"组别 | 样本量 | 香农指数\n荣誉组 | 10008 | 1.099\n影响力组 | 7077 | 1.278\n零被引组 | 2939 | 1.214"
    rows, start = [], 0
    for line in table.split("\n"):
        rows.append([start, start + len(line)])
        start += len(line) + 1
    blocks = [_blk("B029", "S1", u"在删除参考文献为0 的论文后，三组论文合计20184 篇。"),
              dict(_blk("B088", "S2", table, kind="table"), sents=rows),
              _blk("B084", "S1", u"The errors are shown in Table 2. MACE outperforms BOTNet by 40% on energies.")]
    leads = an_guide.conflict_candidates(_index([_sec("S1", u"2 结果"), _sec("S2", u"附录A", kind="appendix")], blocks,
                                                language="zh"))
    assert any(u"10008+7077+2939 = 20024 [@B088.2-4]" in line and u"20184" in line for line in leads), leads
    assert any(u"表 2" in line and u"40%" in line for line in leads), leads


def test_a_cut_at_a_clause_ends_with_a_full_stop():
    """Hy on zh-novelty: the overview ended in '…领域间不可直接比较；' and read as broken off."""
    import an_guide
    cut = an_guide.fit_to_limit(u"第一句讲问题 [@B001]。第二句讲领域间不可直接比较；第三句讲团队规模越大新颖性越低这一长句会超出上限 [@B002]。",
                                30, "chars")
    assert cut.endswith(u"不可直接比较。"), cut


def test_appendix_parts_are_noted_on_their_own():
    """mace: A.1 to A.5 (extra runs, algorithm, tensor shapes, training details) pressed into one 'A Appendix'."""
    from an_index import note_sections
    sections = [_sec("S1", "1 Introduction"), _sec("S4", "A Appendix", kind="appendix"),
                _sec("S5", "A.1 Extra runs", parent="S4", kind="appendix", level=2),
                _sec("S6", "A.2 Training details", parent="S4", kind="appendix", level=2)]
    for section, chars in zip(sections, (900, 1330, 600, 700)):     # (a section's chars count its sub-sections)
        section["chars"] = chars
    noted = [s["id"] for s in note_sections(_index(sections, []), appendix=True)]
    assert noted == ["S1", "S4", "S5", "S6"], noted
    assert [s["id"] for s in note_sections(_index(sections, []))] == ["S1"], "appendices stay noted, not required"
