#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T28 acceptance: prints RED BLUE OK only when docs/reports/red-blue.md has its four sections and its verdict
says that no further change is expected to move the score (D43). Otherwise it prints what is missing."""
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "docs", "reports", "red-blue.md")


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if not os.path.isfile(PATH):
        print("RED BLUE MISSING: %s" % PATH)
        return 1
    text = io.open(PATH, encoding="utf-8").read()
    absent = [name for name in ("## Red", "## Blue", "## Residual gaps", "## Verdict") if name not in text]
    if absent:
        print("RED BLUE INCOMPLETE: no section %s" % ", ".join(absent))
        return 1
    verdict = re.search(r"^Verdict:\s*(.+)$", text, re.M)
    if not verdict:
        print("RED BLUE INCOMPLETE: no 'Verdict:' line")
        return 1
    if re.search(r"no further change is expected", verdict.group(1), re.I):
        print("RED BLUE OK: %s" % verdict.group(1)[:200])
        return 0
    print("RED BLUE NOT YET: %s" % verdict.group(1)[:200])
    return 1


if __name__ == "__main__":
    sys.exit(main())
