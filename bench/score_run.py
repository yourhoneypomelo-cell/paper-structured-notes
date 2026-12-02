#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Score the result.json of one run with checks that treat a run with and without the Skill alike.

    python bench/score_run.py .tmp/runs/zhn-qwen-skill-1 [--json]

Only the notes are read: the evidence table (`sources`, `evidence`), the run records and anything the
program of the Skill adds (`skill_report`, `verification`, `status_detail`) are left out, so quotes that a
program copied do not count for the model. The paper text comes from PyMuPDF for a PDF, or from the file
itself for text formats. Checks:

- contract: case_id right, every required field present and not empty, status a known word
- numbers: share of the numbers in the notes that stand in the paper (years and locators excluded)
- sections: share of the outline titles that stand in the paper, and whether they follow its order
- locators: share of the outline points that name a page
- limits: a length limit stated in a field description ("200 字以内", "at most 300 words") held, anchors
  counted as text, the way a reader counts them
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import unicodedata

NOTE_SKIP = {"case_id", "status", "status_detail", "sources", "evidence", "source_documents", "verification",
             "change_records", "artifacts", "skill_report", "uncertainty"}
STATUS_WORDS = {"success", "partial", "cannot_determine", "refused", "failed"}
LOCATOR = re.compile(r"\[[^\]]*p\.\s*\d[^\]]*\]|\bp{1,2}\.\s*\d+(?:\s*[-–]\s*\d+)?|第\s*\d+\s*页|\b[BES]\d{2,4}(?:\.\d+)?\b|"
                     r"¶\s*\d+|§\s*[\d.]+|\bs\d+\b|\b(?:Table|Fig(?:ure)?|Eq)\.?\s*\d+|[表图式]\s*\d+")
NUMBER = re.compile(r"[-−–]?\d+(?:\.\d+)?%?")
PAGE = re.compile(r"\bp{1,2}\.\s*\d|第\s*\d+\s*页|\bpage\s*\d", re.I)


def norm(text):
    text = unicodedata.normalize("NFKC", text or "")
    text = text.replace(u"−", "-").replace(u"–", "-").replace(u"—", "-")
    return re.sub(r"\s+", "", text)


def paper_text(input_dir, case):
    path = os.path.join(input_dir, case.get("paper_path") or (case.get("materials") or {}).get("paper")
                        or (case.get("inputs") or {}).get("paper") or "")
    if not os.path.isfile(path):
        for base, _, files in os.walk(os.path.join(input_dir, "materials")):
            for name in files:
                path = os.path.join(base, name)
                break
    if path.lower().endswith(".pdf"):
        import fitz
        with fitz.open(path) as doc:
            return "\n".join(page.get_text() for page in doc)
    with io.open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)


def significant_numbers(text):
    text = LOCATOR.sub(" ", unicodedata.normalize("NFKC", text))
    out = []
    for match in NUMBER.finditer(text):
        token = match.group(0).replace(u"−", "-").replace(u"–", "-")
        digits = token.strip("-%")
        if "." not in digits and "%" not in token and len(digits) < 3:
            continue        # small integers say little and match anywhere
        if re.fullmatch(r"(19|20)\d\d", digits):
            continue        # years
        out.append(token)
    return out


def number_in_paper(token, paper):
    bare = token.lstrip("-").rstrip("%")
    return bare in paper


def outline_items(outline):
    if isinstance(outline, dict):
        outline = outline.get("sections") or list(outline.values())
    return outline if isinstance(outline, list) else []


def title_of(item):
    if isinstance(item, dict):
        for key in ("title", "section_title", "section", "heading", "name", u"章节", u"标题"):
            if isinstance(item.get(key), str):
                return item[key]
    return None


def points_of(item):
    if not isinstance(item, dict):
        return []
    for key in ("points", "notes", "key_points", u"要点"):
        if isinstance(item.get(key), list):
            return item[key]
    return []


def length_limit(description):
    found = re.search(r"(\d+)\s*(?:字|个字|characters|chars)\s*(?:以内|之内)?", description or "")
    if found and re.search(u"以内|之内|不超过|至多|at most|up to|within|最多", description):
        return int(found.group(1)), "chars"
    found = re.search(r"(?:at most|up to|within)\s*(\d+)\s*words", description or "", re.I)
    if found:
        return int(found.group(1)), "words"
    return None


def contract_of(case):
    """(required names, {name: description}) from a contract given as a mapping, a list of objects or of names."""
    contract = case.get("output_contract") or {}
    schema = case.get("output_schema")
    if not contract and isinstance(schema, dict):
        # a JSON schema: required names, descriptions under properties
        props = schema.get("properties") or {}
        return list(schema.get("required") or props.keys()), dict(
            (name, (spec or {}).get("description") or "") for name, spec in props.items())
    if isinstance(contract, dict):
        fields = contract.get("fields") or {}
        if isinstance(fields, list):
            fields = dict((f.get("name"), f.get("description") or "") for f in fields if isinstance(f, dict))
        return list(contract.get("required") or fields.keys()), fields
    names, descriptions = [], {}
    for item in contract:
        if isinstance(item, dict) and item.get("name"):
            names.append(item["name"])
            descriptions[item["name"]] = item.get("description") or ""
        elif isinstance(item, str):
            names.append(item)
    return ["case_id"] + [n for n in names if n != "case_id"], descriptions


