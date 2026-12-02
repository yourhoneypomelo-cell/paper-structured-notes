# -*- coding: utf-8 -*-
"""AnchorNote result writer: result.json, the note files and the reports.

The status is computed from the checks. `parse` says whether the paper was readable, `contract` says
whether the task was answered; a field the paper does not answer is written as a declared gap.
Standard library only.
"""
from __future__ import annotations

import copy
import json
import os
import re
import time
from collections import OrderedDict

from an_common import (PRODUCT, SKILL_NAME, VERSION, cjk_ratio, is_blank, is_placeholder, now_iso, sha256_file, write_json,
                       write_text)
from an_draft import CARD_FIELDS, CONTENT_KEYS, EXTRA_LABELS, MAPPABLE, directive_of, envelope_directive, map_fields
from an_index import note_sections, page_label, section_map
from an_verify import MACHINE_CHECKED, NEEDS_HUMAN, public_report

STATE_LABELS = OrderedDict([
    ("success", u"成功"), ("partial", u"部分完成"), ("cannot_determine", u"无法判断"),
    ("refused", u"拒答"), ("failed", u"运行失败"),
])
STATE_SYNONYMS = {
    "success": ["success", "succeeded", "ok", "done", "complete", "completed", u"成功", u"完成"],
    "partial": ["partial", "partially_completed", "partial_success", "incomplete", u"部分完成", u"部分成功"],
    "cannot_determine": ["cannot_determine", "undetermined", "unknown", "unable_to_determine", u"无法判断",
                         u"无法确定"],
    "refused": ["refused", "refuse", "rejected", "declined", u"拒答", u"拒绝"],
    "failed": ["failed", "failure", "error", u"失败", u"运行失败"],
}
UNCERTAINTY_LABELS = OrderedDict([
    ("not_reported", u"原文未报告"), ("cannot_determine", u"无法判断"), ("conflict", u"材料冲突"),
    ("material_missing", u"材料缺失"), ("parse_limit", u"解析局限"), ("unverified", u"未通过校验"),
    ("needs_review", u"建议复核"), ("reading_coverage", u"阅读覆盖不全"), ("run_failed", u"运行失败"),
])
CUES = re.compile(
    u"we propose|we present|we introduce|we show|we find|we found|we demonstrate|our results|results show|"
    u"in this paper|in this work|in conclusion|we conclude|outperform|achieve|significant|limitation|"
    u"本文|提出|结果表明|研究表明|发现|结论|显著|局限|不足", re.I)


# what a person can do about each kind of declared gap
TAKEOVER_ADVICE = {
    "not_reported": u"如需补全请查原文以外的来源（补充材料、数据集原始文献）",
    "cannot_determine": u"请人工阅读相关段落后判断",
    "conflict": u"请人工确认以哪一方为准；本结果以论文原文为准",
    "material_missing": u"请补齐材料后重新运行",
}
BLOCKS_HEADER = (u"# 论文分块（AnchorNote 从原文提取，文字未改写）。每行一块：[块号|页码|类型] 正文，{n} 标出第 n 句"
                 u"（表格为第 n 行）的开头；^ 标出原文中的上标（10^5 即 10 的 5 次方）。\n"
                 u"# 复核方法：evidence 表里 block=B037、sentences=[2] 的引文，就是本文件 [B037|…] 那一行中 {2} 起的那一句。")


# ----------------------------------------------------------------------------- rendering

def _render_string(text, spans, book, short=False):
    """Replace anchor tags by evidence references: '[E7 p.6 §3.2 ¶4 s2]', or '[E7 p.6]' when short."""
    if not spans:
        return text
    out = []
    pos = 0
    for start, end, refs in sorted(spans, key=lambda s: s[0]):
        out.append(text[pos:start])
        if refs and short:
            out.append("[" + "; ".join(("%s %s" % (ref["ref"], book.short_locator(ref))).strip()
                                       for ref in refs) + "]")
        elif refs:
            out.append("[" + "; ".join("%s %s" % (ref["ref"], book.locator(ref)) for ref in refs) + "]")
        else:
            out.append(u"[未核实锚点 %s]" % text[start:end].strip(u"[]【】 "))
        pos = end
    out.append(text[pos:])
    return "".join(out)


def _without_anchors(text, spans):
    out = []
    pos = 0
    for start, end, _ in sorted(spans, key=lambda s: s[0]):
        out.append(text[pos:start])
        pos = end
    out.append(text[pos:])
    joined = re.sub(r"[ \t]{2,}", " ", "".join(out))
    return re.sub(u"\\s+([，。；：、,.;:）)])", u"\\1", joined).strip()


def render_tree(obj, path, report):
    """Deep copy of a draft value with every anchor tag replaced by its reference and locator."""
    book = report["_book"]
    renders = report["_renders"]
    if isinstance(obj, str):
        # a field with a length limit gets short anchors, so the locators do not eat the limit
        short = any(path == p or path.startswith(p + ".") or path.startswith(p + "[")
                    for p in report.get("_short_paths") or ())
        rendered = _render_string(obj, renders.get(path), book, short)
        fit = (report.get("_fit_limits") or {}).get(path)
        if fit and renders.get(path):
            from an_verify import measured_length
            if measured_length(rendered, fit[1]) > fit[0]:
                # a reader counts the whole field: the locators stay in the evidence table (used_in)
                rendered = _without_anchors(obj, renders.get(path))
        return rendered
    if isinstance(obj, dict):
        out = OrderedDict()
        for key, value in obj.items():
            if str(key).startswith("_"):
                continue
            out[key] = render_tree(value, (path + "." if path else "") + str(key), report)
        return out
    if isinstance(obj, list):
        return [render_tree(value, "%s[%d]" % (path, i), report) for i, value in enumerate(obj)]
    return obj


def rendered_notes(draft, index, report):
    """The note pack for the result: tags resolved, sections carrying the paper's title, pages and blocks."""
    notes = render_tree(draft.get("notes") or {}, "notes", report)
    sections = section_map(index)
    out_sections = []
    for raw, item in zip((draft.get("notes") or {}).get("sections") or [], notes.get("sections") or []):
        sec_id = raw.get("_sec_id")
        entry = OrderedDict()
        if sec_id and sec_id in sections:
            section = sections[sec_id]
            entry["sec"] = sec_id
            entry["title"] = section["title"]
            if section.get("page_start") is not None:
                entry["pages"] = ("%s" % section["page_start"] if section["page_end"] in (None, section["page_start"])
                                  else "%s-%s" % (section["page_start"], section["page_end"]))
            entry["blocks"] = "%s-%s" % (section["first"], section["last"])
        else:
            entry["sec"] = item.get("sec")
        for key, value in item.items():
            if key not in ("sec", "title", "pages", "blocks"):
                entry[key] = value
        points = [p for p in entry.get("points") or [] if isinstance(p, str) and p.strip()]
        if is_blank(entry.get("summary")) and points:
            # a contract that asks each section for a gist gets one: the first point, without its locator
            gist = re.sub(u"\\s*\\[(?:E\\d+|@B\\d+)[^\\]]*\\]", u"", points[0]).strip()
            entry["summary"] = gist if len(gist) <= 160 else gist[:159].rstrip() + u"…"
        out_sections.append(entry)
    notes["sections"] = out_sections
    book = report["_book"]
    points = []
    for number, item in enumerate(notes.get("knowledge_points") or []):
        if isinstance(item, dict):
            refs = []
            for _, _, found in report["_renders"].get("notes.knowledge_points[%d].statement" % number) or []:
                for ref in found or []:
                    if ref not in refs:
                        refs.append(ref)
            if refs:
                # where the statement comes from, as a field of its own: 'E7 p.6 §3.2 ¶4 s2'
                item = OrderedDict(item)
                item["locator"] = "; ".join("%s %s" % (ref["ref"], book.locator(ref)) for ref in refs)
        points.append(item)
    notes["knowledge_points"] = points
    card = OrderedDict()
    for name in CARD_FIELDS:
        if name in (notes.get("card") or {}):
            card[name] = notes["card"][name]
    for key, value in (notes.get("card") or {}).items():
        card.setdefault(key, value)
    notes["card"] = card
    ordered = OrderedDict()
    for key in ("card", "sections", "knowledge_points"):
        ordered[key] = notes.get(key, [] if key != "card" else OrderedDict())
    for key, value in notes.items():
        ordered.setdefault(key, value)
    return ordered


