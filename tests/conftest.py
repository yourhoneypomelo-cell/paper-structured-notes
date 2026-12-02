# -*- coding: utf-8 -*-
"""Shared fixtures: case folders built in a temporary directory and a runner for the command line.

Every test writes only under pytest's tmp_path, so no watched file changes during a run.
"""
from __future__ import annotations

import io
import json
import os
import sys
import zipfile
from collections import OrderedDict
from contextlib import redirect_stdout

import pytest

# The submission folder must hold text files only, so importing its scripts must not leave .pyc files there.
sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBMISSION = os.path.join(ROOT, "submission")
SCRIPTS = os.path.join(SUBMISSION, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

PAPER_MD = u"""# Cobalt Catalysts for Low-Temperature Fischer-Tropsch Synthesis

Jane Doe, Wei Zhang

## Abstract

We study cobalt catalysts supported on alumina for Fischer-Tropsch synthesis (FTS). The best catalyst
reached a CO conversion of 87.5% at 240 °C. Selectivity to C5+ hydrocarbons was 81.2%.

## 1 Introduction

Fischer-Tropsch synthesis (FTS) converts synthesis gas into liquid hydrocarbons. Cobalt is the preferred
active metal for low-temperature operation, e.g. in slurry reactors. Earlier studies reported conversions
below 70% under comparable conditions (Smith et al., 2019). The research question of this work is whether
a smaller cobalt particle size raises the conversion without loss of selectivity.

## 2 Methods

### 2.1 Catalyst preparation

Catalysts were prepared by incipient wetness impregnation with a cobalt loading of 15 wt%. The samples
were calcined at 350 °C for 4 h. Three catalysts with particle sizes of 6, 9 and 14 nm were obtained.

### 2.2 Reaction tests

Reaction tests were run in a fixed-bed reactor at 2.0 MPa and a gas hourly space velocity of 3,600 h-1.
The H2/CO ratio was 2.1. Each run lasted 120 h.

## 3 Results

Table 1 shows the performance of the three catalysts. The 9 nm catalyst gave the highest CO conversion
of 87.5% at 240 °C. At 220 °C the conversion dropped to 61.3%. The methane selectivity stayed below 8.4%.

Table 1: Catalytic performance of the three catalysts.

| Catalyst | Particle size (nm) | CO conversion (%) | C5+ selectivity (%) |
| --- | --- | --- | --- |
| Co-6 | 6 | 72.4 | 78.9 |
| Co-9 | 9 | 87.5 | 81.2 |
| Co-14 | 14 | 69.8 | 80.1 |

Figure 1: CO conversion as a function of temperature for the three catalysts.

## 4 Discussion

The optimum at 9 nm agrees with the structure sensitivity reported for cobalt. A limitation of this
study is that the stability was only followed for 120 h, so deactivation at longer times is unknown.
The conclusions hold for alumina supports and may not transfer to silica.

## 5 Conclusion

A cobalt particle size of 9 nm maximizes CO conversion at 240 °C while keeping C5+ selectivity above 80%.

## References

1. Smith, J. et al. Cobalt particle size effects. J. Catal. 2019, 370, 1-10.
2. Lee, K. Fischer-Tropsch reactors. Chem. Eng. J. 2020, 400, 125-140.
"""

PAPER_ZH = u"""# 钴基催化剂低温费托合成性能研究

张伟，李娜

## 摘要

本文研究了氧化铝负载钴基催化剂的费托合成（Fischer-Tropsch synthesis，FTS）性能。最佳催化剂在 240 °C 下
CO 转化率达到 87.5%。C5+ 选择性为 81.2%。

## 一、引言

费托合成可将合成气转化为液体烃。已有研究在相近条件下的转化率低于 70%。本文的研究问题是减小钴颗粒尺寸
能否在不损失选择性的前提下提高转化率。

## 二、实验方法

催化剂采用等体积浸渍法制备，钴负载量为 15 wt%。样品在 350 °C 焙烧 4 h。反应在固定床反应器中进行，
压力 2.0 MPa，空速 3600 h-1。

## 三、结果与讨论

9 nm 催化剂的 CO 转化率最高，在 240 °C 下达到 87.5%。温度降至 220 °C 时转化率降为 61.3%。本研究的局限
在于稳定性只考察了 120 h。

## 四、结论

钴颗粒尺寸为 9 nm 时转化率最高，同时 C5+ 选择性保持在 80% 以上。

## 参考文献

[1] 王强. 钴基催化剂研究进展. 化工学报, 2020, 71(1): 1-10.
"""

CONTRACT = {
    "summary": "全文摘要",
    "section_summaries": "按论文原有章节的摘要",
    "paper_card": "论文卡片",
    "knowledge_points": "知识点清单",
    "funding": "经费来源",
    "evidence": "原文定位",
    "uncertainty": "未报告与不确定",
    "status": "运行状态",
}


def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if isinstance(content, bytes):
        with open(path, "wb") as fh:
            fh.write(content)
    else:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)


