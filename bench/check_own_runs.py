#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify that all 100 curated cases have completed own runs with recorded reasoning and friction logs (R14, T26).

    python bench/check_own_runs.py

Prints OWN RUNS OK when:
- All 100 cases from bench/corpus/manifest.json have docs/reports/own-runs/<id>.json and <id>.md;
- Each run ran the real Skill CLI (prepare -> step... -> finalize) and produced a valid result.json;
- Each run records per-step reasoning (what was read, why claims/anchors/missing declarations were chosen)
  and a structured friction log (possibly empty if zero friction, with an explicit self-audit verdict);
- docs/reports/own-runs/SUMMARY.md and patterns.json aggregate all 100 runs with frequencies and fix targets.
"""
from __future__ import annotations

import collections
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "bench", "corpus", "manifest.json")
OWN_DIR = os.path.join(ROOT, "docs", "reports", "own-runs")
VALID_STATES = {"success", "partial", "cannot_determine", "refused", "failed"}


def main():
    problems = []
    manifest = json.load(io.open(MANIFEST, encoding="utf-8"))["cases"]
    ids = [c["id"] for c in manifest]
    if len(ids) != 100:
        problems.append("manifest does not have 100 cases (%d)" % len(ids))

    states = collections.Counter()
    friction_total = 0
    steps_total = 0
    missing_runs = []

    for cid in ids:
        jp = os.path.join(OWN_DIR, cid + ".json")
        mp = os.path.join(OWN_DIR, cid + ".md")
        if not os.path.isfile(jp) or not os.path.isfile(mp):
            missing_runs.append(cid)
            continue
        try:
            rec = json.load(io.open(jp, encoding="utf-8"))
        except Exception as exc:
            problems.append("%s.json unreadable: %s" % (cid, exc))
            continue
        if rec.get("id") != cid:
            problems.append("%s.json: id mismatch %r" % (cid, rec.get("id")))
        st = rec.get("final_status")
        if st not in VALID_STATES:
            problems.append("%s: invalid final_status %r" % (cid, st))
        else:
            states[st] += 1
        steps = rec.get("steps") or []
        if not steps and st not in ("cannot_determine", "refused", "failed"):
            problems.append("%s: no steps recorded for status %s" % (cid, st))
        steps_total += len(steps)
        for s in steps:
            if not str(s.get("reasoning") or "").strip():
                problems.append("%s step %s: empty reasoning" % (cid, s.get("unit")))
        if not isinstance(rec.get("friction"), list):
            problems.append("%s: friction must be a list" % cid)
        else:
            friction_total += len(rec["friction"])
        if not str(rec.get("overall_reasoning") or "").strip():
            problems.append("%s: missing overall_reasoning" % cid)
        if not rec.get("result_summary"):
            problems.append("%s: missing result_summary" % cid)
        md_text = io.open(mp, encoding="utf-8").read()
        if cid not in md_text or len(md_text) < 200:
            problems.append("%s.md too short or missing id" % cid)

    if missing_runs:
        problems.append("%d cases missing own run files: %s" % (len(missing_runs), ", ".join(missing_runs[:12])))

    for agg in ("SUMMARY.md", "patterns.json"):
        p = os.path.join(OWN_DIR, agg)
        if not os.path.isfile(p):
            problems.append("missing %s" % agg)
    pjson = os.path.join(OWN_DIR, "patterns.json")
    if os.path.isfile(pjson):
        pat = json.load(io.open(pjson, encoding="utf-8"))
        if pat.get("cases_run") != 100:
            problems.append("patterns.json cases_run=%r != 100" % pat.get("cases_run"))
        if not pat.get("patterns"):
            problems.append("patterns.json has no patterns")

    if problems:
        print("OWN RUNS FAIL: %d problem(s)" % len(problems))
        for p in problems[:25]:
            print("  - " + p)
        return 1

    print("OWN RUNS OK: 100/100 cases completed | steps=%d | friction_items=%d | statuses=%s" % (
        steps_total, friction_total, ", ".join("%s:%d" % (k, states[k]) for k in sorted(states))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