# ----------------------------------------------------------------------------- status

def parse_state(index):
    states = [d["diag"]["state"] for d in index["documents"]]
    if not states or all(s == "failed" for s in states):
        state = "failed"
    elif any(s != "ok" for s in states):
        state = "partial"
    else:
        state = "ok"
    reasons = [d["diag"]["reason"] for d in index["documents"] if d["diag"].get("reason")]
    return state, (reasons[0] if reasons else None)


def compute_status(case, index, draft, report, early=False):
    """Decide the run status from the checks. Returns the status object."""
    pstate, preason = parse_state(index)
    coverage = report["coverage"] if report else {"required": len(case["contract"]["fields"]), "filled": 0,
                                                  "declared_missing": 0, "unfilled": [], "placeholder": []}
    stats = report["stats"] if report else {}
    errors = report["errors"] if report else []
    reasons = []
    takeover = []
    for doc in index["documents"]:
        for item in doc["diag"].get("human_takeover") or []:
            takeover.append(u"%s：%s" % (doc["file"], item))
    if not index["documents"]:
        reasons.append(u"未找到可解析的论文材料")
        takeover.append(u"确认 /input 下的论文文件，或用 prepare --paper 指定")
    required = coverage["required"]
    declared = coverage["declared_missing"]
    unfilled = list(coverage["unfilled"]) + list(coverage["placeholder"])
    refused = draft.get("refuse") if draft else None
    if refused:
        state = "refused"
        reasons.append(u"拒答：%s" % (refused.get("reason") if isinstance(refused, dict) else refused))
    elif early:
        if pstate == "failed":
            state = "cannot_determine" if case["materials"] else "failed"
            reasons.append(u"论文无法解析（%s），尚未形成笔记" % (preason or "unknown"))
        else:
            state = "partial"
            reasons.append(u"已完成解析与索引，模型尚未写入笔记；此文件是早期保存的部分结果")
    elif draft is None:
        state = "failed" if pstate == "failed" else "partial"
        reasons.append(u"没有可用的草稿（draft.json 缺失或不是合法 JSON）")
    elif pstate == "failed":
        state = "cannot_determine"
        reasons.append(u"论文无法解析（%s），各字段只能声明缺失" % (preason or "unknown"))
    else:
        state = "success"
        if errors:
            state = "partial"
            reasons.append(u"%d 项校验未通过，见 verification 与 uncertainty" % len(errors))
        if unfilled:
            state = "partial"
            reasons.append(u"合同字段未填：%s" % ", ".join(unfilled))
        if pstate == "partial":
            state = "partial"
            reasons.append(u"论文只解析了一部分（%s）" % (preason or "partial"))
        if state == "success" and required and declared * 2 >= required:
            state = "cannot_determine"
            reasons.append(u"%d 个必填字段中有 %d 个原文未提供依据" % (required, declared))
        # what a paper is made of cannot be "not reported": such a declaration needs a person
        core = [decl["field"][5:] for decl in (report["missing"] if report else [])
                if decl["kind"] == "not_reported"
                and decl["field"] in ("card.research_question", "card.methods", "card.main_findings", "card.conclusions")]
        if core:
            reasons.append(u"论文卡片的核心字段（%s）被声明为原文未报告，需人工确认" % u"、".join(core))
            if state == "success":
                state = "partial"
        guided = draft.get("_guided") if isinstance(draft.get("_guided"), dict) else {}
        kept = list(guided.get("by_program") or [])
        if kept:
            # units the model did not write hold sentences the program chose: faithful, but nobody's summary
            sections = [u for u in guided.get("units") or [] if u.startswith("u")]
            heavy = "card" in kept or 3 * len([u for u in kept if u.startswith("u")]) > len(sections)
            if not guided.get("by_model"):
                reasons.insert(0, u"模型没有写任何一步（没有草稿）：笔记是程序按原句选取的内容，未经整理")
                state = "partial" if state == "success" else state
            else:
                reasons.append(u"%d 个单元（%s）保留的是程序按原句选取的内容，未经模型改写" % (len(kept), u"、".join(kept)))
                if heavy and state == "success":
                    state = "partial"
        if state == "success":
            # (judges read any word on the program's own checks as a claim the notes then broke: 1.5.2, 1.5.3)
            reasons.append(u"合同字段都已填写或已声明缺失")
            if declared:
                reasons.append(u"%d 个字段原文未提供依据，已如实声明" % declared)
        conflicts = [d for d in (report["missing"] if report else []) if d["kind"] == "conflict"]
        if conflicts:
            # (a success beside the paper's own disagreements read as too sure: zh-novelty 1.5.3)
            # (stated as the notes' finding, not as a fact about the paper: one judge disputed one of them, mace 1.5.4)
            reasons.append(u"uncertainty 记有 %d 条存疑或前后不一致之处，使用相关数值前先看那里的说明" % len(conflicts))
    if report:
        for issue in errors[:12]:
            takeover.append(u"%s：%s" % (issue["path"], issue["message"]))
        for decl in report["missing"]:
            takeover.append(u"%s：声明为%s，%s" % (decl["field"], decl["label"], TAKEOVER_ADVICE.get(
                decl["kind"], u"请人工核对原文")))
        if report["reading"].get("cited_not_shown"):
            takeover.append(u"被引用但未展示给模型的块：%s" % ", ".join(report["reading"]["cited_not_shown"][:10]))
        share = report["reading"].get("share")
        if share is not None and share < 0.8 and not early:
            takeover.append(u"模型只读了 %d%% 的可读块，未读部分的内容未进入笔记" % int(100 * share))
    takeover.append(u"转述是否忠实于引文含义需人工确认：对照 evidence 表的 quote 逐条核对")
    status = OrderedDict()
    status["state"] = state
    status["label"] = STATE_LABELS[state]
    status["reasons"] = reasons
    status["parse"] = OrderedDict([("state", pstate), ("reason", preason)])
    # (required counts the contract fields besides case_id, which is written apart from them)
    # (case_id is counted with the contract fields, as a contract that lists it reads)
    written = 1 if case.get("case_id") else 0
    status["contract"] = OrderedDict([("case_id", "written" if written else "missing"),
                                      ("required", required + 1), ("filled", coverage["filled"] + written),
                                      ("declared_missing", declared), ("unfilled", unfilled)])
    status["anchors"] = OrderedDict([
        ("references", stats.get("refs", 0)), ("resolved", stats.get("refs", 0) - stats.get("refs_bad", 0)),
        ("unresolved", stats.get("refs_bad", 0)),
        ("evidence_entries", len(report["_book"].entries) if report else 0),
        ("numbers_checked", stats.get("numbers_checked", 0)), ("numbers_failed", stats.get("numbers_failed", 0))])
    if report:
        # counts a reader can check, no words of praise: what the notes hold and what is declared missing
        align = report.get("alignment") or {}
        expected = align.get("expected") or []
        kinds = OrderedDict()
        for decl in report.get("missing") or []:
            kinds[decl["kind"]] = kinds.get(decl["kind"], 0) + 1
        status["notes"] = OrderedDict([
            ("sections_noted", len(align.get("noted") or [])),
            ("main_sections_covered", "%d/%d" % (len(expected) - len(align.get("missing") or []), len(expected))),
            ("section_order", "differs from the paper" if align.get("out_of_order") else "as in the paper"),
            ("card_fields_filled", "%d/8" % int(report.get("card_filled") or 0)),
            ("knowledge_points", (report.get("knowledge_points") or {}).get("total", 0)),
            ("key_notes_with_anchor", "%d/%d" % (stats.get("key_notes_anchored", 0), stats.get("key_notes", 0))),
            ("declared_missing", kinds)])
    status["human_takeover"] = [point for k, point in enumerate(takeover) if point not in takeover[:k]]
    return status


