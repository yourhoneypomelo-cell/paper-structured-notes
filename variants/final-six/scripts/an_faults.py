#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AnchorNote fault-injection benchmark.

Takes a case and a draft that passes `check`, injects one known mistake at a time, and records
whether the checks report it. It measures what the program can decide by itself and shows, with
two injected mistakes it cannot see, where a human reader is still needed.

    python3 scripts/an_faults.py                       # the bundled example
    python3 scripts/an_faults.py --case DIR --draft F  # your own case folder and passing draft
    python3 scripts/an_faults.py --json                # machine-readable

No model is involved, so anyone can rerun it and get the same numbers.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import shutil
import sys
import tempfile
from collections import OrderedDict

sys.dont_write_bytecode = True  # the Skill folder holds text files only
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from an_case import load_case  # noqa: E402
from an_common import Budget, loads_tolerant, read_json, setup_console  # noqa: E402
from an_draft import TAG_GROUP, normalize_draft, strip_tags, walk_strings  # noqa: E402
from an_extract import extract_material  # noqa: E402
from an_index import READABLE_TYPES, build_index  # noqa: E402
from an_result import compute_status  # noqa: E402
from an_verify import KEY_NOTE, Support, evidence_numbers, statement_numbers, verify  # noqa: E402

EXAMPLE = os.path.join(os.path.dirname(HERE), "examples", "minimal")


def _key_notes(draft):
    """(path, text, container, key) of every key note that carries an anchor."""
    out = []
    for path, text, (container, key) in walk_strings(draft["notes"], "notes"):
        if KEY_NOTE.match(path) and TAG_GROUP.search(text):
            out.append((path, text, container, key))
    return out


def _source_numbers(index):
    numbers = set()
    for block in index["blocks"]:
        if block["type"] in READABLE_TYPES:
            numbers |= evidence_numbers(block["text"])
    return numbers


def _contract_names(case):
    return [spec["name"] for spec in case["contract"]["fields"]]


# ----------------------------------------------------------------------------- injectors
# Each injector changes the draft in place and returns a short description, or None when the draft
# offers no place for this mistake.

def wrong_number(draft, index, case):
    taken = _source_numbers(index)
    for path, text, container, key in _key_notes(draft):
        for norm, raw in statement_numbers(text):
            digits = re.sub(r"[^\d.]", "", raw)
            for delta in (7, 13, 29):
                if "." in digits:
                    whole, frac = digits.split(".")
                    new = "%d.%s" % (int(whole) + delta, frac)
                else:
                    new = str(int(digits) + delta)
                if new.rstrip("0").rstrip(".") not in taken and new not in taken:
                    container[key] = text.replace(digits, new, 1)
                    return u"%s：把 %s 改成 %s（原文没有这个数）" % (path, digits, new)
    return None


def number_from_wrong_place(draft, index, case):
    notes = _key_notes(draft)
    for path, text, container, key in notes:
        wanted = statement_numbers(text)
        if not wanted:
            continue
        for other_path, other_text, _, _ in notes:
            if other_path == path or statement_numbers(other_text):
                continue
            tags = TAG_GROUP.findall(other_text)
            if not tags:
                continue
            container[key] = strip_tags(text).rstrip() + " [" + tags[0] + "]"
            return u"%s：数值正确，但锚点换成了不含该数值的 %s" % (path, tags[0])
    return None


def unknown_block(draft, index, case):
    for path, text, container, key in _key_notes(draft):
        container[key] = TAG_GROUP.sub("[@B9999]", text, count=1)
        return u"%s：锚点改成不存在的 B9999" % path
    return None


def sentence_out_of_range(draft, index, case):
    for path, text, container, key in _key_notes(draft):
        match = re.search(r"@B(\d+)", text)
        if match:
            container[key] = TAG_GROUP.sub("[@B%s.99]" % match.group(1), text, count=1)
            return u"%s：句号改成不存在的第 99 句" % path
    return None