def score(run_dir):
    input_dir = os.path.join(run_dir, "input")
    with io.open(os.path.join(input_dir, "case.json"), encoding="utf-8") as handle:
        case = json.load(handle)
    required, descriptions = contract_of(case)
    out = {"run": os.path.basename(os.path.abspath(run_dir)), "result": False}
    path = os.path.join(run_dir, "output", "result.json")
    try:
        with io.open(path, encoding="utf-8") as handle:
            result = json.load(handle)
    except (OSError, ValueError) as exc:
        out["error"] = "%s: %s" % (type(exc).__name__, exc)
        out["total"] = 0.0
        return out
    out["result"] = True
    paper = norm(paper_text(input_dir, case))

    present = [name for name in required if name in result and result[name] not in (None, "", [], {})]
    status = result.get("status")
    status_word = status.get("state") if isinstance(status, dict) else status
    out["contract"] = {"required": len(required), "present": len(present),
                       "missing": [name for name in required if name not in present],
                       "case_id_ok": result.get("case_id") == (case.get("case_id") or case.get("id")),
                       "status_ok": status_word in STATUS_WORDS}

    notes = dict((k, v) for k, v in result.items() if k not in NOTE_SKIP)
    numbers = [token for text in strings(notes) for token in significant_numbers(text)]
    found = [token for token in numbers if number_in_paper(norm(token), paper)]
    out["numbers"] = {"checked": len(numbers), "in_paper": len(found),
                      "not_in_paper": sorted(set(numbers) - set(found))[:15]}

    items = outline_items(result.get("outline_notes") if "outline_notes" in result else
                          next((v for k, v in result.items() if "outline" in k or "section" in k), None))
    titles = [title_of(item) for item in items if title_of(item)]
    positions = []
    cursor = 0
    in_order = True
    for title in titles:
        bare = norm(re.sub(r"^[\d.\s]+|^[一二三四五六七八九十]+[、.]", "", title))
        if len(bare) < 2:
            positions.append(-1)
            continue
        # each title is looked for after the one before it: a body sentence may name '附录A' early on
        at = paper.find(bare, cursor)
        if at < 0:
            at = paper.find(bare)
            in_order = in_order and at < 0
        else:
            cursor = at + len(bare)
        positions.append(at)
    placed = [p for p in positions if p >= 0]
    out["sections"] = {"titles": len(titles), "in_paper": len(placed), "in_order": in_order}
    points = [p for item in items for p in points_of(item)]
    with_page = [p for p in points if PAGE.search(json.dumps(p, ensure_ascii=False))]
    out["locators"] = {"points": len(points), "with_page": len(with_page)}

    limits = []
    for name, description in descriptions.items():
        limit = length_limit(description if isinstance(description, str) else json.dumps(description, ensure_ascii=False))
        value = result.get(name)
        if limit and isinstance(value, str):
            size = len(re.sub(r"\s+", "", value)) if limit[1] == "chars" else len(value.split())
            limits.append({"field": name, "limit": limit[0], "size": size, "held": size <= limit[0]})
    out["limits"] = limits

    parts = [
        len(present) / float(len(required) or 1),
        1.0 if out["contract"]["case_id_ok"] and out["contract"]["status_ok"] else 0.0,
        len(found) / float(len(numbers)) if numbers else 0.5,
        (len(placed) / float(len(titles))) * (1.0 if out["sections"]["in_order"] else 0.5) if titles else 0.0,
        len(with_page) / float(len(points)) if points else 0.0,
        sum(1 for item in limits if item["held"]) / float(len(limits)) if limits else 1.0,
    ]
    out["parts"] = [round(p, 3) for p in parts]
    out["total"] = round(100.0 * sum(parts) / len(parts), 1)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", help="run folders made by bench/run_case.py")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    rows = [score(run) for run in args.runs]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    for row in rows:
        if not row["result"]:
            print("%-22s total %5.1f  no result.json (%s)" % (row["run"], row["total"], row.get("error", "")[:80]))
            continue
        c, n, s, l = row["contract"], row["numbers"], row["sections"], row["locators"]
        print("%-22s total %5.1f  contract %d/%d  numbers %d/%d  titles %d/%d%s  points with page %d/%d  limits %s" % (
            row["run"], row["total"], c["present"], c["required"], n["in_paper"], n["checked"],
            s["in_paper"], s["titles"], "" if s["in_order"] else " (order broken)", l["with_page"], l["points"],
            ", ".join("%s %d/%d" % (x["field"], x["size"], x["limit"]) for x in row["limits"]) or "-"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
