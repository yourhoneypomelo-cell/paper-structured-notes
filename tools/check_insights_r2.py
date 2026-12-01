#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the second insights loop (T30).

Prints INSIGHTS R2 OK when the report and JSON agree, sources have an address and a claim,
and each proposal is either already covered by a test or deferred to a task that exists.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "reports", "insights-survey-r2.json")
REPORT = os.path.join(ROOT, "docs", "reports", "insights-survey-r2.md")
TASKS = os.path.join(ROOT, "docs", "state", "TASKS.md")
DECISIONS = ("adopted", "deferred", "rejected", "already there")
NOTES = (
    ".tmp/research-r2/papers-grounding.md",
    ".tmp/research-r2/papers-layout.md",
    ".tmp/research-r2/community.md",
    ".tmp/research-r2/weak-model.md",
)


def main():
    problems = []
    for path in (DATA, REPORT):
        if not os.path.isfile(path):
            print("INSIGHTS R2 FAIL: missing %s" % os.path.relpath(path, ROOT))
            return 1
    data = json.load(io.open(DATA, encoding="utf-8"))
    text = io.open(REPORT, encoding="utf-8").read()
    tasks = set(re.findall(r"(?m)^\| (T\d+) \|", io.open(TASKS, encoding="utf-8").read()))
    for rel in NOTES:
        if not os.path.isfile(os.path.join(ROOT, rel)):
            problems.append("working note missing: %s" % rel)
    sources = data.get("sources") or []
    proposals = data.get("proposals") or []
    if len(sources) < 12:
        problems.append("only %d sources" % len(sources))
    kinds = set()
    known = set(item.get("id") for item in proposals)
    for source in sources:
        sid = source.get("id") or ""
        kinds.add(source.get("kind"))
        if not str(source.get("claim") or "").strip():
            problems.append("%s: no claim" % sid)
        if not str(source.get("url") or "").startswith("http"):
            problems.append("%s: no url" % sid)
        if source.get("decision") not in DECISIONS:
            problems.append("%s: bad decision" % sid)
        for ref in source.get("proposals") or []:
            if ref not in known:
                problems.append("%s names unknown proposal %s" % (sid, ref))
    if "paper" not in kinds:
        problems.append("no paper source")
    if not (kinds & set(["post", "qa", "blog"])):
        problems.append("no community source")
    for item in proposals:
        pid = item.get("id") or ""
        decision = item.get("decision")
        if decision not in DECISIONS:
            problems.append("%s: bad decision %r" % (pid, decision))
        if pid not in text:
            problems.append("%s is not in the report" % pid)
        if not str(item.get("note") or "").strip():
            problems.append("%s: no note" % pid)
        if decision == "deferred" and item.get("where") not in tasks:
            problems.append("%s deferred to %r" % (pid, item.get("where")))
        if decision == "adopted":
            test = item.get("test") or ""
            rel, _, name = test.partition("::")
            path = os.path.join(ROOT, rel)
            if not os.path.isfile(path) or ("def %s(" % name) not in io.open(path, encoding="utf-8").read():
                problems.append("%s adopted but test %r is missing" % (pid, test))
    if problems:
        print("INSIGHTS R2 FAIL: %d problem(s)" % len(problems))
        for line in problems[:25]:
            print("  - " + line)
        return 1
    print("INSIGHTS R2 OK: %d sources (%s); %d proposals" % (
        len(sources), ", ".join(sorted(k for k in kinds if k)), len(proposals)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
