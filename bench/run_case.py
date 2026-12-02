#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run one case through official DeepSeek Harness (headless), with or without the Skill.

The run mirrors the contest: the same case folder, the same prompt and the same budget for both
conditions; only the Skill differs. The Skill is offered through `customSkillDirs`, with the default
skill roots switched off, so nothing else on this machine leaks into either condition.

    python bench/run_case.py --case bench/cases/mace --condition skill --name mace-skill-1
    python bench/run_case.py --case bench/cases/mace --condition base  --name mace-base-1

By default the harness uses its own model settings. A model behind an OpenAI-compatible gateway is
chosen with --base-url, --key-env and --model, or with a preset:

    python bench/run_case.py --case bench/cases/mace --condition skill --gateway bohrium

The key is read by the harness from the environment variable that --key-env names. This script
passes the name only: no key value is read, written or printed here. With a gateway the DeepSeek
credentials are taken out of the run's environment, so a wrong setting fails instead of charging
another account.

    python bench/run_case.py --condition skill --gateway bohrium --check-config

prints whether the composed harness configuration names the provider and the model, and sends nothing.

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
BUDGET_TOKENS = 16384   # per response, reasoning included
# Presets for --gateway: an OpenAI-compatible endpoint, the variable that holds its key, a default model.
GATEWAYS = {
    "bohrium": {"provider": "bohrium-gateway", "base_url": "https://open.bohrium.com/openapi/model-gateway/v1",
                "key_env": "BOHRIUM_MODEL_KEY", "model": "qwen3.8-27b", "api": "openai-completions"},
    # GLM-5.3 Flash, Ling 3.1 Flash and gpt-6-luna for R16 (model ids from GET /models, 2026-12-02)
    "commandcode": {"provider": "commandcode", "base_url": "https://api.commandcode.ai/provider/v1",
                    "key_env": "COMMANDCODE_API_KEY", "model": "z-ai/glm-5.3-flash", "api": "openai-completions"},
    # the user's local agent endpoint (started by the user), gpt-6-luna for R16
    "local-agent": {"provider": "local-agent", "base_url": "http://localhost:64134/v1",
                    "key_env": "LOCAL_AGENT_KEY", "model": "gpt-6-luna", "api": "openai-completions"},
}
# Credentials of the harness's own route; removed from a run that is meant to use a gateway.
DEEPSEEK_ENV = ("DEEPSEEK_API_KEY", "DEEPSEEK_BASE_URL", "DEEPSEEK_MODEL", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")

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


def write_patch(path, skills_root, provider=None):
    """Harness patch: only the given skill root is visible (or none), and the model route if one is given.

    `provider` is a dict with provider, base_url, api, key_env and model. The patch names the
    environment variable of the key, never its value.
    """
    lines = []
    if os.name == "nt":
        # The contest container is Linux and offers a bash tool. On Windows the harness also mounts a
        # PowerShell tool; it is switched off here so that a run uses the shell the contest uses.
        # (the harness switches its bash plugins off on win32 and its PowerShell plugins on)
        lines += ["- id: bash-sandbox", "  disabled: false", "- id: tool-bash", "  disabled: false",
                  "- id: pwsh-sandbox", "  disabled: true", "- id: tool-pwsh", "  disabled: true"]
    lines += ["- id: skill-filesystem", "  config:", "    includeDefaultRoots: false", "    watch: false"]
    if skills_root:
        lines += ["    customSkillDirs:", "      - '%s'" % skills_root.replace("\\", "/")]
    else:
        lines += ["    customSkillDirs: []"]
    if provider:
        # Most OpenAI-compatible gateways refuse the developer role and max_completion_tokens
        # (DeepSeek Harness guide, "Request compatibility"), so both are set to the plain forms.
        lines += ["- id: llm-pi-ai", "  config:", "    providers:", "      %s:" % provider["provider"],
                  "        apiKeyEnv: %s" % provider["key_env"], "        api: %s" % provider["api"],
                  "        baseURL: '%s'" % provider["base_url"], "        compat:",
                  "          supportsDeveloperRole: false", "          maxTokensField: max_tokens",
                  "        models:", "          - id: '%s'" % provider["model"],
                  "            maxTokens: %d" % BUDGET_TOKENS,
                  "- id: agent-default-model", "  config:", "    provider: %s" % provider["provider"],
                  "    model: '%s'" % provider["model"]]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def folder_hash(folder, skip=("examples", "__pycache__")):
    """SHA-256 over the relative paths and bytes of the files of a folder, so runs name the Skill version they used.

    The sample output under examples/ is left out: it is regenerated from the program and changes no run.
    """
    import hashlib
    digest = hashlib.sha256()
    for base, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in skip)
        for name in sorted(files):
            path = os.path.join(base, name)
            digest.update(os.path.relpath(path, folder).replace("\\", "/").encode("utf-8") + b"\0")
            with open(path, "rb") as fh:
                digest.update(fh.read())
    return digest.hexdigest()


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