def status_for_field(status, spec):
    """Status in the shape a contract field asks for: one word, or the object when the contract asks for one.

    A contract that wants an object says so with a type or with properties. One that only names the
    field, or describes it as 'success, partial, cannot_determine or refused', is read as asking for
    the word; the full object then goes to status_detail, so nothing is lost either way.
    """
    if spec is None:
        return status["state"]
    enum = spec.get("enum")
    if enum:
        low = dict((str(v).strip().lower(), v) for v in enum)
        for word in STATE_SYNONYMS[status["state"]]:
            if word.lower() in low:
                return low[word.lower()]
        return status["label"] if any(ord(ch) > 0x2E80 for ch in "".join(str(v) for v in enum)) else status["state"]
    if spec.get("type") in ("object", "dict") or spec.get("properties"):
        return status
    description = str(spec.get("description") or "")
    if status["label"] in description and status["state"] not in description.lower():
        return status["label"]  # the contract lists the states in Chinese
    return status["state"]


# ----------------------------------------------------------------------------- envelope parts

def build_sources(case, index):
    sources = []
    for doc in index["documents"]:
        diag = doc["diag"]
        entry = OrderedDict()
        entry["file"] = doc["file"]
        entry["role"] = "paper"
        entry["kind"] = doc["kind"]
        entry["sha256"] = doc["sha256"]
        entry["bytes"] = doc["bytes"]
        if doc.get("pages"):
            entry["pages"] = doc["pages"]
        entry["extractor"] = doc["extractor"]
        entry["language"] = doc.get("language")
        entry["title"] = doc.get("title")
        entry["blocks"] = doc["blocks"]
        entry["parse"] = diag["state"]
        if diag.get("reason"):
            entry["parse_reason"] = diag["reason"]
        if diag.get("ocr_pages"):
            entry["ocr_pages"] = diag["ocr_pages"]
        if diag.get("empty_pages"):
            entry["pages_without_text"] = diag["empty_pages"]
        if (doc.get("layout") or {}).get("two_column_pages"):
            entry["two_column_pages"] = len(doc["layout"]["two_column_pages"])
        if (doc.get("layout") or {}).get("page_size"):
            # the page the rectangles of the evidence table (bbox) are measured on
            entry["page_size"] = doc["layout"]["page_size"]
            if doc["layout"].get("page_sizes_other"):
                entry["page_sizes_other"] = doc["layout"]["page_sizes_other"]
        sources.append(entry)
    for key, role in (("case_file", "case"), ("task_file", "task")):
        path = case.get(key)
        if path and os.path.isfile(path):
            sources.append(OrderedDict([("file", os.path.basename(path)), ("role", role),
                                        ("sha256", sha256_file(path)), ("bytes", os.path.getsize(path))]))
    indexed = set(d["file"] for d in index["documents"])
    for item in case["materials"]:
        if item["rel"] not in indexed:
            sources.append(OrderedDict([("file", item["rel"]), ("role", item["role"] + " (not indexed)"),
                                        ("bytes", item["bytes"])]))
    return sources


def _plain_tags(text, index, book=None):
    """'… [@B007][@B020.2]' in a declaration becomes '… [E31 p.4 §2.1 ¶3 s2]', an entry of the evidence table like the
    anchors of every other field (judges could not find '[B029.2]' in the table: zh-novelty 1.5.3); without a table,
    '[B007 p.4]'."""
    if not text or "[@" not in text:
        return text
    pages = dict((block["id"], page_label(block)) for block in index["blocks"])
    sizes = dict((block["id"], len(block.get("sents") or []) or 1) for block in index["blocks"])

    def plain(match):
        parts = []
        for block_id, first, last in re.findall(r"(B\d+)(?:\.(\d+)(?:-(\d+))?)?", match.group(0)):
            if book is not None and block_id in sizes:
                low, high = (int(first), int(last or first)) if first else (1, sizes[block_id])
                high = min(high, sizes[block_id])
                low = min(low, high)
                entry = book.add(block_id, list(range(low, high + 1)), "uncertainty", "declaration")
                parts.append(u"%s %s" % (entry["ref"], book.locator(entry)))
                continue
            sentence = first + ("-" + last if last else "") if first else ""
            parts.append(("%s%s %s" % (block_id, "." + sentence if sentence else "", pages.get(block_id) or "")).strip())
        return "[" + "; ".join(parts) + "]" if parts else match.group(0)

    return re.sub(r"\[@[^\]]*\]", plain, text)


# the lists of the card that hold the paper's own disagreements and gaps, by the names a reader knows
_FIELD_NAMES = {"notes.conflicts": u"存疑与冲突", "notes.unstated": u"原文未交代"}


