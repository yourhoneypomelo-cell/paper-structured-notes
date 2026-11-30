#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AnchorNote command line: prepare, show, find, check, finalize, doctor, selftest.

Typical run inside the evaluation container (no arguments needed, the contract paths are the defaults):

    python3 scripts/anchornote.py prepare     # read /input, index the paper, save an early partial result
    python3 scripts/anchornote.py show        # read the paper in chunks; repeat until END
    (write /app/work/an/draft.json)
    python3 scripts/anchornote.py check       # anchors, numbers, contract, section order
    python3 scripts/anchornote.py finalize    # /app/output/result.json and the note files

Standard library only for the program itself; PDF extraction uses whichever extractor is installed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import traceback
from collections import OrderedDict

# The Skill folder holds text files only: no compiled files are written next to the scripts.
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from an_common import (PRODUCT, SHOW_BYTE_BUDGET, SHOW_CHAR_BUDGET, SKILL_NAME, VERSION, Budget, Printer,  # noqa: E402
                       clip, compact_json, now_iso, read_json, resolve_paths, save_pointer, setup_console,
                       utf8_len, write_json, write_text)
from an_case import label_mismatches, load_case  # noqa: E402
from an_draft import (DIRECTIVE_HELP, DRAFT_NAME, MAPPABLE, MISSING_KINDS, TEMPLATE_NAME, build_template,  # noqa: E402
                      load_draft, normalize_draft, pack_directive)
from an_extract import extract_material, probe_tools  # noqa: E402
from an_index import (READABLE_TYPES, block_map, build_index, outline_text, reading_copy, render_block,  # noqa: E402
                      section_header, section_map)
from an_result import auto_draft, build_result, write_outputs  # noqa: E402
from an_verify import public_report, verify  # noqa: E402

PY = "python3" if os.name != "nt" else "python"
SELF = os.path.abspath(__file__)
_HINT = {"flags": ""}


def _quote(path):
    return '"%s"' % path if re.search(r"\s", path) else path


def set_hint_paths(paths):
    """When the case does not use the contract paths, the printed next commands carry --work."""
    from an_common import DEFAULT_WORK
    if os.path.abspath(paths.work_dir) != os.path.abspath(DEFAULT_WORK):
        _HINT["flags"] = " --work %s" % _quote(paths.work_dir)
    else:
        _HINT["flags"] = ""


def cmdline(sub):
    """A command line the model can copy: interpreter, this script, subcommand, then the work folder."""
    return "%s %s %s%s" % (PY, _quote(SELF), sub, _HINT["flags"])


# ----------------------------------------------------------------------------- state files

def load_state(paths):
    obj, _, err = read_json(paths.an("state.json"))
    if err or not isinstance(obj, dict):
        return None
    return obj


def save_state(paths, state):
    write_json(paths.an("state.json"), state)


def load_json_file(path, default):
    obj, _, err = read_json(path)
    return default if err else obj


def record_run(paths, state, command, started, note=None):
    runs = state.setdefault("runs", [])
    entry = OrderedDict([("command", command), ("at", now_iso()), ("seconds", round(time.time() - started, 2))])
    if note:
        entry["note"] = note
    runs.append(entry)
    del runs[:-40]
    save_state(paths, state)


TIME_BUDGET = 900       # seconds one case may take in the evaluation
TIME_HALF = 420         # after this: finish the draft in hand, do not expand it
TIME_TIGHT = 650        # after this: finalize now


def clock_line(state, command=None):
    """One line that tells the model how much of the time budget is gone and what that means.

    The clock starts at the first `prepare` of a case; the evaluator's own clock starts a little
    earlier (session start, skill load), so the thresholds leave a margin.
    """
    start = state.get("clock_start") if state else None
    if not start:
        return None
    used = int(time.time() - float(start))
    if command == "finalize":
        # the result is written: what is left to decide is whether there is time to add to it
        if used < TIME_HALF:
            advice = u"时间充裕：结果已写出，可以按“预算”一节加厚后再 check、finalize 一次"
        elif used < TIME_TIGHT:
            advice = u"时间过半：结果已写出，除非发现明显错误，到此为止，直接汇报"
        else:
            advice = u"时间紧：结果已写出，不要再改，直接汇报"
    elif used < TIME_HALF:
        advice = u"时间充裕，按流程继续"
    elif used < TIME_TIGHT:
        advice = u"时间过半：手上的草稿通过 check 后立即 finalize，不要再扩写"
    else:
        advice = u"时间紧：现在就运行 finalize，未完成的部分会如实标注"
    return u"TIME 已用约 %d 秒（从首次 prepare 起算；整轮预算 %d 秒）：%s" % (used, TIME_BUDGET, advice)


def add_clock(out, state, command=None):
    line = clock_line(state, command)
    if line:
        out.add(line)


def load_workspace(paths):
    """State, case and index of a prepared case, or (None, None, None) with a message printed."""
    state = load_state(paths)
    case = load_json_file(paths.an("case_info.json"), None)
    index = load_json_file(paths.an("index.json"), None)
    if state is None or case is None or index is None:
        print("NOT PREPARED: %s has no index. Run first: %s" % (paths.an_dir, cmdline("prepare")))
        return None, None, None
    return state, case, index


def contract_names(case):
    """Field names of the output contract of a loaded case."""
    return [spec["name"] for spec in case["contract"]["fields"]]


def load_shown(paths):
    data = load_json_file(paths.an("shown.json"), {})
    return set(data.get("blocks") or []), data


def save_shown(paths, shown, data):
    data["blocks"] = sorted(shown)
    write_json(paths.an("shown.json"), data)


