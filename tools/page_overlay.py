#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Draw the blocks of the index on the pages they came from, for a review by eye.

The index says where every block stands (`boxes`). This tool renders each page of the PDF and draws
those rectangles on it, coloured by block type and labelled with the block number, so that a reviewer
looking at the picture can check what no comparison of text with text can show: whether the reading
order follows the columns, whether a heading, caption, table, formula or footnote was taken for what
it is, whether running headers were removed, and what on the page is in no block at all.

    python tools/page_overlay.py --pdf paper.pdf --out .tmp/review/paper            run prepare, then draw
    python tools/page_overlay.py --pdf paper.pdf --index work/an/index.json --out DIR  draw an existing index
    python tools/page_overlay.py --pdf paper.pdf --out DIR --pages 1-4 --backend pdfplumber --two-up

Needs PyMuPDF to render (and Pillow for --two-up). It is a review tool and not part of the Skill.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(ROOT, "submission", "scripts", "anchornote.py")
# colour and short name per block type
STYLE = {
    "title": ((0.55, 0.0, 0.0), "TITLE"), "heading": ((0.85, 0.0, 0.0), "H"), "abstract": ((0.0, 0.2, 0.6), "ABS"),
    "para": ((0.1, 0.35, 0.9), "P"), "list": ((0.0, 0.55, 0.55), "L"), "caption": ((0.0, 0.55, 0.1), "CAP"),
    "table": ((0.95, 0.5, 0.0), "TAB"), "figtext": ((0.45, 0.45, 0.45), "FIG"), "equation": ((0.6, 0.0, 0.75), "EQ"),
    "footnote": ((0.55, 0.35, 0.1), "FN"), "reference": ((0.6, 0.6, 0.6), "REF"), "code": ((0.2, 0.2, 0.2), "CODE"),
}


def parse_pages(spec, count):
    if not spec:
        return list(range(1, count + 1))
    pages = []
    for part in spec.split(","):
        if "-" in part:
            low, high = part.split("-", 1)
            pages += list(range(int(low), min(int(high), count) + 1))
        elif part.strip():
            pages.append(int(part))
    return [p for p in pages if 1 <= p <= count]


def prepare_index(pdf, backend=None, password=None):
    """Run the Skill's prepare on a throw-away case folder that holds the PDF; return (index, folder)."""
    folder = tempfile.mkdtemp(prefix="overlay-")
    materials = os.path.join(folder, "input", "materials")
    os.makedirs(materials)
    shutil.copyfile(pdf, os.path.join(materials, os.path.basename(pdf)))
    with open(os.path.join(folder, "input", "case.json"), "w", encoding="utf-8") as fh:
        json.dump({"case_id": "overlay", "output_contract": ["summary", "status"]}, fh)
    with open(os.path.join(folder, "input", "task.md"), "w", encoding="utf-8") as fh:
        fh.write("Summarize the paper.\n")
    cmd = [sys.executable, CLI, "prepare", "--input", os.path.join(folder, "input"),
           "--work", os.path.join(folder, "work"), "--out", os.path.join(folder, "out")]
    if backend:
        cmd += ["--backend", backend]
    if password:
        cmd += ["--password", password]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    path = os.path.join(folder, "work", "an", "index.json")
    if not os.path.isfile(path):
        print("prepare did not write an index (exit %s):\n%s" % (done.returncode, (done.stdout or "")[-1500:]))
        return None, folder
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh), folder


