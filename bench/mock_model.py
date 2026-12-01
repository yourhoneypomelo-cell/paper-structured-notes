#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A scripted "model" behind an OpenAI-compatible endpoint, to test the harness path without a model.

    python bench/mock_model.py --port 8765 --policy follow --log .tmp/mock/requests.jsonl

It answers POST /v1/chat/completions the way a model would that follows the Skill to the letter: it loads the
Skill, runs the first command of SKILL.md with the folders the prompt names, and after every tool result runs
the command printed at the end of that result. No language model is involved. What a run with it shows is
whether the printed instructions can be followed mechanically inside DeepSeek Harness: Skill discovery, the
shell tool, here-documents, sizes of tool results, the number of requests. It says nothing about whether a
weak model follows them; that takes a run with the model (bench/run_case.py --gateway ...).

Policies (what is handed in at a step):
  follow   every proposed line is reworded (a mark in front), so the unit counts as written by the model
  echo     the proposal goes back unchanged (a model that copies)
  lazy     nothing is handed in: bare `step` until the program moves on
  stop:N   like follow, but the run ends without finalize after N units (a model that stops early)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

END_MARK = "AN_END"
STATE = {"policy": "follow", "log": None, "lock": threading.Lock(), "units": 0}


def text_of(content):
    """The text of a message content, which is a string or a list of parts."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(part.get("text") or part.get("content") or "") for part in content if isinstance(part, dict))
    return "" if content is None else str(content)


def tool_names(body):
    return [tool.get("function", {}).get("name") or tool.get("name") for tool in body.get("tools") or []]


def reword(body_lines):
    """A unit as a model that writes its own lines would hand it in: every proposed line marked as reworded."""
    out = []
    for line in body_lines:
        stripped = line.strip()
        if stripped.startswith("- ") and u"未报告" not in stripped and "not reported" not in stripped:
            if "|" in stripped:      # a term line: term | aliases | type | statement
                parts = stripped.split("|")
                parts[-1] = u" 改写：" + parts[-1].strip()
                line = "|".join(parts)
            else:
                line = u"- 改写：" + stripped[2:]
        elif re.match(u"^(概括|承接|summary|link)\\s*[:：]\\s*$", stripped):
            line = stripped + (u"本节的一句总括。" if stripped.startswith((u"概括", "summary")) else u"承上启下。")
        elif re.match(u"^[^-#].{0,40}[:：]\\s*\\S", stripped) and u"未报告" not in stripped and "[@" in stripped:
            key, sep, value = re.split(u"([:：])", stripped, 1)
            line = key + sep + u"改写：" + value.strip()
        elif re.match(u"^[A-Za-z_][A-Za-z0-9_]{2,40}[:：]\\s*$", stripped):
            # a contract field the program left empty: a script cannot write it, so it says what it can say
            line = stripped + u"未报告（查过：脚本化模型不会写这个字段）"
        out.append(line)
    return out


def next_action(messages, policy):
    """What a literal follower does next: ('tool', name, arguments) or ('text', final answer)."""
    user = text_of(next((m.get("content") for m in messages if m.get("role") == "user"), ""))
    results = [m for m in messages if m.get("role") == "tool"]
    calls = [call for m in messages if m.get("role") == "assistant" for call in (m.get("tool_calls") or [])]
    last = text_of(results[-1].get("content")) if results else ""
    if not calls:
        STATE["units"] = 0
        return ("tool", "skill", {"name": "weekly-skill"})
    first_name = calls[0].get("function", {}).get("name")
    if len(calls) == 1 and first_name == "skill":
        # the Skill is loaded: its first command, with the folders the prompt names
        base = re.search(r"(?im)^\s*(?:Base directory|base_dir|Skill directory)[^:：]*[:：]\s*(\S.*)$", last)
        script = "python3 %s/scripts/anchornote.py" % (base.group(1).strip().rstrip("/\\").replace("\\", "/") if base
                                                       else "/skills/weekly-skill")
        folders = dict(re.findall(u"(案例输入目录|工作目录|输出目录)：(\\S+?)[（。\\s]", user))
        command = script + " prepare"
        if folders:
            command += " --input %s --work %s --out %s" % tuple(
                folders.get(key, "").replace("\\", "/") for key in (u"案例输入目录", u"工作目录", u"输出目录"))
        return ("tool", "bash", {"description": "Read the case and index the paper", "command": command})
    if "===== REPORT" in last:
        report = last.split("===== REPORT", 1)[1].split("\n", 1)[1].strip()
        return ("text", report)
    if policy.startswith("stop:") and STATE["units"] >= int(policy.split(":")[1]):
        return ("text", u"（脚本化的模型在这里停下，没有运行 finalize。）")
    lines = last.split("\n")
    heads = [k for k, line in enumerate(lines) if line.rstrip().endswith("<<'%s'" % END_MARK)]
    if heads and policy != "lazy":
        head = heads[-1]
        end = next((k for k in range(head + 1, len(lines)) if lines[k].strip() == END_MARK), len(lines))
        body = lines[head + 1:end]
        if policy != "echo":
            body = reword(body) if u"只这一次机会" not in last else body
        STATE["units"] += 1
        command = "\n".join([lines[head]] + body + [END_MARK])
        return ("tool", "bash", {"description": "Hand in this step", "command": command})
    if heads and policy == "lazy":
        bare = lines[heads[-1]].rsplit("<<", 1)[0].strip()
        return ("tool", "bash", {"description": "Next step", "command": bare})
    told = [line for line in lines if line.startswith((u"现在运行：", "NEXT: "))]
    if told:
        command = re.sub(u"^(现在运行：|NEXT: )", "", told[-1]).strip()
        return ("tool", "bash", {"description": "Run the command the last output names", "command": command})
    return ("text", u"脚本化的模型没有在上一条输出里找到下一条命令，停下。最后一条输出的结尾：" + last[-300:])


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):      # (quiet)
        pass

    def _json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            return self._json(200, {"object": "list", "data": [{"id": "robot", "object": "model"}]})
        self._json(404, {"error": {"message": "not found"}})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except ValueError:
            return self._json(400, {"error": {"message": "bad JSON"}})
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._json(404, {"error": {"message": "only /chat/completions is served"}})
        with STATE["lock"]:
            # the model name of a request may choose the policy: robot-follow, robot-echo, robot-lazy, robot-stop3
            named = re.match(r"robot-(follow|echo|lazy|stop)(\d*)$", str(body.get("model") or ""))
            policy = (named.group(1) + (":" + named.group(2) if named.group(2) else "")) if named else STATE["policy"]
            action = next_action(body.get("messages") or [], policy)
            if STATE["log"]:
                with open(STATE["log"], "a", encoding="utf-8") as handle:
                    last = (body.get("messages") or [{}])[-1]
                    handle.write(json.dumps({
                        "at": time.strftime("%H:%M:%S"), "messages": len(body.get("messages") or []),
                        "tools": tool_names(body), "stream": bool(body.get("stream")),
                        "max_tokens": body.get("max_tokens") or body.get("max_completion_tokens"),
                        "last_role": last.get("role"), "last_chars": len(text_of(last.get("content"))),
                        "action": [action[0], action[1] if action[0] == "tool" else action[1][:80]],
                        "settings": {k: body[k] for k in body if k not in ("messages", "tools")},
                        "tool_schemas": body.get("tools") if len(body.get("messages") or []) <= 3 else None,
                    }, ensure_ascii=False) + "\n")
        known = tool_names(body)
        if action[0] == "tool" and action[1] not in known:
            action = ("text", u"脚本化的模型需要工具 %s，而本次请求只提供了：%s" % (action[1], ", ".join(str(n) for n in known)))
        created = int(time.time())
        ident = "chatcmpl-mock-%d" % created
        if action[0] == "tool":
            message = {"role": "assistant", "content": None, "tool_calls": [{
                "index": 0, "id": "call_%d" % int(time.time() * 1000), "type": "function",
                "function": {"name": action[1], "arguments": json.dumps(action[2], ensure_ascii=False)}}]}
            finish = "tool_calls"
        else:
            message = {"role": "assistant", "content": action[1]}
            finish = "stop"
        usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        if not body.get("stream"):
            plain = dict(message)
            for call in plain.get("tool_calls") or []:
                call.pop("index", None)
            return self._json(200, {"id": ident, "object": "chat.completion", "created": created, "model": body.get("model"),
                                    "choices": [{"index": 0, "message": plain, "finish_reason": finish}], "usage": usage})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        def send(obj):
            self.wfile.write(("data: %s\n\n" % (obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))).encode("utf-8"))
            self.wfile.flush()

        base = {"id": ident, "object": "chat.completion.chunk", "created": created, "model": body.get("model")}
        send(dict(base, choices=[{"index": 0, "delta": message, "finish_reason": None}]))
        send(dict(base, choices=[{"index": 0, "delta": {}, "finish_reason": finish}], usage=usage))
        send("[DONE]")
        self.close_connection = True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--policy", default="follow", help="follow, echo, lazy or stop:N")
    parser.add_argument("--log", help="file that receives one line per request")
    args = parser.parse_args()
    STATE["policy"] = args.policy
    STATE["log"] = args.log
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("mock model on http://127.0.0.1:%d/v1 (policy %s)" % (args.port, args.policy))
    sys.stdout.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
