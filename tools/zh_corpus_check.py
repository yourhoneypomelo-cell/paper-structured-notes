#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Measure the index on papers of mainland Chinese journals, against facts the Skill did not produce.

The contest statement names papers that are not in Chinese as a special case, so Chinese papers are the
normal one. Chinese journals print what an arXiv corpus does not show: two narrow columns typeset with
Founder FX or SoWise, a caption in Chinese and in English under every figure, headings set in a heading
typeface at body size, numbering such as '1. 1', tables turned on their side, a full-width figure above
two columns, a sentence end written '.' instead of '。'. `tools/zh_corpus.json` lists open-access papers
with what is known about each from a source other than this Skill:

    the publisher's article page   title, the caption of every figure and table, the number of references
    the bookmarks of the PDF       the section headings
    the metadata of the PDF        the title

    python tools/zh_corpus_check.py --fetch --papers .tmp/review/zh/pdf      download the PDFs (not stored here)
    python tools/zh_corpus_check.py --papers .tmp/review/zh/pdf              measure with the first extractor
    python tools/zh_corpus_check.py --papers ... --backend pdftotext --json out.json

Where no outside source gives a value, the tool reports counts that need none: numbers missing from the
heading sequence (1, 1.1, 1.2, 2 ...), unnumbered headings in a numbered paper, figure numbers missing
between 1 and the largest, paragraphs wider than a column on a two-column page (two columns read as
one), paragraphs that end without a sentence end, blocks of undecodable characters.

It is a measurement, not a gate: it prints the counts and every disagreement, and exits 0.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(ROOT, "submission", "scripts", "anchornote.py")
CORPUS = os.path.join(ROOT, "tools", "zh_corpus.json")
SENT_END = re.compile(u"[.!?。！？:：;；…．][\"'”’)\\]）】」』]*$")
CONTINUES = re.compile(u"^[，、；。：）】」』,;)]")
KNOWN = set([u"摘要", u"abstract", u"关键词", u"keywords", u"引言", u"前言", u"绪论", u"结论", u"结语", u"结束语", u"总结",
             u"总结与展望", u"结论与展望", u"参考文献", u"references", u"致谢", u"附录", u"符号说明", u"数据可用性声明",
             u"作者贡献声明", u"利益冲突声明", u"展望"])


def fetch(url, target):
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    referer = re.match(r"https?://[^/]+/", url).group(0)
    request = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "Accept": "application/pdf,*/*", "Referer": referer})
    with urllib.request.urlopen(request, timeout=180, context=context) as response:
        data = response.read()
    if not data.startswith(b"%PDF"):
        raise RuntimeError("the publisher did not return a PDF")
    with open(target, "wb") as fh:
        fh.write(data)
    time.sleep(2)


def index_of(pdf, backend=None, cli=CLI):
    folder = tempfile.mkdtemp(prefix="zhc-")
    try:
        os.makedirs(os.path.join(folder, "input", "materials"))
        shutil.copyfile(pdf, os.path.join(folder, "input", "materials", "paper.pdf"))
        with open(os.path.join(folder, "input", "case.json"), "w", encoding="utf-8") as fh:
            json.dump({"case_id": "corpus", "output_contract": ["summary"]}, fh)
        with open(os.path.join(folder, "input", "task.md"), "w", encoding="utf-8") as fh:
            fh.write("Summarize the paper.\n")
        cmd = [sys.executable, cli, "prepare", "--input", os.path.join(folder, "input"),
               "--work", os.path.join(folder, "work"), "--out", os.path.join(folder, "out")]
        if backend:
            cmd += ["--backend", backend]
        started = time.time()
        done = subprocess.run(cmd, capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                                                                 PYTHONIOENCODING="utf-8"))
        seconds = time.time() - started
        path = os.path.join(folder, "work", "an", "index.json")
        if not os.path.isfile(path):
            return None, seconds, done.stdout.decode("utf-8", "replace")
        with io.open(path, encoding="utf-8") as fh:
            return json.load(fh), seconds, done.stdout.decode("utf-8", "replace")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def key(text):
    """Letters and digits only, full-width forms folded, so that spacing and punctuation do not count."""
    out = []
    for ch in text or "":
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            ch = chr(code - 0xFEE0)
        if ch.isalnum():
            out.append(ch.lower())
    return "".join(out)