# ----------------------------------------------------------------------------- prepare

def _chunks_needed(blocks, char_budget=SHOW_CHAR_BUDGET, byte_budget=SHOW_BYTE_BUDGET):
    """How many `show` calls the given blocks take under the character and byte budgets."""
    chars = 0
    nbytes = 0
    for block in blocks:
        if block["type"] == "reference":
            continue
        chars += len(block["text"]) + 24
        nbytes += utf8_len(block["text"]) + 24
    return max(1, int(max(chars / float(char_budget), nbytes / float(byte_budget)) + 0.999))


def _case_password(case_obj):
    if isinstance(case_obj, dict):
        for key in ("password", "pdf_password", "passwd", "user_password"):
            if isinstance(case_obj.get(key), str):
                return case_obj[key]
    return None


def _template_text(template):
    """The draft template as JSON, one section per line so it stays short."""
    lines = ["{", ' "contract": ' + json.dumps(template["contract"], ensure_ascii=False, indent=1).replace("\n", "\n ")
             + ",", ' "notes": {', '  "card": ' + json.dumps(template["notes"]["card"], ensure_ascii=False) + ",",
             '  "sections": [']
    sections = template["notes"]["sections"]
    for i, item in enumerate(sections):
        lines.append("   " + json.dumps(item, ensure_ascii=False) + ("," if i + 1 < len(sections) else ""))
    lines.append("  ],")
    lines.append('  "knowledge_points": ' + json.dumps(template["notes"]["knowledge_points"], ensure_ascii=False))
    lines.append(" },")
    lines.append(' "missing": []')
    lines.append("}")
    return "\n".join(lines)


