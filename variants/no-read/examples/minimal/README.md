# 最小调用示例

一组完整的输入、调用方式和示意输出，用来说明接口。
这里的论文是为演示而虚构的短文，不是真实论文，也不是任何正式评测案例；输出文件都标明了“示意输出”。

## 文件

| 文件 | 内容 |
| --- | --- |
| `input/case.json` | 示例案例：`case_id`、材料、语言、8 个合同字段 |
| `input/task.md` | 示例任务说明 |
| `input/paper.md` | 虚构短文，48 行，摘要加 5 个正文章节，1 张表 |
| `draft.example.json` | 示例草稿：手写整份草稿时（`references/manual-draft.md`）模型应该写出的东西 |
| `result.example.json` | 示意输出：用上面的输入和草稿实际运行得到的 `result.json`，加了示例声明 |
| `notes.example.md` | 示意输出：同一次运行得到的 `notes.md`，加了示例声明 |

## 调用

在 Skill 目录下执行。`WORK` 和 `OUT` 换成任意空目录；评测环境里不用这三个参数。

默认的分步流程（`SKILL.md` 讲的那一种）：

```bash
python3 scripts/anchornote.py prepare --input examples/minimal/input --work WORK --out OUT
python3 scripts/anchornote.py step --work WORK          # 给出第 1 步：原文、写法、一条填好内容的命令
python3 scripts/anchornote.py step --work WORK <<'AN_END'
要点：
- 把它给出的要点改写成自己的一句话，出处照它给的写
概括：这一节的一句总括
AN_END
python3 scripts/anchornote.py finalize --work WORK      # 任何时候都可以定稿；没写的步骤保留程序选的原句
```

示意输出是用另一条路得到的：手写整份草稿。它只需要一个输入文件，所以适合放在这里复现：

```bash
python3 scripts/anchornote.py prepare --manual --input examples/minimal/input --work WORK --out OUT
python3 scripts/anchornote.py show --work WORK
cp examples/minimal/draft.example.json WORK/an/draft.json      # 真实使用时这一步由模型写草稿
python3 scripts/anchornote.py check --work WORK
python3 scripts/anchornote.py finalize --work WORK
```

一条命令跑完同样的流程并核对结果：

```bash
python3 scripts/anchornote.py selftest
```

预期输出（示意）：

```text
SELFTEST PASSED: prepare, check and finalize ran on the bundled example; status=success, 17 evidence entries, all quotes copied from the source
```

## 每一步看到什么

`prepare` 打印任务全文、case.json、合同字段清单、论文目录和草稿模板，并在 `OUT/result.json` 存一份
状态为部分完成的早期结果。目录部分（示意）：

```text
DOC 1: paper.md | markdown | markdown reader (standard library) | language: en
  title: Effect of Stirring Speed on the Yield of a Model Esterification (Synthetic Example)
S1 [front] Front matter  (B001–B003, 142 chars)
  S2 [abstract] Abstract  (B004–B005, 244 chars)
  S3 [body] 1 Introduction  (B006–B007, 287 chars)
  S4 [body] 2 Methods  (B008–B009, 252 chars)
  S5 [body] 3 Results  (B010–B013, 304 chars)
  S6 [body] 4 Discussion  (B014–B015, 282 chars)
  S7 [body] 5 Conclusion  (B016–B017, 132 chars)
FIGURES AND TABLES: Table 1=B012
ABBREVIATIONS STATED BY THE PAPER: LPE = liquid phase esterification (B007)
```

`show` 打印带块号和句号的原文（示意）：

```text
== S5 3 Results (B010–B013) ==
[B011|L27] Table 1 lists the yields. {2}The yield rose from 61.0% at 200 rpm to 84.5% at 600 rpm. {3}At 800 rpm the yield was 84.9%, …
[B013|L32|table] Stirring speed (rpm) | Yield (%) {2}200 | 61.0 {3}400 | 75.3 {4}600 | 84.5 {5}800 | 84.9
```

草稿里的一条笔记和它在结果里的样子：

```text
草稿   "产率从 200 rpm 时的 61.0% 升至 600 rpm 时的 84.5% [@B011.2]"
结果   "产率从 200 rpm 时的 61.0% 升至 600 rpm 时的 84.5% [E8 L27 §3 ¶1 s2]"
证据   {"ref": "E8", "locator": "L27 §3 ¶1 s2", "section": "3 Results", "paragraph": 1, "block": "B011",
        "sentences": [2], "quote": "The yield rose from 61.0% at 200 rpm to 84.5% at 600 rpm.",
        "verbatim": true, "numbers_check": "pass"}
```

这篇短文是 Markdown，没有页码，所以定位用源文件行号 `L27`；PDF 会是 `p.6` 这样的页码。

`check` 通过时（示意）：

```text
CHECK PASSED: 0 error(s), 0 warning(s)   [draft files: draft.json]
contract: required 8, filled 8 (declared missing 1), unfilled none
anchors: 24 refs, 0 unresolved → 17 evidence entries | numbers: 38 checked, 38 ok (1 by extending to a neighbouring sentence), 0 failed
sections: 5 noted of 5 main; missing none; order ok | card fields 8/8 | knowledge points 2
reading: 17/17 readable blocks shown (100%)
```

## 试一试校验

把 `WORK/an/draft.json` 里的 `84.5%` 改成 `85.4%` 再运行 `check`，会看到（示意）：

```text
CHECK FAILED: 1 error(s), 0 warning(s)   [draft files: draft.json]
ERRORS — fix these in the draft (1)
  - [number_not_in_source] notes.card.main_findings[0]: 数值 85.4% 在全文索引中找不到  → 核对原文后更正；若是自己换算的结果，在句中写明“推算”
```

`python3 scripts/an_faults.py` 会自动注入 17 类这样的错误并报告检出情况。

## 这个示例演示了什么

| 要点 | 在示例里的体现 |
| --- | --- |
| 合同字段全覆盖 | 8 个字段都在结果里，顺序在 `case_id` 之后 |
| 指令 | `section_notes`、`paper_card`、`knowledge_points`、`evidence`、`uncertainty`、`status` 由程序放入核验过的数据 |
| 缺失声明 | `funding` 原文没有，写成“【原文未报告】…（已检索：funding=0 处；…）” |
| 表格按行引用 | `[@B013.3]` 变成 `[E14 L32 §3 table row3]`，引文是 `400 | 75.3` |
| 锚点自动扩展 | 一条笔记提到 600 rpm 而所引句子里没有，程序把含 600 的相邻句并入证据并记入变更记录 |
| 状态 | 全部通过后是 `success`，并注明 1 个字段原文未提供依据 |
