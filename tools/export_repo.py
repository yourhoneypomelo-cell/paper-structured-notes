#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write the public repository of the Skill into a folder.

What goes in: the Skill as submitted (submission/), the tests, the tools, the bench scripts and cases
without their papers, the record of the trial runs, the review against page images, the survey of
open-source projects with its data file, and the root files kept under public/.
What stays out: the workspace state, chats, scratch files, downloaded papers and run folders.

A file is refused, and nothing is written, when it holds the name of this machine's user, the path of
this workspace or of the home folder, or a string that looks like a key or a token. A file that is
not UTF-8 text is refused as well: the repository holds text only.

    python tools/export_repo.py --out DIR      write the repository files into DIR (DIR/.git is kept)
    python tools/export_repo.py --list         print what would be written
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (folder in the workspace, folder in the repository, file name patterns that are taken)
TREES = [
    ("submission", "submission", (".md", ".py", ".json", ".txt")),
    ("tests", "tests", (".py",)),
    ("tools", "tools", (".py", ".json")),
    ("bench", "bench", (".py", ".md", ".json")),
    ("public", "", ("",)),   # the root files of the repository: every file under public/
]
FILES = [("pytest.ini", "pytest.ini"), ("docs/reports/blind-runs.md", "docs/reports/blind-runs.md"),
         ("docs/reports/multimodal-review.md", "docs/reports/multimodal-review.md"),
         ("docs/reports/oss-survey.md", "docs/reports/oss-survey.md"),
         ("docs/reports/oss-survey.json", "docs/reports/oss-survey.json"),
         ("docs/reports/zh-corpus-pymupdf.json", "docs/reports/zh-corpus-pymupdf.json"),
         ("docs/reports/zh-corpus-pdftotext.json", "docs/reports/zh-corpus-pdftotext.json")]
# the reports of the helper readers and of the page judges that the review and the survey rest on
FILES += [("docs/reports/%s/%s" % (folder, name), "docs/reports/%s/%s" % (folder, name))
          for folder in ("oss-notes", "page-judges")
          for name in sorted(os.listdir(os.path.join(ROOT, "docs", "reports", folder))) if name.endswith(".md")]
SKIP_DIRS = set(["__pycache__", ".pytest_cache", "materials", "runs", "papers", "zh-papers"])
# Not published: the check of the survey of papers and posts (T20). Its data, docs/reports/insights-survey.*
# and docs/reports/insights/, stays in the workspace, because one of its reports quotes forum posts of other
# participants and counts of the public attempt list; without the data the tool has nothing to check.
SKIP_FILES = set(["tools/check_insights.py"])
KEY_LIKE = re.compile(r"cpk_[A-Za-z0-9_\-]{16,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                      r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|Bearer [A-Za-z0-9_\-\.]{24,}")


def private_markers():
    """Strings of this machine that must not reach a public file."""
    markers = set()
    for value in (getpass.getuser(), os.environ.get("USERNAME"), os.environ.get("COMPUTERNAME")):
        if value and len(value) >= 4:
            markers.add(value)
    for path in (ROOT, os.path.expanduser("~")):
        markers.add(path)
        markers.add(path.replace("\\", "/"))
        markers.add(path.replace("\\", "\\\\"))
    return sorted(m for m in markers if m)


def public_names():
    """Names that are public by nature and may hold a private marker as a part: the owner of the repository."""
    names = []
    path = os.path.join(ROOT, "submission", "GITHUB_URL.txt")
    if os.path.isfile(path):
        match = re.match(r"^https://github\.com/([A-Za-z0-9_.\-]+)/", open(path, "r", encoding="utf-8").readline().strip())
        if match:
            names.append(match.group(1).lower())
    return names


def collect():
    """[(source path, path in the repository)] of everything that is published."""
    out = []
    for src, dst, suffixes in TREES:
        base = os.path.join(ROOT, src)
        for folder, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if suffixes != ("",) and not name.lower().endswith(suffixes):
                    continue
                full = os.path.join(folder, name)
                rel = os.path.relpath(full, base).replace(os.sep, "/")
                if ((dst + "/" + rel) if dst else rel) in SKIP_FILES:
                    continue
                out.append((full, (dst + "/" + rel) if dst else rel))
    for src, dst in FILES:
        out.append((os.path.join(ROOT, src.replace("/", os.sep)), dst))
    return out


def problems(items):
    """Reasons not to publish, as a list of strings."""
    found = []
    markers = private_markers()
    allowed = public_names()
    seen = {}
    for full, rel in items:
        if rel in seen:
            found.append("%s would be written twice (%s and %s)" % (rel, seen[rel], full))
        seen[rel] = full
        if not os.path.isfile(full):
            found.append("%s is missing" % rel)
            continue
        data = open(full, "rb").read()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            found.append("%s is not UTF-8 text" % rel)
            continue
        if b"\r\n" in data:
            found.append("%s has CRLF line endings" % rel)
        low = text.lower()
        for name in allowed:
            low = low.replace(name, "")
        for marker in markers:
            if marker.lower() in low:
                found.append("%s holds a name or path of this machine" % rel)
                break
        if KEY_LIKE.search(text):
            found.append("%s holds a string that looks like a key" % rel)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", help="folder that receives the repository files")
    parser.add_argument("--list", action="store_true", help="print the files and write nothing")
    args = parser.parse_args()
    items = collect()
    bad = problems(items)
    if bad:
        print("EXPORT REFUSED: %d problem(s)" % len(bad))
        for line in bad:
            print("  - " + line)
        return 1
    if args.list or not args.out:
        for _, rel in items:
            print(rel)
        print("%d files, %d bytes" % (len(items), sum(os.path.getsize(full) for full, _ in items)))
        return 0
    out = os.path.abspath(args.out)
    if os.path.commonpath([out, ROOT]) == ROOT and not out.startswith(os.path.join(ROOT, ".tmp")):
        print("EXPORT REFUSED: write the repository outside the workspace or under .tmp/")
        return 1
    os.makedirs(out, exist_ok=True)
    # what a former export left and is not published any more is removed; .git stays
    wanted = set(rel for _, rel in items)
    for folder, dirs, files in os.walk(out):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            rel = os.path.relpath(os.path.join(folder, name), out).replace(os.sep, "/")
            if rel not in wanted:
                os.remove(os.path.join(folder, name))
    for full, rel in items:
        target = os.path.join(out, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(full, target)
    print("EXPORT OK: %d files, %d bytes -> %s" % (len(items), sum(os.path.getsize(full) for full, _ in items), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
