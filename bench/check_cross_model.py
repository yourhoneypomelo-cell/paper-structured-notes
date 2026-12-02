#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Does the Skill help every model it is tried with (R15)? Prints CROSS MODEL OK or CROSS MODEL FAIL.

    python bench/check_cross_model.py --collect      # gather .tmp/runs and .tmp/judge into the ledger
    python bench/check_cross_model.py                # judge the ledger

The ledger, docs/reports/cross-model/ledger.json, holds one row per harness run (model, case, condition,
the SHA-256 of the Skill folder it used, time, requests, the score of bench/score_run.py) and the blind
judgements of bench/judge_pair.py. For each model in MODELS the check asks:

1. runs of the current Skill (the hash of submission/ now) exist, and each delivered a result inside
   900 seconds and 64 requests;
2. on each case, the mean program score of those runs is at least that of the base runs;
3. a blind judgement of a current Skill run against a base run exists, and the Skill run's mean is at least
   the base run's;
4. on each case, the mean program score is not lower than that of an earlier Skill version by more than
   TOLERANCE points.
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bench"))
from run_case import BUDGET_REQUESTS, BUDGET_SECONDS, folder_hash  # noqa: E402
from score_run import score  # noqa: E402

LEDGER = os.path.join(ROOT, "docs", "reports", "cross-model", "ledger.json")
MODELS = ("qwen3.8-27b", "deepseek-v4.1-flash",                                   # R15, Bohrium gateway
          "z-ai/glm-5.3-flash", "inclusionai/ling-3.1-flash", "gpt-6-luna")          # R16, commandcode
TOLERANCE = 2.0
# a run that ended on the provider's side (quota, credits, local memory) is a service failure, not a result
SERVICE_FAILURE = re.compile(r"plan_exhausted|insufficient credits|Allocation error : not enough memory|"
                             r"ECONNREFUSED|PI_AI_ERROR: 5\d\d", re.I)


