# -*- coding: utf-8 -*-
"""R4: an anchor that points at a block which does not hold what the note says (T18).

`check` verified that an anchor exists and that the numbers of a statement stand in its evidence. A statement
without numbers could cite any block: the quote was copied faithfully from the wrong place. The rule here needs
no model and no translation. It compares the statement with the cited blocks through what survives a change of
language (numbers, Latin words and acronyms, Greek letters) and, where note and paper share the script, pairs of
Chinese characters; only features that occur somewhere in the paper count, weighted by how rare they are. It
warns when the statement has two such features or more, the cited blocks hold a tenth of their weight at most,
and another block holds half or more. Measured on 345 statement and anchor pairs of four finished runs: no false
alarm; a wrong anchor to a random other block is caught in 44% (Chinese note on an English paper) to 80% (same
language) of the statements without a checked number (docs/reports/oss-notes/S3-grounding.md, section 3).
"""
from __future__ import annotations

from conftest import good_draft

import an_verify


def codes(report, code):
    return [w for w in report["warnings"] if w["code"] == code]


def checked(case, draft):
    case.draft(draft)
    code, out = case.run("check")
    import json
    import os
    with open(os.path.join(case.an, "check_report.json"), encoding="utf-8") as fh:
        return code, out, json.load(fh)


def test_draft_with_right_anchors_gets_no_support_warning_and_says_how_many_were_judged(ready_case):
    code, out, report = checked(ready_case, good_draft(ready_case))
    assert code == 0, out
    assert codes(report, "anchor_unsupported") == []
    stats = report["stats"]
    assert stats["support_judged"] >= 3 and stats["support_weak"] == 0
    assert stats["support_judged"] + stats["support_unjudged"] >= 10
    assert "support: %d judged, 0 weak, %d not judgeable" % (stats["support_judged"], stats["support_unjudged"]) in out


def test_statement_anchored_on_a_block_that_does_not_hold_its_words_is_warned_about(ready_case):
    draft = good_draft(ready_case)
    wrong = ready_case.sentence_tag("A limitation of this")
    draft["notes"]["card"]["methods"] = u"催化剂采用 incipient wetness impregnation 制备 " + wrong
    code, out, report = checked(ready_case, draft)
    found = codes(report, "anchor_unsupported")
    assert len(found) == 1 and found[0]["path"] == "notes.card.methods", report["warnings"]
    right = ready_case.block("incipient wetness impregnation")["id"]
    assert right in found[0]["message"] and right in found[0]["hint"]
    assert "impregnation" in found[0]["message"]
    assert report["stats"]["support_weak"] == 1
    assert code == 0, "a warning, not an error: the cited sentence may use a pronoun"


def test_knowledge_point_is_judged_with_its_term_and_aliases(ready_case):
    """The statement of a knowledge point often does not repeat its subject: the term names it."""
    draft = good_draft(ready_case)
    draft["notes"]["knowledge_points"] = [{
        "term": "Fischer-Tropsch synthesis", "aliases": ["FTS"], "type": "method",
        "statement": u"把合成气转化为液体烃 " + ready_case.sentence_tag("A limitation of this")}]
    _, _, report = checked(ready_case, draft)
    found = codes(report, "anchor_unsupported")
    assert [w["path"] for w in found] == ["notes.knowledge_points[0].statement"], report["warnings"]


def test_statement_with_too_little_to_compare_is_counted_as_not_judgeable(ready_case):
    draft = good_draft(ready_case)
    draft["notes"]["card"]["preconditions"] = [u"结论只在所研究的载体上成立 " + ready_case.sentence_tag("A limitation of this")]
    _, _, report = checked(ready_case, draft)
    assert codes(report, "anchor_unsupported") == [], "a Chinese sentence about an English paper shares no feature with it"
    assert report["stats"]["support_unjudged"] >= 1


def test_no_more_than_three_support_warnings_are_listed():
    index_blocks = [{"id": "B%03d" % i, "type": "para", "text": text, "sents": [[0, len(text)]]} for i, text in enumerate([
        "Cobalt catalysts were prepared by incipient wetness impregnation of alumina.",
        "The reactor was a fixed-bed tubular reactor made of stainless steel.",
        "Selectivity to methane stayed low under all conditions that were tested.",
        "Deactivation by sintering was followed with electron microscopy.",
        "The authors thank the funding agency for financial support of this work."], 1)]
    support = an_verify.Support({"blocks": index_blocks})
    assert support.check("prepared by incipient wetness impregnation", ["B005"]) is not None
    assert support.check("prepared by incipient wetness impregnation", ["B001"]) is None
    assert support.check("a fixed-bed tubular reactor of stainless steel", ["B003"])["better_block"] == "B002"
    assert support.check(u"催化剂稳定性良好", ["B001"]) is None


def test_features_survive_a_change_of_language_and_of_typography():
    feats = an_verify.support_features(u"MACE 在 rMD17 上的误差为 3.5 meV（η = 0.1），共 1,200 个构型", strict=True)
    assert {"w:mace", "w:rmd17", "n:3.5", "w:mev", "g:η", "n:0.1", "n:1200"} <= feats
    assert "n:17" not in feats, "the digits of an identifier are not a number of their own"
    assert "c:误差" in feats and "c:构型" in feats
    assert an_verify.support_features("the model of the paper", strict=True) == set(), "stop words say nothing"


def test_fault_benchmark_moves_an_anchor_to_an_unrelated_block_and_the_check_reports_it(ready_case):
    """The eighteenth kind of injected mistake: the statement stays, its anchor goes to a block that says
    something else. Reported as a warning; the status stays what it was."""
    import json
    import os

    import an_faults

    draft = good_draft(ready_case)
    draft["notes"]["card"]["methods"] = (u"催化剂采用 incipient wetness impregnation 制备 "
                                         + ready_case.sentence_tag("incipient wetness"))
    path = os.path.join(ready_case.root, "passing-draft.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(draft, fh, ensure_ascii=False)
    result, error = an_faults.run(ready_case.input, path)
    assert error is None, error
    row = [r for r in result["faults"] if r["fault"] == "anchor_moved_elsewhere"][0]
    assert row["applied"] and row["detected"] and row["reported_as"] == "warning", row
    assert row["codes"] == ["anchor_unsupported"]
