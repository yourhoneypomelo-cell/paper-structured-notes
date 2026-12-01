#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify the 100-case curated test set (R13, T25).

    python bench/check_testset.py

Prints TESTSET OK when all 100 cases are present, distinct, hash-verified, readable by an_case.load_case,
and meet the required diversity across fields, journals, languages, article types, special inputs and
output-contract shapes.
"""
from __future__ import annotations

import collections
import hashlib
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "submission", "scripts"))

import an_case  # noqa: E402

MANIFEST = os.path.join(ROOT, "bench", "corpus", "manifest.json")
CASES_DIR = os.path.join(ROOT, "bench", "corpus", "cases")
PAPERS_DIR = os.path.join(ROOT, "bench", "corpus", "papers")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def main():
    problems = []
    if not os.path.isfile(MANIFEST):
        print("TESTSET FAIL: missing %s" % MANIFEST)
        return 1
    data = json.load(io.open(MANIFEST, encoding="utf-8"))
    cases = data.get("cases") or []
    if len(cases) != 100:
        problems.append("expected 100 cases, got %d" % len(cases))

    seen_ids = set()
    seen_whys = set()
    seen_hashes = {}
    strata = collections.Counter()
    fields = collections.Counter()
    journals = collections.Counter()
    kinds = collections.Counter()
    langs = collections.Counter()
    out_langs = collections.Counter()
    shapes = collections.Counter()

    for item in cases:
        cid = item.get("id")
        if not cid or cid in seen_ids:
            problems.append("duplicate or missing id: %r" % cid)
            continue
        seen_ids.add(cid)
        why = str(item.get("why") or "").strip()
        if len(why) < 25:
            problems.append("%s: why is missing or too short" % cid)
        elif why in seen_whys:
            problems.append("%s: duplicate why" % cid)
        seen_whys.add(why)

        strata[item.get("stratum")] += 1
        fields[item.get("field")] += 1
        journals[item.get("journal")] += 1
        kinds[item.get("kind")] += 1
        langs[item.get("paper_language")] += 1
        out_langs[item.get("output_language")] += 1
        shapes[item.get("contract_shape")] += 1

        # Verify case folder and load_case
        case_in = os.path.join(CASES_DIR, cid, "input")
        if not os.path.isdir(case_in):
            problems.append("%s: missing input dir" % cid)
            continue
        for rel in item.get("materials") or []:
            fpath = os.path.join(case_in, rel.replace("/", os.sep))
            if not os.path.isfile(fpath):
                problems.append("%s: missing material %s" % (cid, rel))
        # Verify hash on stored file
        if item.get("stored_file"):
            sp = os.path.join(ROOT, "bench", "corpus", item["stored_file"].replace("/", os.sep))
            if not os.path.isfile(sp):
                problems.append("%s: missing stored file %s" % (cid, item["stored_file"]))
            else:
                got = sha256_file(sp)
                if got != item.get("sha256"):
                    problems.append("%s: sha256 mismatch" % cid)
                if item.get("source_type") not in ("derived_empty",) and got in seen_hashes:
                    problems.append("%s: identical bytes to %s" % (cid, seen_hashes[got]))
                seen_hashes[got] = cid

        try:
            loaded = an_case.load_case(case_in)
            if not loaded.get("case_id"):
                problems.append("%s: load_case found no case_id" % cid)
            if not loaded.get("contract", {}).get("fields"):
                problems.append("%s: load_case found no contract fields" % cid)
        except Exception as exc:
            problems.append("%s: load_case raised %s" % (cid, exc))

    # Diversity thresholds from docs/specs/hundred-case-set/requirements.md
    if len(strata) < 10:
        problems.append("expected 10 strata, got %d" % len(strata))
    real_fields = set(f for f in fields if f not in ("unknown", "non_paper"))
    if len(real_fields) < 15:
        problems.append("expected >=15 distinct disciplines, got %d: %s" % (len(real_fields), sorted(real_fields)))
    if kinds["review"] < 15:
        problems.append("expected >=15 reviews, got %d" % kinds["review"])
    if kinds["research"] < 60:
        problems.append("expected >=60 research articles, got %d" % kinds["research"])
    for lang in ("zh", "zh-Hant", "en", "ja", "de", "fr", "es", "ko"):
        if langs[lang] < 1:
            problems.append("missing paper language %s" % lang)
    if out_langs["zh"] < 50 or out_langs["en"] < 10:
        problems.append("output languages skewed: %s" % dict(out_langs))
    if len(shapes) < 8:
        problems.append("expected >=8 contract shapes, got %d" % len(shapes))
    if len(journals) < 35:
        problems.append("expected >=35 distinct journals/sources, got %d" % len(journals))

    if problems:
        print("TESTSET FAIL: %d problem(s)" % len(problems))
        for p in problems[:30]:
            print("  - " + p)
        return 1

    print("TESTSET OK: %d distinct cases | %d strata | %d disciplines | %d journals/sources | %d paper languages (%s) | %d contract shapes | reviews=%d research=%d dataset=%d non_paper=%d" % (
        len(cases), len(strata), len(real_fields), len(journals), len(langs),
        ", ".join("%s:%d" % (k, langs[k]) for k in sorted(langs)),
        len(shapes), kinds["review"], kinds["research"], kinds["dataset"], kinds["non_paper"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