def cmd_prepare(args):
    started = time.time()
    budget = Budget(args.time_budget)
    paths = resolve_paths(args, for_prepare=True)
    set_hint_paths(paths)
    out = Printer()
    case = load_case(paths.input_dir, explicit_papers=args.paper)
    password = args.password or _case_password(case.get("case"))
    docs = []
    for item in case["materials"]:
        if item["index"]:
            docs.append(extract_material(item, paths.an_dir, budget, backend=args.backend, password=password,
                                         allow_ocr=not args.no_ocr))
    index = build_index(docs)
    sample = " ".join(b["text"] for b in index["blocks"] if b["type"] in READABLE_TYPES)[:200000]
    mismatches = label_mismatches(case["labels"], sample) if sample else []
    state = load_state(paths) or OrderedDict()
    new_hashes = [d["sha256"] for d in index["documents"]]
    if not state.get("clock_start") or state.get("doc_hashes") != new_hashes:
        state["clock_start"] = started  # a re-run of prepare on the same material keeps the first start
    state["version"] = VERSION
    state["paths"] = paths.as_dict()
    state["label_mismatches"] = mismatches
    state["environment"] = OrderedDict([
        ("python", sys.version.split()[0]), ("platform", sys.platform),
        ("extractors_used", sorted(set(d["extractor"] for d in index["documents"] if d.get("extractor"))))])
    state["doc_hashes"] = [d["sha256"] for d in index["documents"]]
    write_json(paths.an("index.json"), index)
    case_info = OrderedDict((k, v) for k, v in case.items())
    write_json(paths.an("case_info.json"), case_info)
    write_text(paths.an("paper.txt"), reading_copy(index))
    write_text(paths.an("outline.md"), outline_text(index) + "\n")
    template = build_template(case, index)
    write_json(paths.an(TEMPLATE_NAME), template)
    shown, shown_data = load_shown(paths)
    if shown_data.get("doc_hashes") != state["doc_hashes"]:
        shown, shown_data = set(), {"doc_hashes": state["doc_hashes"], "cursor": None, "skimmed": 0}
        save_shown(paths, shown, shown_data)
    save_state(paths, state)

    # an honest partial result before any reading, so a run that stops early still leaves one
    early_note = None
    try:
        existing, _, _ = load_draft(paths.an_dir, contract_names(case))
        if existing is None:
            draft = normalize_draft(auto_draft(case, index))
            report = verify(draft, index, case, None)
            result, status = build_result(paths, case, index, draft, report, state, early=True)
            write_outputs(paths, case, index, result, status, report)
            early_note = "EARLY RESULT saved: %s (status=%s, 自动摘录兜底；finalize 会覆盖它)" % (
                paths.out("result.json"), status["state"])
        else:
            early_note = "draft.json already exists and is kept; result.json is left as it is"
    except Exception as exc:  # the early result must never block the run, and a result must exist
        write_text(paths.an("crash.log"), traceback.format_exc())
        minimal_result(paths, case.get("case_id"), contract_names(case), "partial",
                       u"早期结果生成出错（%s: %s），仅保留合同字段骨架" % (type(exc).__name__, exc))
        early_note = "EARLY RESULT reduced to a skeleton after an error (%s: %s); see %s" % (
            type(exc).__name__, exc, paths.an("crash.log"))
    save_pointer(paths)
    record_run(paths, state, "prepare", started)

    stats = index["stats"]
    out.add("%s %s prepare: done in %.1fs" % (PRODUCT, VERSION, time.time() - started))
    out.add("PATHS  input=%s  work=%s  output=%s" % (paths.input_dir, paths.an_dir, paths.out_dir))
    for note in paths.notes:
        out.add("  note: " + note)
    lang = case["language"]
    out.add("CASE   case_id=%s (%s)   output_language=%s (%s)" % (
        case["case_id"], case["case_id_source"], lang["value"] or "?", lang["source"]))
    for message in case["errors"]:
        out.add("  ERROR: " + message)
    for message in case["notes"]:
        out.add("  note: " + message)

    if case["task_text"].strip():
        text = case["task_text"].strip()
        out.add("")
        out.add("===== TASK (%s, %d chars) =====" % (os.path.basename(case["task_file"] or "task"), len(text)))
        limit = 6500
        out.add(text[:limit])
        if len(text) > limit:
            out.add("…(+%d chars; read the rest with the read tool: %s)" % (len(text) - limit, case["task_file"]))
    if case["case"] is not None:
        compact = json.dumps(compact_json(case["case"], 320), ensure_ascii=False, indent=1)
        out.add("")
        out.add("===== CASE.JSON (%s; long strings clipped) =====" % (case["case_file"]))
        out.add(clip(compact, 4200))

    contract = case["contract"]
    out.add("")
    out.add("===== OUTPUT CONTRACT: %d fields (source: %s; shape: %s) =====" % (
        len(contract["fields"]), contract["source"] or "not found", contract["shape"]))
    for i, spec in enumerate(contract["fields"], 1):
        facts = [f for f in (spec.get("type"), "required" if spec["required"] else "optional") if f]
        line = " %d. %s [%s]" % (i, spec["name"], ", ".join(facts))
        if spec.get("description"):
            line += " — " + clip(spec["description"], 260)
        if spec.get("enum"):
            line += "  enum=%s" % json.dumps(spec["enum"], ensure_ascii=False)
        out.add(line)
    for note in contract["notes"]:
        out.add("  note: " + note)
    if contract["files"]:
        out.add("  files named by the contract: " + ", ".join(contract["files"]))
    out.add("  result.json 必须含 case_id 和以上每个字段；字段写在 draft.json 的 contract 里。")

    out.add("")
    out.add("===== MATERIAL: %d document(s) indexed, %d blocks, %d readable, about %d tokens =====" % (
        len(index["documents"]), stats["blocks"], stats["readable_blocks"], stats["est_tokens"]))
    for doc in index["documents"]:
        diag = doc["diag"]
        out.add("DOC %d %s: parse=%s%s" % (doc["doc"], doc["file"], diag["state"],
                                           (" (%s)" % diag["reason"]) if diag.get("reason") else ""))
        for message in (diag.get("errors") or [])[:4]:
            out.add("  ERROR: " + message)
        for message in (diag.get("warnings") or [])[:4]:
            out.add("  warning: " + message)
        for message in (diag.get("human_takeover") or [])[:3]:
            out.add("  human takeover: " + message)
    others = [m for m in case["materials"] if not m["index"]]
    if others:
        out.add("  other files (not indexed): " + ", ".join("%s (%s)" % (m["rel"], m["role"]) for m in others[:12]))
    if case["labels"]:
        out.add("CASE LABELS: " + "; ".join("%s=“%s”" % (l["key"], l["value"]) for l in case["labels"][:8]))
        if mismatches:
            out.add("  LABEL CHECK: 这些标签的用词在论文正文中一次也没出现 → " + "; ".join(
                "%s=“%s”" % (m["key"], m["value"]) for m in mismatches[:6]))
        out.add("  标签只是线索：读完后对照论文实际内容；标签与原文不符时以原文为准，不按标签补造，"
                "并在 missing 里声明：{\"field\": \"%s\", \"kind\": \"conflict\", \"note\": \"论文实际讲的是…\"}。" % (
                    (mismatches or case["labels"])[0]["key"]))
    if case["scope"]:
        out.add("EVIDENCE SCOPE in case.json: " + clip(json.dumps([s["value"] for s in case["scope"]],
                                                                 ensure_ascii=False), 400))
    out.add("")
    out.add("===== OUTLINE (论文自身的章节；引用块号 B###) =====")
    out.add(clip(outline_text(index), 5200))
    kind = index.get("paper_kind") or {}
    if kind.get("kind") == "review":
        # a review has no data or experiments of its own: what the card fields mean there
        out.add(u"PAPER KIND: 看起来是综述（依据：%s）。读完自己判断：不是综述就忽略这几行；"
                u"是综述，它没有自己的数据和实验，卡片各字段这样填：" % u"；".join(kind["signals"]))
        out.add(u"  research_question=综述要回答的问题和覆盖范围；data_materials=综述了哪些体系、文献和年代，"
                u"检索与筛选方式（原文没写就在 missing 声明 not_reported，不算局限）；")
        out.add(u"  methods=综述怎么组织（分类的轴）；key_conditions=各类方法成立或适用的条件；"
                u"main_findings=各方向的共识、分歧和代表性数值；conclusions=作者的总判断与展望；")
        out.add(u"  limitations=这篇综述自身的局限和它指出的空白；preconditions=这些判断依赖的前提。"
                u"不要把“没有做实验”写成局限：综述本来就不做实验。")
    equations = sum(1 for b in index["blocks"] if b["type"] == "equation")
    if equations:
        out.add(u"FORMULAS: 本文有 %d 个公式块。公式的文字层常丢失分式、根号、上下标的结构（三次根号下的分式会读成一串"
                u"符号）：笔记里写公式算什么、编号和位置，以解释它的正文句为证据，不要照 equation 块重写公式。" % equations)

    if index["blocks"]:
        out.add("")
        out.add("===== DRAFT TEMPLATE (%s) =====" % paths.an(TEMPLATE_NAME))
        out.add(clip(_template_text(template), 5200))
        out.add("sections 清单 = 论文正文的全部一级章节；篇幅大的一级章节另列出它的二级小节。可按目录再加其他小节，顺序须与论文一致。")
        out.add("模板里预填的指令是按字段名和字段说明选的；对照合同的说明，不合适就换。每个指令放进结果的内容：")
        for name, meaning in DIRECTIVE_HELP.items():
            out.add("  %-24s %s" % (name, meaning))
        out.add("  字段映射改键名：{\"@notes.card\": {\"研究问题\": \"research_question\", \"局限\": \"limitations\"}}，"
                "左边是合同要的键名（可以是中文），右边是笔记包里的键名")
        out.add("  可读的键：" + "；".join("%s: %s" % (name[len("@notes."):], ", ".join(MAPPABLE[name]))
                                    for name in ("@notes.sections", "@notes.card", "@notes.knowledge_points")))
        for spec in case["contract"]["fields"]:
            proposal, unmatched = pack_directive(spec)
            if proposal and unmatched:
                out.add(u"  %s：说明里点名的“%s”在笔记包里没有对应的键。模板先填了 %s；需要这些键名时"
                        u"改成字段映射（右边选最接近的键），或自己写这个字段。" % (
                            spec["name"], u"、".join(unmatched), proposal))
        out.add("missing kinds: " + ", ".join(MISSING_KINDS.keys()) + "；同一字段可以有多条声明")
    chunks = _chunks_needed(index["blocks"])
    out.add("")
    out.add("===== NEXT =====")
    if not index["blocks"]:
        out.add("论文没有可读文本。不要编造内容：在 %s 的 missing 里逐个声明合同字段（kind=material_missing 或" % paths.an(DRAFT_NAME))
        out.add("cannot_determine，note 写原因），然后运行 %s 和 %s。" % (cmdline("check"), cmdline("finalize")))
    else:
        pending = [d for d in index["documents"] if (d["diag"].get("pages_pending") or [])]
        if pending:
            # (the warning above names the pages; without this line NEXT sent the model on to `show`)
            out.add(u"0. 还有页没读完（见上面的 warning）：先再运行一次 %s ，它从断点继续；提示消失后再往下做。" % cmdline("prepare"))
        if not any(s["kind"] == "body" for s in index["sections"]):
            out.add(u"   目录里没有 [body] 章节（没识别出标题）：笔记按页或按出现顺序组织，并在 missing 里声明 "
                    u"{\"field\": \"sections\", \"kind\": \"cannot_determine\", \"note\": \"未识别出章节标题\"}。")
        out.add("1. 读原文：%s    （重复执行直到出现 END，约 %d 次）" % (cmdline("show"), chunks))
        if stats["est_tokens"] > 60000:
            out.add("   长文：先 %s 通读要点，再对要引用的章节用 show --section S# 精读。" % cmdline("show --skim"))
        out.add("2. 写草稿：用 write 工具写 %s（照上面的模板；每条要点句末加 [@B###] 或 [@B###.句号]）" % paths.an(DRAFT_NAME))
        out.add("3. 校验：%s    有 ERROR 就改草稿再校验" % cmdline("check"))
        out.add("4. 定稿：%s" % cmdline("finalize"))
        out.add("查证据或核实“原文未报告”：%s" % cmdline('find "关键词|keyword"'))
    if early_note:
        out.add(early_note)
    add_clock(out, state)
    out.flush()
    return 0


