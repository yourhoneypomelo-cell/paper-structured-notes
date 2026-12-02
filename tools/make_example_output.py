#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regenerate the sample output of the bundled example.

Runs the real commands (prepare, show, check, finalize) on submission/examples/minimal with its example
draft and writes the result as submission/examples/minimal/result.example.json and notes.example.md.
The sample is marked as an example: a notice is added, machine paths are replaced by the contract paths
and the timestamp is fixed, so the file does not change from run to run.

    python tools/make_example_output.py           # write the files
    python tools/make_example_output.py --check   # exit 1 if the files on disk are out of date
"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
from collections import OrderedDict
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(ROOT, "submission", "examples", "minimal")
# set before the import: Python writes a module's cache file before the module's own first line runs
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "submission", "scripts"))

import anchornote  # noqa: E402
from an_common import dumps_pretty  # noqa: E402

NOTICE = (u"示意输出：由自带示例输入（examples/minimal/input，虚构短文）和示例草稿（draft.example.json）实际运行生成，"
          u"仅用于说明输出结构，不是任何正式评测案例的结果。")


def build():
    root = tempfile.mkdtemp(prefix="anchornote_example_")
    try:
        work = os.path.join(root, "work")
        out = os.path.join(root, "output")
        sink = io.StringIO()
        with redirect_stdout(sink):
            anchornote.main(["prepare", "--input", os.path.join(EXAMPLE, "input"), "--work", work, "--out", out])
            anchornote.main(["show", "--work", work])
            shutil.copyfile(os.path.join(EXAMPLE, "draft.example.json"), os.path.join(work, "an", "draft.json"))
            code = anchornote.main(["check", "--work", work])
            anchornote.main(["finalize", "--work", work])
        if code != 0:
            raise SystemExit("the example draft does not pass check:\n" + sink.getvalue()[-2000:])
        with open(os.path.join(out, "result.json"), "r", encoding="utf-8") as fh:
            result = json.load(fh, object_pairs_hook=OrderedDict)
        with open(os.path.join(out, "notes.md"), "r", encoding="utf-8") as fh:
            notes = fh.read()
    finally:
        shutil.rmtree(root, ignore_errors=True)
    sample = OrderedDict([("_example_notice", NOTICE)])
    sample.update(result)
    report = sample.get("skill_report")     # (1.5.3 keeps it in verification_report.json, unless a contract asks)
    if isinstance(report, dict):
        report["paths"] = OrderedDict([("input", "/input"), ("work", "/app/work"), ("an", "/app/work/an"),
                                       ("output", "/app/output")])
        report["environment"] = OrderedDict([("python", "3.x"), ("platform", "linux"), ("extractors_used", [
            "markdown reader (standard library)"])])
        report["timing"]["generated_at"] = "2026-11-30T00:00:00+0800"
        report["timing"]["script_seconds"] = 0.5
        # (times differ from run to run: the sample carries fixed ones, as its notice says it is a sample)
        if "wall_seconds" in report["timing"]:
            report["timing"]["wall_seconds"] = 1
    detail = sample.get("status_detail") if isinstance(sample.get("status_detail"), dict) else sample.get("status")
    if isinstance(detail, dict) and isinstance(detail.get("effort"), dict):
        detail["effort"]["wall_seconds"] = 1
    notes = u"> " + NOTICE + u"\n\n" + notes
    return dumps_pretty(sample) + "\n", notes


def main():
    result_text, notes_text = build()
    targets = [(os.path.join(EXAMPLE, "result.example.json"), result_text),
               (os.path.join(EXAMPLE, "notes.example.md"), notes_text)]
    if "--check" in sys.argv:
        stale = []
        for path, text in targets:
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    if fh.read() != text:
                        stale.append(os.path.basename(path))
            except OSError:
                stale.append(os.path.basename(path))
        if stale:
            print("EXAMPLE OUTPUT STALE: %s; run python tools/make_example_output.py" % ", ".join(stale))
            return 1
        print("EXAMPLE OUTPUT OK")
        return 0
    for path, text in targets:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print("written %s (%d bytes)" % (os.path.relpath(path, ROOT), len(text.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
