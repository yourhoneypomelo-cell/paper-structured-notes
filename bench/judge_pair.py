#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Blind pairwise judgement of two runs on the same case by language models behind the Bohrium gateway.

    python bench/judge_pair.py .tmp/runs/zhn-qwen-skill-1 .tmp/runs/zhn-qwen-base-1 --out .tmp/judge/zhn-qwen.json

Each judge sees the task, the contract, the paper text and the two result.json files labelled A and B, and
scores each by the items of the contest rubric that the notes decide. Every judge runs twice with the order
swapped, so a preference for the first or second place cancels out. The key is read from BOHRIUM_MODEL_KEY
(or the variable --key-env names) and never printed. These are measured judgements of other models, not the
platform's score.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score_run import paper_text  # noqa: E402

BASE_URL = "https://open.bohrium.com/openapi/model-gateway/v1"
JUDGES = ("qwen4-max", "glm-5.4")
ITEMS = (("task_completion", 15), ("correctness", 15), ("completeness", 5), ("verifiability", 5),
         ("structure_and_reuse", 10))
MAX_RESULT_CHARS = 90000

PROMPT = u"""你是“文献总结与结构化笔记”赛题的评审。下面是同一篇论文、同一任务的两份结果 A 和 B。请对照论文原文，分别给两份结果打分。

评分项（分值上限）：
- task_completion（15）：是否真的把论文变成与章节对应、字段齐备、可继续使用的笔记，而不是一段压缩后的通读摘要；合同字段是否齐全、格式是否符合说明（包括字数上限）。
- correctness（15）：论断、数值、变量与方法条件是否与原文一致；锚点是否指向真正对应的位置；有没有编造或曲解。
- completeness（5）：是否覆盖关键章节与要素：研究问题、数据、方法、结果、结论、局限、结论成立的前提。
- verifiability（5）：每条关键笔记能否按锚点回到原文；章节切分与抽取过程能否被独立复核。
- structure_and_reuse（10）：骨架是否跟论文自己的章节和论证顺序走；笔记是否可检索、可比较、可继续加工（字段化卡片、去重的知识点）。

要求：逐项独立打分，可以给小数；不要因为篇幅长就给高分，也不要因为篇幅短就给高分；发现的问题要具体到字段或条目。
只输出一个 JSON 对象，不要输出别的文字，格式：
{{"A": {{"task_completion": 0, "correctness": 0, "completeness": 0, "verifiability": 0, "structure_and_reuse": 0, "issues": ["..."]}},
 "B": {{"task_completion": 0, "correctness": 0, "completeness": 0, "verifiability": 0, "structure_and_reuse": 0, "issues": ["..."]}},
 "preferred": "A 或 B 或 tie", "reason": "一两句"}}

===== 任务说明 task.md =====
{task}

===== case.json =====
{case}

===== 论文原文（PDF 文字层，可能有排版噪声）=====
{paper}

===== 结果 A（result.json）=====
{a}

===== 结果 B（result.json）=====
{b}
"""


def read(path, limit=None):
    with io.open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    if limit and len(text) > limit:
        text = text[:limit] + u"\n…（以下 %d 字符被截去）" % (len(text) - limit)
    return text


def ask(model, prompt, key, retries=3, base_url=BASE_URL):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0, "max_tokens": 24000}).encode("utf-8")
    for turn in range(retries):
        # (a provider behind Cloudflare refuses the default urllib user agent: error 1010)
        request = urllib.request.Request(base_url + "/chat/completions", data=body, method="POST",
                                         headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                                  "User-Agent": "OpenAI/Python 1.40.0"})
        try:
            with urllib.request.urlopen(request, timeout=600) as response:
                data = json.load(response)
            choice = (data.get("choices") or [{}])[0]
            content = choice.get("message", {}).get("content") or ""
            found = re.search(r"\{.*\}", content, re.S)
            if found:
                try:
                    return json.loads(found.group(0)), data.get("usage")
                except ValueError:
                    pass
            print("  %s: no JSON in the answer (finish %s, %d chars, usage %s), retrying" % (
                model, choice.get("finish_reason"), len(content), data.get("usage")), file=sys.stderr, flush=True)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            print("  %s: %s %s, retrying" % (model, str(exc)[:120], detail), file=sys.stderr)
        except (urllib.error.URLError, ValueError, OSError) as exc:
            print("  %s: %s, retrying" % (model, str(exc)[:200]), file=sys.stderr)
        time.sleep(5 + 5 * turn)
    return None, None


def total(card):
    return round(sum(float(card.get(name) or 0) for name, _ in ITEMS), 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first", help="run folder (for example the Skill run)")
    parser.add_argument("second", help="run folder of the same case (for example the base run)")
    parser.add_argument("--judges", default=",".join(JUDGES))
    parser.add_argument("--key-env", default="BOHRIUM_MODEL_KEY")
    parser.add_argument("--base-url", default=BASE_URL, help="OpenAI-compatible endpoint of the judges")
    parser.add_argument("--out", help="write the judgements here as JSON")
    args = parser.parse_args()
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    key = os.environ.get(args.key_env)
    if not key:
        print("the environment variable %s is not set" % args.key_env)
        return 2
    input_dir = os.path.join(args.first, "input")
    case = json.load(io.open(os.path.join(input_dir, "case.json"), encoding="utf-8"))
    results = []
    for run in (args.first, args.second):
        path = os.path.join(run, "output", "result.json")
        results.append(read(path, MAX_RESULT_CHARS) if os.path.isfile(path) else u"（这次运行没有写出 result.json）")
    common = dict(task=read(os.path.join(input_dir, "task.md")), case=json.dumps(case, ensure_ascii=False, indent=1),
                  paper=paper_text(input_dir, case))
    names = [os.path.basename(os.path.abspath(r)) for r in (args.first, args.second)]
    record = {"runs": names, "judgements": []}
    sums = {names[0]: [], names[1]: []}
    for judge in [j for j in args.judges.split(",") if j]:
        for order in ((0, 1), (1, 0)):
            prompt = PROMPT.format(a=results[order[0]], b=results[order[1]], **common)
            started = time.time()
            answer, usage = ask(judge, prompt, key, base_url=args.base_url.rstrip("/"))
            if not answer:
                print("%-10s order %s: no judgement" % (judge, "AB" if order == (0, 1) else "BA"), flush=True)
                continue
            cards = {names[order[0]]: answer.get("A") or {}, names[order[1]]: answer.get("B") or {}}
            preferred = {"A": names[order[0]], "B": names[order[1]]}.get(str(answer.get("preferred")).strip()[:1], "tie")
            for name, card in cards.items():
                sums[name].append(total(card))
            record["judgements"].append({"judge": judge, "order": [names[i] for i in order], "cards": cards,
                                         "preferred": preferred, "reason": answer.get("reason"),
                                         "seconds": round(time.time() - started, 1), "usage": usage})
            print("%-10s order %s: %s %.1f | %s %.1f | preferred %s" % (
                judge, "first-second" if order == (0, 1) else "second-first", names[0], total(cards[names[0]]),
                names[1], total(cards[names[1]]), preferred), flush=True)
    record["mean"] = dict((name, round(sum(v) / len(v), 2) if v else None) for name, v in sums.items())
    record["preferred_count"] = dict((name, sum(1 for j in record["judgements"] if j["preferred"] == name))
                                     for name in names)
    print("mean of 50: %s" % json.dumps(record["mean"], ensure_ascii=False))
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with io.open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