# ----------------------------------------------------------------------------- show and find

def _parse_block_spec(spec, blocks):
    """'B010-B030,B044' -> ordered list of block ids."""
    ids = [b["id"] for b in blocks]
    numbers = dict((int(b[1:]), b) for b in ids)
    chosen = []
    for part in re.split(r"[,;\s]+", spec.strip()):
        if not part:
            continue
        match = re.match(r"^B?(\d+)(?:\s*[-–~]\s*B?(\d+))?$", part, re.I)
        if not match:
            continue
        first = int(match.group(1))
        last = int(match.group(2)) if match.group(2) else first
        for number in range(first, last + 1):
            if number in numbers and numbers[number] not in chosen:
                chosen.append(numbers[number])
    return chosen


def _skim(block):
    """First sentence plus up to two sentences that carry numbers or signal words."""
    from an_result import CUES
    sents = block.get("sents") or []
    if block["type"] not in ("para", "list", "abstract") or len(sents) <= 2:
        return render_block(block)
    picked = [1]
    for i, (start, end) in enumerate(sents, 1):
        if i == 1:
            continue
        text = block["text"][start:end]
        if (re.search(r"\d", text) or CUES.search(text)) and len(picked) < 3:
            picked.append(i)
    parts = []
    for i in picked:
        start, end = sents[i - 1]
        piece = block["text"][start:end].strip()
        parts.append(piece if i == 1 else "{%d}%s" % (i, piece))
    head = "[%s|%s|skim %d/%d] " % (block["id"], ("p%s" % block["page"]) if block.get("page") else "-",
                                    len(picked), len(sents))
    return head + " ".join(parts)