def draw(pdf, index, out, pages=None, zoom=1.6, two_up=False, password=None, label_size=5.2):
    import fitz  # PyMuPDF

    os.makedirs(out, exist_ok=True)
    doc = fitz.open(pdf)
    if doc.needs_pass:
        doc.authenticate(password or "")
    by_page = {}
    for block in index["blocks"]:
        if block.get("doc", 1) != 1:
            continue
        boxes = block.get("boxes") or []
        for part, box in enumerate(boxes):
            by_page.setdefault(int(box[0]), []).append((block, box, part, len(boxes)))
    wanted = parse_pages(pages, doc.page_count)
    written = []
    listing = []
    for number in wanted:
        page = doc[number - 1]
        items = by_page.get(number, [])
        for block, box, part, parts in items:
            colour, short = STYLE.get(block["type"], ((0, 0, 0), block["type"][:4].upper()))
            rect = fitz.Rect(box[1], box[2], box[3], box[4]) * page.derotation_matrix
            rect.normalize()
            page.draw_rect(rect, color=colour, width=0.6)
            tag = "%s %s" % (block["id"], short)
            if block["type"] == "heading" and block.get("level"):
                tag += str(block["level"])
            if block.get("label"):
                tag += " " + block["label"]
            if parts > 1:
                tag += " (%d/%d)" % (part + 1, parts)
            size = label_size
            width = fitz.get_text_length(tag, fontname="helv", fontsize=size) + 2
            spot = fitz.Rect(rect.x0, rect.y0 - size - 1.2, rect.x0 + width, rect.y0)
            if spot.y0 < 0:
                spot = fitz.Rect(rect.x0, rect.y0, rect.x0 + width, rect.y0 + size + 1.2)
            page.draw_rect(spot, color=None, fill=colour, fill_opacity=0.9, width=0)
            page.insert_text((spot.x0 + 1, spot.y1 - 1.4), tag, fontname="helv", fontsize=size, color=(1, 1, 1))
            listing.append("p%d %s %-8s %s" % (number, block["id"], block["type"], block["text"][:70].replace("\n", " / ")))
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        path = os.path.join(out, "p%03d.png" % number)
        pix.save(path)
        written.append(path)
    if two_up and written:
        from PIL import Image

        sheets = []
        for start in range(0, len(written), 2):
            images = [Image.open(p) for p in written[start:start + 2]]
            width = sum(i.width for i in images) + 8 * (len(images) - 1)
            sheet = Image.new("RGB", (width, max(i.height for i in images)), (255, 255, 255))
            x = 0
            for image in images:
                sheet.paste(image, (x, 0))
                x += image.width + 8
            name = "sheet_%s.png" % "_".join(os.path.basename(p)[1:4] for p in written[start:start + 2])
            sheet.save(os.path.join(out, name))
            sheets.append(os.path.join(out, name))
        written = sheets
    with open(os.path.join(out, "blocks.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(listing) + "\n")
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--index", help="an index.json written by prepare for this PDF; made on the fly when absent")
    parser.add_argument("--out", required=True, help="folder for the PNG files")
    parser.add_argument("--pages", help="for example 1-4,9 (default: all)")
    parser.add_argument("--backend", help="extractor for prepare: pymupdf, pdftotext, pdfplumber, pdfminer, pypdf")
    parser.add_argument("--password")
    parser.add_argument("--zoom", type=float, default=1.6)
    parser.add_argument("--label-size", type=float, default=5.2, help="font size of the block labels, in points")
    parser.add_argument("--two-up", action="store_true", help="two pages side by side per picture")
    args = parser.parse_args()
    folder = None
    if args.index:
        with open(args.index, "r", encoding="utf-8") as fh:
            index = json.load(fh)
    else:
        index, folder = prepare_index(args.pdf, args.backend, args.password)
        if index is None:
            return 1
    try:
        boxed = sum(1 for b in index["blocks"] if b.get("boxes"))
        if not boxed:
            print("the index holds no block rectangles (extractor %s gives no coordinates)" % (
                index["documents"][0].get("extractor") if index["documents"] else "?"))
            return 1
        written = draw(args.pdf, index, args.out, args.pages, args.zoom, args.two_up, args.password, args.label_size)
        document = index["documents"][0]
        print("OVERLAY OK: %d pictures in %s | extractor %s, %d blocks with rectangles, two-column pages %s" % (
            len(written), args.out, document.get("extractor"), boxed,
            (document.get("layout") or {}).get("two_column_pages")))
    finally:
        if folder:
            shutil.rmtree(folder, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