def posix_shell_path(run_dir):
    """PATH for a run on Windows: Git Bash before the WSL launcher, and a python3 that runs this Python.

    The harness runs `bash -c <command>`. On a Windows machine without a WSL distribution the first
    bash on PATH is the WSL launcher, which fails; Git for Windows brings a real bash. The Skill's
    commands call python3, which Windows does not have under that name. Returns the PATH, or None when
    no Git Bash is found (the run then uses whatever bash the machine has).
    """
    if os.name != "nt":
        return None
    for folder in (r"C:\Program Files\Git\bin", r"C:\Program Files (x86)\Git\bin",
                   os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Git", "bin")):
        if os.path.isfile(os.path.join(folder, "bash.exe")):
            shim = os.path.join(run_dir, "bin")
            os.makedirs(shim, exist_ok=True)
            python = sys.executable.replace("\\", "/")
            with open(os.path.join(shim, "python3"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write('#!/bin/sh\nexec "%s" "$@"\n' % python)
            with open(os.path.join(shim, "python3.cmd"), "w", encoding="utf-8", newline="\r\n") as fh:
                fh.write('@"%s" %%*\n' % sys.executable)
            return os.pathsep.join([shim, folder, os.environ.get("PATH", "")])
    return None


def check_config(dsh, provider):
    """Compose the harness configuration with the patch and say what it names. Sends no request."""
    import tempfile
    folder = tempfile.mkdtemp(prefix="bench-config-")
    try:
        patch = os.path.join(folder, "patch.yml")
        write_patch(patch, None, provider)
        done = subprocess.run([dsh, "--profile", "headless", "--patch", patch, "--dump-config"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    text = done.stdout or ""
    if done.returncode != 0 or not text.strip():
        print("CONFIG FAIL: the harness did not compose the configuration (exit %s)" % done.returncode)
        print((done.stderr or "").strip()[:600])
        return 1
    if not provider:
        print("CONFIG OK: the harness composes its configuration; no gateway was asked for")
        return 0
    wanted = [("provider", "provider: %s" % provider["provider"]), ("model", provider["model"]),
              ("base URL", provider["base_url"]), ("key variable", "apiKeyEnv: %s" % provider["key_env"]),
              ("protocol", "api: %s" % provider["api"])]
    absent = [label for label, needle in wanted if needle not in text]
    if absent:
        print("CONFIG FAIL: the composed configuration does not name the %s" % ", ".join(absent))
        return 1
    print("CONFIG OK: default model %s of provider %s at %s (%s), key from the variable %s (%s)" % (
        provider["model"], provider["provider"], provider["base_url"], provider["api"], provider["key_env"],
        "set" if os.environ.get(provider["key_env"]) else "not set"))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", help="case folder that contains input/")
    parser.add_argument("--condition", choices=["skill", "base"], required=True)
    parser.add_argument("--name", help="run name (default: <case>-<condition>-<time>)")
    parser.add_argument("--runs", default=DEFAULT_RUNS, help="folder that receives the run folders")
    parser.add_argument("--skill", default=SKILL_SRC, help="Skill folder to install for the skill condition")
    parser.add_argument("--timeout", type=int, default=BUDGET_SECONDS + 120)
    parser.add_argument("--permission-mode", default="danger-full-access",
                        help="harness permission preset; the container of the contest runs unrestricted")
    parser.add_argument("--model", help="model id for the harness (default: the profile's default)")
    parser.add_argument("--gateway", choices=sorted(GATEWAYS), help="preset of an OpenAI-compatible gateway")
    parser.add_argument("--base-url", help="base URL of an OpenAI-compatible endpoint")
    parser.add_argument("--key-env", help="name of the environment variable that holds the key of that endpoint")
    parser.add_argument("--provider-id", default="bench-gateway", help="provider id used in the harness config")
    parser.add_argument("--api", default="openai-completions",
                        choices=["openai-completions", "openai-responses", "anthropic-messages", "google-generative-ai"])
    parser.add_argument("--check-config", action="store_true",
                        help="compose the harness configuration, say what it names, send nothing")
    args = parser.parse_args()
    provider = None
    if args.gateway or args.base_url:
        preset = dict(GATEWAYS[args.gateway]) if args.gateway else {"provider": args.provider_id, "api": args.api}
        provider = {"provider": preset["provider"], "api": preset.get("api") or args.api,
                    "base_url": args.base_url or preset.get("base_url"),
                    "key_env": args.key_env or preset.get("key_env"), "model": args.model or preset.get("model")}
        absent = [k for k in ("base_url", "key_env", "model") if not provider[k]]
        if absent:
            print("a gateway run needs --base-url, --key-env and --model (missing: %s)" % ", ".join(absent))
            return 2
    if not args.case and not args.check_config:
        print("--case is required")
        return 2

    dsh = find_dsh()
    if not dsh:
        print("dsh (DeepSeek Harness) is not on PATH")
        return 2
    if args.check_config:
        return check_config(dsh, provider)
    if provider and not os.environ.get(provider["key_env"]):
        print("the environment variable %s is not set; set it to the key of %s and run again" % (
            provider["key_env"], provider["base_url"]))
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
    write_patch(patch, skills_root, provider)
    prompt = PROMPT.format(input=os.path.join(run_dir, "input"), work=os.path.join(run_dir, "work"),
                           output=os.path.join(run_dir, "output"))
    with open(os.path.join(run_dir, "prompt.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(prompt)

    cmd = [dsh, "--profile", "headless", "--patch", patch, "--json", "--permission-mode", args.permission_mode,
           "--approval-policy", "never", "-"]
    env = dict(os.environ)
    env["DSH_PERMISSION_MODE"] = args.permission_mode
    shell_path = posix_shell_path(run_dir)
    if shell_path:
        env["PATH"] = shell_path
    env["PYTHONDONTWRITEBYTECODE"] = "1"    # the Skill folder of a run stays text only
    env["PYTHONIOENCODING"] = "utf-8"
    # DSH calls the Messages API at <DEEPSEEK_BASE_URL>/messages. A machine-wide value that points at the
    # plain API root (set for other tools) gives HTTP 404, so the subprocess gets the Messages root.
    base = env.get("DEEPSEEK_BASE_URL", "").rstrip("/")
    if base in ("https://api.deepseek.com", "https://api.deepseek.com/v1"):
        env["DEEPSEEK_BASE_URL"] = "https://api.deepseek.com/anthropic"
    if provider:
        for variable in DEEPSEEK_ENV:   # a gateway run must not fall back to another account
            env.pop(variable, None)
    elif args.model:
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
        "permission_mode": args.permission_mode,
        "model": provider["model"] if provider else (args.model or "profile default"),
        "provider": provider["provider"] if provider else "profile default",
        "base_url": provider["base_url"] if provider else None,
        "key_env": provider["key_env"] if provider else None,
        "shell": "Git Bash first on PATH, python3 shim" if shell_path else "bash of the machine",
        "skill_sha256": folder_hash(os.path.join(skills_root, "weekly-skill")) if skills_root else None,
    }
    with open(os.path.join(run_dir, "run.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