def cmd_show(args):
    started = time.time()
    paths = resolve_paths(args)
    set_hint_paths(paths)
    state, case, index = load_workspace(paths)
    if state is None:
        return 2
    blocks = index["blocks"]
    by_id = block_map(index)
    sections = section_map(index)
    shown, shown_data = load_shown(paths)
    out = Printer()
    explicit = False
    if args.blocks:
        ids = _parse_block_spec(args.blocks, blocks)
        explicit = True
    elif args.section:
        from an_draft import resolve_section_ref
        sec_id = resolve_section_ref(args.section, index)
        if sec_id is None:
            print("unknown section %r. Sections: %s" % (args.section, ", ".join(s["id"] for s in index["sections"])))
            return 2
        section = sections[sec_id]
        first, last = int(section["first"][1:]), int(section["last"][1:])
        ids = [b["id"] for b in blocks if first <= int(b["id"][1:]) <= last]
        explicit = True
    else:
        start = None
        if args.start:
            match = re.match(r"^B?(\d+)$", args.start.strip(), re.I)
            start = int(match.group(1)) if match else None
        elif shown_data.get("cursor") and not args.restart:
            start = int(shown_data["cursor"][1:])
        ids = [b["id"] for b in blocks if start is None or int(b["id"][1:]) >= start]
    if not ids:
        print("no blocks selected. The index has %d blocks (B001–%s)." % (len(blocks), blocks[-1]["id"] if blocks else "-"))
        return 2
    char_budget = args.max_chars or SHOW_CHAR_BUDGET
    byte_budget = int(SHOW_BYTE_BUDGET * char_budget / float(SHOW_CHAR_BUDGET))
    used = 0
    used_bytes = 0
    printed = []
    last_sec = None
    refs_skipped = 0
    stopped_at = None
    lines = []
    for block_id in ids:
        block = by_id[block_id]
        if block["type"] == "reference" and not args.refs:
            refs_skipped += 1
            continue
        text = _skim(block) if args.skim else render_block(block, full=args.full or (explicit and bool(args.blocks)))
        header = None
        if block["sec"] != last_sec:
            header = section_header(sections[block["sec"]], index)
        cost = len(text) + 1 + ((len(header) + 2) if header else 0)
        cost_bytes = utf8_len(text) + 1 + ((utf8_len(header) + 2) if header else 0)
        if printed and (used + cost > char_budget or used_bytes + cost_bytes > byte_budget):
            stopped_at = block_id
            break
        if header:
            lines.append("")
            lines.append(header)
            last_sec = block["sec"]
        lines.append(text)
        used += cost
        used_bytes += cost_bytes
        printed.append(block_id)
    readable = [b["id"] for b in blocks if b["type"] in READABLE_TYPES]
    out.add("SHOW %s–%s (%d blocks, %d chars) of %s–%s%s" % (
        printed[0] if printed else "-", printed[-1] if printed else "-", len(printed), used,
        blocks[0]["id"], blocks[-1]["id"], "  [skim: 每段只列首句和含数值/信号词的句子]" if args.skim else ""))
    for line in lines:
        out.add(line)
    shown.update(printed)
    if args.skim:
        shown_data["skimmed"] = int(shown_data.get("skimmed") or 0) + len(printed)
    if not explicit:
        shown_data["cursor"] = stopped_at
    save_shown(paths, shown, shown_data)
    seen = sum(1 for b in readable if b in shown)
    out.add("")
    out.add("---")
    add_clock(out, state)
    if refs_skipped:
        out.add("(%d reference entries skipped; add --refs to list them)" % refs_skipped)
    if stopped_at:
        left = [by_id[b] for b in ids[ids.index(stopped_at):] if by_id[b]["type"] != "reference" or args.refs]
        more = _chunks_needed(left, char_budget, byte_budget)
        suffix = ""
        if explicit:
            suffix = " --blocks %s-%s" % (stopped_at, ids[-1]) + (" --full" if args.full else "")
        elif args.skim:
            suffix = " --skim"
        if args.max_chars:
            suffix += " --max-chars %d" % args.max_chars  # the host cut the output once: keep the smaller size
        out.add("NEXT: %s    (continues at %s; about %d more chunk(s); read so far %d/%d blocks)" % (
            cmdline("show" + suffix), stopped_at, more, seen, len(readable)))
    else:
        out.add("END of selection. Read so far %d/%d readable blocks." % (seen, len(readable)))
        if seen >= len(readable) or not explicit:
            out.add("现在写草稿 %s（模板 %s）：先写精简而完整的一份，每次 write 不超过四千字；" % (
                paths.an(DRAFT_NAME), paths.an(TEMPLATE_NAME)))
            out.add("写不下就把 sections、knowledge_points、missing 放进 %s 再写一次。两份都写完立刻运行 %s，通过后 %s。" % (
                paths.an("draft.part2.json"), cmdline("check"), cmdline("finalize")))
    out.flush()
    record_run(paths, state, "show", started)
    return 0


def cmd_find(args):
    started = time.time()
    paths = resolve_paths(args)
    set_hint_paths(paths)
    state, case, index = load_workspace(paths)
    if state is None:
        return 2
    from an_common import norm_match
    query = " ".join(args.query)
    terms = [t.strip() for t in query.split("|") if t.strip()]
    if not terms:
        print('usage: find "term one|term two"   (terms separated by | ; --regex for regular expressions)')
        return 2
    shown, shown_data = load_shown(paths)
    out = Printer()
    hits = []
    counts = OrderedDict((t, 0) for t in terms)
    patterns = []
    for term in terms:
        if args.regex:
            try:
                patterns.append(re.compile(term, re.I))
            except re.error as exc:
                print("bad regular expression %r: %s" % (term, exc))
                return 2
        else:
            patterns.append(norm_match(term))
    for block in index["blocks"]:
        if block["type"] not in READABLE_TYPES and not (args.refs and block["type"] == "reference"):
            continue
        sents = block.get("sents") or [[0, len(block["text"])]]
        for i, (start, end) in enumerate(sents, 1):
            text = block["text"][start:end]
            normal = norm_match(text)
            matched = False
            for term, pattern in zip(terms, patterns):
                ok = bool(pattern.search(text)) if args.regex else (pattern in normal)
                if ok:
                    counts[term] += 1
                    matched = True
            if matched:
                hits.append((block, i, text.strip(), len(sents)))
    out.add("FIND %s → %d sentence(s)" % (" | ".join("%s=%d" % (t, c) for t, c in counts.items()), len(hits)))
    for block, i, text, total in hits[:args.max]:
        ref = "%s.%d" % (block["id"], i) if total > 1 else block["id"]
        page = ("p%s" % block["page"]) if block.get("page") else "-"
        out.add("[%s|%s|%s] %s" % (ref, page, block["sec"], clip(text, 420)))
        shown.add(block["id"])
    if len(hits) > args.max:
        out.add("…%d more hits not listed (use --max N)" % (len(hits) - args.max))
    if not hits:
        out.add("0 hits：可作为“原文未报告”的检索依据——在 missing 里写 kind=not_reported，并把这些词放进 searched。")
    save_shown(paths, shown, shown_data)
    log = load_json_file(paths.an("search_log.json"), [])
    log.append(OrderedDict([("query", query), ("terms", [OrderedDict([("term", t), ("hits", c)])
                                                        for t, c in counts.items()]), ("at", now_iso())]))
    write_json(paths.an("search_log.json"), log[-60:])
    add_clock(out, state)
    out.flush()
    record_run(paths, state, "find", started)
    return 0


