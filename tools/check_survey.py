#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check that the survey of open-source projects rests on what it says it rests on.

docs/reports/oss-survey.json lists every project with the facts measured through the repository API,
and every lesson with the file, the lines and a phrase of the source it was read in. This check
opens each cited file at the recorded commit, in the local clone under .tmp/oss/src when it is there
and on raw.githubusercontent.com otherwise, and looks for the phrase in the cited lines. It also
checks that the report names every project and every lesson of the data file.

Prints one line that starts with "SURVEY OK" and exits 0, or lists what does not hold and exits 1.

    python tools/check_survey.py            use local clones, fetch what is missing
    python tools/check_survey.py --offline  never use the network; a citation without a local clone is listed as not checked
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "docs", "reports", "oss-survey.json")
REPORT = os.path.join(ROOT, "docs", "reports", "oss-survey.md")
CLONES = os.path.join(ROOT, ".tmp", "oss", "src")
FACTS = ("stars", "license", "pushed", "commits_90d")


_SEEN = {}


def read_source(project, path, offline):
    """(lines, where) of a cited file, or (None, reason). A file is opened once."""
    key = (project["name"], path)
    if key not in _SEEN:
        _SEEN[key] = _read_source(project, path, offline)
    return _SEEN[key]


def _read_source(project, path, offline):
    local = os.path.join(CLONES, project.get("folder") or "", path.replace("/", os.sep))
    if project.get("folder") and os.path.isfile(local):
        with io.open(local, encoding="utf-8", errors="replace") as fh:
            return fh.read().splitlines(), "local"
    if offline:
        return None, "no local clone"
    url = "https://raw.githubusercontent.com/%s/%s/%s" % (project["name"], project["commit"], path)
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "survey check"})
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read().decode("utf-8", "replace").splitlines(), "remote"
    except Exception as exc:
        return None, "cannot fetch %s: %s" % (url, exc)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    problems = []
    for path in (DATA, REPORT):
        if not os.path.isfile(path):
            print("SURVEY FAIL: %s does not exist" % os.path.relpath(path, ROOT))
            return 1
    with io.open(DATA, encoding="utf-8") as fh:
        data = json.load(fh)
    with io.open(REPORT, encoding="utf-8") as fh:
        report = fh.read()
    projects = dict((p["name"], p) for p in data["projects"])
    for project in data["projects"]:
        missing = [key for key in FACTS if project.get(key) in (None, "")]
        if missing:
            problems.append("%s: no measured %s" % (project["name"], ", ".join(missing)))
        if project.get("depth") not in ("read", "skimmed", "measured"):
            problems.append("%s: depth must be read, skimmed or measured" % project["name"])
        if project.get("depth") == "read" and not project.get("commit"):
            problems.append("%s: read at source level but no commit recorded" % project["name"])
        if project["name"] not in report:
            problems.append("%s is not named in the report" % project["name"])
    checked = {"local": 0, "remote": 0}
    unchecked = []
    for lesson in data["lessons"]:
        if lesson.get("verdict") not in ("adopted", "already there", "not adopted", "later"):
            problems.append("%s: verdict must be adopted, already there, not adopted or later" % lesson["id"])
        if lesson["id"] not in report:
            problems.append("%s is not in the report" % lesson["id"])
        project = projects.get(lesson["project"])
        if project is None:
            problems.append("%s cites a project that is not in the list: %s" % (lesson["id"], lesson["project"]))
            continue
        if project.get("depth") != "read":
            problems.append("%s cites %s, which is not marked as read" % (lesson["id"], project["name"]))
        lines, where = read_source(project, lesson["file"], args.offline)
        if lines is None:
            unchecked.append("%s (%s)" % (lesson["id"], where))
            continue
        first, last = lesson["lines"]
        window = "\n".join(lines[max(0, first - 3):last + 2])
        if lesson["phrase"] not in window:
            problems.append("%s: the phrase is not in %s lines %d-%d of %s at %s" % (
                lesson["id"], lesson["file"], first, last, project["name"], (project.get("commit") or "")[:10]))
        else:
            checked[where] += 1
    if problems:
        print("SURVEY FAIL: %d problem(s)" % len(problems))
        for line in problems:
            print("  - " + line)
        return 1
    if unchecked and not checked["local"] and not checked["remote"]:
        print("SURVEY FAIL: no citation could be opened: %s" % ", ".join(unchecked[:6]))
        return 1
    depth = [p.get("depth") for p in data["projects"]]
    print("SURVEY OK: %d projects measured on %s (%d read at source level, %d skimmed, %d measured only); "
          "%d lessons, %d citations found in the cited lines (%d in local clones, %d fetched)%s" % (
              len(depth), data["measured_on"], depth.count("read"), depth.count("skimmed"), depth.count("measured"),
              len(data["lessons"]), checked["local"] + checked["remote"], checked["local"], checked["remote"],
              ("; not checked: " + ", ".join(unchecked)) if unchecked else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