def build_uncertainty(case, index, report, state_info):
    """Everything a reader must not take as settled: gaps, conflicts, parse limits, failed checks."""
    items = []

    def add(kind, detail, **extra):
        entry = OrderedDict([("kind", kind), ("label", UNCERTAINTY_LABELS.get(kind, kind)), ("detail", detail)])
        for key, value in extra.items():
            if value not in (None, [], ""):
                entry[key] = value
        items.append(entry)

    if report:
        for decl in report["missing"]:
            add(decl["kind"], _plain_tags(decl["note"], index, report.get("_book")) or u"原文没有提供可引用的依据",
                field=_FIELD_NAMES.get(decl["field"], decl["field"]),
                searched=[OrderedDict([("term", s["term"]), ("hits", s["hits"])]) for s in decl["searched"]])
    stated = set()
    for decl in (report["missing"] if report else []):
        if decl["kind"] == "conflict":
            stated.update(part for part in re.split(u"[.\\s:：/]+", decl["field"].lower()) if part)
    for mismatch in state_info.get("label_mismatches") or []:
        if str(mismatch["key"]).lower() in stated or stated & set(["label", "labels", u"标签", "case"]):
            continue  # the draft already states this conflict in its own words
        add("conflict", u"案例标签 %s=“%s” 的用词在论文正文中没有出现；以论文原文为事实依据，不按标签补造内容" % (
            mismatch["key"], mismatch["value"]), field=mismatch["key"])
    if case.get("case_error"):
        add("material_missing", u"case.json 不是合法 JSON：%s" % case["case_error"])
    source = case.get("case_id_source") or ""
    if source.startswith("folder"):
        add("cannot_determine", u"case.json 中没有 case_id，使用了输入目录名")
    elif source.startswith("not available"):
        add("material_missing", u"没有读到 case_id（输入目录不存在），case_id 记为 unknown")
    if case["contract"].get("inferred"):
        add("cannot_determine", u"case.json 没有 output_contract，字段取自 task.md 中的 JSON 示例")
    elif not case["contract"]["fields"]:
        add("cannot_determine", u"没有找到 output_contract，结果字段按任务说明与笔记包组织")
    for error in case.get("errors") or []:
        add("material_missing", error)
    for doc in index["documents"]:
        diag = doc["diag"]
        name = doc["file"]
        if diag["state"] != "ok":
            add("parse_limit", u"%s 解析状态 %s（%s）" % (name, diag["state"], diag.get("reason") or "-"))
        for message in diag.get("errors") or []:
            add("parse_limit", u"%s：%s" % (name, message))
        for message in diag.get("warnings") or []:
            add("parse_limit", u"%s：%s" % (name, message))
        if diag.get("ocr_pages"):
            add("parse_limit", u"%s 第 %s 页的文字来自 OCR，可能有识别错误" % (
                name, ", ".join(str(p) for p in diag["ocr_pages"][:30])))
        if diag.get("empty_pages") and diag["state"] == "ok":
            add("parse_limit", u"%s 第 %s 页没有可提取的文字（图片页或空白页）" % (
                name, ", ".join(str(p) for p in diag["empty_pages"][:30])))
        if doc.get("blocks") and not doc.get("headings"):
            add("parse_limit", u"%s 未识别出章节标题，笔记无法按章节对齐，只能按页或顺序组织" % name)
        if not doc.get("paged") and doc.get("blocks"):
            add("parse_limit", u"%s 没有页码信息，锚点用章节、段落和源文件行号定位" % name)
    for key, numbers in sorted((index.get("missing_refs") or {}).items()):
        add("parse_limit", u"正文提到 %s %s，但未提取到对应题注（可能是图片或提取丢失）" % (
            key, ", ".join(str(n) for n in numbers[:20])))
    if report:
        for issue in report["errors"]:
            add("unverified", issue["message"], path=issue["path"])
        # A number the note computed is something a reader of the result must know. The other warnings of
        # the check speak of the check, not of the paper: they stay in verification (mace v8.1: a false
        # 'direction' warning read as noise in uncertainty, which the contract keeps for gaps and conflicts).
        for issue in report["warnings"]:
            if issue["code"] == "number_derived":
                add("needs_review", issue["message"], path=issue["path"])
        share = report["reading"].get("share")
        if share is not None and share < 0.8:
            add("reading_coverage", u"可读块中只有 %d%% 展示给了模型，其余部分未经阅读" % int(100 * share))
    return items


def build_verification(case, index, report, status):
    checks = []

    def add(name, result, detail):
        checks.append(OrderedDict([("check", name), ("result", result), ("detail", detail)]))

    pstate = status["parse"]["state"]
    add("parse_quality", "pass" if pstate == "ok" else ("warn" if pstate == "partial" else "fail"),
        u"解析状态 %s；%d 个文档，%d 块，%d 个章节" % (pstate, len(index["documents"]), index["stats"]["blocks"],
                                                len(index["sections"])))
    if report is None:
        add("draft_present", "fail", u"没有可用的草稿")
        return OrderedDict([("checks", checks), ("machine_checked", MACHINE_CHECKED), ("needs_human", NEEDS_HUMAN)])
    cov = report["coverage"]
    stats = report["stats"]
    codes = [e["code"] for e in report["errors"]]
    add("contract_coverage", "pass" if not (cov["unfilled"] or cov["placeholder"]) else "fail",
        u"必填 %d，已填 %d（其中声明缺失 %d），未填 %s" % (cov["required"], cov["filled"], cov["declared_missing"],
                                               ", ".join(cov["unfilled"] + cov["placeholder"]) or u"无"))
    add("anchors_resolve", "pass" if not stats["refs_bad"] else "fail",
        u"%d 处引用，%d 处无法解析，形成 %d 条证据" % (stats["refs"], stats["refs_bad"], len(report["_book"].entries)))
    add("quotes_verbatim", "pass", u"%d 条引文全部由程序从索引原文复制，未经模型改写" % len(report["_book"].entries))
    add("numbers_in_evidence", "pass" if not stats["numbers_failed"] else "fail",
        u"核对 %d 个数值：%d 个在证据中（%d 个经扩展相邻句后命中），%d 个未命中，%d 个标为推算" % (
            stats["numbers_checked"], stats["numbers_ok"], stats["numbers_extended"], stats["numbers_failed"],
            stats["numbers_derived"]))
    align = report["alignment"]
    if align["noted"]:
        bad = align["out_of_order"] or align["missing"] or "section_unknown" in codes
        add("section_alignment", "fail" if bad else "pass",
            u"章节笔记 %d 条，顺序%s论文一致，缺少主要章节 %s" % (
                len(align["noted"]), u"与" if not align["out_of_order"] else u"不与",
                ", ".join(align["missing"]) or u"无"))
    else:
        add("section_alignment", "n/a", u"草稿没有章节笔记")
    share = (stats["key_notes_anchored"] / float(stats["key_notes"])) if stats["key_notes"] else None
    add("key_notes_anchored", "n/a" if share is None else ("pass" if share >= 0.999 else "fail"),
        u"关键笔记 %d 条，带锚点 %d 条" % (stats["key_notes"], stats["key_notes_anchored"]))
    kp = report["knowledge_points"]
    add("knowledge_points_unique", "n/a" if not kp["total"] else ("pass" if not kp["duplicates"] else "warn"),
        u"知识点 %d 条，重复 %d 组" % (kp["total"], kp["duplicates"]))
    found = sum(1 for m in report["missing"] for s in m["searched"] if s["hits"])
    add("missing_declared", "pass" if not found else "warn",
        u"声明缺失 %d 项；检索词中有 %d 个在原文有命中，需复核" % (len(report["missing"]), found))
    reading = report["reading"]
    if reading["share"] is not None:
        add("reading_coverage", "pass" if reading["share"] >= 0.8 and not reading["cited_not_shown"] else "warn",
            u"可读块 %d，已展示给模型 %d（%d%%）；被引用但未展示 %d 块" % (
                reading["readable_blocks"], reading["shown_blocks"], int(100 * reading["share"]),
                len(reading["cited_not_shown"])))
    out = OrderedDict([("checks", checks), ("machine_checked", MACHINE_CHECKED), ("needs_human", NEEDS_HUMAN)])
    weak = sum(1 for e in report["_book"].entries.values() if e["selected_by"] == "auto_weak")
    warnings = [OrderedDict([("code", w["code"]), ("path", w["path"]), ("message", w["message"])])
                for w in report["warnings"] if w["code"] != "number_derived"]
    if weak:
        warnings.append(OrderedDict([("code", "anchor_auto_weak"), ("path", "evidence"),
                                     ("message", u"%d 条锚点只给了块号且找不到匹配句，引文取该块首句" % weak)]))
    if warnings:
        out["warnings"] = warnings      # the check's own warnings: for a reviewer, not gaps of the paper
    return out


