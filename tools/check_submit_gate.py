#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate before a submission (R18): an attempt is made only when every check here passes.

    python tools/check_submit_gate.py --trace PATH

Checks, in order: the Skill's resource limits (at most 50 UTF-8 text files, 500 KB each, 2 MB in all, no links,
SKILL.md on top with name and description); tests/test_submission.py; the public link (tools/check_github_url.py);
result.json of the three bench cases after a guided run with the program's choice (case_id, every contract field,
a status word, no local path); the trace against the CLI's own trace checks (playground trace convert); and a
dry-run bundle (outputs/SKILL.md, no gateway key, no cache files).

Prints "GATE OK" and exits 0 when all pass; otherwise "GATE BLOCKED" with each failed check, and exits 1.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBMISSION = os.path.join(ROOT, "submission")
CASES = ("mace", "zh-novelty", "zh-review")
CHALLENGE = "product-arena-06-6d8cf72b"
STATES = set(["success", "partial", "cannot_determine", "refused", "failed"])
LOCAL_PATH = re.compile(r"[A-Za-z]:\\\\|[A-Za-z]:/|/Users/|/home/|AppData")


def check_resources():
    problems, files, total = [], 0, 0
    for folder, dirs, names in os.walk(SUBMISSION):
        for name in dirs:
            if name == "__pycache__" or os.path.islink(os.path.join(folder, name)):
                problems.append("folder not allowed: %s" % os.path.relpath(os.path.join(folder, name), ROOT))
        for name in names:
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, ROOT)
            if os.path.islink(path):
                problems.append("link: %s" % rel)
                continue
            size = os.path.getsize(path)
            files += 1
            total += size
            if size > 500 * 1024:
                problems.append("over 500 KB: %s (%d bytes)" % (rel, size))
            try:
                io.open(path, encoding="utf-8").read()
            except UnicodeDecodeError:
                problems.append("not UTF-8 text: %s" % rel)
    if files > 50:
        problems.append("%d files (at most 50)" % files)
    if total > 2 * 1024 * 1024:
        problems.append("%d bytes in all (at most 2 MB)" % total)
    skill = os.path.join(SUBMISSION, "SKILL.md")
    if not os.path.isfile(skill):
        problems.append("no SKILL.md at the top of submission/")
    else:
        head = io.open(skill, encoding="utf-8").read().split("---")
        front = head[1] if len(head) > 2 else ""
        if not re.search(r"^name:\s*\S+", front, re.M) or not re.search(r"^description:\s*\S+", front, re.M):
            problems.append("SKILL.md front matter lacks name or description")
    return problems, "%d files, %d bytes" % (files, total)


def check_command(args, expect):
    done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = (done.stdout or "") + (done.stderr or "")
    if done.returncode != 0 or expect not in text:
        return ["%s: exit %s; %s" % (" ".join(args[1:3]), done.returncode, text.strip().splitlines()[-1:] or "")]
    return []


def check_results():
    sys.path.insert(0, os.path.join(SUBMISSION, "scripts"))
    sys.dont_write_bytecode = True
    import anchornote
    from an_case import load_case
    os.environ["ANCHORNOTE_HANDIN"] = "stdin"
    anchornote._stdin_text = lambda wait=1.5: u""
    problems = []
    for name in CASES:
        root = tempfile.mkdtemp(prefix="gate_")
        try:
            inp = os.path.join(root, "input")
            shutil.copytree(os.path.join(ROOT, "bench", "cases", name, "input"), inp)
            work, out = os.path.join(root, "work"), os.path.join(root, "output")
            sink = io.StringIO()
            with redirect_stdout(sink):
                anchornote.main(["prepare", "--input", inp, "--work", work, "--out", out])
                for _ in range(30):
                    text = sink.getvalue()
                    anchornote.main(["step", "--skip", "--work", work])
                    if sink.getvalue().count(u"===== ") == text.count(u"===== "):
                        break
                code = anchornote.main(["finalize", "--work", work])
            path = os.path.join(out, "result.json")
            raw = io.open(path, encoding="utf-8").read()
            result = json.loads(raw)
            case = load_case(inp)
            if code != 0:
                problems.append("%s: finalize exit %s" % (name, code))
            if result.get("case_id") != case["case_id"]:
                problems.append("%s: case_id %r, case.json %r" % (name, result.get("case_id"), case["case_id"]))
            absent = [spec["name"] for spec in case["contract"]["fields"] if spec["name"] not in result]
            if absent:
                problems.append("%s: contract fields absent: %s" % (name, ", ".join(absent)))
            state = result.get("status")
            word = state.get("state") if isinstance(state, dict) else state
            if word not in STATES and not (case["contract"]["fields"] and isinstance(state, (str, dict))):
                problems.append("%s: status %r" % (name, state))
            if LOCAL_PATH.search(raw):
                problems.append("%s: result.json names a local path" % name)
        except Exception as exc:  # a crash is a failed check, not a crashed gate
            problems.append("%s: %s" % (name, exc))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return problems