def heading_number(text):
    """'2.3' for '2.3 性能测试' and for '2. 3 性能测试', else None."""
    match = re.match(u"^(\\d{1,2}(?:\\s?[.．]\\s?\\d{1,2}){0,3})(?:[.．]?\\s|(?=[\u4e00-\u9fff]))", text.strip())
    return re.sub(u"\\s|．", lambda m: "." if m.group(0) == u"．" else "", match.group(1)) if match else None


def sequence_gaps(numbers):
    """Numbers a complete sequence would hold between the ones found: 2.3 when 2.2 and 2.4 are there."""
    have = set(numbers)
    gaps = set()
    for number in numbers:
        parts = number.split(".")
        last = int(parts[-1])
        for earlier in range(1, last):
            candidate = ".".join(parts[:-1] + [str(earlier)])
            if candidate not in have:
                gaps.add(candidate)
        if len(parts) > 1 and ".".join(parts[:-1]) not in have:
            gaps.add(".".join(parts[:-1]))
    return sorted(gaps, key=lambda n: [int(p) for p in n.split(".")])


def measure(paper, index, seconds):
    doc = index["documents"][0]
    layout = doc.get("layout") or {}
    blocks = index["blocks"]
    sections = dict((s["id"], s) for s in index.get("sections") or [])
    kind_of = lambda b: (sections.get(b.get("sec")) or {}).get("kind")
    width = (layout.get("page_size") or [0, 0])[0]
    two_col = set(layout.get("two_column_pages") or [])
    out = {"id": paper["id"], "seconds": round(seconds, 1), "extractor": doc.get("extractor"), "blocks": len(blocks),
           "body_size": layout.get("body_font_size"), "problems": []}
    say = out["problems"].append

    # title
    title = next((b["text"] for b in blocks if b["type"] == "title"), None)
    if paper.get("title"):
        out["title_ok"] = bool(title) and key(title) == key(paper["title"])
        if not out["title_ok"]:
            say("title: %r, expected %r" % ((title or "")[:60], paper["title"][:60]))

    # headings
    headings = [b for b in blocks if b["type"] == "heading"]
    found_keys = dict((key(b["text"]), b) for b in headings)
    if paper.get("headings"):
        expected = [key(text) for _, text in paper["headings"]]
        missing = [text for (_, text), k in zip(paper["headings"], expected) if k not in found_keys]
        # (the English title printed after the reference list heads the section of the English abstract:
        # the bookmarks do not list it, and it is counted on its own below)
        extra = [b["text"] for b in headings if key(b["text"]) not in expected
                 and key(re.sub(u"^[\\d.．\\s]+", "", b["text"])) not in KNOWN and kind_of(b) != "abstract"]
        out["headings"] = {"expected": len(expected), "found": len(expected) - len(missing), "extra": len(extra)}
        for text in missing:
            say("heading missing: %s" % text[:50])
        for text in extra:
            say("heading extra: %s" % text[:50])
    numbers = [n for n in (heading_number(b["text"]) for b in headings) if n]
    gaps = sequence_gaps(numbers)
    numbered_paper = len(numbers) >= 3
    unnumbered = [b["text"] for b in headings if numbered_paper and not heading_number(b["text"])
                  and key(b["text"]) not in KNOWN and kind_of(b) not in ("front", "references", "back", "abstract")]
    out["sequence_gaps"] = gaps
    out["unnumbered_headings"] = len(unnumbered)
    out["english_title_sections"] = len([b for b in headings if kind_of(b) == "abstract" and key(b["text"]) not in KNOWN])
    if not paper.get("headings"):
        for number in gaps:
            say("heading number missing from the sequence: %s" % number)
        for text in unnumbered:
            say("unnumbered heading in a numbered paper: %s" % text[:50])

    # figures and tables
    captions = [b for b in blocks if b["type"] == "caption" and b.get("label")]
    by_label = {}
    for block in captions:
        by_label.setdefault(block["label"], []).append(block)
    for name, word in (("figures", "Figure"), ("tables", "Table")):
        numbers = sorted(int(l.split()[-1]) for l in by_label if l.split()[0] == word and l.split()[-1].isdigit())
        expected = paper.get(name)
        top = expected if expected is not None else (max(numbers) if numbers else 0)
        missing = [n for n in range(1, top + 1) if n not in numbers]
        extra = [n for n in numbers if n > top]
        doubled = [n for n in numbers if len(by_label["%s %d" % (word, n)]) > 1]
        out[name] = {"expected": expected, "found": len([n for n in numbers if n <= top]), "missing": missing,
                     "extra": extra, "doubled": len(doubled)}
        for number in missing:
            say("%s %d has no caption block" % (word, number))
        for number in extra:
            say("%s %d is not in the paper" % (word, number))
    if paper.get("captions"):
        right = 0
        for label, text in paper["captions"].items():
            ours = "%s %s" % ("Figure" if label[0] == u"图" else "Table", label[1:])
            want = key(text)[:10]
            if any(want and want in key(b["text"]) for b in by_label.get(ours, [])):
                right += 1
            else:
                say("caption of %s does not read %r" % (ours, text[:24]))
        out["caption_text"] = {"expected": len(paper["captions"]), "right": right}

    # references
    refs = [b for b in blocks if b["type"] == "reference"]
    out["references"] = {"expected": paper.get("references"), "found": len(refs),
                         "section": any(s["kind"] == "references" for s in sections.values())}
    if not out["references"]["section"]:
        say("no reference section found")
    elif paper.get("references") and len(refs) != paper["references"]:
        say("references: %d blocks, the paper lists %d" % (len(refs), paper["references"]))

    # paragraphs
    body = [b for b in blocks if b["type"] in ("para", "abstract") and kind_of(b) not in ("front", "references", "back")]
    wide = []
    for block in body:
        for box in block.get("boxes") or []:
            if width and box[0] in two_col and box[3] - box[1] >= 0.62 * width and len(block["text"]) >= 60 \
                    and block["type"] == "para":
                wide.append(block)
                break
    open_end = [b for b in body if len(b["text"]) >= 60 and not SENT_END.search(b["text"].rstrip())]
    cont = [b for b in body if CONTINUES.match(b["text"]) and len(b["text"]) >= 20]
    garbage = [b for b in blocks if len(b["text"]) >= 8 and b["text"].count(u"\ufffd") >= 0.2 * len(b["text"])]
    out["paragraphs"] = len(body)
    out["wide_on_two_column_page"] = len(wide)
    out["open_end"] = len(open_end)
    out["starts_with_continuation"] = len(cont)
    out["undecodable_blocks"] = len(garbage)
    out["abstract"] = any(b["type"] == "abstract" for b in blocks)
    out["ocr_pages"] = (doc.get("diag") or {}).get("ocr_pages") or []
    out["warnings"] = (doc.get("diag") or {}).get("warnings") or []
    for block in wide[:6]:
        say("paragraph wider than a column on a two-column page: %s p%s %s" % (block["id"], block["page"], block["text"][:30]))
    if not out["abstract"]:
        say("no abstract block")
    for warning in out["warnings"]:
        say("warning: %s" % warning[:110])
    if out["ocr_pages"]:
        say("pages read by OCR: %s" % out["ocr_pages"])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--papers", required=True, help="folder with the PDFs, named <id>.pdf")
    parser.add_argument("--fetch", action="store_true", help="download the PDFs that are missing")
    parser.add_argument("--backend", help="pymupdf, pdftotext, pdfplumber, pdfminer or pypdf (default: the first installed)")
    parser.add_argument("--scripts", help="folder with another version of anchornote.py, for a comparison")
    parser.add_argument("--only", help="part of a paper id")
    parser.add_argument("--json", help="write the results to this file")
    parser.add_argument("--quiet", action="store_true", help="print the totals only")
    args = parser.parse_args()
    out = sys.stdout if sys.stdout.encoding and sys.stdout.encoding.lower().startswith("utf") else io.TextIOWrapper(
        sys.stdout.buffer, encoding="utf-8", errors="replace")
    with io.open(CORPUS, encoding="utf-8") as fh:
        corpus = json.load(fh)
    os.makedirs(args.papers, exist_ok=True)
    cli = os.path.join(args.scripts, "anchornote.py") if args.scripts else CLI
    results = []
    for paper in corpus["papers"]:
        if args.only and args.only not in paper["id"]:
            continue
        pdf = os.path.join(args.papers, paper["id"] + ".pdf")
        if not os.path.isfile(pdf):
            if not args.fetch:
                continue
            try:
                fetch(paper["url"], pdf)
            except Exception as exc:
                out.write("%-20s not fetched: %s\n" % (paper["id"], exc))
                continue
        index, seconds, _ = index_of(pdf, args.backend, cli)
        if index is None:
            out.write("%-20s no index\n" % paper["id"])
            results.append({"id": paper["id"], "error": "no index"})
            continue
        result = measure(paper, index, seconds)
        results.append(result)
        if not args.quiet:
            out.write("== %s | %s | %.1fs | body %s | %d problems\n" % (
                paper["id"], result["extractor"], seconds, result["body_size"], len(result["problems"])))
            for problem in result["problems"]:
                out.write("   %s\n" % problem)
    good = [r for r in results if "error" not in r]

    def total(path, field=None):
        values = [r.get(path) for r in good]
        if field:
            values = [v.get(field) for v in values if isinstance(v, dict)]
        return sum(len(v) if isinstance(v, list) else (v or 0) for v in values if v is not None)

    scored = lambda name: [r[name] for r in good if isinstance(r.get(name), dict) and r[name].get("expected") is not None]
    totals = {
        "papers": len(good),
        "titles": "%d/%d" % (sum(1 for r in good if r.get("title_ok")), sum(1 for r in good if "title_ok" in r)),
        "headings_found": "%d/%d" % (sum(h["found"] for h in scored("headings")), sum(h["expected"] for h in scored("headings"))),
        "headings_extra": sum(h["extra"] for h in scored("headings")),
        "sequence_gaps": total("sequence_gaps"),
        "unnumbered_headings": total("unnumbered_headings"),
        "english_title_sections": total("english_title_sections"),
        "figures_found": "%d/%d" % (sum(f["found"] for f in scored("figures")), sum(f["expected"] for f in scored("figures"))),
        "tables_found": "%d/%d" % (sum(f["found"] for f in scored("tables")), sum(f["expected"] for f in scored("tables"))),
        "labels_missing_all": sum(len(r[n]["missing"]) for r in good for n in ("figures", "tables")),
        "labels_extra_all": sum(len(r[n]["extra"]) for r in good for n in ("figures", "tables")),
        "labels_doubled": sum(r[n]["doubled"] for r in good for n in ("figures", "tables")),
        "caption_text": "%d/%d" % (sum(c["right"] for c in scored("caption_text")), sum(c["expected"] for c in scored("caption_text"))),
        "references_found": "%d/%d" % (sum(min(f["found"], f["expected"]) for f in scored("references")),
                                       sum(f["expected"] for f in scored("references"))),
        "reference_sections": "%d/%d" % (sum(1 for r in good if r["references"]["section"]), len(good)),
        "abstracts": "%d/%d" % (sum(1 for r in good if r["abstract"]), len(good)),
        "wide_on_two_column_page": total("wide_on_two_column_page"),
        "open_end": total("open_end"),
        "starts_with_continuation": total("starts_with_continuation"),
        "undecodable_blocks": total("undecodable_blocks"),
        "papers_with_ocr_pages": sum(1 for r in good if r["ocr_pages"]),
        "papers_with_warnings": sum(1 for r in good if r["warnings"]),
        "paragraphs": total("paragraphs"),
        "seconds": round(sum(r["seconds"] for r in good), 1),
    }
    out.write("TOTAL " + " | ".join("%s %s" % (k, v) for k, v in totals.items()) + "\n")
    if args.json:
        with io.open(args.json, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps({"backend": args.backend, "totals": totals, "papers": results}, ensure_ascii=False, indent=1) + "\n")
    out.flush()


if __name__ == "__main__":
    main()