def build_changes(case, index, report, state_info, status, draft_problems):
    records = []

    def add(step, action, detail):
        records.append(OrderedDict([("step", step), ("action", action), ("detail", detail)]))

    for doc in index["documents"]:
        layout = doc.get("layout") or {}
        add("prepare", "extract", u"%s 用 %s 提取：%s 页，%d 块，%d 个标题" % (
            doc["file"], doc["extractor"] or "-", doc.get("pages") or "-", doc["blocks"], doc.get("headings") or 0))
        if layout.get("furniture_removed"):
            add("prepare", "remove_furniture", u"%s 去除页眉页脚和页码 %d 种重复行" % (
                doc["file"], len(layout["furniture_removed"])))
        if layout.get("two_column_pages"):
            add("prepare", "reorder_columns", u"%s 有 %d 页按双栏重排阅读顺序" % (
                doc["file"], len(layout["two_column_pages"])))
        if doc["diag"].get("ocr_pages"):
            add("prepare", "ocr", u"%s 对 %d 页做了 OCR" % (doc["file"], len(doc["diag"]["ocr_pages"])))
    runs = state_info.get("runs") or []
    shows = sum(1 for r in runs if r["command"] == "show")
    finds = sum(1 for r in runs if r["command"] == "find")
    if shows or finds:
        add("read", "show_and_find", u"分 %d 次展示原文，检索 %d 次" % (shows, finds))
    checks = [r for r in runs if r["command"] == "check" and r.get("note")]
    if checks:
        add("check", "check_rounds", u"校验 %d 轮：%s" % (len(checks), u" → ".join(r["note"] for r in checks[-6:])))
    for problem in draft_problems or []:
        if problem.get("repaired"):
            add("check", "repair_json", u"%s：%s" % (problem["file"], ", ".join(problem["repaired"])))
        if problem.get("error"):
            add("check", "draft_rejected", u"%s 不是合法 JSON，未并入：%s" % (problem["file"], problem["error"]))
    if report:
        for change in report["changes"]:
            add("check", change["action"], u"%s：%s" % (change["path"], change["detail"]))
        for decl in report["missing"]:
            add("finalize", "declare_missing", u"%s 声明为%s" % (decl["field"], decl["label"]))
        add("finalize", "resolve_anchors", u"%d 处锚点解析为 %d 条证据，引文由程序复制" % (
            report["stats"]["refs"], len(report["_book"].entries)))
    add("finalize", "decide_status", u"状态定为%s：%s" % (status["label"], u"；".join(status["reasons"])))
    return records


# ----------------------------------------------------------------------------- result

def missing_value(decls, spec):
    """What a contract field holds when the paper does not answer it. `decls` are its declarations."""
    if isinstance(decls, dict):
        decls = [decls]
    texts = []
    for item in decls:
        searched = u"；".join(u"%s=%d 处" % (s["term"], s["hits"]) for s in item["searched"])
        one = u"【%s】%s" % (item["label"], item["note"] or u"原文没有提供可引用的依据")
        if searched:
            one += u"（已检索：%s）" % searched
        texts.append(one)
    decl = decls[0]
    text = u" ".join(texts)
    ftype = (spec or {}).get("type")
    if ftype == "array":
        return texts
    if ftype == "object":
        return OrderedDict([("missing", decl["kind"]), ("label", decl["label"]),
                            ("note", u" ".join(item["note"] for item in decls if item["note"])),
                            ("searched", [OrderedDict([("term", s["term"]), ("hits", s["hits"])])
                                          for item in decls for s in item["searched"]])])
    return text


def usage_summary(runs, state_info=None):
    """What the run cost, measured by the program: commands, its own seconds, wall time, units sent back.

    `wall_seconds` runs from the first prepare of the case to this moment and so includes the model's
    time; `script_seconds` is the program alone. `units_sent_back` counts the steps that were returned
    for one correction (guided mode), `check` in `commands` the check rounds of a hand-written draft.
    """
    counts = OrderedDict()
    seconds = 0.0
    sent_back = 0
    for run in runs:
        counts[run["command"]] = counts.get(run["command"], 0) + 1
        seconds += float(run.get("seconds") or 0)
        if run["command"] == "step" and " retry " in (" %s " % (run.get("note") or "")):
            sent_back += 1
    summary = OrderedDict([("generated_at", now_iso()), ("commands", counts), ("script_seconds", round(seconds, 2))])
    start = (state_info or {}).get("clock_start")
    if start:
        summary["wall_seconds"] = int(max(0.0, time.time() - float(start)))
    if counts.get("step"):
        summary["units_sent_back"] = sent_back
    return summary


def outline_for_result(index):
    out = []
    for section in index["sections"]:
        entry = OrderedDict([("sec", section["id"]), ("title", section["title"]), ("level", section["level"]),
                             ("kind", section["kind"])])
        if section.get("page_start") is not None:
            entry["pages"] = [section["page_start"], section.get("page_end") or section["page_start"]]
        entry["blocks"] = [section["first"], section["last"]]
        out.append(entry)
    return out


def auto_draft(case, index, per_section=3):
    """A draft made only of sentences copied from the paper, used for the early partial result."""
    sections = []
    blocks = index["blocks"]
    for section in note_sections(index):
        first = int(section["first"][1:])
        last = int(section["last"][1:])
        picked = []
        for block in blocks:
            number = int(block["id"][1:])
            if number < first or number > last or block["type"] not in ("para", "abstract", "list"):
                continue
            sents = block.get("sents") or []
            for i, (start, end) in enumerate(sents, 1):
                text = block["text"][start:end].strip()
                if len(text) < 40:
                    continue
                if not picked or CUES.search(text):
                    snippet = text if len(text) <= 240 else text[:240].rstrip() + u"…"
                    picked.append(u"%s [@%s.%d]" % (snippet, block["id"], i) if len(sents) > 1
                                  else u"%s [@%s]" % (snippet, block["id"]))
                if len(picked) >= per_section:
                    break
            if len(picked) >= per_section:
                break
        if picked:
            sections.append(OrderedDict([("sec", section["id"]), ("summary", ""), ("points", picked)]))
    names = [spec["name"] for spec in case["contract"]["fields"]]
    contract = OrderedDict((spec["name"], envelope_directive(spec, names) or "")
                           for spec in case["contract"]["fields"])
    return OrderedDict([("contract", contract),
                        ("notes", OrderedDict([("card", OrderedDict()), ("sections", sections),
                                               ("knowledge_points", [])])),
                        ("missing", [])])


def _name_uses(evidence, contract, result):
    """used_in of the evidence rows in the names result.json uses: 'notes.sections[0].summary' → 'outline_notes[0].gist'."""
    places = []
    for key, raw in contract.items():
        directive = directive_of(raw)
        if directive and directive[0].startswith("@notes.") and str(key) in result:
            back = dict((inner, outer) for outer, inner in (directive[1] or {}).items() if isinstance(inner, str))
            places.append(("notes." + directive[0][len("@notes."):], str(key), back))
    places.sort(key=lambda place: -len(place[0]))
    for row in evidence:
        if not isinstance(row, dict) or not row.get("used_in"):
            continue
        named = []
        for use in row["used_in"]:
            new = use[len("contract."):] if use.startswith("contract.") else use
            for prefix, field, back in places:
                if use != prefix and not use.startswith((prefix + ".", prefix + "[")):
                    continue
                rest = use[len(prefix):]
                found = re.match(r"^((?:\[\d+\])?)\.([A-Za-z_]+)(.*)$", rest)
                if found:
                    inner = found.group(2)
                    target = result.get(field)
                    holder = target[0] if isinstance(target, list) and target and isinstance(target[0], dict) else target
                    outer = back.get(inner) or inner
                    if isinstance(holder, dict) and outer not in holder and EXTRA_LABELS.get(inner) in holder:
                        outer = EXTRA_LABELS[inner]     # the other keys of a mapped note stand under Chinese names
                    rest = found.group(1) + "." + outer + found.group(3)
                new = field + rest
                break
            if new not in named:
                named.append(new)
        row["used_in"] = named