# ----------------------------------------------------------------------------- check and finalize

def _print_issues(out, title, issues, limit):
    if not issues:
        return
    out.add("%s (%d)" % (title, len(issues)))
    for issue in issues[:limit]:
        line = "  - [%s] %s: %s" % (issue["code"], issue["path"], issue["message"])
        if issue.get("hint"):
            line += "  → " + issue["hint"]
        out.add(line)
    if len(issues) > limit:
        out.add("  …%d more, see check_report.json" % (len(issues) - limit))


def _report_summary(out, report):
    stats = report["stats"]
    cov = report["coverage"]
    out.add("contract: required %d, filled %d (of these, left to a missing declaration: %d), unfilled %s%s" % (
        cov["required"], cov["filled"], cov["declared_missing"],
        ", ".join(cov["unfilled"] + cov["placeholder"]) or "none",
        (" | missing declarations in all: %d" % len(report["missing"])) if report.get("missing") else ""))
    out.add("anchors: %d refs, %d unresolved → %d evidence entries | numbers: %d checked, %d ok (%d by extending "
            "to a neighbouring sentence), %d failed" % (
                stats["refs"], stats["refs_bad"], len(report["_book"].entries), stats["numbers_checked"],
                stats["numbers_ok"], stats["numbers_extended"], stats["numbers_failed"]))
    if stats.get("support_judged") or stats.get("support_unjudged"):
        # how many statements could be compared with the blocks they cite, word for word; the rest hold
        # too little that the paper also holds (a note in another language than the paper, a short phrase)
        out.add("support: %d judged, %d weak, %d not judgeable (words of each statement against the blocks it cites; "
                "meaning is not checked)" % (stats["support_judged"], stats["support_weak"], stats["support_unjudged"]))
    align = report["alignment"]
    out.add("sections: %d noted of %d main; missing %s; order %s | card fields %d/8 | knowledge points %d" % (
        len(align["noted"]), len(align["expected"]), ", ".join(align["missing"]) or "none",
        "WRONG" if align["out_of_order"] else "ok", report["card_filled"], report["knowledge_points"]["total"]))
    for change in report.get("changes") or []:
        if change.get("action") == "field_map_extra_keys":
            out.add("note: " + change["detail"])
    reading = report["reading"]
    if reading["share"] is not None:
        out.add("reading: %d/%d readable blocks shown (%d%%)" % (
            reading["shown_blocks"], reading["readable_blocks"], int(100 * reading["share"])))


def cmd_check(args):
    started = time.time()
    paths = resolve_paths(args)
    set_hint_paths(paths)
    state, case, index = load_workspace(paths)
    if state is None:
        return 2
    draft, files, problems = load_draft(paths.an_dir, contract_names(case))
    out = Printer()
    for problem in problems:
        if problem.get("error"):
            out.add("JSON ERROR in %s: %s" % (problem["file"], problem["error"]))
        elif problem.get("repaired"):
            out.add("note: %s was repaired on load (%s); fix the file when convenient" % (
                problem["file"], ", ".join(problem["repaired"])))
    if draft is None:
        out.add("CHECK: no usable draft. Write %s (template: %s)." % (paths.an(DRAFT_NAME), paths.an(TEMPLATE_NAME)))
        out.flush()
        return 1
    shown, _ = load_shown(paths)
    report = verify(draft, index, case, shown)
    write_json(paths.an("check_report.json"), public_report(report))
    errors = report["errors"]
    out.add("CHECK %s: %d error(s), %d warning(s)   [draft files: %s]" % (
        "PASSED" if not errors else "FAILED", len(errors), len(report["warnings"]), ", ".join(files)))
    _report_summary(out, report)
    _print_issues(out, "ERRORS — fix these in the draft", errors, 30)
    _print_issues(out, "WARNINGS", report["warnings"], 18)
    out.add("")
    add_clock(out, state)
    if errors:
        out.add("NEXT: 用 edit 工具改 %s，再运行 %s。改不了的字段在 missing 里如实声明。" % (
            paths.an(DRAFT_NAME), cmdline("check")))
        out.add("时间不够时直接运行 %s：结果会标为部分完成并列出未通过项。" % cmdline("finalize"))
    else:
        out.add("NEXT: %s" % cmdline("finalize"))
    out.flush()
    record_run(paths, state, "check", started, "errors=%d warnings=%d" % (len(errors), len(report["warnings"])))
    return 0 if not errors else 1