class Case(object):
    """One case folder with its work and output folders, and a runner for the command line."""

    def __init__(self, root):
        self.root = str(root)
        self.input = os.path.join(self.root, "input")
        self.work = os.path.join(self.root, "work")
        self.out = os.path.join(self.root, "output")
        self.an = os.path.join(self.work, "an")
        os.makedirs(self.input)

    def add(self, name, content):
        write_file(os.path.join(self.input, name), content)
        return os.path.join(self.input, name)

    def run(self, *args):
        """Run one subcommand. Returns (exit code, printed text)."""
        import anchornote
        argv = list(args)
        command = argv[0]
        if command == "prepare":
            argv += ["--input", self.input, "--work", self.work, "--out", self.out]
        elif command != "selftest":
            argv += ["--work", self.work]
        sink = io.StringIO()
        with redirect_stdout(sink):
            code = anchornote.main(argv)
        return code, sink.getvalue()

    def draft(self, obj, name="draft.json"):
        write_file(os.path.join(self.an, name), obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))

    def lean_result(self):
        """result.json exactly as written."""
        with open(os.path.join(self.out, "result.json"), "r", encoding="utf-8") as fh:
            return json.load(fh, object_pairs_hook=OrderedDict)

    def result(self):
        """result.json with the run's own record put back (D62 keeps it in verification_report.json)."""
        result = self.lean_result()
        path = os.path.join(self.out, "verification_report.json")
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                record = json.load(fh, object_pairs_hook=OrderedDict).get("result_record") or {}
            for key, value in record.items():
                if key == "status_detail" and isinstance(result.get("status_detail"), dict):
                    result["status_detail"].update(value)
                elif key not in result:
                    result[key] = value
        notes = os.path.join(self.out, "notes.json")
        if os.path.isfile(notes):
            # the full evidence rows (D66 keeps a short form of each in result.json)
            with open(notes, "r", encoding="utf-8") as fh:
                full = dict((row["ref"], row) for row in json.load(fh, object_pairs_hook=OrderedDict).get("evidence") or [])
            for key, value in result.items():
                if isinstance(value, list) and value and all(isinstance(r, dict) and "quote" in r and "ref" in r
                                                             for r in value):
                    merged = []
                    for row in value:
                        whole = OrderedDict(full.get(row["ref"]) or row)
                        if "used_in" in row:
                            whole["used_in"] = row["used_in"]   # (result.json names the fields as the contract does)
                        merged.append(whole)
                    result[key] = merged
        return result

    def index(self):
        with open(os.path.join(self.an, "index.json"), "r", encoding="utf-8") as fh:
            return json.load(fh)

    def block(self, needle, btype=None):
        """First block whose text contains `needle`."""
        for block in self.index()["blocks"]:
            if needle in block["text"] and (btype is None or block["type"] == btype):
                return block
        raise AssertionError("no block contains %r" % needle)

    def sentence_tag(self, needle):
        """Anchor tag such as [@B012.2] for the sentence that contains `needle`."""
        block = self.block(needle)
        for i, (start, end) in enumerate(block["sents"], 1):
            if needle in block["text"][start:end]:
                return "[@%s.%d]" % (block["id"], i) if len(block["sents"]) > 1 else "[@%s]" % block["id"]
        raise AssertionError("no sentence contains %r" % needle)


@pytest.fixture(autouse=True)
def handed(monkeypatch):
    """What a test hands in on standard input with the next `step` (a here-document in a real run).

    Every test runs the commands in this process, so the real read of standard input is replaced: it would
    read the input of pytest itself. `handed["text"] = ...` before `case.run("step")` hands a unit in.
    """
    import anchornote
    box = {"text": u""}

    def read(wait=1.5):
        text, box["text"] = box["text"], u""
        return text

    monkeypatch.setattr(anchornote, "_stdin_text", read)
    monkeypatch.setenv("ANCHORNOTE_HANDIN", "stdin")
    return box


