#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run one case through official DeepSeek Harness (headless), with or without the Skill.

The run mirrors the contest: the same case folder, the same prompt and the same budget for both
conditions; only the Skill differs. The Skill is offered through `customSkillDirs`, with the default
skill roots switched off, so nothing else on this machine leaks into either condition.

    python bench/run_case.py --case bench/cases/bert --condition skill --name bert-skill-1
    python bench/run_case.py --case bench/cases/bert --condition base  --name bert-base-1

Each run folder holds input/, work/, output/, events.jsonl (the harness event stream), stderr.txt and
run.json (wall time, model steps, tool calls, exit code). Nothing here is part of the submission.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_RUNS = os.path.join(ROOT, ".tmp", "runs")
SKILL_SRC = os.path.join(ROOT, "submission")
BUDGET_SECONDS = 900
BUDGET_REQUESTS = 64

PROMPT = u"""你在一个评测容器里完成一个科研阅读案例。

- 案例输入目录：{input}（含 case.json、task.md 和论文材料）。先读 task.md 和 case.json，再读实际的论文文件，不要根据标签臆测内容。
- 工作目录：{work}。中间文件放这里。
- 输出目录：{output}。最终结果写入 {output}/result.json，必须包含 case_id 和 case.json 里 output_contract 的全部字段，并如实给出状态、来源、不确定性和变更记录；可编辑的笔记等产物也放在输出目录。
- 部分完成要说明限制；原文没有的内容不要编造。
- 预算：最多 64 次模型请求、900 秒。尽早保存部分结果，再逐步完善。

完成后用几句话汇报结果。"""


def find_dsh():
    for name in ("dsh.cmd", "dsh"):
        path = shutil.which(name)
        if path:
            return path
    return None


