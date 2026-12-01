#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check the second open-source survey (T29).

Prints SURVEY R2 OK when docs/reports/oss-survey-r2.md and .json agree, every lesson has a
verdict, a later or adopted lesson names a task that exists, and the working notes exist.
It does not re-download the cited repositories. Line-level citations stay in .tmp/research-r2/.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "reports", "oss-survey-r2.json")
REPORT = os.path.join(ROOT, "docs", "reports", "oss-survey-r2.md")
TASKS = os.path.join(ROOT, "docs", "state", "TASKS.md")
VERDICTS = ("adopted", "already there", "not adopted", "later")
NOTES = (
    ".tmp/research-r2/oss-parsers.md",
    ".tmp/research-r2/oss-notes.md",
)


def main():
    problems = []
    for path in (DATA, REPORT):
        if not os.path.isfile(path):
            print("SURVEY R2 FAIL: missing %s" % os.path.relpath(path, ROOT))
            return 1
    data = json.load(io.open(DATA, encoding="utf-8"))
    report = io.open(REPORT, encoding="utf-8").read()
    tasks = set(re.findall(r"(?m)^\| (T\d+) \|", io.open(TASKS, encoding="utf-8").read()))
    for rel in NOTES:
        if not os.path.isfile(os.path.join(ROOT, rel)):
            problems.append("working note missing: %s" % rel)
        elif os.path.basename(rel) not in report:
            problems.append("report does not name %s" % rel)
    projects = data.get("projects") or []
    lessons = data.get("lessons") or []
    if len(projects) < 8:
        problems.append("only %d projects" % len(projects))
    if len(lessons) < 8:
        problems.append("only %d lessons" % len(lessons))
    names = set()
    for project in projects:
        name = project.get("name") or ""
        names.add(name)
        if project.get("depth") not in ("read", "skimmed", "measured"):
            problems.append("%s: bad depth" % name)
        if name and name not in report:
            problems.append("%s is not in the report" % name)
        if not str(project.get("url") or "").startswith("http"):
            problems.append("%s: no url" % name)
    verdicts = set()
    for lesson in lessons:
        lid = lesson.get("id") or ""
        verdict = lesson.get("verdict")
        verdicts.add(verdict)
        if verdict not in VERDICTS:
            problems.append("%s: bad verdict %r" % (lid, verdict))
        if lid not in report:
            problems.append("%s is not in the report" % lid)
        if not str(lesson.get("claim") or "").strip():
            problems.append("%s: no claim" % lid)
        if lesson.get("project") not in names:
            problems.append("%s cites an unknown project" % lid)
        if verdict in ("later", "adopted"):
            where = lesson.get("where") or ""
            if where not in tasks:
                problems.append("%s is %s but where=%r is not a task" % (lid, verdict, where))
        if verdict == "adopted":
            test = lesson.get("test") or ""
            rel, _, name = test.partition("::")
            path = os.path.join(ROOT, rel)
            if not test or not os.path.isfile(path) or ("def %s(" % name) not in io.open(path, encoding="utf-8").read():
                problems.append("%s is adopted but test %r is missing" % (lid, test))
    for needed in ("already there", "not adopted", "later"):
        if needed not in verdicts:
            problems.append("no lesson with verdict %s" % needed)
    if problems:
        print("SURVEY R2 FAIL: %d problem(s)" % len(problems))
        for line in problems[:25]:
            print("  - " + line)
        return 1
    print("SURVEY R2 OK: %d projects, %d lessons (%s)" % (
        len(projects), len(lessons), ", ".join("%s %d" % (v, sum(1 for item in lessons if item.get("verdict") == v)) for v in VERDICTS if any(item.get("verdict") == v for item in lessons))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
