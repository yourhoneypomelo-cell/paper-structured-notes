#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the second multimodal review (T31).

Prints REVIEW R2 OK when the report names the five partial cases, refuses a rank claim,
and points at the page-truth tests without treating them as a full online score.
"""
from __future__ import annotations

import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "docs", "reports", "multimodal-review-r2.md")
CASES = ("c040", "c075", "c084", "c085", "c096")


def main():
    problems = []
    if not os.path.isfile(REPORT):
        print("REVIEW R2 FAIL: missing report")
        return 1
    text = io.open(REPORT, encoding="utf-8").read()
    for cid in CASES:
        if cid not in text:
            problems.append("report does not name %s" % cid)
    for phrase in ("does not say the Skill is first", "not a page-image check", "D43"):
        if phrase not in text:
            problems.append("report is missing the limit: %s" % phrase)
    for rel in ("tests/test_page_truth.py", "tests/test_zh_page_truth.py"):
        if rel not in text:
            problems.append("report does not cite %s" % rel)
        if not os.path.isfile(os.path.join(ROOT, rel)):
            problems.append("missing %s" % rel)
    if problems:
        print("REVIEW R2 FAIL: %d problem(s)" % len(problems))
        for line in problems:
            print("  - " + line)
        return 1
    print("REVIEW R2 OK: five partials named, no rank claimed, page-truth tests cited as a partial cover")
    return 0


if __name__ == "__main__":
    sys.exit(main())
