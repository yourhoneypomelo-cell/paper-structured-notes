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
import glob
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
import an_guide  # noqa: E402
from an_draft import AUTO_NAME  # noqa: E402
from an_verify import public_report, verify  # noqa: E402

PY = "python3" if os.name != "nt" else "python"
SELF = os.path.abspath(__file__)
_HINT = {"flags": ""}


def _quote(path):
    # (a backslash is an escape in a POSIX shell, and Python on Windows takes forward slashes)
    path = path.replace("\\", "/") if os.name == "nt" else path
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
    elif command == "step":
        if used < TIME_HALF:
            advice = u"时间充裕，照 step 给出的这一步做"
        elif used < TIME_TIGHT:
            advice = u"时间过半：每步写短一些（要点 2 条即可），不要回头改已经收下的步骤"
        else:
            advice = u"时间紧：现在就运行 finalize，没写的步骤保留程序的选择"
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
    # Guided mode: a complete draft of the program's own choice and the plan of units. A weak model that
    # writes nothing still ends with this draft; one that follows `step` replaces it unit by unit.
    guide = guided_draft = None
    try:
        baseline = an_guide.baseline_draft(case, index)
        previous = load_json_file(paths.an(GUIDE_NAME), None)
        if isinstance(previous, dict) and previous.get("doc_hashes") == state["doc_hashes"]:
            guide = previous        # a second prepare on the same material keeps what was accepted
        else:
            guide = OrderedDict([("version", 2), ("doc_hashes", state["doc_hashes"]),
                                 ("units", an_guide.plan_units(case, index, baseline)), ("open", None),
                                 ("tries", OrderedDict()), ("misses", OrderedDict()), ("accepted", OrderedDict()),
                                 ("source", OrderedDict()), ("clock", OrderedDict())])
            for stale in glob.glob(os.path.join(paths.an_dir, "units", "*.txt")):
                try:
                    os.remove(stale)        # units written for another paper are not handed in for this one
                except OSError:
                    pass
            state["finalized"] = False
        write_json(paths.an(BASELINE_NAME), baseline)
        guided_draft = _save_guide(paths, guide, baseline)
    except Exception:
        write_text(paths.an("crash.log"), traceback.format_exc())
        guide = guided_draft = None
    shown, shown_data = load_shown(paths)
    if shown_data.get("doc_hashes") != state["doc_hashes"]:
        shown, shown_data = set(), {"doc_hashes": state["doc_hashes"], "cursor": None, "skimmed": 0}
        save_shown(paths, shown, shown_data)
    state["mode"] = "guided" if guide is not None and not getattr(args, "manual", False) else "manual"
    save_state(paths, state)

    # an honest partial result before any reading, so a run that stops early still leaves one
    early_note = None
    try:
        hand = [f for f in glob.glob(os.path.join(paths.an_dir, "draft*.json"))
                if os.path.basename(f) not in (TEMPLATE_NAME, AUTO_NAME)]
        if not hand:
            draft = normalize_draft(_copy(guided_draft) if guided_draft is not None else auto_draft(case, index),
                                    contract_names(case))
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
    # Guided mode prints the case in brief: every line a weak model reads and does not need is one more
    # thing it may act on. The full print (task, case.json, outline, template) comes with --manual.
    guided = guide is not None and not getattr(args, "manual", False)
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
        limit = 1200 if guided else 6500
        out.add(text[:limit])
        if len(text) > limit:
            out.add("…(+%d chars; read the rest with the read tool: %s)" % (len(text) - limit, case["task_file"]))
    if case["case"] is not None and not guided:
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
            line += " — " + clip(spec["description"], 100 if guided else 260)
        if spec.get("enum"):
            line += "  enum=%s" % json.dumps(spec["enum"], ensure_ascii=False)
        out.add(line)
    for note in contract["notes"]:
        out.add("  note: " + note)
    if contract["files"]:
        out.add("  files named by the contract: " + ", ".join(contract["files"]))
    if guided:
        out.add(u"  result.json 由程序写出，含 case_id 和以上每个字段；你只做下面 PLAN 里的步骤。")
    else:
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
        if guided:
            out.add(u"  标签只是线索，以论文实际内容为准，不按标签补造；标签与原文不符时，程序会在结果里记为材料冲突。")
        else:
            out.add("  标签只是线索：读完后对照论文实际内容；标签与原文不符时以原文为准，不按标签补造，"
                    "并在 missing 里声明：{\"field\": \"%s\", \"kind\": \"conflict\", \"note\": \"论文实际讲的是…\"}。" % (
                        (mismatches or case["labels"])[0]["key"]))
    if case["scope"]:
        out.add("EVIDENCE SCOPE in case.json: " + clip(json.dumps([s["value"] for s in case["scope"]],
                                                                 ensure_ascii=False), 400))
    out.add("")
    kind = index.get("paper_kind") or {}
    if guided:
        # the plan below lists the sections; here only what each document is
        for line in outline_text(index).split("\n"):
            if line.startswith(("DOC ", "REFERRED TO BUT NOT EXTRACTED")) or line.strip().startswith("title:"):
                out.add(clip(line, 300))
        if kind.get("kind") == "review":
            out.add(u"PAPER KIND: 看起来是综述（依据：%s）。读完自己判断：不是综述就忽略这一行；"
                    u"是综述，写卡片的那一步会说明各字段怎么填。" % u"；".join(kind["signals"]))
    else:
        out.add("===== OUTLINE (论文自身的章节；引用块号 B###) =====")
        out.add(clip(outline_text(index), 5200))
    if kind.get("kind") == "review" and not guided:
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
    if equations and guided:
        out.add(u"FORMULAS: 本文有 %d 个公式块，文字层可能丢失分式、根号和上下标的结构；遇到公式的那一步会说明怎么记。" % equations)
    if equations and not guided:
        out.add(u"FORMULAS: 本文有 %d 个公式块。公式的文字层常丢失分式、根号、上下标的结构（三次根号下的分式会读成一串"
                u"符号）：结构读得全时笔记里写出公式本体和变量含义；读不全时不写成可计算的式子，用文字说明各部分算什么，"
                u"注明“文字层缺失结构，精确形式需看原文版面”；出处用公式块和解释它的正文句。" % equations)

    if not guided:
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
    if guided:
        out.add(u"TIME 已用约 %d 秒（从首次 prepare 起算；整轮预算 %d 秒）" % (
            int(time.time() - float(state.get("clock_start") or time.time())), TIME_BUDGET))
        _guided_next(out, paths, case, index, guide)     # the next command is the last thing printed
    else:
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


