#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download the papers of the bench cases from arXiv and check them against bench/papers.json.

The repository holds the cases (case.json, task.md) and not the papers. Each paper is fetched by its
arXiv identifier, with its version, into the path its case expects, and its SHA-256 is compared with
the recorded one. A file that is already there and has the right hash is not downloaded again.

    python bench/fetch_papers.py            fetch what is missing
    python bench/fetch_papers.py --check    only say what is there
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="download nothing, report the state of each paper")
    args = parser.parse_args()
    with open(os.path.join(HERE, "papers.json"), "r", encoding="utf-8") as fh:
        papers = json.load(fh)["papers"]
    bad = 0
    for paper in papers:
        target = os.path.join(HERE, paper["path"].replace("/", os.sep))
        if os.path.isfile(target) and sha256(target) == paper["sha256"]:
            print("ok       %-12s %s" % (paper["case"], paper["path"]))
            continue
        if args.check:
            print("%-8s %-12s %s" % ("differs" if os.path.isfile(target) else "missing", paper["case"], paper["path"]))
            bad += 1
            continue
        url = "https://arxiv.org/pdf/%s" % paper["arxiv"]
        print("fetching %-12s %s" % (paper["case"], url))
        request = urllib.request.Request(url, headers={"User-Agent": "anchornote-bench (paper fetch for a benchmark)"})
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with urllib.request.urlopen(request, timeout=120) as response, open(target, "wb") as out:
            out.write(response.read())
        found = sha256(target)
        if found != paper["sha256"]:
            # arXiv can regenerate a PDF; the text is the same, the bytes are not
            print("  note: SHA-256 is %s, recorded %s; the case still runs, compare results with care" % (
                found, paper["sha256"]))
        time.sleep(3)  # be polite to arXiv
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