def write_patch(path, skills_root):
    """Harness patch: only the given skill root is visible (or none)."""
    lines = ["- id: skill-filesystem", "  config:", "    includeDefaultRoots: false", "    watch: false"]
    if skills_root:
        lines += ["    customSkillDirs:", "      - '%s'" % skills_root.replace("\\", "/")]
    else:
        lines += ["    customSkillDirs: []"]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def summarize_events(path):
    """Count what the harness did from its JSON event stream."""
    stats = {"events": 0, "tool_calls": 0, "tools": {}, "assistant_messages": 0, "skill_loaded": False,
             "final_reason": None, "session": None, "errors": [], "tool_errors": 0}
    last_kind = None
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                stats["events"] += 1
                kind = event.get("type")
                if kind == "session":
                    stats["session"] = event.get("sessionId")
                elif kind == "status" and event.get("phase") == "step_start":
                    stats["model_requests"] = stats.get("model_requests", 0) + 1
                elif kind == "tool_call":
                    stats["tool_calls"] += 1
                    name = event.get("name") or event.get("tool") or "?"
                    stats["tools"][name] = stats["tools"].get(name, 0) + 1
                    if name == "skill":
                        stats["skill_loaded"] = True
                elif kind == "tool_result":
                    if event.get("error"):
                        stats["tool_errors"] += 1
                elif kind == "final":
                    reason = event.get("reason")
                    stats["final_reason"] = reason.get("kind") if isinstance(reason, dict) else reason
                elif kind == "error":
                    stats["errors"].append(str(event.get("message"))[:300])
                if kind in ("text", "thinking", "tool_call") and last_kind not in ("text", "thinking", "tool_call"):
                    stats["assistant_messages"] += 1
                if kind in ("text", "thinking", "tool_call", "tool_result"):
                    last_kind = kind
    except OSError:
        pass
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", required=True, help="case folder that contains input/")
    parser.add_argument("--condition", choices=["skill", "base"], required=True)
    parser.add_argument("--name", help="run name (default: <case>-<condition>-<time>)")
    parser.add_argument("--runs", default=DEFAULT_RUNS, help="folder that receives the run folders")
    parser.add_argument("--skill", default=SKILL_SRC, help="Skill folder to install for the skill condition")
    parser.add_argument("--timeout", type=int, default=BUDGET_SECONDS + 120)
    parser.add_argument("--permission-mode", default="danger-full-access",
                        help="harness permission preset; the container of the contest runs unrestricted")
    parser.add_argument("--model", help="model id for the harness (default: the profile's default)")
    args = parser.parse_args()

    dsh = find_dsh()
    if not dsh:
        print("dsh (DeepSeek Harness) is not on PATH")
        return 2
    case_dir = os.path.abspath(args.case)
    src_input = os.path.join(case_dir, "input")
    if not os.path.isdir(src_input):
        print("case folder has no input/: %s" % case_dir)
        return 2
    name = args.name or "%s-%s-%s" % (os.path.basename(case_dir), args.condition, time.strftime("%H%M%S"))
    run_dir = os.path.join(os.path.abspath(args.runs), name)
    if os.path.isdir(run_dir):
        shutil.rmtree(run_dir)
    os.makedirs(run_dir)
    shutil.copytree(src_input, os.path.join(run_dir, "input"))
    for sub in ("work", "output"):
        os.makedirs(os.path.join(run_dir, sub))
    skills_root = None
    if args.condition == "skill":
        skills_root = os.path.join(run_dir, "skills")
        shutil.copytree(os.path.abspath(args.skill), os.path.join(skills_root, "weekly-skill"),
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    patch = os.path.join(run_dir, "patch.yml")
    write_patch(patch, skills_root)
    prompt = PROMPT.format(input=os.path.join(run_dir, "input"), work=os.path.join(run_dir, "work"),
                           output=os.path.join(run_dir, "output"))
    with open(os.path.join(run_dir, "prompt.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(prompt)

    cmd = [dsh, "--profile", "headless", "--patch", patch, "--json", "--permission-mode", args.permission_mode,
           "--approval-policy", "never", "-"]
    env = dict(os.environ)
    env["DSH_PERMISSION_MODE"] = args.permission_mode
    # DSH calls the Messages API at <DEEPSEEK_BASE_URL>/messages. A machine-wide value that points at the
    # plain API root (set for other tools) gives HTTP 404, so the subprocess gets the Messages root.
    base = env.get("DEEPSEEK_BASE_URL", "").rstrip("/")
    if base in ("https://api.deepseek.com", "https://api.deepseek.com/v1"):
        env["DEEPSEEK_BASE_URL"] = "https://api.deepseek.com/anthropic"
    if args.model:
        env["DEEPSEEK_MODEL"] = args.model
    events = os.path.join(run_dir, "events.jsonl")
    started = time.time()
    timed_out = False
    with open(events, "wb") as out, open(os.path.join(run_dir, "stderr.txt"), "wb") as err:
        proc = subprocess.Popen(cmd, cwd=run_dir, stdin=subprocess.PIPE, stdout=out, stderr=err, env=env)
        try:
            proc.communicate(prompt.encode("utf-8"), timeout=args.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            proc.communicate()
    wall = time.time() - started
    stats = summarize_events(events)
    result_path = os.path.join(run_dir, "output", "result.json")
    summary = {
        "name": name, "case": os.path.basename(case_dir), "condition": args.condition,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(started)),
        "wall_seconds": round(wall, 1), "exit_code": proc.returncode, "timed_out": timed_out,
        "within_time_budget": wall <= BUDGET_SECONDS,
        "model_requests": stats.get("model_requests", 0), "tool_calls": stats["tool_calls"],
        "within_request_budget": stats.get("model_requests", 0) <= BUDGET_REQUESTS,
        "tools": stats["tools"], "tool_errors": stats["tool_errors"], "skill_loaded": stats["skill_loaded"],
        "final_reason": stats["final_reason"], "session": stats["session"], "errors": stats["errors"],
        "result_json_exists": os.path.isfile(result_path),
        "result_json_bytes": os.path.getsize(result_path) if os.path.isfile(result_path) else 0,
        "output_files": sorted(os.listdir(os.path.join(run_dir, "output"))),
        "harness": "dsh " + subprocess.run([dsh, "--version"], capture_output=True, text=True).stdout.strip(),
        "permission_mode": args.permission_mode, "model": args.model or "profile default",
    }
    with open(os.path.join(run_dir, "run.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