def _guided_back(paths, state, case, index):
    """The line that sends a reader of `show` back to the guided steps; None in the hand-written flow."""
    mode = state.get("mode")
    if mode == "manual":
        return None
    guide = load_json_file(paths.an(GUIDE_NAME), None)
    if not isinstance(guide, dict) or (mode is None and os.path.isfile(paths.an(DRAFT_NAME))):
        return None
    zh = an_guide.notes_language(case, index) == "zh"
    ids = [unit["id"] for unit in guide.get("units") or []]
    open_id = guide.get("open")
    if open_id in ids:
        if zh:
            return u"读够了就回到第 %d 步（%s）：用那一步输出最后的 step 命令，把这一步的内容和命令一起交上去。" % (
                ids.index(open_id) + 1, open_id)
        return u"When you have read enough, go back to step %d (%s): run the step command printed at the end of that step, with this step's content." % (
            ids.index(open_id) + 1, open_id)
    if ids and all(uid in (guide.get("source") or {}) for uid in ids):
        return (u"各步都已完成：现在运行 %s" if zh else u"All steps are done: now run %s") % cmdline("finalize")
    return (u"现在运行 %s ，它给出第 1 步的原文、写法和要运行的命令。" if zh
            else u"Now run %s ; it prints step 1 with its source, how to write it and the command to run.") % cmdline("step")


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
    guided_back = _guided_back(paths, state, case, index)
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
        if guided_back:
            out.add(guided_back)
    else:
        out.add("END of selection. Read so far %d/%d readable blocks." % (seen, len(readable)))
        if guided_back:
            out.add(guided_back)
        elif seen >= len(readable) or not explicit:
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


# ----------------------------------------------------------------------------- guided mode

GUIDE_NAME = "guide.json"
BASELINE_NAME = "baseline.json"
CLOCK_MARGIN = 60       # the evaluator's clock starts before the first prepare (session start, skill load)
STEP_RESERVE = 60       # seconds kept for finalize and the closing report
STEP_DEFAULT = 45       # seconds one step is taken to cost before any was measured
MUST_KINDS = ("fields", "card")     # units done first when time will not reach for all of them


def _must_kinds(baseline):
    """The units done first when time is short: the terms too when a contract field is made of them.

    (Qwen v8.3 on zh-novelty: the clock left the terms unit out, and key_terms kept the program's fragments.)
    """
    contract = (baseline or {}).get("contract") or {}
    holds_terms = any(isinstance(v, str) and v.strip().startswith("@notes.knowledge_points") for v in contract.values())
    return MUST_KINDS + (("terms",) if holds_terms else ())


# how to repair a fault in the words of a unit (the hints of `check` speak of the JSON draft)
GUIDED_HINTS = {
    "card_field_empty": u"在这个字段的冒号后面写一两句并带出处；原文确实没有，就写：未报告（查过：词1、词2）",
    "contract_field_empty": u"在“字段名：”后面写内容并带出处；原文确实没有，就写：未报告（查过：词1、词2）",
    "key_note_unanchored": u"在这一条的句末加上出处 [@块号.句号]，块号用前面“原文”里出现过的",
    "anchor_unknown_block": u"这个块号不存在。原文每块开头的方括号里是块号：[B037|p5] 的出处写作 [@B037.句号]",
    "anchor_sentence_range": u"这一块没有这么多句。句号是原文里 {2}、{3} 这样的数字，第一句是 1；拿不准就只写 [@块号]",
    "number_not_in_evidence": u"这个数不在你引的那句原文里：把出处换成含这个数的那一句，或照原文把数改对",
    "number_not_in_source": u"原文里没有这个数：照原文写，不换算、不四舍五入；自己算的数去掉",
    "summary_number_unsupported": u"“概括”里的数必须是本节原文里有的：照原文写，或把数去掉",
}