def cmd_finalize(args):
    started = time.time()
    paths = resolve_paths(args)
    set_hint_paths(paths)
    state, case, index = load_workspace(paths)
    if state is None:
        return 2
    draft, files, problems = load_draft(paths.an_dir, contract_names(case))
    out = Printer()
    shown, _ = load_shown(paths)
    used_auto = False
    if draft is None:
        used_auto = True
        draft_for_result = normalize_draft(auto_draft(case, index))
        report = verify(draft_for_result, index, case, None)
        result, status = build_result(paths, case, index, draft_for_result, report, state, problems, early=True)
        status["reasons"].insert(0, u"没有可用的草稿，结果只含程序自动摘录")
    else:
        report = verify(draft, index, case, shown)
        result, status = build_result(paths, case, index, draft, report, state, problems)
    record_run(paths, state, "finalize", started, "status=%s" % status["state"])
    from an_result import usage_summary
    result["skill_report"]["timing"] = usage_summary(state.get("runs") or [])
    artifacts, written = write_outputs(paths, case, index, result, status, report)
    write_json(paths.an("check_report.json"), public_report(report))
    out.add("FINALIZE: status=%s (%s)" % (status["state"], status["label"]))
    for reason in status["reasons"]:
        out.add("  - " + reason)
    if not used_auto:
        _report_summary(out, report)
    out.add("files in %s:" % paths.out_dir)
    for item in artifacts:
        out.add("  %s%s — %s" % (item["file"], (" (%d bytes)" % item["bytes"]) if item.get("bytes") else "",
                                item["purpose"]))
    out.add("result.json keys: " + ", ".join(written.keys()))
    if report["errors"] and not used_auto:
        _print_issues(out, "STILL FAILING (listed in result.json under uncertainty)", report["errors"], 12)
        out.add("可继续修改草稿后重新运行 check 和 finalize；结果文件会被覆盖。")
    if status["human_takeover"]:
        out.add("human takeover points: %d (see %s.human_takeover)" % (
            len(status["human_takeover"]), "status_detail" if "status_detail" in written else "status"))
    add_clock(out, state, "finalize")
    out.add("向用户汇报：状态、结果文件路径、未通过项与声明缺失的字段。")
    out.flush()
    return 0


# ----------------------------------------------------------------------------- doctor and selftest

def cmd_doctor(args):
    tools = probe_tools()
    paths = resolve_paths(args, create=False)
    out = Printer()
    out.add("%s %s (%s) doctor" % (PRODUCT, VERSION, SKILL_NAME))
    out.add("python %s on %s" % (tools["python"], tools["platform"]))
    out.add("PDF extractors, in the order tried: %s" % (", ".join(tools["pdf_backends"]) or "NONE INSTALLED"))
    out.add("modules: " + (", ".join("%s %s" % kv for kv in sorted(tools["modules"].items())) or "none"))
    out.add("commands: " + (", ".join(sorted(tools["commands"].keys())) or "none"))
    ocr = tools["ocr"]
    out.add("OCR: %s%s" % ("available" if ocr["available"] else "not available",
                           (" (languages: %s; render: %s)" % (", ".join(ocr["languages"][:12]), ocr["render"]))
                           if ocr["available"] else ""))
    out.add("text, Markdown, HTML, XML, LaTeX, DOCX and JSON materials need only the standard library")
    for label, path in (("input", paths.input_dir or "/input"), ("work", paths.work_dir), ("output", paths.out_dir)):
        out.add("%s: %s (%s)" % (label, path, "exists" if path and os.path.isdir(path) else "missing"))
    if not tools["pdf_backends"]:
        out.add("WARNING: a PDF cannot be read here. Install one of: pymupdf, pdfplumber, pdfminer.six, pypdf, "
                "poppler-utils")
    out.flush()
    return 0


def cmd_selftest(args):
    import shutil
    import tempfile
    example = os.path.join(os.path.dirname(HERE), "examples", "minimal")
    if not os.path.isdir(os.path.join(example, "input")):
        print("SELFTEST: example folder not found: %s" % example)
        return 2
    root = tempfile.mkdtemp(prefix="anchornote_selftest_")
    try:
        ns = argparse.Namespace(input=os.path.join(example, "input"), work=os.path.join(root, "work"),
                                out=os.path.join(root, "output"), paper=None, backend=None, password=None,
                                no_ocr=True, time_budget=40)
        import contextlib
        import io
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            cmd_prepare(ns)
            shutil.copyfile(os.path.join(example, "draft.example.json"),
                            os.path.join(root, "work", "an", DRAFT_NAME))
            code = cmd_check(ns)
            cmd_finalize(ns)
        result, _, err = read_json(os.path.join(root, "output", "result.json"))
        problems = []
        if err:
            problems.append("result.json unreadable: %s" % err)
        else:
            if code != 0:
                problems.append("check reported errors on the example draft")
            if result.get("status", {}).get("state") != "success":
                problems.append("status is %r, expected success" % result.get("status", {}).get("state"))
            if not result.get("evidence"):
                problems.append("no evidence entries")
            for row in result.get("evidence") or []:
                if not row.get("quote"):
                    problems.append("evidence %s has no quote" % row.get("ref"))
        if problems:
            print("SELFTEST FAILED: " + "; ".join(problems))
            print(sink.getvalue()[-1500:])
            return 1
        print("SELFTEST PASSED: prepare, check and finalize ran on the bundled example; status=success, "
              "%d evidence entries, all quotes copied from the source" % len(result["evidence"]))
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ----------------------------------------------------------------------------- main