def gateway_keys():
    try:
        import winreg
    except ImportError:
        return [(name, os.environ[name]) for name in ("BOHRIUM_MODEL_KEY", "BOHRIUM_MODEL_KEY_2", "COMMANDCODE_API_KEY",
                                                      "LOCAL_AGENT_KEY") if os.environ.get(name)]
    keys = []
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
        for name in ("BOHRIUM_MODEL_KEY", "BOHRIUM_MODEL_KEY_2", "COMMANDCODE_API_KEY", "LOCAL_AGENT_KEY"):
            try:
                keys.append((name, winreg.QueryValueEx(reg, name)[0]))
            except OSError:
                pass
    return [(n, v) for n, v in keys if v and len(v) >= 12]


def playground(*args):
    exe = shutil.which("playground") or shutil.which("playground.cmd")
    if not exe:
        return None, "playground CLI not found"
    done = subprocess.run([exe] + list(args), cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode, (done.stdout or "") + (done.stderr or "")


# The two checks a trace without token and cost data cannot pass. The user accepted that risk for the Cursor
# session trace (D67, Q13); with --accept-trace-risk they are reported, not blocking.
RESOURCE_SIGNALS = ("cost_floor", "zero_resource_signals")


def check_trace(trace, accept_risk=False):
    problems, accepted = [], []
    for name, value in gateway_keys():
        if value in io.open(trace, encoding="utf-8", errors="replace").read():
            problems.append("the trace holds %s" % name)
    out = os.path.join(tempfile.mkdtemp(prefix="gate_trace_"), "converted.jsonl")
    code, text = playground("trace", "convert", "--trace", trace, "--out", out)
    found = text.find("{")
    try:
        validation = json.loads(text[found:]).get("validation") or {}
    except ValueError:
        return problems + ["trace convert gave no report: %s" % text.strip()[:200]], accepted
    for failure in validation.get("failures") or []:
        if accept_risk and failure.split(":")[0] in RESOURCE_SIGNALS:
            accepted.append("trace check: %s" % failure)
        else:
            problems.append("trace check: %s" % failure)
    return problems, accepted


def check_bundle(trace):
    out = os.path.join(tempfile.mkdtemp(prefix="gate_bundle_"), "bundle.zip")
    code, text = playground("submit", "--challenge-id", CHALLENGE, "--outputs", "submission", "--trace", trace,
                            "--no-auto-skills", "--bundle-out", out, "--dry-run")
    if code != 0 or not os.path.isfile(out):
        return ["dry run failed: %s" % text.strip()[-300:]]
    problems = []
    archive = zipfile.ZipFile(out)
    names = archive.namelist()
    if "outputs/SKILL.md" not in names:
        problems.append("bundle without outputs/SKILL.md")
    if [n for n in names if "__pycache__" in n or n.endswith(".pyc")]:
        problems.append("bundle holds cache files")
    keys = gateway_keys()
    for name in names:
        data = archive.read(name)
        for key_name, value in keys:
            if value.encode("utf-8") in data:
                problems.append("bundle file %s holds %s" % (name, key_name))
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trace", help="the trajectory file the submission would carry")
    parser.add_argument("--accept-trace-risk", action="store_true",
                        help="report, not block, the trace's missing token and cost signals (only on the user's word: D67)")
    args = parser.parse_args()
    accepted = []
    failed = []
    problems, size = check_resources()
    failed += ["resources: " + p for p in problems]
    print("resources: %s%s" % (size, "" if not problems else " (%d problems)" % len(problems)))
    failed += ["tests: " + p for p in check_command([sys.executable, "-m", "pytest", "tests/test_submission.py", "-q"],
                                                    "passed")]
    failed += ["public link: " + p for p in check_command([sys.executable, "tools/check_github_url.py"], "PUBLIC OK")]
    failed += ["results: " + p for p in check_results()]
    if not args.trace:
        failed.append("trace: no --trace given")
    else:
        problems, accepted = check_trace(args.trace, args.accept_trace_risk)
        failed += ["trace: " + p for p in problems]
        failed += ["bundle: " + p for p in check_bundle(args.trace)]
    for line in accepted:
        print("  accepted risk (D67): " + line)
    if failed:
        print("GATE BLOCKED: %d checks failed" % len(failed))
        for line in failed:
            print("  - " + line)
        return 1
    print("GATE OK: resources, tests, public link, results of %d cases, trace and bundle%s"
          % (len(CASES), " (trace resource signals accepted as a risk)" if accepted else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