def skill_hash(folder):
    """Hash of a Skill folder as bench/run_case.py copies it (no __pycache__, no .pyc)."""
    import shutil
    import tempfile
    work = tempfile.mkdtemp(prefix="skill-hash-")
    try:
        target = os.path.join(work, "weekly-skill")
        shutil.copytree(folder, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        return folder_hash(target)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def collect(runs_dir, judge_dir):
    ledger = {"runs": [], "judgements": []}
    if os.path.isfile(LEDGER):
        with io.open(LEDGER, encoding="utf-8") as handle:
            ledger = json.load(handle)
    known = dict((row["name"], row) for row in ledger["runs"])
    for path in sorted(glob.glob(os.path.join(runs_dir, "*", "run.json"))):
        run_dir = os.path.dirname(path)
        with io.open(path, encoding="utf-8") as handle:
            run = json.load(handle)
        if run.get("model") not in MODELS:
            continue
        name = os.path.basename(run_dir)
        stderr = os.path.join(run_dir, "stderr.txt")
        if os.path.isfile(stderr):
            with io.open(stderr, encoding="utf-8", errors="replace") as handle:
                tail = handle.read()[-4000:]
            if SERVICE_FAILURE.search(tail):
                # the statement: 'actual service failures are paused separately'; such a run says nothing of the Skill
                ledger.setdefault("service_failures", [])
                if name not in ledger["service_failures"]:
                    ledger["service_failures"].append(name)
                known.pop(name, None)
                continue
        sha = None
        if run.get("condition") == "skill":
            sha = folder_hash(os.path.join(run_dir, "skills", "weekly-skill"))   # the copy the run used
        scored = score(run_dir)
        known[name] = {"name": name, "case": run.get("case"), "model": run.get("model"),
                       "condition": run.get("condition"), "skill_sha256": sha if run.get("condition") == "skill" else None,
                       "started": run.get("started"), "wall_seconds": run.get("wall_seconds"),
                       "model_requests": run.get("model_requests"), "final_reason": run.get("final_reason"),
                       "result": scored.get("result"), "program_score": scored.get("total"),
                       "program_detail": dict((k, scored.get(k)) for k in ("contract", "numbers", "sections", "locators", "limits"))}
    ledger["runs"] = sorted(known.values(), key=lambda row: (row["case"] or "", row["model"], row["condition"], row["name"]))
    judged = dict(((tuple(j["runs"])), j) for j in ledger["judgements"])
    for path in sorted(glob.glob(os.path.join(judge_dir, "*.json"))):
        with io.open(path, encoding="utf-8") as handle:
            record = json.load(handle)
        if len(record.get("runs") or []) == 2 and record.get("judgements"):
            judged[tuple(record["runs"])] = {"runs": record["runs"], "mean": record.get("mean"),
                                             "preferred_count": record.get("preferred_count"),
                                             "judges": sorted(set(j["judge"] for j in record["judgements"])),
                                             "count": len(record["judgements"]), "file": os.path.relpath(path, ROOT).replace("\\", "/")}
    ledger["judgements"] = list(judged.values())
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with io.open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(ledger, handle, ensure_ascii=False, indent=2)
    print("ledger: %d runs, %d judgements -> %s" % (len(ledger["runs"]), len(ledger["judgements"]), os.path.relpath(LEDGER, ROOT)))


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def check():
    if not os.path.isfile(LEDGER):
        print("CROSS MODEL FAIL: no ledger; run with --collect first")
        return 1
    with io.open(LEDGER, encoding="utf-8") as handle:
        ledger = json.load(handle)
    current = skill_hash(os.path.join(ROOT, "submission"))
    by_name = dict((row["name"], row) for row in ledger["runs"])
    problems = []
    print("current Skill %s" % current[:12])
    for model in MODELS:
        rows = [row for row in ledger["runs"] if row["model"] == model]
        now = [row for row in rows if row["condition"] == "skill" and row["skill_sha256"] == current]
        base = [row for row in rows if row["condition"] == "base"]
        if not now:
            problems.append("%s: no run of the current Skill" % model)
            continue
        for row in now:
            if not row["result"] or (row["wall_seconds"] or 0) > BUDGET_SECONDS or (row["model_requests"] or 0) > BUDGET_REQUESTS:
                problems.append("%s: %s did not deliver inside the budget" % (model, row["name"]))
        for case in sorted(set(row["case"] for row in now)):
            s = mean(row["program_score"] for row in now if row["case"] == case)
            b = mean(row["program_score"] for row in base if row["case"] == case)
            old = mean(row["program_score"] for row in rows
                       if row["case"] == case and row["condition"] == "skill" and row["skill_sha256"] not in (None, current))
            print("  %-20s %-10s skill %5.1f (n=%d)  base %s (n=%d)  earlier Skill %s" % (
                model, case, s, sum(1 for r in now if r["case"] == case),
                "%5.1f" % b if b is not None else "  -  ", sum(1 for r in base if r["case"] == case),
                "%5.1f" % old if old is not None else "-"))
            if b is None:
                problems.append("%s/%s: no base run" % (model, case))
            elif s < b:
                problems.append("%s/%s: program score of the Skill %.1f below the base %.1f" % (model, case, s, b))
            if old is not None and s < old - TOLERANCE:
                problems.append("%s/%s: program score %.1f below the earlier Skill version %.1f" % (model, case, s, old))
        judged = []
        for record in ledger["judgements"]:
            first, second = (by_name.get(name) for name in record["runs"])
            if not first or not second or first["model"] != model and second["model"] != model:
                continue
            pair = dict((row["condition"], row) for row in (first, second))
            if set(pair) != {"skill", "base"} or pair["skill"]["skill_sha256"] != current or pair["skill"]["model"] != model:
                continue
            means = record.get("mean") or {}
            judged.append((pair["skill"]["name"], means.get(pair["skill"]["name"]), pair["base"]["name"], means.get(pair["base"]["name"])))
        if not judged:
            problems.append("%s: no blind judgement of a current Skill run against a base run" % model)
        for skill_name, s, base_name, b in judged:
            print("  %-20s judged %s %.2f vs %s %.2f (of 50)" % (model, skill_name, s or 0, base_name, b or 0))
            if s is None or b is None or s < b:
                problems.append("%s: judges put %s below %s" % (model, skill_name, base_name))
    if problems:
        print("CROSS MODEL FAIL")
        for line in problems:
            print("  - " + line)
        return 1
    print("CROSS MODEL OK")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--collect", action="store_true", help="gather run folders and judgements into the ledger")
    parser.add_argument("--runs", default=os.path.join(ROOT, ".tmp", "runs"))
    parser.add_argument("--judge", default=os.path.join(ROOT, ".tmp", "judge"))
    args = parser.parse_args()
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if args.collect:
        collect(args.runs, args.judge)
        return 0
    return check()


if __name__ == "__main__":
    sys.exit(main())