RULES = {
    "zh": {
        "source": u"--- 原文：[B037|p5] 是块号和页码；{2} 是这一块第 2 句的开头；带 table、caption、equation、figtext 的块不是正文 ---",
        "how": u"--- 这一步怎么写（只做这一件事）---",
        "abstract": u"--- 摘要（全文的概览，可以引用）---",
        "section": [
            u"1. “要点”每条一行，以“- ”开头：一句话只写一个事实（做了什么、在什么条件下、得到多少、说明什么），句末写出处 [@块号.句号]；概括几项（如三项贡献）时，出处要覆盖每一项。",
            u"2. 出处只用上面原文里的块号。{2} 表示第 2 句，第一句是 1；一块只有一句就写 [@块号]。数字和单位照原文写，不换算；英文原文里的数词写成阿拉伯数字（two → 2）。",
            u"3. 每节写 3 到 6 条要点，长节和结果节可写到 10 条：数据、方法条件、主要数值、结论各有着落。原句里的限定词（“约”“可能”“部分”“在…条件下”）要保留；原句指代不明（如“训练需要一天以上”没说是哪个模型）时不替原文认定，写“原文指代不明”。",
            u"4. “概括”写一句总括，不带出处；“承接”写这一节和前后章节的关系，一句；“作用”写这一节在本文论证里具体做了什么（一句，用本文的内容，不要只留“提出问题并交代背景”这类通用话）。",
            u"5. 下面已填好程序按原句挑的要点：把每条改写成你自己的一句话（更短、更清楚），也可以换成更要紧的句子。",
        ],
        "several": u"   这一步有 %d 节：每个以“## ”开头的行下面，各写各的要点、概括、承接。",
        "recap": u"--- 各节要点（只根据上面的摘要、这些要点和前面读过的原文来写）---",
        "leads": u"--- 程序找到的线索（只是线索：对照原文核对；确实前后不能同时成立的数，或编号、交叉引用的错误，写进“存疑与冲突”）---",
        "card": [
            u"1. 八个字段逐个处理。原文里有：写一两句，句末带出处 [@块号.句号]。原文里没有：保留“未报告（查过：…）”，这就是正确答案，不要编。",
            u"2. “主要发现”3 到 5 条，每条一行，以“- ”开头：写清对象、条件、指标和数值（数字单位照原文），保留原句的限定词。",
            u"3. “关键条件”写让结论成立的方法条件和参数；“成立前提”写结论在什么范围或假设下才成立。",
            u"4. “局限”写研究本身的限制（样本、指标效度、因果识别、适用范围），每条开头标【作者自述】（原文明说的）或【读者推断】（你从原文看出的，也要带出处）；图表读不清这类阅读问题不是局限。",
            u"5. 出处用上面摘要里的块号或各节要点后面的 [@…]。下面已填好程序按原句挑的内容：逐个字段核对，改写成你自己的话。",
            u"6. “存疑与冲突”：论文自己前后不能同时成立的数或说法（总数与分组之和、表格与正文、摘要与正文），每条一行，写清两处各是多少、差多少，带两处出处；能互相解释的（如 950 训练加 50 验证是 1000 的划分）不算，任务说明或标签与论文不符也不算；没发现就保留“- 无”。",
            u"7. “未交代”：理解或复用结论必需、原文却没说明的口径（样本或分组怎么界定、数据截至何时、用的软件和参数），每条一行写清缺什么，句末写（查过：词1、词2）；没有就保留“- 无”。",
        ],
        "terms": [
            u"1. 每行一条，以“- ”开头，竖线分四栏：- 术语 | 别名 | 类型 | 一句说明 [@块号.句号]。没有别名，那一栏空着。",
            u"2. 类型只用这七个词之一：concept、method、variable、dataset、metric、finding、condition。",
            u"3. 写 10 到 15 条全文最要紧的概念、方法、变量、指标、数据集和分组。缩写和全称算同一条：一个写在术语栏，另一个写在别名栏；同一个东西的不同叫法（含中英文）并成一条。相关但不同的概念、不同的指标（如 MAE 与 RMSE）不是别名；原文没有展开的缩写不要自己展开。",
            u"4. “一句说明”用你自己的话写它在本文里指什么或怎么用，出处用前面各步原文里见过的块号。下面是程序从关键词和缩写里挑的：核对、改写、增删。",
        ],
        "terms_example": u"   格式示意（块号换成真实的）：- 费托合成 | FTS, Fischer-Tropsch synthesis | method | 把合成气转化为液体烃 [@块号.句号]",
        "fields_head": u"--- 这几个合同字段要你写 ---",
        "fields": [
            u"1. 每个字段一行：字段名：内容。事实句的句末带出处 [@块号.句号]，用上面摘要里的块号或各节要点后面的出处。",
            u"2. 说明里有字数上限的照办（出处不算字数）。数字和单位照原文写。",
            u"3. 字段要的东西原文里没有：写 字段名：未报告（查过：词1、词2），词用原文的语言。这是正确答案，不要编。拿不准先查：%s",
            u"4. 概述、摘要类字段：说明里列出的每一项（如研究问题、做法、主要结论）都要写到，主要结论带关键数值。",
        ],
        "review": u"   本文看起来是综述（你读下来不是，就忽略这一行）：“数据与材料”写综述了哪些体系、文献和年代；“方法”写综述怎么分类组织；"
                  u"“主要发现”写各方向的共识、分歧和代表性数值；综述不做实验，不要把“没有做实验”写成局限。",
        "equation": u"   原文里有 equation 块：公式的文字层常丢失分式、根号、上下标。结构读得全时，要点里写出公式本体，逐个说明变量；求和、连乘、根号、分式的结构读不全时，不要写成可以直接计算的式子，用文字说明分子、分母和各变量各算什么，写明“文字层缺失结构，精确形式需看原文版面”，并在“存疑与冲突”里记一条。版面上散落的数字不要当成公式编号。出处用公式块和解释它的正文句。",
        "table": u"   table 块里 {2} 是第 2 行，| 分隔单元格；引用表格的某一行写 [@块号.行号]。先看表题和表注对列、符号和差值方向的定义（如“均差=组2−组1”），按定义写；结果表的关键数值（最优值、对比基线、提升幅度）写进要点。写“最高”“最优”“优于”之前，把同一行或同一列的数逐个比一遍；正文说的百分比和按表算出的不一致，就写进“存疑与冲突”。",
        "raised": u"   原文里的 ^ 表示后面的字符在原文里是上标：10^5 是 10 的 5 次方，词尾的 ^12 多是引文号。",
        "run": u"--- 现在运行下面这一条命令：两行 %s 之间是这一步的内容，改成你写的；思考从简，直接运行 ---",
        "file": u"--- 现在做两件事：1）用 write 工具把下面两条横线之间的内容（改成你写的）写进文件 %s ；2）运行 %s ---",
        "keep_going": u"（这一轮还没做完：所有步骤做完、运行完 finalize 之前，不要只用文字回复，每次都直接运行命令。）",
        "english": None,
    },
    "en": {
        "source": u"--- Source: [B037|p5] is the block id and page; {2} opens sentence 2 of that block; blocks marked table, caption, equation or figtext are not running text ---",
        "how": u"--- How to write this step (do only this) ---",
        "abstract": u"--- Abstract (the whole paper in brief; it may be cited) ---",
        "section": [
            u"1. One point per line under 'points:', starting with '- ': one sentence, one fact (what was done, under which condition, how much, what it shows), ending with its anchor [@block.sentence]; a line that sums up several items (three contributions) cites each of them.",
            u"2. Use only block ids from the source above. {2} means sentence 2, the first sentence is 1; a block with one sentence is cited as [@B037]. Copy numbers and units as printed.",
            u"3. Write 3 to 6 points per section, up to 10 for long and results sections: data, method conditions, main values and conclusions each get a point. Keep the qualifiers of the source sentence (about, may, some, under ...); when a sentence does not say what it refers to (a training time without the model), do not decide for it: write that the paper leaves it open.",
            u"4. 'summary': one sentence, no anchor. 'link': how this section relates to its neighbours, one sentence. 'role': what this section does in this paper's argument, one sentence in the paper's own terms, not a generic phrase such as 'states the problem'.",
            u"5. The points below are sentences the program picked: rewrite each in your own words (shorter, clearer), or replace it with a more important one.",
        ],
        "several": u"   This step has %d sections: write points, summary and link under each line that starts with '## '.",
        "recap": u"--- Points noted so far (write only from these and from the source you have read) ---",
        "leads": u"--- Leads the program found (leads only: check them in the paper; numbers that cannot both hold, and wrong numbering or cross-references, go into 'conflicts') ---",
        "card": [
            u"1. Take the eight fields one by one. In the paper: one or two sentences ending with an anchor [@block.sentence]. Not in the paper: keep 'not reported (searched: ...)'. That is the correct answer; do not invent.",
            u"2. 'main findings': 3 to 5 lines starting with '- ', each with object, condition, measure and value (numbers and units as printed), qualifiers kept.",
            u"3. 'key conditions': the method conditions and parameters the conclusions depend on. 'preconditions': the range or assumptions within which the conclusions hold.",
            u"4. Limitations are limits of the study itself (sample, validity of a measure, causal claims, scope); each starts with [stated by the authors] or [reader's inference] (an inference needs an anchor too). A figure that cannot be read is no limitation of the study.",
            u"5. Take anchors from the points above. The content below is the program's pick of sentences: check each field and rewrite it in your own words.",
            u"6. 'conflicts': numbers or statements of the paper that cannot both hold (a total against the sum of its groups, a table against the text, the abstract against the body), one per line, with both values, the difference and both anchors. Two figures that explain each other (950 for training and 50 for validation out of 1000) are no conflict, nor is a task label that does not fit the paper; keep '- none' when you found none.",
            u"7. 'unstated': what a reader needs to reuse the conclusions and the paper does not say (how a sample or group was drawn, the date of the data, the software and settings), one per line, ending with (searched: word1, word2); keep '- none' when there is nothing.",
        ],
        "terms": [
            u"1. One line each, starting with '- ', four columns: - term | aliases | type | one sentence [@block.sentence]. Leave aliases empty when there are none.",
            u"2. type is one of: concept, method, variable, dataset, metric, finding, condition.",
            u"3. Write the 10 to 15 most important concepts, methods, variables, metrics, datasets and groups. An abbreviation and its full form are one line: one as the term, the other as an alias; other names of the same thing (in either language) join that line. Related but different concepts or measures (MAE and RMSE) are not aliases; do not expand an abbreviation the paper does not expand.",
            u"4. The sentence says in your own words what the term means or does in this paper. The lines below come from keywords and abbreviations: check, rewrite, add, remove.",
        ],
        "terms_example": u"   Format (use a real block id): - Fischer-Tropsch synthesis | FTS | method | turns syngas into liquid hydrocarbons [@block.sentence]",
        "fields_head": u"--- Contract fields for you to write ---",
        "fields": [
            u"1. One line per field: name: content. Factual sentences end with an anchor [@block.sentence] taken from the points above.",
            u"2. Keep to a stated length limit (anchors do not count). Copy numbers and units as printed.",
            u"3. When the paper does not hold what a field asks for, write name: not reported (searched: word1, word2), in the paper's language. That is the correct answer; do not invent. To check first: %s",
            u"4. An overview or summary field covers every item its description lists (for example question, method, main conclusions), the main conclusions with their key values.",
        ],
        "review": u"   This paper looks like a review (ignore this line if it is not): 'data and materials' is what systems, papers and years it covers; 'methods' is how it is organised; "
                  u"'main findings' are the agreements, disagreements and representative numbers; a review runs no experiments, so that is not a limitation.",
        "equation": u"   The source holds equation blocks: the text layer of a formula often loses fractions, roots and indices. Write the formula itself when its structure reads whole, and say what each variable is; when a sum, product, root or fraction cannot be read, do not write a formula one could compute with: say in words what the numerator, the denominator and each variable are, write 'the text layer lost the structure; see the page for the exact form', and add a line to 'conflicts'. Do not take a stray number of the layout for an equation number. Anchor it to the equation block and the sentence that explains it.",
        "table": u"   In a table block {2} is row 2 and | separates the cells; cite one row as [@block.row]. Read first how the caption and the table note define the columns, signs and the direction of a difference (for example 'mean difference = group 2 - group 1'); put the key values of a results table (best value, baseline, gain) into the points. Before writing 'best', 'highest' or 'better than', compare every value of that row or column; a percentage in the text that the table's values do not bear out goes into 'conflicts'.",
        "raised": u"   A ^ in the source means the next characters are raised in the paper: 10^5 is ten to the fifth, a ^12 at the end of a word is mostly a citation number.",
        "run": u"--- Now run this one command: the lines between the two %s are this step's content, replace them with yours; think briefly, then run it ---",
        "file": u"--- Now do two things: 1) with the write tool, put the lines between the two rules below (replaced with yours) into the file %s ; 2) run %s ---",
        "keep_going": u"(The run is not done: until every step is done and finalize has run, do not answer in words only; run the command each time.)",
        "english": u"The task asks for notes in English: write every note line in English.",
    },
}