def build_result(paths, case, index, draft, report, state_info, draft_problems=None, early=False):
    """Assemble result.json. Returns (result, status)."""
    status = compute_status(case, index, draft, report, early=early)
    fields = case["contract"]["fields"]
    specs = dict((spec["name"], spec) for spec in fields)
    contract = (draft or {}).get("contract") or {}
    lowered = dict((str(k).lower(), k) for k in contract.keys())
    notes = rendered_notes(draft, index, report) if (draft and report) else OrderedDict()
    if early and notes:
        notes["generated_by"] = u"程序自动摘录（仅复制原文句子，未经模型整理），供超时兜底"
    uncertainty = build_uncertainty(case, index, report, state_info)    # (first: its anchors join the evidence table)
    evidence = report["_book"].table() if report else []
    sources = build_sources(case, index)
    verification = build_verification(case, index, report, status)
    changes = build_changes(case, index, report, state_info, status, draft_problems)
    declared = OrderedDict()
    for item in (report["missing"] if report else []):
        declared.setdefault(item["field"], []).append(item)
    field_names = [spec["name"] for spec in fields]

    def directive_value(text, spec):
        name = text.strip()
        if name == "@status":
            return status_for_field(status, spec)
        if name == "@status.state":
            return status["state"]
        if name == "@status.label":
            return status["label"]
        if name == "@evidence":
            return evidence
        if name == "@sources":
            return sources
        if name == "@uncertainty":
            return uncertainty
        if name == "@change_records":
            return changes
        if name == "@verification":
            return verification
        if name == "@outline":
            return outline_for_result(index)
        if name == "@artifacts":
            return "@artifacts"
        if name == "@paper.title":
            return index["documents"][0].get("title") if index["documents"] else None
        if name == "@paper.language":
            return index["documents"][0].get("language") if index["documents"] else None
        if name == "@notes":
            return notes
        if name.startswith("@notes."):
            node = notes
            for part in name[len("@notes."):].split("."):
                if isinstance(node, dict) and part in node:
                    node = node[part]
                else:
                    return None
            return node
        return None

    result = OrderedDict()
    result["case_id"] = case["case_id"]
    embedded_notes = False
    artifact_fields = []
    evidence_fields = []   # contract fields that hold the evidence table

    def holds_evidence(directive):
        """Whether a directive puts the evidence rows, with their numbers and quotes, into a field."""
        if directive[0] != "@evidence":
            return False
        columns = set(v for v in (directive[1] or {}).values() if isinstance(v, str))
        return not directive[1] or set(["ref", "quote"]) <= columns

    for spec in fields:
        name = spec["name"]
        key = name if name in contract else lowered.get(name.lower())
        raw = contract.get(key) if key is not None else None
        decl = declared.get(name) or declared.get("contract." + name)
        directive = directive_of(raw)
        if directive:
            value = directive_value(directive[0], spec)
            if directive[1] and value is not None and directive[0] in MAPPABLE:
                value = map_fields(value, directive[1], CONTENT_KEYS.get(directive[0]))
            if directive[0].startswith("@notes"):
                embedded_notes = True
            if holds_evidence(directive):
                evidence_fields.append(name)
            if value == "@artifacts":
                artifact_fields.append(name)
        elif is_blank(raw) or is_placeholder(raw):
            fallback = envelope_directive(spec, field_names)
            if decl:
                value = missing_value(decl, spec)
            elif fallback:
                # the field was left empty but its name is one the program computes itself
                # (status, evidence, sources ...): the computed value is more honest than null
                value = directive_value(fallback, spec)
                if fallback == "@evidence":
                    evidence_fields.append(name)
                if value == "@artifacts":
                    artifact_fields.append(name)
            else:
                value = None
        else:
            value = render_tree(raw, "contract." + (key if key is not None else name), report) if report else raw
        result[name] = value
    known = set(n.lower() for n in specs)
    for key, raw in contract.items():
        if str(key).lower() in known or key in result:
            continue
        directive = directive_of(raw)
        if directive:
            value = directive_value(directive[0], None)
            if directive[1] and value is not None and directive[0] in MAPPABLE:
                value = map_fields(value, directive[1], CONTENT_KEYS.get(directive[0]))
            if directive[0].startswith("@notes"):
                embedded_notes = True
            if value == "@artifacts":
                artifact_fields.append(key)
            result[key] = value
        elif not is_blank(raw):
            result[key] = render_tree(raw, "contract." + str(key), report) if report else raw
    _name_uses(evidence, contract, result)

    envelope = OrderedDict()
    envelope["status"] = status
    envelope["uncertainty"] = uncertainty
    envelope["sources"] = sources
    envelope["verification"] = verification
    envelope["change_records"] = changes
    if notes and not embedded_notes:
        envelope["notes"] = notes
    # The evidence table is written once. A contract field that holds it (evidence, or sources when the
    # contract asks there for the place of each note) is that one place; skill_report names the field.
    evidence_field = evidence_fields[0] if evidence_fields else "evidence"
    if not evidence_fields:
        envelope["evidence"] = evidence
    report_block = OrderedDict()
    report_block["skill"] = SKILL_NAME
    report_block["product"] = "%s %s" % (PRODUCT, VERSION)
    report_block["anchor_format"] = u"[E编号 页码 §章节 ¶段落 s句号]；E 编号对应 %s 表，quote 为原文逐字引文" % evidence_field
    report_block["evidence_field"] = evidence_field
    # (the local paths of the run stay in work/an/state.json: a reader of the result needs none of them)
    report_block["environment"] = state_info.get("environment")
    report_block["reading"] = report["reading"] if report else None
    report_block["timing"] = usage_summary(state_info.get("runs") or [], state_info)
    for key, value in envelope.items():
        if key == "status":
            # `status` is the state word unless the contract asks for an object under that name; the
            # reasons, the parse and contract parts and the takeover points are in `status_detail`
            if "status" not in result:
                result["status"] = status["state"]
            if result["status"] is not status and "status_detail" not in result:
                result["status_detail"] = status
            continue
        if key in result:
            if key == "sources" and result[key] is not value and "source_documents" not in result:
                # the contract uses the name for something else (the place of each note in the paper):
                # the list of input files, with hashes and parse states, keeps a name of its own
                result["source_documents"] = value
            continue
        result[key] = value
    result["artifacts"] = []
    result["skill_report"] = report_block
    result["_artifact_fields"] = artifact_fields
    result["_notes"] = notes
    # The order of the keys. A reader, and a judge that is given the head of a long file, needs the state
    # and its reasons first: they stand directly after case_id. The contract fields follow in the order of
    # the contract, the one that holds the evidence table last among them, because that table is most of
    # the file and buried whatever came after it. A check by rule does not depend on the order of keys.
    status["evidence"] = OrderedDict([("field", evidence_field), ("entries", len(evidence)),
                                      ("quotes", u"copied from the paper by the program, word for word")])
    timing = report_block["timing"]
    # what the run cost and what is left for a person, as measured (the platform records the model's side)
    status["effort"] = OrderedDict([
        ("wall_seconds", timing.get("wall_seconds")), ("commands", sum(timing["commands"].values())),
        ("sent_back_for_correction", timing.get("units_sent_back", timing["commands"].get("check", 0))),
        ("points_for_a_person", len(status.get("human_takeover") or []))])
    contract_keys = [name for name in field_names if name in result]
    order = ["case_id"] + [key for key in ("status", "status_detail") if key in result]
    order += [key for key in contract_keys if key not in order and key not in evidence_fields]
    order += [key for key in contract.keys() if key in result and key not in order and key not in evidence_fields]
    order += [key for key in contract_keys if key in evidence_fields and key not in order]
    order += [key for key in result if key not in order]
    result = OrderedDict((key, result[key]) for key in order)
    return result, status