@pytest.fixture
def make_case(tmp_path):
    counter = {"n": 0}

    def factory(contract=CONTRACT, paper=PAPER_MD, paper_name="paper.md", task=u"阅读论文并生成结构化笔记。用中文作答。",
                case_extra=None, case_id="case-001", with_case=True):
        counter["n"] += 1
        case = Case(tmp_path / ("case%d" % counter["n"]))
        if with_case:
            obj = {"case_id": case_id, "output_contract": contract}
            if case_id is None:
                del obj["case_id"]
            if contract is None:
                del obj["output_contract"]
            obj.update(case_extra or {})
            case.add("case.json", json.dumps(obj, ensure_ascii=False, indent=1))
        if task is not None:
            case.add("task.md", task)
        if paper is not None:
            case.add(paper_name, paper)
        return case

    return factory


def good_draft(case):
    """A complete draft for PAPER_MD whose every statement is anchored and every number is in its evidence."""
    t = case.sentence_tag
    sections = [s for s in case.index()["sections"] if s["kind"] == "body" and s["level"] <= 1]
    by_title = dict((s["title"], s["id"]) for s in sections)
    return {
        "contract": {
            "summary": u"研究氧化铝负载钴催化剂的费托合成；9 nm 催化剂在 240 °C 下 CO 转化率 87.5% " + t("highest CO conversion"),
            "section_summaries": "@notes.sections",
            "paper_card": "@notes.card",
            "knowledge_points": "@notes.knowledge_points",
            "funding": "",
            "evidence": "@evidence",
            "uncertainty": "@uncertainty",
            "status": "@status",
        },
        "notes": {
            "card": {
                "research_question": u"更小的钴颗粒能否在不损失选择性的前提下提高转化率 " + t("research question of this work"),
                "data_materials": u"粒径 6、9、14 nm 的三种催化剂 " + t("Three catalysts"),
                "methods": u"等体积浸渍法制备，固定床反应器评价 " + t("incipient wetness") + t("fixed-bed reactor"),
                "key_conditions": u"2.0 MPa，空速 3,600 h-1 " + t("fixed-bed reactor") + u"；H2/CO 为 2.1 " + t("H2/CO ratio"),
                "main_findings": [u"9 nm 催化剂在 240 °C 下 CO 转化率最高，为 87.5% " + t("highest CO conversion"),
                                  u"220 °C 时转化率降至 61.3% " + t("dropped to 61.3%")],
                "conclusions": u"9 nm 粒径使 240 °C 下 CO 转化率最大，C5+ 选择性保持在 80% 以上 " + t("maximizes CO conversion"),
                "limitations": [u"【作者自述】稳定性只跟踪了 120 h " + t("A limitation of this")],
                "preconditions": [u"结论适用于氧化铝载体 " + t("hold for alumina supports")],
            },
            "sections": [
                {"sec": by_title["1 Introduction"], "role": u"提出问题", "summary": u"说明背景与研究问题。",
                 "points": [u"此前相近条件下转化率低于 70% " + t("below 70%")], "link": u"引出第 2 节的实验设计"},
                {"sec": by_title["2 Methods"], "role": u"方法", "summary": u"催化剂制备与反应评价条件。",
                 "points": [u"钴负载量 15 wt% " + t("15 wt%"), u"每次运行 120 h " + t("Each run lasted")],
                 "link": u"为第 3 节结果提供条件"},
                {"sec": by_title["3 Results"], "role": u"结果", "summary": u"三种催化剂的性能对比。",
                 "points": [u"甲烷选择性低于 8.4% " + t("methane selectivity")], "link": u"支撑第 4 节的讨论"},
                {"sec": by_title["4 Discussion"], "role": u"讨论", "summary": u"解释粒径最优值并说明局限。",
                 "points": [u"9 nm 处的最优值与钴的结构敏感性一致 " + t("optimum at 9 nm")], "link": u"导出结论"},
                {"sec": by_title["5 Conclusion"], "role": u"结论", "summary": u"总结最优粒径。",
                 "points": [u"9 nm 时转化率最大 " + t("maximizes CO conversion")], "link": u"回应引言的问题"},
            ],
            "knowledge_points": [
                {"term": u"费托合成", "aliases": ["FTS", "Fischer-Tropsch synthesis"], "type": "method",
                 "statement": u"把合成气转化为液体烃 " + t("converts synthesis gas")},
            ],
        },
        "missing": [{"field": "funding", "kind": "not_reported", "note": u"全文未见资助说明",
                     "searched": ["funding", "grant"]}],
    }