def _copy(obj):
    return json.loads(json.dumps(obj, ensure_ascii=False), object_pairs_hook=OrderedDict)


def is_blank_value(value):
    from an_common import is_blank
    return is_blank(value)


def _unit_file(paths, unit):
    return os.path.join(paths.an_dir, "units", unit["id"] + ".txt")


def _save_guide(paths, guide, baseline):
    """Write the plan and the draft as it stands (the program's choice with the accepted units). Returns the draft."""
    write_json(paths.an(GUIDE_NAME), guide)
    draft = an_guide.compose(baseline, guide["units"], guide["accepted"], guide["source"])
    if guide.get("refuse"):
        draft["refuse"] = guide["refuse"]
    write_json(paths.an(AUTO_NAME), draft)
    return draft


def _stdin_text(wait=1.5):
    """The text handed in on standard input (a here-document), or an empty string when there is none.

    A harness may leave standard input open and silent, and a read that waits for its end would then hang
    the command. The read therefore runs on the raw descriptor in a thread and is given up after a short
    wait. (DeepSeek Harness runs commands with standard input closed, so there the answer is immediate.)
    """
    try:
        if sys.stdin is None or os.isatty(0):
            return u""
    except (OSError, ValueError, AttributeError):
        return u""
    import threading
    chunks = []
    done = threading.Event()

    def pump():
        try:
            while sum(len(chunk) for chunk in chunks) < 400000:
                data = os.read(0, 65536)
                if not data:
                    break
                chunks.append(data)
        except OSError:
            pass
        done.set()

    thread = threading.Thread(target=pump)
    thread.daemon = True
    thread.start()
    done.wait(wait)
    if not done.is_set() and chunks:
        done.wait(4.0)      # text is arriving: let it end
    raw = b"".join(chunks)
    for encoding in ("utf-8", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def _hand_in_route():
    """'stdin' where a here-document works (a POSIX shell), else 'file'. ANCHORNOTE_HANDIN overrides."""
    forced = (os.environ.get("ANCHORNOTE_HANDIN") or "").strip().lower()
    if forced in ("stdin", "file"):
        return forced
    return "stdin" if (os.name != "nt" or os.environ.get("MSYSTEM") or os.environ.get("SHELL")) else "file"


def _hand_in_lines(paths, unit, template, lang):
    """The closing lines of a step: the one command (or the two actions) that hand the unit in."""
    words = RULES[lang]
    if _hand_in_route() == "stdin":
        return ([words["run"] % an_guide.END_MARK, u"%s <<'%s'" % (cmdline("step"), an_guide.END_MARK)]
                + list(template) + [an_guide.END_MARK])
    return [words["file"] % (_unit_file(paths, unit), cmdline("step")), u"-----"] + list(template) + [u"-----"]


def _unit_rules(unit, case, index, draft, lang):
    """The few rules of one unit, printed with it: a rule is read where it applies."""
    words = RULES[lang]
    lines = [words["how"]]
    if unit["kind"] == "section":
        lines += words["section"]
        if len(unit["secs"]) > 1:
            lines.insert(4, words["several"] % len(unit["secs"]))
    elif unit["kind"] == "card":
        lines += words["card"]
        if (index.get("paper_kind") or {}).get("kind") == "review":
            lines.append(words["review"])
    elif unit["kind"] == "terms":
        lines += words["terms"]
        if not draft["notes"]["knowledge_points"]:
            lines.append(words["terms_example"])
    else:
        lines += words["fields"][:2] + [words["fields"][2] % cmdline(u'find "词1|词2"' if lang == "zh" else 'find "word1|word2"')]
        lines += words["fields"][3:]
    if words["english"]:
        lines.append(words["english"])
    return lines


def _guided_next(out, paths, case, index, guide):
    lang = an_guide.notes_language(case, index)
    units = guide["units"]
    marks = {"model": u" 已写", "model-repaired": u" 已写（去掉了有问题的部分）", "program": u" 保留程序的选择",
             "confirmed": u" 交回的是程序的原句"}
    out.add("")
    out.add(u"===== PLAN：共 %d 步，每步运行一条命令 =====" % len(units))
    for number, unit in enumerate(units, 1):
        out.add(u" %2d. %-6s %s%s" % (number, unit["id"], an_guide.unit_title(unit, index, lang),
                                      marks.get(guide["source"].get(unit["id"]), u"")))
    out.add(u"程序已按原句选好一份完整的笔记兜底，并已写出结果文件：哪一步你没写，那一步就保留程序选的原句，结果里如实标明。")
    out.add("")
    out.add("===== NEXT =====")
    if not index["blocks"]:
        out.add(u"论文没有可读文本。不要编造内容：各字段已由程序声明缺失。现在运行 %s ，然后如实汇报。" % cmdline("finalize"))
        return
    pending = [d for d in index["documents"] if (d["diag"].get("pages_pending") or [])]
    if pending:
        out.add(u"0. 还有页没读完（见上面的 warning）：先再运行一次 %s ，它从断点继续；提示消失后再往下做。" % cmdline("prepare"))
    if not any(s["kind"] == "body" for s in index["sections"]):
        out.add(u"   目录里没有 [body] 章节（没识别出标题）：程序已按出现顺序分步，并已替你声明 sections 为 cannot_determine（章节无法对齐），照常一步一步做。")
    if index["stats"]["est_tokens"] > 60000:
        out.add(u"   长文：每一步只显示那一部分开头的原文。要看更多：%s 通读要点，或 show --section S# 精读一节。" % cmdline("show --skim"))
    else:
        # the whole paper first: numbers that disagree across sections, a formula drawn in a figure, an
        # appendix of group sizes are seen only by a reader who has read it all (judged on zh-novelty)
        out.add(u"先通读全文：运行 %s ，重复执行直到出现 END（约 %d 次）。" % (cmdline("show"), _chunks_needed(index["blocks"])))
    out.add(u"现在运行：%s" % cmdline("step") if index["stats"]["est_tokens"] > 60000 else u"读完再运行：%s" % cmdline("step"))
    out.add(u"它给出第 1 步的原文、写法和要运行的命令。之后每条命令输出的最后几行都是下一步要运行的命令：照做，直到出现 ALL UNITS DONE，再运行 finalize。")
    out.add(u"一次只做一步；不要自己读 PDF，不要自己写 result.json 或 draft.json。")


def _issue_place(path):
    """Where an issue of the check stands, in the words of a unit."""
    found = re.match(r"notes\.sections\[\d+\]\.points\[(\d+)\]", path)
    if found:
        return u"第 %d 条要点" % (int(found.group(1)) + 1)
    found = re.match(r"notes\.sections\[\d+\]\.(\w+)", path)
    if found:
        return {"summary": u"概括", "role": u"作用", "link": u"承接"}.get(found.group(1), found.group(1))
    found = re.match(r"notes\.card\.(\w+)(?:\[(\d+)\])?", path)
    if found:
        label = an_guide.CARD_KEYS.get(found.group(1), (found.group(1),))[0]
        return label + ((u"第 %d 条" % (int(found.group(2)) + 1)) if found.group(2) else u"")
    found = re.match(r"notes\.knowledge_points\[(\d+)\]", path)
    if found:
        return u"第 %d 条知识点" % (int(found.group(1)) + 1)
    found = re.match(r"contract\.([^.\[]+)", path)
    if found:
        return u"字段 %s" % found.group(1)
    found = re.match(r"missing\[(?:card\.)?([^\]]+)\]", path)
    if found:
        return an_guide.CARD_KEYS.get(found.group(1), (u"字段 %s" % found.group(1),))[0]
    return path


def _print_unit(out, paths, case, index, guide, baseline, unit, shown, shown_data, brief=False):
    """Everything the model needs for one unit, the action last: its source, the rules, the command to run.

    The whole output of a step stays under an_guide.STEP_CHARS: the harness prunes larger tool results
    when it compacts the conversation, and a weak model uses the end of what it is shown best.
    """
    lang = an_guide.notes_language(case, index)
    words = RULES[lang]
    ids = [u["id"] for u in guide["units"]]
    draft = an_guide.compose(baseline, guide["units"], guide["accepted"], guide["source"])
    template = an_guide.unit_template(unit, draft, case, lang, index)
    rules = _unit_rules(unit, case, index, draft, lang)
    # (Ling on mace answered in words after the first step, and the harness ended the run there)
    closing = [words["keep_going"]] + _hand_in_lines(paths, unit, template, lang)
    head = u"===== 第 %d/%d 步（%s）：%s =====" % (ids.index(unit["id"]) + 1, len(ids), unit["id"],
                                             an_guide.unit_title(unit, index, lang))
    fixed = sum(len(line) + 1 for line in [head] + rules + closing)
    out.add(head)
    if brief:
        pass
    elif unit["kind"] == "section":
        room = max(2000, min(an_guide.UNIT_CHARS, an_guide.STEP_CHARS - fixed - 300))
        noted = [sec for other in guide["units"] if other["kind"] == "section" for sec in other["secs"]]
        out.add(words["source"])
        first = []
        if ids.index(unit["id"]) == 0:
            # the first step opens with the abstract: the whole in a few sentences, before its first part
            summary, first = an_guide.abstract_lines(index, min(1400, room // 3))
            if summary:
                out.add(words["abstract"])
                for line in summary:
                    out.add(line)
                room -= sum(len(line) for line in summary)
        lines, seen, left = an_guide.unit_source(unit, index, room, an_guide.cited_sentences(template), noted, lang)
        seen = list(first) + list(seen)
        over = out.size + sum(len(line) + 1 for line in lines) + fixed - len(head) - an_guide.STEP_CHARS
        while over > 0 and len(lines) > 2:
            over -= len(lines.pop()) + 1        # the size of a step is a hard limit: the last source lines go
        for line in lines:
            out.add(line)
        if left:
            out.add(u"（这一步还有 %d 块原文没显示；要看：%s）" % (len(left), cmdline("show --from %s" % left[0])))
        # sub-sections the skeleton folds into this step: each still gets a point of its own
        folded = [s for s in index["sections"] if s.get("parent") in unit["secs"] and s["id"] not in noted
                  and s["kind"] == "body"]
        if folded:
            names = (u"、" if lang == "zh" else u", ").join(clip(s["title"], 30) for s in folded)
            out.add((u"   这一步的节下有小节：%s。每个小节至少写一条要点。" if lang == "zh"
                     else u"   This step holds the sub-sections %s: give each at least one point.") % names)
        # a section with no prose of its own (mace '5 Results'): its heading is all there is to cite
        parts_only = [item for item in draft["notes"]["sections"] if item.get("_parts_only") and item["sec"] in unit["secs"]]
        for item in parts_only:
            out.add((u"   %s「%s」没有自己的正文，只有小节：要点是导读，每个小节一条，写它回答什么问题、用什么数据或方法，出处用那一小节正文的块号（下面已填好，改写成你的话），不要引用标题，具体数值留给小节自己写；“概括”一句说它分成哪几部分。"
                     if lang == "zh" else
                     u"   %s '%s' has no text of its own, only sub-sections: its points are a guide, one per sub-section, saying what it "
                     u"answers and with which data or method, cited to that sub-section's text (filled in below; rewrite them), never to a "
                     u"heading; leave the values to the sub-sections. 'summary' says in one sentence what its parts are.")
                    % (item["sec"], clip(item.get("title") or u"", 30)))
        # sub-sections noted on their own (mace '5 Results' repeated what 5.1 and 5.2 said)
        parts = [s for s in index["sections"] if s.get("parent") in unit["secs"] and s["id"] in noted
                 and s["id"] not in unit["secs"] and s["parent"] not in [item["sec"] for item in parts_only]]
        if parts:
            names = (u"、" if lang == "zh" else u", ").join(clip(s["title"], 30) for s in parts)
            out.add((u"   %s 另有自己的笔记：这里只写本节开头那段自己的内容，同一事实只写一次。" if lang == "zh"
                     else u"   %s have notes of their own: write here only what this section's own opening says, each fact only once.")
                    % names)
        shown.update(seen)
        save_shown(paths, shown, shown_data)
        # what the source of this step holds decides which of the reading rules are printed with it
        types = dict((block["id"], block["type"]) for block in index["blocks"])
        if any(types.get(block) == "equation" for block in seen):
            rules.append(words["equation"])
        if any(types.get(block) == "table" for block in seen):
            rules.append(words["table"])
        if any("^" in line for line in lines):
            rules.append(words["raised"])
    elif unit["kind"] in ("card", "fields"):
        if unit["kind"] == "fields":
            specs = dict((spec["name"], spec) for spec in case["contract"]["fields"])
            out.add(words["fields_head"])
            before = out.size
            for name in unit["names"]:
                out.add(u"  %s — %s" % (name, clip((specs.get(name) or {}).get("description") or u"（合同没有说明）", 260)))
                if name not in specs or not is_blank_value(draft["contract"].get(name)):
                    continue        # (the program has filled it: the content stands in the command below)
                terms, found = an_guide.field_candidates(specs[name], index, 2 if len(unit["names"]) > 3 else 3)
                if found:
                    out.add(u"      可能相关的原句（核对后再用，出处就是开头的块号.句号）：" if lang == "zh"
                            else u"      Sentences that may hold it (check before use; the reference is the block.sentence in front):")
                    for ref, text in found:
                        out.add(u"      %s %s" % (ref, text))
                elif terms and an_guide.field_is_fact(specs[name]):
                    out.add((u"      程序按“%s”查过，没有找到相关的句子" if lang == "zh" else u"      The program searched for '%s' and found no sentence")
                            % (u"、" if lang == "zh" else u", ").join(terms[:5]))
            fixed += out.size - before
        summary, first = an_guide.abstract_lines(index, 1200)
        if summary:
            out.add(words["abstract"])
            for line in summary:
                out.add(line)
            fixed += sum(len(line) + 1 for line in summary) + len(words["abstract"])
            shown.update(first)
            save_shown(paths, shown, shown_data)
        if unit["kind"] == "card":
            # what judges found and the notes missed: '…see Appendix 5.3.3' (mace), two sections numbered 2 (zh-novelty)
            leads = an_guide.conflict_candidates(index, lang)
            if leads:
                out.add(words["leads"])
                for line in leads:
                    out.add(u"   - " + line)
                fixed += len(words["leads"]) + sum(len(line) + 6 for line in leads)
                shown.update(re.findall(u"@(B\\d+)", u" ".join(leads)))
                save_shown(paths, shown, shown_data)
        out.add(words["recap"])
        out.add(an_guide.recap(draft, max(1200, min(3200, an_guide.STEP_CHARS - fixed - 300))))
    for line in rules:
        out.add(line)
    for line in closing:
        out.add(line)


def _guided_report(result, draft):
    """Who wrote which unit, in the skill report of the result."""
    guided = draft.get("_guided") if isinstance(draft.get("_guided"), dict) else None
    if guided is not None and isinstance(result.get("skill_report"), dict):
        result["skill_report"]["guided"] = OrderedDict([
            ("units", guided.get("units")), ("written_by_model", guided.get("by_model")),
            ("program_choice", guided.get("by_program")), ("repaired", guided.get("repaired")),
            ("handed_back_unchanged", guided.get("confirmed") or [])])
    return guided


def _deliver(paths, case, index, state, draft, shown, report=None):
    """result.json and the note files from the draft as it stands. Returns (result, status, report).

    Called after every unit that is settled: a run that ends before `finalize` (a lost tool call, the
    request limit, the clock) then still delivers what was written up to that point.
    """
    draft = normalize_draft(_copy(draft), contract_names(case))
    if report is None:
        report = verify(draft, index, case, shown)
    result, status = build_result(paths, case, index, draft, report, state)
    _guided_report(result, draft)
    write_outputs(paths, case, index, result, status, report)
    return result, status, report


def _step_pace(guide):
    """Seconds one handed-in unit has cost so far (the slowest), or the default before any was measured."""
    clock = guide.get("clock") or {}
    opened, settled = clock.get("opened") or {}, clock.get("settled") or {}
    costs = [float(settled[uid]) - float(opened[uid]) for uid in settled
             if uid in opened and str(guide["source"].get(uid, "")) != "program"]
    costs = [cost for cost in costs if cost > 0]
    return max(5.0, max(costs)) if costs else float(STEP_DEFAULT)


def cmd_step(args):
    """Guided mode: take in the unit the model has just written, save the result, then show the next unit."""
    started = time.time()
    paths = resolve_paths(args)
    set_hint_paths(paths)
    state, case, index = load_workspace(paths)
    if state is None:
        return 2
    out = Printer()
    guide = load_json_file(paths.an(GUIDE_NAME), None)
    baseline = load_json_file(paths.an(BASELINE_NAME), None)
    if not isinstance(guide, dict) or not isinstance(baseline, dict):
        out.add("STEP: no plan found. Run first: %s" % cmdline("prepare"))
        out.flush()
        return 1
    units = guide["units"]
    by_id = OrderedDict((unit["id"], unit) for unit in units)
    shown, shown_data = load_shown(paths)
    if getattr(args, "status", False):
        _guided_next(out, paths, case, index, guide)
        out.flush()
        return 0
    guide.setdefault("clock", OrderedDict())
    guide["clock"].setdefault("opened", OrderedDict())
    guide["clock"].setdefault("settled", OrderedDict())
    lang = an_guide.notes_language(case, index)
    handed = _stdin_text()
    if not handed.strip() and getattr(args, "text", None):
        handed = u"\n".join(args.text).replace(u"\\n", u"\n")      # the unit given as an argument
    open_id = guide.get("open")
    waiting = False
    report = None
    if open_id in by_id:
        unit = by_id[open_id]
        target = _unit_file(paths, unit)
        if handed.strip():
            write_text(target, handed.replace("\r\n", "\n"))     # the record of what was handed in
        text = u""
        if os.path.isfile(target):
            # (a unit that was sent back and is not handed in again is judged as it was: the answer stands)
            with open(target, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        if getattr(args, "skip", False):
            guide["source"][open_id] = "program"
            out.add(u"UNIT %s：按你的要求，这一步保留程序的选择。" % open_id)
        elif not text.strip():
            misses = int(guide["misses"].get(open_id, 0)) + 1
            guide["misses"][open_id] = misses
            if misses >= 2:
                guide["source"][open_id] = "program"
                out.add(u"UNIT %s：两次都没有收到这一步的内容，这一步保留程序的选择，往下走。" % open_id)
            else:
                out.add(u"UNIT %s：没有收到这一步的内容。内容要和命令一起交，照下面的样子再运行一次：" % open_id)
                waiting = True
        else:
            content, remarks = an_guide.parse_unit(text, unit, case)
            accepted = _copy(guide["accepted"])
            accepted[open_id] = content
            source = dict(guide["source"])
            source[open_id] = "model"
            draft = normalize_draft(_copy(an_guide.compose(baseline, units, accepted, source)), contract_names(case))
            report = verify(draft, index, case, shown)
            issues = an_guide.unit_issues(unit, draft, report, content)
            tries = int(guide["tries"].get(open_id, 0)) + 1
            guide["tries"][open_id] = tries
            if tries >= 2:
                issues = [issue for issue in issues if not issue.get("soft")]    # asked once: the answer stands
            if issues and tries < 2:
                hard = [issue for issue in issues if not issue.get("soft")]
                soft = [issue for issue in issues if issue.get("soft")]
                out.add(u"UNIT %s：还没有收下，%s（只这一次机会）。只动下面点到的地方，别的照旧：" % (open_id, u"，".join(
                    part for part in ((u"有 %d 处要改" % len(hard)) if hard else u"", (u"有 %d 处要核对" % len(soft)) if soft else u"") if part)))
                for issue in issues[:6]:
                    if issue.get("soft"):
                        out.add(u"  - %s：%s" % (_issue_place(issue["path"]), issue["message"]))
                        for hit in an_guide.term_hits(issue.get("terms") or [], index):
                            out.add(u"      %s" % hit)
                        out.add(u"    → 看上面这几处：讲的正是这个字段，就照它写出来并带出处；不相干，就保持“未报告（查过：…）”原样")
                        continue
                    hint = GUIDED_HINTS.get(issue["code"]) or issue.get("hint")
                    out.add(u"  - %s：%s%s" % (_issue_place(issue["path"]), issue["message"], (u"  → " + hint) if hint else u""))
                if len(issues) > 6:
                    out.add(u"  …还有 %d 处同类问题" % (len(issues) - 6))
                if remarks:
                    out.add(u"  （有 %d 处没用上：%s）" % (len(remarks), u"；".join(remarks[:3])))
                # the model's own unit comes back as a ready command, the faulty lines marked: it changes
                # those lines and runs it; sent back unchanged, the valid part is kept
                names = set(str(issue.get("field") or "").split(".")[-1] for issue in soft)
                again = an_guide.unit_template(unit, an_guide.compose(baseline, units, accepted, source), case, lang, index,
                                               an_guide.bad_items(unit, draft, issues), names)
                how = []
                if hard:
                    how.append(u"标了“%s”的行改好%s" % (an_guide.FIX_MARK.strip(), u"（改不好就删掉那一行）" if unit["kind"] in ("section", "terms") else u""))
                if soft:
                    how.append(u"标了“%s”的行照上面说的改写，或保持原样" % an_guide.CHECK_MARK.strip())
                if _hand_in_route() == "stdin":
                    out.add(u"--- 现在运行下面这条命令：这是你刚才交的内容，%s；别的行照旧 ---" % u"；".join(how))
                    out.add(u"%s <<'%s'" % (cmdline("step"), an_guide.END_MARK))
                    for line in again:
                        out.add(line)
                    out.add(an_guide.END_MARK)
                else:
                    out.add(u"--- 这是你刚才交的内容：%s；别的行照旧。整份重新写进 %s ，再运行 %s ---" % (
                        u"；".join(how), target, cmdline("step")))
                    out.add(u"-----")
                    for line in again:
                        out.add(line)
                    out.add(u"-----")
                write_json(paths.an(GUIDE_NAME), guide)
                out.flush()
                record_run(paths, state, "step", started, "%s retry issues=%d" % (open_id, len(issues)))
                return 0
            if issues and unit["kind"] == "fields":
                # a field still over its length limit keeps its leading sentences instead of being dropped
                from an_verify import length_limit
                specs = dict((spec["name"], spec) for spec in case["contract"]["fields"])
                for issue in [i for i in issues if i["code"] == "contract_length"]:
                    name = issue["path"].split(".", 1)[-1]
                    limit = length_limit(specs.get(name))
                    value = content["fields"].get(name)
                    fit = an_guide.fit_to_limit(value, limit[0], limit[1]) if limit and isinstance(value, str) else None
                    if fit:
                        content["fields"][name] = fit
                        issues.remove(issue)
                        out.add(u"UNIT %s：%s 仍超过 %d 字的上限，按句截到上限以内（未改写）。" % (open_id, name, limit[0]))
            if issues and unit["kind"] == "fields":
                # a field still faulty after the retry keeps the sentences that pass the check one by one, rather
                # than falling back to the program's text (DeepSeek v8.3 then rewrote result.json itself)
                faulty = sorted(set(i["path"].split(".", 1)[1] for i in issues if i["path"].startswith("contract.")))
                for name in faulty:
                    value = content["fields"].get(name)
                    if not isinstance(value, str):
                        continue
                    kept_text = u""
                    for piece in an_guide._SENTENCE_PIECE.findall(value):
                        if not piece.strip():
                            continue
                        trial = _copy(content)
                        trial["fields"][name] = (kept_text + piece).strip()
                        tried = _copy(guide["accepted"])
                        tried[open_id] = trial
                        trial_draft = normalize_draft(_copy(an_guide.compose(baseline, units, tried, source)),
                                                      contract_names(case))
                        trial_issues = an_guide.unit_issues(unit, trial_draft, verify(trial_draft, index, case, shown), trial)
                        if not [i for i in trial_issues if i["path"] == "contract." + name and not i.get("soft")]:
                            kept_text += piece
                    if kept_text.strip() and kept_text.strip() != value.strip():
                        content["fields"][name] = kept_text.strip()
                        issues = [i for i in issues if i["path"] != "contract." + name]
                        out.add(u"UNIT %s：%s 去掉了没通过检查的句子，保留其余的句子（未改写）。" % (open_id, name))
            if issues:
                kept, dropped = an_guide.keep_valid(unit, content, an_guide.bad_items(unit, draft, issues))
                report = None       # the draft differs from the one that was checked
                if kept is None:
                    guide["source"][open_id] = "program"
                    out.add(u"UNIT %s：两次都没有通过检查，这一步保留程序的选择。" % open_id)
                else:
                    guide["accepted"][open_id] = kept
                    guide["source"][open_id] = "model-repaired"
                    out.add(u"UNIT %s：收下了没有问题的部分，去掉了 %d 处有问题的。" % (open_id, dropped))
            elif an_guide.same_as_program(unit, content, baseline):
                guide["accepted"][open_id] = content
                guide["source"][open_id] = "confirmed"
                out.add(u"UNIT %s：收到的和程序填的原句一样，这一步仍记为程序的选择。（下一步请把要点改写成你自己的话。）" % open_id)
            else:
                guide["accepted"][open_id] = content
                guide["source"][open_id] = "model"
                out.add(u"UNIT %s OK：已收下。" % open_id)
            if remarks:
                out.add(u"  （有 %d 处没用上：%s）" % (len(remarks), u"；".join(remarks[:3])))
        if not waiting:
            guide["open"] = None
            guide["clock"]["settled"][open_id] = round(time.time(), 1)
    elif handed.strip():
        out.add(u"（这次命令带了内容，但还没有打开任何一步，内容没有用上。）")
    draft = _save_guide(paths, guide, baseline)
    settled = [unit for unit in units if unit["id"] in guide["source"]]
    rest = [unit for unit in units if unit["id"] not in guide["source"]]
    if open_id in by_id and not waiting:
        # the result on disk follows every unit: what is written so far is delivered whatever happens next
        try:
            _, status, _ = _deliver(paths, case, index, state, draft, shown, report)
            state["finalized"] = False
            out.add(u"SAVED %s：已定 %d/%d 步（状态 %s）" % (paths.out("result.json"), len(settled), len(units), status["state"]))
        except Exception as exc:        # a failed save must not stop the steps; finalize builds the result again
            write_text(paths.an("crash.log"), traceback.format_exc())
            out.add(u"（这一步的结果文件没有写成：%s；不影响往下做，finalize 时会重写）" % type(exc).__name__)
    used = int(time.time() - float(state.get("clock_start") or time.time()))
    left = TIME_BUDGET - CLOCK_MARGIN - STEP_RESERVE - used
    pace = _step_pace(guide)
    need = pace * 1.1
    short = bool(rest) and left < need * len(rest)
    if rest and not waiting:
        out.add(u"TIME 已用约 %d 秒（整轮预算 %d 秒），还剩 %d 步%s%s" % (
            used, TIME_BUDGET, len(rest), (u"，最慢的一步用了约 %d 秒" % int(pace)) if settled else u"",
            u"；时间不够全做完：每步写短一些（要点 2 条即可）" if short and left >= need else u""))
    if waiting:
        _print_unit(out, paths, case, index, guide, baseline, by_id[open_id], shown, shown_data, brief=True)
    elif (not rest or left < need) and state.get("finalized"):
        out.add(u"已经定稿，结果文件在 %s 。把 finalize 输出的 REPORT 作为最后的回复，然后结束，不再运行命令。" % paths.out("result.json"))
    elif not rest:
        by_model = [uid for uid in guide["source"] if str(guide["source"][uid]).startswith("model")]
        out.add(u"ALL UNITS DONE：共 %d 步，你写了 %d 步，%d 步是程序的选择。" % (
            len(units), len(by_model), len(units) - len(by_model)))
        out.add(u"现在运行：%s" % cmdline("finalize"))
    elif left < need:
        out.add(u"时间不够再做一步了：剩下 %d 步保留程序的选择。" % len(rest))
        out.add(u"现在运行：%s" % cmdline("finalize"))
    else:
        nxt = rest[0]
        if short:
            # not all of the rest will fit: the contract fields and the card decide more than one more section
            kinds = _must_kinds(baseline)
            must = [unit for unit in rest if unit["kind"] in kinds]
            if must and nxt["kind"] not in kinds:
                nxt = must[0]
                out.add(u"先做最要紧的一步（合同字段、卡片%s），做不到的步骤保留程序的选择。" % (
                    u"、术语" if "terms" in kinds else u""))
        guide["open"] = nxt["id"]
        guide["clock"]["opened"][nxt["id"]] = round(time.time(), 1)
        write_json(paths.an(GUIDE_NAME), guide)
        _print_unit(out, paths, case, index, guide, baseline, nxt, shown, shown_data)
    out.flush()
    record_run(paths, state, "step", started, "open=%s done=%d/%d" % (guide.get("open"), len(units) - len(rest), len(units)))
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
    if getattr(args, "refuse", None):
        guide = load_json_file(paths.an(GUIDE_NAME), None)
        baseline = load_json_file(paths.an(BASELINE_NAME), None)
        if isinstance(guide, dict) and isinstance(baseline, dict):
            guide["refuse"] = OrderedDict([("reason", str(args.refuse))])
            _save_guide(paths, guide, baseline)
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
    guided = _guided_report(result, draft) if draft is not None else None
    state["finalized"] = True
    record_run(paths, state, "finalize", started, "status=%s" % status["state"])
    from an_result import usage_summary
    result["skill_report"]["timing"] = usage_summary(state.get("runs") or [], state)
    detail = result.get("status_detail") if isinstance(result.get("status_detail"), dict) else status
    if isinstance(detail.get("effort"), dict):
        timing = result["skill_report"]["timing"]       # (the finalize run itself is now counted)
        detail["effort"]["wall_seconds"] = timing.get("wall_seconds")
        detail["effort"]["commands"] = sum(timing["commands"].values())
    artifacts, written = write_outputs(paths, case, index, result, status, report)
    write_json(paths.an("check_report.json"), public_report(report))
    out.add("FINALIZE: status=%s (%s)" % (status["state"], status["label"]))
    for reason in status["reasons"]:
        out.add("  - " + reason)
    if guided is not None:
        # a guided run ends here: the files in one line, then the report to hand over (printed last)
        out.add("files in %s: %s" % (paths.out_dir, ", ".join(item["file"] for item in artifacts)))
        if report["errors"]:
            out.add(u"未通过校验 %d 项：已如实写进 result.json 的 uncertainty，状态因此不是 success。" % len(report["errors"]))
    else:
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
    # DeepSeek v8.3 rewrote result.json with its own script after finalize: what it wrote was checked by nothing
    keep_out = (u"result.json 由程序写成并逐项核对过：不要自己改 result.json，也不要用脚本改。"
                u"想改哪一部分，就重新交那一步（step）或改草稿，再运行 finalize。")
    if guided is None:
        add_clock(out, state, "finalize")
        out.add(keep_out)
        out.add("向用户汇报：状态、结果文件路径、未通过项与声明缺失的字段。")
    else:
        # the end of a guided run: the report is ready to be copied, and the last line says to stop
        out.add("")
        out.add(keep_out)
        out.add(u"===== REPORT：把下面几行作为你最后的回复，然后结束，不要再运行命令 =====")
        for line in _closing_report(paths, state, status, report, guided):
            out.add(line)
    out.flush()
    return 0


def _closing_report(paths, state, status, report, guided):
    """The few lines a model hands to the user at the end: the state, where the result is, what is open."""
    from an_result import digest_line
    cov = report["coverage"]
    lines = [u"状态：%s（%s）" % (status["state"], status["label"]),
             u"结果文件：%s（同一目录下还有 notes.md 等可编辑的笔记文件）" % paths.out("result.json")]
    if status["state"] != "success":
        for reason in status["reasons"][:3]:
            lines.append(u"原因：%s" % clip(reason, 160))
    unfilled = cov["unfilled"] + cov["placeholder"]
    lines.append(u"合同字段：必填 %d 个，已填 %d 个（其中声明原文缺失 %d 个）%s" % (
        cov["required"], cov["filled"], cov["declared_missing"],
        (u"；未填：%s" % u"、".join(unfilled)) if unfilled else u""))
    lines.append(u"核验摘要：%s" % digest_line(status))
    kept = guided.get("by_program") or []
    lines.append(u"步骤：共 %d 步，模型写了 %d 步%s" % (
        len(guided.get("units") or []), len(guided.get("by_model") or []),
        (u"；保留程序按原句选择的步骤：%s" % u"、".join(kept)) if kept else u""))
    for point in (status.get("human_takeover") or [])[:3]:
        lines.append(u"需人工确认：%s" % clip(point if isinstance(point, str) else json.dumps(point, ensure_ascii=False), 160))
    used = int(time.time() - float(state.get("clock_start") or time.time()))
    lines.append(u"用时约 %d 秒。到此结束。" % used)
    return lines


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
            state = result.get("status")
            state = state.get("state") if isinstance(state, dict) else state    # a word, or the object a contract asks for
            if state != "success":
                problems.append("status is %r, expected success" % state)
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
    # (a harness gives one foreground command a fixed time, 60 seconds in the headless profile of DeepSeek
    # Harness 0.2.2 and 120 by the default of its bash tool, and then moves it to a background job; the
    # reading stops well before that and goes on at the next call)
    p.add_argument("--time-budget", type=float, default=40.0, help="seconds this command may use (default 40)")
    p.add_argument("--manual", action="store_true", help="print the guidance for a hand-written draft.json instead of the guided steps")
    p.set_defaults(func=cmd_prepare)

    p = sub.add_parser("step", help="guided mode: take in the unit just written and show the next one")
    common(p)
    p.add_argument("--skip", action="store_true", help="keep the program's choice for the open unit")
    p.add_argument("--status", action="store_true", help="print the plan and what is done")
    p.add_argument("text", nargs="*", help="the unit, when it is not handed in on standard input (a here-document)")
    p.set_defaults(func=cmd_step)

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
    p.add_argument("--refuse", metavar="REASON", help="guided mode: refuse the task (it asks for invented data, "
                   "or the material is no paper); the status becomes refused")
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