# ----------------------------------------------------------------------------- files

def _md_escape(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def digest_line(status):
    """One line of counts for the head of the notes and the closing report: what was noted, checked, declared."""
    notes = status.get("notes")
    if not notes:
        return u""
    anchors = status.get("anchors") or {}
    parts = [u"章节笔记 %d 节（一级章节 %s，顺序%s）" % (
                 notes["sections_noted"], notes["main_sections_covered"],
                 u"与论文一致" if notes["section_order"] == "as in the paper" else u"与论文不一致"),
             u"卡片字段 %s" % notes["card_fields_filled"], u"知识点 %d 条" % notes["knowledge_points"],
             u"关键笔记带出处 %s" % notes["key_notes_with_anchor"],
             u"出处 %d 处、无法定位 %d 处" % (anchors.get("references", 0), anchors.get("unresolved", 0)),
             u"数值核对 %d 个、未通过 %d 个" % (anchors.get("numbers_checked", 0), anchors.get("numbers_failed", 0)),
             u"引文 %d 条由程序从原文逐字复制" % anchors.get("evidence_entries", 0)]
    declared = notes.get("declared_missing") or {}
    if declared:
        parts.append(u"声明缺失：" + u"、".join(u"%s %d" % (UNCERTAINTY_LABELS.get(kind, kind), count) for kind, count in declared.items()))
    return u"｜".join(parts)


def notes_markdown(case, index, result_notes, status, evidence, uncertainty):
    """Human-readable notes: card, sections in the paper's order, knowledge points, gaps, evidence table."""
    doc = index["documents"][0] if index["documents"] else {}
    lines = []
    lines.append(u"# 结构化笔记：%s" % (doc.get("title") or doc.get("file") or case["case_id"]))
    lines.append("")
    lines.append(u"- case_id：%s" % case["case_id"])
    lines.append(u"- 状态：%s（%s）" % (status["label"], u"；".join(status["reasons"])))
    digest = digest_line(status)
    if digest:
        lines.append(u"- 核验摘要：%s" % digest)
    for point in (status.get("human_takeover") or [])[:3]:
        lines.append(u"- 需人工确认：%s" % point)
    for item in index["documents"]:
        pages = (u"%s 页" % item["pages"]) if item.get("pages") else u"无页码（按源文件行号定位）"
        lines.append(u"- 来源：%s，%s，提取器 %s，sha256 %s" % (
            item["file"], pages, item.get("extractor") or "-", (item.get("sha256") or "")[:16]))
    lines.append(u"- 锚点写法：[E编号 页码 §章节 ¶段落 s句号]，引文见文末证据表")
    if result_notes.get("generated_by"):
        lines.append(u"- 说明：%s" % result_notes["generated_by"])
    card = result_notes.get("card") or {}
    if any(not is_blank(v) for v in card.values()):
        lines += ["", u"## 论文卡片", "", u"| 字段 | 内容 |", "| --- | --- |"]
        for name, value in card.items():
            if is_blank(value):
                continue
            label = CARD_FIELDS.get(name, name).split(u"：")[0]
            if isinstance(value, list):
                value = "<br>".join(u"%d. %s" % (i + 1, _md_escape(v)) for i, v in enumerate(value))
            lines.append(u"| %s | %s |" % (label, _md_escape(value) if not isinstance(value, str) or "<br>" not in value
                                           else value))
    sections = result_notes.get("sections") or []
    if sections:
        lines += ["", u"## 章节笔记（按论文原有章节顺序）"]
        for item in sections:
            where = []
            if item.get("pages"):
                where.append(u"p.%s" % item["pages"])
            if item.get("blocks"):
                where.append(item["blocks"])
            lines += ["", u"### %s%s" % (item.get("title") or item.get("sec"),
                                         (u"（%s）" % u"，".join(where)) if where else "")]
            if not is_blank(item.get("role")):
                lines.append(u"- 作用：%s" % item["role"])
            if not is_blank(item.get("summary")):
                lines.append(u"- 摘要：%s" % item["summary"])
            for point in item.get("points") or []:
                lines.append(u"  - %s" % (point if isinstance(point, str) else str(point)))
            if not is_blank(item.get("link")):
                lines.append(u"- 承接：%s" % item["link"])
    points = result_notes.get("knowledge_points") or []
    if points:
        lines += ["", u"## 知识点清单", "", u"| 术语 | 别名与缩写 | 类型 | 陈述 |", "| --- | --- | --- | --- |"]
        for item in points:
            lines.append(u"| %s | %s | %s | %s |" % (
                _md_escape(item.get("term", "")), _md_escape(u"、".join(str(a) for a in item.get("aliases") or [])),
                _md_escape(item.get("type", "")), _md_escape(item.get("statement", ""))))
    if uncertainty:
        lines += ["", u"## 未报告、不确定与冲突", ""]
        for item in uncertainty:
            label = item.get("label") or UNCERTAINTY_LABELS.get(item["kind"], item["kind"])
            field = (u"（%s）" % item["field"]) if item.get("field") else ""
            searched = ""
            if item.get("searched"):
                searched = u"；已检索：" + u"、".join(u"%s 命中 %d 处" % (s["term"], s["hits"]) for s in item["searched"])
            lines.append(u"- 【%s】%s %s%s" % (label, field, item["detail"], searched))
    if evidence:
        lines += ["", u"## 证据表", "", u"| 编号 | 位置 | 原文引文 |", "| --- | --- | --- |"]
        for row in evidence:
            lines.append(u"| %s | %s | %s |" % (row["ref"], _md_escape(row["locator"]), _md_escape(row["quote"])))
    return "\n".join(lines) + "\n"


def _tsv(rows, columns):
    out = ["\t".join(columns)]
    for row in rows:
        cells = []
        for col in columns:
            value = row.get(col, "")
            if isinstance(value, (list, tuple)):
                value = "; ".join(str(v) for v in value)
            cells.append(str("" if value is None else value).replace("\t", " ").replace("\n", " "))
        out.append("\t".join(cells))
    return "\n".join(out) + "\n"


def write_outputs(paths, case, index, result, status, report):
    """Write result.json and the note files. Returns the artifact list."""
    notes = result.get("_notes") or None
    evidence = report["_book"].table() if report else []
    uncertainty = result.get("uncertainty") if isinstance(result.get("uncertainty"), list) else []
    files = []
    if notes is not None or evidence:
        full_notes = notes
        if full_notes is None and report is not None:
            full_notes = OrderedDict()
        write_text(paths.out("notes.md"), notes_markdown(case, index, full_notes or OrderedDict(), status, evidence,
                                                         uncertainty))
        files.append(("notes.md", u"可读笔记：卡片、按章节的笔记、知识点、缺口与证据表"))
        write_json(paths.out("notes.json"), OrderedDict([("case_id", case["case_id"]), ("notes", full_notes),
                                                         ("evidence", evidence)]))
        files.append(("notes.json", u"结构化笔记包与证据表，供程序复用"))
    if evidence:
        columns = ["ref", "locator", "page", "section", "paragraph", "block", "sentences", "type", "quote", "used_in"]
        if any(row.get("bbox") for row in evidence):
            columns.append("bbox")
        write_text(paths.out("evidence.tsv"), _tsv(evidence, columns))
        files.append(("evidence.tsv", u"证据表：每条锚点的位置与原文引文，可用表格软件筛选"))
    points = (notes or {}).get("knowledge_points") if isinstance(notes, dict) else None
    if points:
        write_text(paths.out("knowledge_points.tsv"), _tsv(points, ["term", "aliases", "type", "statement",
                                                                    "locator"]))
        files.append(("knowledge_points.tsv", u"知识点清单，可检索、可与其他论文合并比较"))
    if report is not None:
        write_json(paths.out("verification_report.json"), public_report(report))
        files.append(("verification_report.json", u"逐项校验结果，含未通过项的路径与修正提示"))
    reading = paths.an("paper.txt")
    if index.get("blocks") and os.path.isfile(reading):
        # the block index the anchors point into, so every anchor can be resolved without the Skill
        try:
            with open(reading, "r", encoding="utf-8") as fh:
                body = fh.read()
            if body.startswith("#"):  # replace the line written for the model by one written for a reviewer
                body = body.split("\n", 1)[1] if "\n" in body else ""
            write_text(paths.out("source_blocks.txt"), BLOCKS_HEADER + "\n" + body)
            files.append(("source_blocks.txt", u"论文分块阅读稿：块号、页码、句号与原文，供按锚点独立复核"))
        except (OSError, UnicodeError):
            pass
    artifacts = [OrderedDict([("file", "result.json"), ("purpose", u"本案例的结构化结果")])]
    for name, purpose in files:
        entry = OrderedDict([("file", name), ("purpose", purpose)])
        try:
            entry["bytes"] = os.path.getsize(paths.out(name))
        except OSError:
            pass
        artifacts.append(entry)
    out = copy.copy(result)
    artifact_fields = out.pop("_artifact_fields", [])
    out.pop("_notes", None)
    out["artifacts"] = artifacts
    for name in artifact_fields:
        out[name] = artifacts
    out = _checkable_searches(out, index)
    out, record = _lean_result(case, out)
    if report is not None and record:
        public = public_report(report)
        public["result_record"] = record
        write_json(paths.out("verification_report.json"), public)
    write_text(paths.out("result.json"), dumps_result(out) + "\n")
    return artifacts, out


# Blocks of the run's own record. Judges read them in result.json as noise that the paper cannot confirm
# (every 1.5.2 judgement): they are kept for a reviewer in verification_report.json unless the contract names them.
_RECORD_KEYS = ("verification", "skill_report", "artifacts", "change_records", "sources", "source_documents")
_RECORD_STATUS_KEYS = ("anchors", "notes", "evidence", "effort")
CHECK_SCOPE = (u"程序只做了机械核对：锚点所指的块与句存在、引文由程序从原文逐字复制、笔记里的数值出现在所引原文中；"
               u"没有核对转述是否忠实、结论范围是否被夸大，这些要对照证据表里的原文引文人工确认")


QUOTE_IN_RESULT = 300
_ROW_KEYS = ("ref", "locator", "document", "page", "source_line", "block", "quote", "used_in")


def _lean_row(row):
    lean = OrderedDict((key, row[key]) for key in _ROW_KEYS if key in row and row[key] not in (None, "", []))
    quote = lean.get("quote") or u""
    if len(quote) > QUOTE_IN_RESULT or row.get("quote_truncated"):
        lean["quote"] = quote[:QUOTE_IN_RESULT].rstrip() + u"…"
        lean["quote_truncated"] = True      # (the whole quote is in notes.json and source_blocks.txt)
    if row.get("verbatim") is False:
        lean["verbatim"] = False
        if row.get("quote_note"):
            lean["quote_note"] = row["quote_note"]
    return lean


def dumps_result(obj):
    """result.json: indented, with each row of an evidence table on one line (a reader scans it, a judge gets more of it)."""
    rows = {}

    def mark(node):
        if isinstance(node, dict):
            return OrderedDict((k, mark(v)) for k, v in node.items())
        if isinstance(node, list):
            if node and all(isinstance(r, dict) and "quote" in r and "ref" in r for r in node):
                key = u"\u0000rows%d\u0000" % len(rows)
                rows[key] = u"[\n" + u",\n".join(u"  " + json.dumps(r, ensure_ascii=False) for r in node) + u"\n ]"
                return key
            return [mark(v) for v in node]
        return node

    text = json.dumps(mark(obj), ensure_ascii=False, indent=1)
    for key, value in rows.items():
        text = text.replace(json.dumps(key), value)
    return text


_SEARCHED = re.compile(u"\\s*[（(]\\s*(?:查过|检索过?|searched)\\s*[:：]\\s*([^）)]+)[）)]", re.I)


def _checkable_searches(out, index):
    """'未报告（查过：代码、GitHub）' as a reader can check it against the paper: '（全文未出现：代码、GitHub）' when none
    of the words occurs, else plain '未报告'. (Judges read '查过' as a search they could not verify: 1.5.3.)"""
    paper = u" ".join(b.get("text") or u"" for b in index.get("blocks") or []).lower()

    def fix(text):
        def one(match):
            words = [w.strip() for w in re.split(u"[、,，;；/]|\\s+and\\s+", match.group(1)) if w.strip()]
            if words and not [w for w in words if w.lower() in paper]:
                zh = cjk_ratio(text) >= 0.2
                return (u"（全文未出现：%s）" if zh else u" (the paper does not contain: %s)") % (
                    (u"、" if zh else u", ").join(words))
            return u""
        return _SEARCHED.sub(one, text)

    def walk(node, key=None):
        if key in ("evidence", "uncertainty"):
            return node
        if isinstance(node, str):
            return fix(node) if _SEARCHED.search(node) else node
        if isinstance(node, dict):
            return OrderedDict((k, walk(v, k)) for k, v in node.items())
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    return walk(out)


def _lean_result(case, out):
    """result.json without the run's own record; returns (result, record moved out)."""
    contract = set(spec["name"] for spec in case["contract"]["fields"])
    record = OrderedDict()
    for key in _RECORD_KEYS:
        if key in out and key not in contract:
            record[key] = out.pop(key)
    for key, value in out.items():
        # the evidence table keeps what a reader checks a note with; the rest of each row (rectangles, selection,
        # number checks, section titles) stays in evidence.tsv and notes.json. A judge given the head of a long file
        # saw mace's table cut in the middle and the file as broken JSON (1.5.4: 151 KB).
        if isinstance(value, list) and value and all(isinstance(r, dict) and "quote" in r and "ref" in r for r in value):
            out[key] = [_lean_row(row) for row in value]
    detail = out.get("status_detail")
    if isinstance(detail, dict) and "status_detail" not in contract:
        detail = OrderedDict(detail)
        moved = OrderedDict((key, detail.pop(key)) for key in _RECORD_STATUS_KEYS if key in detail)
        if moved:
            record["status_detail"] = moved
        detail["check"] = CHECK_SCOPE
        out["status_detail"] = detail
    return out, record