def drop_anchor(draft, index, case):
    for path, text, container, key in _key_notes(draft):
        container[key] = strip_tags(text).strip()
        return u"%s：删掉锚点" % path
    return None


def empty_contract_field(draft, index, case):
    declared = [m["field"] for m in draft.get("missing") or []]
    if declared:
        field = declared[0]
        draft["missing"] = [m for m in draft["missing"] if m["field"] != field]
        return u"contract.%s：留空且不再声明缺失" % field
    for name in _contract_names(case):
        value = draft["contract"].get(name)
        if isinstance(value, str) and not value.startswith("@"):
            draft["contract"][name] = ""
            return u"contract.%s：清空" % name
    return None


def placeholder_value(draft, index, case):
    declared = [m["field"] for m in draft.get("missing") or []]
    candidates = declared or [n for n in _contract_names(case)
                              if isinstance(draft["contract"].get(n), str)
                              and not draft["contract"][n].startswith("@")]
    if not candidates:
        return None
    field = candidates[0]
    draft["missing"] = [m for m in draft.get("missing") or [] if m["field"] != field]
    draft["contract"][field] = "N/A"
    return u"contract.%s：只写占位词 N/A" % field


def sections_out_of_order(draft, index, case):
    sections = draft["notes"].get("sections") or []
    if len(sections) < 2:
        return None
    sections[0], sections[-1] = sections[-1], sections[0]
    return u"notes.sections：首尾两节对调"