def build_parser():
    parser = argparse.ArgumentParser(prog="anchornote.py", description="%s %s: structured, anchored paper notes"
                                     % (PRODUCT, VERSION))
    sub = parser.add_subparsers(dest="command")

    def common(p):
        p.add_argument("--input", help="case folder (default /input)")
        p.add_argument("--work", help="work folder (default /app/work)")
        p.add_argument("--out", help="output folder (default /app/output)")

    p = sub.add_parser("prepare", help="read the case, index the paper, save an early partial result")
    common(p)
    p.add_argument("--paper", action="append", help="paper file to use instead of discovery (repeatable)")
    p.add_argument("--backend", help="force one PDF extractor: pymupdf, pdfplumber, pdfminer, pypdf, pdftotext")
    p.add_argument("--password", help="password of an encrypted PDF")
    p.add_argument("--no-ocr", action="store_true", help="do not run OCR on pages without text")
    p.add_argument("--resume", action="store_true", help="continue OCR that an earlier prepare did not finish")
    p.add_argument("--time-budget", type=float, default=50.0, help="seconds this command may use (default 50)")
    p.set_defaults(func=cmd_prepare)

    p = sub.add_parser("show", help="print the next chunk of the paper with block ids")
    common(p)
    p.add_argument("--from", dest="start", help="start at this block, for example B120")
    p.add_argument("--blocks", help="print these blocks, for example B030-B045,B060")
    p.add_argument("--section", help="print one section, for example S5")
    p.add_argument("--skim", action="store_true", help="first sentence and key sentences only (long papers)")
    p.add_argument("--full", action="store_true", help="do not clip tables and figure text")
    p.add_argument("--refs", action="store_true", help="include reference entries")
    p.add_argument("--restart", action="store_true", help="start again from the first block")
    p.add_argument("--max-chars", type=int, help="characters in one chunk (default %d)" % SHOW_CHAR_BUDGET)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("find", help='search sentences: find "term one|term two"')
    common(p)
    p.add_argument("query", nargs="+")
    p.add_argument("--regex", action="store_true")
    p.add_argument("--refs", action="store_true", help="also search reference entries")
    p.add_argument("--max", type=int, default=30)
    p.set_defaults(func=cmd_find)

    p = sub.add_parser("check", help="check the draft: anchors, numbers, contract, section order")
    common(p)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("finalize", help="write result.json and the note files")
    common(p)
    p.set_defaults(func=cmd_finalize)

    p = sub.add_parser("doctor", help="list the extractors and folders available here")
    common(p)
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("selftest", help="run the bundled example end to end")
    p.set_defaults(func=cmd_selftest)
    return parser


def minimal_result(paths, case_id, field_names, state, reason):
    """Write a result.json that holds case_id, every contract field as null, and an honest status."""
    labels = {"failed": u"运行失败", "partial": u"部分完成"}
    payload = OrderedDict([("case_id", case_id)])
    for name in field_names or []:
        if name not in ("status", "uncertainty"):
            payload[name] = None
    status = OrderedDict([
        ("state", state), ("label", labels.get(state, state)), ("reasons", [reason]),
        ("contract", OrderedDict([("required", len(field_names or [])), ("filled", 0),
                                  ("unfilled", list(field_names or []))])),
        ("human_takeover", [u"查看 %s 中的 crash.log；合同字段均未填写，需重新运行或人工整理" % paths.an_dir])])
    payload["status"] = state
    payload["status_detail"] = status
    payload["uncertainty"] = [OrderedDict([("kind", "run_failed"),
                                           ("detail", u"%s；没有编造任何内容" % reason)])]
    payload["sources"] = []
    payload["change_records"] = [OrderedDict([("step", "run"), ("action", "error"), ("detail", reason)])]
    payload["skill_report"] = OrderedDict([("skill", SKILL_NAME), ("product", "%s %s" % (PRODUCT, VERSION))])
    write_json(paths.out("result.json"), payload)
    return payload


def _emergency_result(args, command, exc):
    """If prepare or finalize crashes, leave a result.json that says so instead of nothing."""
    try:
        paths = resolve_paths(args, for_prepare=(command == "prepare"))
        target = paths.out("result.json")
        write_text(paths.an("crash.log"), traceback.format_exc())
        if command == "finalize" or not os.path.isfile(target):
            case_id = None
            names = []
            info = load_json_file(paths.an("case_info.json"), None)
            if info:
                case_id = info.get("case_id")
                names = [spec["name"] for spec in (info.get("contract") or {}).get("fields") or []]
            if case_id is None and paths.input_dir:
                try:
                    case = load_case(paths.input_dir)
                    case_id = case.get("case_id")
                    names = contract_names(case)
                except Exception:
                    pass
            minimal_result(paths, case_id, names, "failed",
                           u"%s 命令异常中止：%s: %s" % (command, type(exc).__name__, exc))
    except Exception:
        pass


def main(argv=None):
    setup_console()
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        return args.func(args)
    except SystemExit:
        raise
    except Exception as exc:
        tail = traceback.format_exc().strip().split("\n")[-6:]
        print("ERROR in %s: %s: %s" % (args.command, type(exc).__name__, exc))
        print("\n".join(tail))
        if args.command in ("prepare", "finalize"):
            _emergency_result(args, args.command, exc)
            print("A result.json with status=failed was written so the run leaves an honest record.")
            print(u"下一步：原样重试这条命令一次；仍失败就如实汇报，不要自己拼 result.json。")
        else:
            # check, show and find change nothing on disk: the early result and the draft are still there
            print(u"下一步：原样重试一次；仍失败就跳过 %s，继续后面的步骤，最后照常运行 finalize。" % args.command)
        return 2


if __name__ == "__main__":
    sys.exit(main())
