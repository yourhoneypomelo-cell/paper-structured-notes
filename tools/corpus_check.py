#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Measure the index against expectation files that other people wrote for real papers.

DeepPaperNote (https://github.com/917Dhj/DeepPaperNote, MIT) keeps one expectation file per paper of its
regression corpus: the title, every figure and table label, and the first and last words of some
captions. They were written by its maintainers for their own parser, so for this Skill they are a
ground truth nobody here could bend. This tool runs `prepare` on the same papers and counts what agrees.

    git clone --depth 1 https://github.com/917Dhj/DeepPaperNote
    python tools/corpus_check.py --expectations DeepPaperNote/evals/expectations --papers papers/ --fetch
    python tools/corpus_check.py --expectations ... --papers papers/ --backend pdftotext

Only the papers whose source is an arXiv identifier can be fetched (`--fetch`); the others are used
when their PDF is already in the papers folder under the name of the expectation file. Nothing is
stored in this repository: the expectation files and the papers stay where you put them.

It is a measurement, not a gate: it prints the counts and every disagreement, and exits 0.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(ROOT, "submission", "scripts", "anchornote.py")


def fetch(arxiv, target):
    request = urllib.request.Request("https://arxiv.org/pdf/%s" % arxiv,
                                     headers={"User-Agent": "anchornote corpus check"})
    with urllib.request.urlopen(request, timeout=180) as response:
        data = response.read()
    if not data.startswith(b"%PDF"):
        raise RuntimeError("arXiv did not return a PDF for %s" % arxiv)
    with open(target, "wb") as fh:
        fh.write(data)
    time.sleep(3)  # be polite to arXiv


def index_of(pdf, backend=None):
    folder = tempfile.mkdtemp(prefix="corpus-")
    try:
        os.makedirs(os.path.join(folder, "input", "materials"))
        shutil.copyfile(pdf, os.path.join(folder, "input", "materials", "paper.pdf"))
        with open(os.path.join(folder, "input", "case.json"), "w", encoding="utf-8") as fh:
            json.dump({"case_id": "corpus", "output_contract": ["summary"]}, fh)
        with open(os.path.join(folder, "input", "task.md"), "w", encoding="utf-8") as fh:
            fh.write("Summarize the paper.\n")
        cmd = [sys.executable, CLI, "prepare", "--input", os.path.join(folder, "input"),
               "--work", os.path.join(folder, "work"), "--out", os.path.join(folder, "out")]
        if backend:
            cmd += ["--backend", backend]
        started = time.time()
        subprocess.run(cmd, capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        seconds = time.time() - started
        path = os.path.join(folder, "work", "an", "index.json")
        if not os.path.isfile(path):
            return None, seconds
        with io.open(path, encoding="utf-8") as fh:
            return json.load(fh), seconds
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def squeeze(text):
    return re.sub(r"\s+", " ", text or "").strip()


def norm_label(label):
    """'Fig 1' and 'Fig. 1' of the expectation files are 'Figure 1' in the index."""
    return re.sub(r"^Fig\.?\s*(?=[A-Z]?\d)", "Figure ", squeeze(label))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--expectations", required=True, help="folder with the expectation files (*.json)")
    parser.add_argument("--papers", required=True, help="folder with the PDFs, named like the expectation files")
    parser.add_argument("--fetch", action="store_true", help="download missing papers that come from arXiv")
    parser.add_argument("--backend", help="pymupdf, pdftotext, pdfplumber, pdfminer or pypdf (default: the first installed)")
    parser.add_argument("--json", help="write the results to this file")
    args = parser.parse_args()
    os.makedirs(args.papers, exist_ok=True)
    totals = {"papers": 0, "titles": 0, "labels": 0, "found": 0, "extra": 0, "captions": 0, "starts": 0, "ends": 0}
    results = []
    for path in sorted(glob.glob(os.path.join(args.expectations, "*.json"))):
        with io.open(path, encoding="utf-8") as fh:
            expect = json.load(fh)
        name = os.path.basename(path)[:-5]
        pdf = os.path.join(args.papers, name + ".pdf")
        source = re.match(r"arXiv:(\d{4}\.\d{4,5}(?:v\d+)?)", expect.get("source") or "")
        if not os.path.isfile(pdf):
            if not (args.fetch and source):
                continue
            try:
                fetch(source.group(1), pdf)
            except Exception as exc:
                print("%-28s not fetched: %s" % (name, exc))
                continue
        with open(pdf, "rb") as fh:
            same = hashlib.sha256(fh.read()).hexdigest() == expect.get("sha256")
        index, seconds = index_of(pdf, args.backend)
        if index is None:
            print("%-28s no index" % name)
            results.append({"name": name, "error": "no index"})
            continue
        doc = index["documents"][0]
        ours = {}
        for block in index["blocks"]:
            if block["type"] == "caption" and block.get("label"):
                ours.setdefault(norm_label(block["label"]), block)
        want = [norm_label(label) for label in expect.get("labels") or []]
        missing = [label for label in want if label not in ours]
        kinds = set(label.split(" ")[0] for label in want)
        extra = [label for label in ours if label not in want and label.split(" ")[0] in kinds
                 and not label.startswith("Appendix")]
        notes = []
        starts_ok = ends_ok = 0
        for label, ends in (expect.get("captions") or {}).items():
            block = ours.get(norm_label(label))
            if block is None:
                notes.append("%s: not found" % label)
                continue
            text = squeeze(block["text"])
            body = re.sub(r"^(?:Figure|Fig\.?|Table|Algorithm)\s*[A-Z]?\d+[.:|]?\s*", "", text)
            start = body.startswith(squeeze(ends["starts"]))
            end = text.endswith(squeeze(ends["ends"]))
            starts_ok += start
            ends_ok += end
            if not (start and end):
                notes.append("%s p.%s start=%s end=%s: %r ... %r" % (label, block["page"], start, end, text[:60], text[-50:]))
        title_ok = squeeze(doc.get("title") or "").lower() == squeeze(expect.get("title")).lower()
        if not expect.get("readable", True):
            # a paper whose text layer cannot be read: what counts is that it is reported, not what it holds
            notes.append("expected unreadable; parse=%s (%s)" % (doc["diag"].get("state"), doc["diag"].get("reason")))
        totals["papers"] += 1
        totals["titles"] += title_ok
        totals["labels"] += len(want)
        totals["found"] += len(want) - len(missing)
        totals["extra"] += len(extra)
        totals["captions"] += len(expect.get("captions") or {})
        totals["starts"] += starts_ok
        totals["ends"] += ends_ok
        print("%-28s same file %-5s %3s pages %5.1fs  title %-5s labels %2d/%2d  not expected %d  captions %d/%d start, %d/%d end" % (
            name, same, doc.get("pages"), seconds, title_ok, len(want) - len(missing), len(want), len(extra),
            starts_ok, len(expect.get("captions") or {}), ends_ok, len(expect.get("captions") or {})))
        if not title_ok:
            print("      title here: %r | expected: %r" % (doc.get("title"), expect.get("title")))
        if missing:
            print("      labels not found: %s" % missing)
        if extra:
            print("      labels not expected: %s" % extra[:12])
        for note in notes:
            print("      " + note)
        results.append({"name": name, "source": expect.get("source"), "same_file": same, "pages": doc.get("pages"),
                        "seconds": round(seconds, 1), "extractor": doc.get("extractor"), "title_ok": bool(title_ok),
                        "labels": len(want), "missing": missing, "extra": extra,
                        "captions": len(expect.get("captions") or {}), "starts_ok": starts_ok, "ends_ok": ends_ok,
                        "notes": notes})
    print("CORPUS: %(papers)d papers | titles %(titles)d | labels %(found)d of %(labels)d | not expected %(extra)d | "
          "captions %(starts)d of %(captions)d start, %(ends)d of %(captions)d end" % totals)
    if args.json:
        with io.open(args.json, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps({"totals": totals, "results": results}, ensure_ascii=False, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