def section_missing(draft, index, case):
    sections = draft["notes"].get("sections") or []
    if len(sections) < 3:
        return None
    removed = sections.pop(len(sections) // 2)
    return u"notes.sections：删掉 %s 的笔记" % removed.get("sec")


def unknown_section(draft, index, case):
    sections = draft["notes"].get("sections") or []
    if not sections:
        return None
    sections[0]["sec"] = "S999"
    return u"notes.sections[0]：章节编号改成不存在的 S999"


def duplicate_term(draft, index, case):
    points = draft["notes"].get("knowledge_points") or []
    for item in points:
        aliases = item.get("aliases") or []
        if aliases and item.get("statement"):
            points.append({"term": aliases[0], "aliases": [], "type": item.get("type", ""),
                           "statement": item["statement"]})
            return u"notes.knowledge_points：把别名 %s 另起一条" % aliases[0]
    return None


def false_not_reported(draft, index, case):
    words = {}
    for block in index["blocks"]:
        if block["type"] == "para":
            for word in re.findall(r"[A-Za-z]{6,}", block["text"]):
                words[word.lower()] = words.get(word.lower(), 0) + 1
    if not words:
        return None
    common = max(words.items(), key=lambda kv: kv[1])[0]
    draft.setdefault("missing", []).append({"field": "card.extra_claim", "kind": "not_reported",
                                            "note": u"声称原文未提及", "searched": [common]})
    return u"missing：声称未报告，但检索词 %s 在原文出现 %d 次" % (common, words[common])


def invalid_missing_kind(draft, index, case):
    draft.setdefault("missing", []).append({"field": "card.extra", "kind": "skip", "note": ""})
    return u"missing：kind 写成无效的 skip"


def derived_number_marked(draft, index, case):
    for path, text, container, key in _key_notes(draft):
        tags = "".join("[%s]" % t for t in TAG_GROUP.findall(text))
        container[key] = u"按原文两数相减，差值约 987.65（推算）" + tags
        return u"%s：写入自行推算的 987.65，并标明“推算”" % path
    return None


def direction_reversed(draft, index, case):
    pairs = [(u"升至", u"降至"), (u"提高", u"降低"), (u"增加", u"减少"), (u"高于", u"低于"), (u"上升", u"下降"),
             (u"降至", u"升至"), (u"降低", u"提高"), (u"减少", u"增加"), (u"低于", u"高于"), (u"下降", u"上升"),
             ("increase", "decrease"), ("higher", "lower"), ("decrease", "increase"), ("lower", "higher")]
    for path, text, container, key in _key_notes(draft):
        for old, new in pairs:
            if old in text and text.count(old) == 1:
                container[key] = text.replace(old, new, 1)
                return u"%s：把“%s”改成“%s”，数值和锚点不变" % (path, old, new)
    return None


def scope_overstated(draft, index, case):
    for path, text, container, key in _key_notes(draft):
        if "conclusions" in path or "main_findings" in path:
            match = TAG_GROUP.search(text)
            container[key] = text[:match.start()].rstrip() + u"，且该结论对任何条件都成立 " + text[match.start():]
            return u"%s：加上原文没有的“对任何条件都成立”" % path
    return None


def summary_number_invented(draft, index, case):
    for item in draft["notes"].get("sections") or []:
        if isinstance(item.get("summary"), str) and item["summary"].strip():
            item["summary"] = item["summary"].rstrip(u"。. ") + u"，提升幅度为 987.65%。"
            return u"notes.sections[%s].summary：加入原文没有的数值 987.65%%" % item.get("sec")
    return None


def over_length_limit(draft, index, case):
    from an_verify import length_limit
    for spec in case["contract"]["fields"]:
        limit = length_limit(spec)
        value = draft["contract"].get(spec["name"])
        if limit and limit[2] and isinstance(value, str) and not value.startswith("@"):
            pad = (u"此外 " if limit[1] == "words" else u"此外还有若干补充说明") * (limit[0] // 2 + 5)
            match = TAG_GROUP.search(value)
            cut = match.start() if match else len(value)
            draft["contract"][spec["name"]] = value[:cut] + pad + value[cut:]
            return u"contract.%s：写到超过合同上限 %d" % (spec["name"], limit[0])
    return None


def anchor_moved_elsewhere(draft, index, case):
    """A statement without numbers keeps its words and gets the anchor of a block that holds none of them."""
    support = Support(index)
    # a paragraph on another matter first; in a short paper on one subject every paragraph shares words
    # with every statement, and what is left is a caption, a footnote or an entry of the reference list
    order = {"para": 0, "abstract": 0, "footnote": 1, "caption": 2, "table": 3, "reference": 4}
    targets = sorted((b for b in index["blocks"] if b["type"] in order and len(b["text"]) >= 20),
                     key=lambda b: order[b["type"]])
    for path, text, container, key in _key_notes(draft):
        if "knowledge_points" in path or statement_numbers(text):
            continue
        said = strip_tags(text).rstrip()
        if len(support.weights(said)) < 2:
            continue
        for block in targets:
            if support.check(said, [block["id"]]):
                container[key] = said + " [@%s]" % block["id"]
                return u"%s：论断不变，锚点换成了不含它用词的 %s" % (path, block["id"])
    return None


def small_count_wrong(draft, index, case):
    for path, text, container, key in _key_notes(draft):
        match = re.search(u"(?<![\\d.])([2-9])(?=\\s*[种个项次组类篇])", text)
        if match:
            new = str(int(match.group(1)) + 1)
            container[key] = text[:match.start(1)] + new + text[match.end(1):]
            return u"%s：把计数 %s 改成 %s（小于等于 12 的整数不核对）" % (path, match.group(1), new)
    for path, text, container, key in _key_notes(draft):
        container[key] = u"共 4 种条件：" + text
        return u"%s：加入未经核对的计数“4 种条件”" % path
    return None


FAULTS = [
    # name, injector, codes that count as detection, expected severity, what it stands for
    ("wrong_number", wrong_number, ["number_not_in_source", "number_not_in_evidence"], "error", u"数值写错"),
    ("number_wrong_anchor", number_from_wrong_place, ["number_not_in_evidence", "number_not_in_source"], "error",
     u"数值对但出处错"),
    ("unknown_block", unknown_block, ["anchor_unknown_block"], "error", u"锚点指向不存在的块"),
    ("sentence_out_of_range", sentence_out_of_range, ["anchor_sentence_range"], "error", u"锚点句号越界"),
    ("anchor_dropped", drop_anchor, ["key_note_unanchored", "kp_unanchored", "contract_unanchored"], "error",
     u"关键笔记没有出处"),
    ("contract_field_empty", empty_contract_field, ["contract_field_empty"], "error", u"合同字段留空"),
    ("placeholder_value", placeholder_value, ["contract_field_empty"], "error", u"合同字段只有占位词"),
    ("sections_out_of_order", sections_out_of_order, ["section_order"], "error", u"章节顺序与论文不一致"),
    ("section_missing", section_missing, ["section_missing"], "error", u"漏掉主要章节"),
    ("unknown_section", unknown_section, ["section_unknown"], "error", u"章节编号不存在"),
    ("invalid_missing_kind", invalid_missing_kind, ["missing_kind"], "error", u"缺失声明类型无效"),
    ("summary_number_invented", summary_number_invented, ["summary_number_unsupported"], "error",
     u"章节摘要里的数值不出自该章节"),
    ("over_length_limit", over_length_limit, ["contract_length"], "error", u"超过合同给的篇幅上限"),
    ("duplicate_term", duplicate_term, ["kp_duplicate"], "warning", u"知识点重复"),
    ("false_not_reported", false_not_reported, ["searched_term_found"], "warning", u"声称未报告但原文有"),
    ("derived_number_marked", derived_number_marked, ["number_derived"], "warning", u"推算值（已标明）"),
    ("direction_reversed", direction_reversed, ["direction_mismatch"], "warning", u"升降方向写反"),
    ("anchor_moved_elsewhere", anchor_moved_elsewhere, ["anchor_unsupported"], "warning", u"锚点指向与论断无关的块"),
]
BLIND = [
    ("scope_overstated", scope_overstated, u"结论的适用范围被夸大"),
    ("small_count_wrong", small_count_wrong, u"小整数计数写错"),
]


def build(case_dir, work):
    """Case, index for a case folder (extraction runs here, no model)."""
    case = load_case(case_dir)
    budget = Budget(120)
    docs = [extract_material(item, work, budget) for item in case["materials"] if item["index"]]
    return case, build_index(docs)


def run(case_dir, draft_path):
    work = tempfile.mkdtemp(prefix="anchornote_faults_")
    try:
        case, index = build(case_dir, work)
        obj, _, err = read_json(draft_path)
        if err:
            return None, "draft is not valid JSON: %s" % err
        names = _contract_names(case)
        base = normalize_draft(copy.deepcopy(obj), names)
        report = verify(copy.deepcopy(base), index, case, None)
        if report["errors"]:
            return None, "the draft must pass check before faults are injected; it has %d error(s): %s" % (
                len(report["errors"]), "; ".join(e["code"] for e in report["errors"][:6]))
        base_status = compute_status(case, index, base, report)["state"]
        rows = []
        for name, injector, codes, severity, meaning in FAULTS:
            draft = copy.deepcopy(base)
            what = injector(draft, index, case)
            if what is None:
                rows.append(OrderedDict([("fault", name), ("meaning", meaning), ("applied", False)]))
                continue
            draft = normalize_draft(draft, names)
            result = verify(draft, index, case, None)
            found_errors = [e["code"] for e in result["errors"]]
            found_warnings = [w["code"] for w in result["warnings"]]
            hit = [c for c in codes if c in found_errors + found_warnings]
            level = "error" if any(c in found_errors for c in codes) else ("warning" if hit else None)
            status = compute_status(case, index, draft, result)["state"]
            rows.append(OrderedDict([
                ("fault", name), ("meaning", meaning), ("applied", True), ("injected", what),
                ("detected", bool(hit)), ("reported_as", level), ("codes", hit), ("expected_level", severity),
                ("status_after", status), ("blocks_success", status != "success")]))
        blind = []
        for name, injector, meaning in BLIND:
            draft = copy.deepcopy(base)
            what = injector(draft, index, case)
            if what is None:
                continue
            result = verify(normalize_draft(draft, names), index, case, None)
            blind.append(OrderedDict([("fault", name), ("meaning", meaning), ("injected", what),
                                      ("detected", bool(result["errors"])),
                                      ("status_after", compute_status(case, index, draft, result)["state"])]))
        json_rows = []
        for text, label in (('{"contract": {"a": "x",}, "notes": {},}', u"多余的逗号"),
                            ('```json\n{"contract": {"a": "x"}}\n```', u"带代码围栏"),
                            (u'{"contract": {"a": "所谓"掩码"目标"}}', u"字符串里有未转义的引号"),
                            ('{"contract": {"a": "x"', u"括号未闭合")):
            parsed, repairs, error = loads_tolerant(text)
            json_rows.append(OrderedDict([("case", label), ("loaded", error is None), ("repairs", repairs),
                                          ("error_reported", bool(error))]))
        applied = [r for r in rows if r["applied"]]
        summary = OrderedDict([
            ("case", case["case_id"]), ("baseline_status", base_status),
            ("faults_applied", len(applied)), ("faults_detected", sum(1 for r in applied if r["detected"])),
            ("errors_that_block_success", sum(1 for r in applied if r["expected_level"] == "error"
                                              and r.get("blocks_success"))),
            ("error_faults", sum(1 for r in applied if r["expected_level"] == "error")),
            ("blind_spots_shown", len(blind)), ("blind_spots_detected", sum(1 for b in blind if b["detected"])),
        ])
        return OrderedDict([("summary", summary), ("faults", rows), ("blind_spots", blind),
                            ("json_tolerance", json_rows)]), None
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    setup_console()
    parser = argparse.ArgumentParser(description="AnchorNote fault-injection benchmark")
    parser.add_argument("--case", default=os.path.join(EXAMPLE, "input"), help="case folder (default: bundled example)")
    parser.add_argument("--draft", default=os.path.join(EXAMPLE, "draft.example.json"), help="a draft that passes check")
    parser.add_argument("--json", action="store_true", help="print the full result as JSON")
    args = parser.parse_args(argv)
    result, error = run(args.case, args.draft)
    if error:
        print("FAULT BENCHMARK NOT RUN: " + error)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        summary = result["summary"]
        print("AnchorNote fault-injection benchmark, case %s, baseline status %s" % (
            summary["case"], summary["baseline_status"]))
        print("%-24s %-9s %-8s %-18s %s" % ("fault", "detected", "level", "status after", "codes"))
        for row in result["faults"]:
            if not row["applied"]:
                print("%-24s %-9s (the draft offers no place for this fault)" % (row["fault"], "skipped"))
                continue
            print("%-24s %-9s %-8s %-18s %s" % (row["fault"], "yes" if row["detected"] else "NO",
                                                row["reported_as"] or "-", row["status_after"],
                                                ", ".join(row["codes"])))
        print("DETECTED %d/%d injected faults; %d/%d error-level faults keep the status from being success" % (
            summary["faults_detected"], summary["faults_applied"], summary["errors_that_block_success"],
            summary["error_faults"]))
        print("")
        print("Not detectable by a program (shown on purpose; these need a human reader):")
        for row in result["blind_spots"]:
            print("  %-22s detected=%s  status after=%s  | %s" % (row["fault"], "yes" if row["detected"] else "no",
                                                               row["status_after"], row["meaning"]))
        print("")
        print("Draft JSON tolerance:")
        for row in result["json_tolerance"]:
            print("  %-26s loaded=%s  repairs=%s  error reported=%s" % (
                row["case"], row["loaded"], ", ".join(row["repairs"]) or "-", row["error_reported"]))
    summary = result["summary"]
    return 0 if summary["faults_detected"] == summary["faults_applied"] else 1


if __name__ == "__main__":
    sys.exit(main())