@pytest.fixture
def ready_case(make_case):
    """A prepared case for PAPER_MD with a complete draft written."""
    case = make_case()
    code, _ = case.run("prepare")
    assert code == 0
    case.draft(good_draft(case))
    return case


# ----------------------------------------------------------------------------- PDF builders

def fitz_or_skip():
    try:
        import pymupdf as fitz
    except Exception:
        fitz = pytest.importorskip("fitz")
    return fitz


LATIN_STYLE = {"h1": (14, "hebo"), "h2": (12, "hebo"), "p": (10, "helv"), "cap": (9, "helv"), "title": (18, "hebo"),
               "small": (9, "helv")}
# A Chinese journal page at its hardest: headings in the body face at body size, no bold anywhere.
CJK_PLAIN_STYLE = {"h1": (10.5, "china-ss"), "h2": (10.5, "china-ss"), "p": (10.5, "china-ss"),
                   "cap": (9, "china-ss"), "title": (18, "china-ss"), "small": (9, "china-ss")}
# 'Elsevier' look: bold first-level headings, second-level headings in italics at body size.
ITALIC_SUB_STYLE = dict(LATIN_STYLE, h2=(10, "heit"))


def _flow(page, fitz, items, x0, x1, y, bottom=780, style=None):
    """Put items into one column starting at y. Returns the y after the last item."""
    sizes = style or LATIN_STYLE
    for kind, text in items:
        size, font = sizes[kind]
        rect = fitz.Rect(x0, y, x1, bottom)
        left = page.insert_textbox(rect, text, fontsize=size, fontname=font, align=0)
        used = (bottom - y) - left if left >= 0 else (bottom - y)
        y += used + (10 if kind == "p" else 6)
    return y


def build_pdf(path, pages, header=None, footer=True, user_pw=None, owner_pw=None, style=None, toc=None):
    """Write a PDF. Each page is {"top": [...], "left": [...], "right": [...]} or a plain list of items.

    `style` maps an item kind to (font size, built-in font name); `toc` is a bookmark list of
    [level, title, page] entries.
    """
    fitz = fitz_or_skip()
    doc = fitz.open()
    small_font = (style or LATIN_STYLE)["small"][1]
    for number, spec in enumerate(pages, 1):
        page = doc.new_page(width=595, height=842)
        if header:
            page.insert_text((72, 40), header, fontsize=8, fontname=small_font)
        if footer:
            page.insert_text((292, 822), str(number), fontsize=8, fontname="helv")
        if isinstance(spec, list):
            _flow(page, fitz, spec, 72, 523, 70, style=style)
        else:
            y = _flow(page, fitz, spec.get("top", []), 50, 545, 70, style=style)
            _flow(page, fitz, spec.get("left", []), 50, 287, y, style=style)
            _flow(page, fitz, spec.get("right", []), 308, 545, y, style=style)
    if toc:
        doc.set_toc(toc)
    kwargs = {}
    if user_pw is not None or owner_pw is not None:
        kwargs = {"encryption": fitz.PDF_ENCRYPT_AES_256, "user_pw": user_pw or "", "owner_pw": owner_pw or "owner"}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc.save(path, **kwargs)
    doc.close()
    return path


def build_scanned_pdf(path, text_pdf):
    """Turn a text PDF into an image-only PDF: every page becomes a picture, so there is no text layer."""
    fitz = fitz_or_skip()
    src = fitz.open(text_pdf)
    out = fitz.open()
    for page in src:
        pix = page.get_pixmap(dpi=110)
        new = out.new_page(width=page.rect.width, height=page.rect.height)
        new.insert_image(new.rect, pixmap=pix)
    out.save(path)
    out.close()
    src.close()
    return path


def build_docx(path, paragraphs):
    """Minimal .docx: paragraphs is [(style or None, text)]; style 'Heading1' makes a level-1 heading."""
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = []
    for style, text in paragraphs:
        ppr = '<w:pPr><w:pStyle w:val="%s"/></w:pPr>' % style if style else ""
        body.append('<w:p>%s<w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>' % (ppr, text))
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>%s'
                '</w:body></w:document>') % (ns, "".join(body))
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="%s">'
              '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style>'
              '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/></w:style>'
              '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/></w:style></w:styles>') % ns
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org'
                                                '/package/2006/content-types"></Types>')
        archive.writestr("word/document.xml", document)
        archive.writestr("word/styles.xml", styles)
    return path
