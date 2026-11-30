---
name: weekly-skill
description: "读取科研案例（/input/case.json、task.md 与论文 PDF 等材料），生成与原文章节对齐、带页码段落锚点的文献总结与结构化笔记，并写出含全部 output_contract 字段的 /app/output/result.json。凡任务涉及论文总结、结构化笔记、阅读笔记、论文卡片、知识点提取、证据回链或要求结论回到原文定位，先加载本 Skill 再动手。自带脚本负责 PDF 解析（双栏、扫描件 OCR、加密识别）、逐字引文、数值核对与状态判定。Use for paper summarization, structured reading notes, paper cards and source-anchored result.json."
---

# AnchorNote：带锚点的论文结构化笔记

把一篇论文变成与原文章节对齐、字段齐备、每条都能回到原文的笔记，并写出合同要求的 `result.json`。
分工：程序做能核验的事（解析、切块、定位、逐字引文、数值核对、状态判定），你做阅读和判断。

三条纪律：

- 不要自己写 PDF 解析代码，也不要手抄引文。这两件事程序已经做了，而且做得更准。
- 原文没有的内容不要补。写进 `missing`，程序会如实记入结果。
- 本文件已包含完成任务所需的全部规则。`README.md` 和 `references/` 是给人查阅的，运行时不用读。

## 何时使用

任务给出 `case.json`、`task.md` 和一篇或多篇论文，要求总结、做笔记、填论文卡片、提取知识点，
或要求结论带页码、章节、段落、图表定位。扫描件、加密文档、超长文、非中文论文也走这套流程。

## Workflow

所有命令的形式是 `python3 SK/scripts/anchornote.py <子命令>`。`SK` 是本 Skill 的目录，即加载本文件时
给出的 Base directory，评测环境里是 `/skills/weekly-skill`。没有 `python3` 就用 `python`。
输入 `/input`、工作目录 `/app/work`、输出 `/app/output` 是默认值，不用传参数；
任务给了别的路径时，给 `prepare` 加 `--input DIR --work DIR --out DIR`，之后照它打印的命令执行。

1. **准备**：运行 `prepare`。它读取 case.json、task.md 和论文，建立块索引，并立刻在输出目录的
   `result.json` 存一份状态为部分完成的早期结果。它的输出包含：任务全文、case.json、
   `output_contract` 的字段清单、论文目录、草稿模板、下一步命令。
2. **读懂合同**：逐条读 `output_contract`（prepare 输出的 OUTPUT CONTRACT 一节），记下每个字段的确切名字，
   以及任务对它的内容和内部结构的要求。字段名照抄，不改写、不合并、不遗漏。
   字段说明里点名了内部的键（如“每节含 title、gist、points”）时，结果里用这些名字作键：
   模板已照说明预填了字段映射，核对一遍，不对就改。
3. **读原文**：运行 `show`，重复执行直到出现 `END`。每块形如 `[B037|p5] 第一句。 {2}第二句。`：
   `B037` 是块号，`p5` 是页码，`{2}` 标出第 2 句的开头。块号后面带类型的是非正文块：
   `caption` 图表题注、`table` 表格、`figtext` 图内文字、`equation` 公式、
   `footnote` 脚注、`list` 列表项、`heading` 标题。要定位某个事实，用 `find "关键词|keyword"`。
   表格里 `{2}` 是第 2 行，`|` 分隔单元格；空单元格表示这一行在那一列没有值，读数时按列对齐。
   `^` 表示后面的字符在原文里是上标：`10^5` 是 10 的 5 次方，`cm^−1` 是单位的指数，词尾的 `^12` 多是引文号。
4. **写草稿**：用 write 工具把草稿写到 prepare 给出的 `draft.json` 路径，格式见下节。
   直接写文件，不要先在回复里打草稿。先写一份完整但精简的草稿，见“预算”一节。
5. **校验**：运行 `check`。有 `ERROR` 就按提示用 edit 工具改草稿，再 `check`，最多三轮。
6. **定稿**：运行 `finalize`。它写出 `result.json` 和笔记文件（`notes.md`、`evidence.tsv` 等，清单见输出）。
7. **汇报**：用几句话说明状态、结果文件位置、声明缺失的字段和仍未通过的校验项。

每条命令的输出里有一行 `TIME 已用约 N 秒`。它说“时间过半”时不再扩写，说“时间紧”时立刻 `finalize`；
`finalize` 之后的那一行会说还值不值得加厚。

## 草稿格式

`draft.json` 有三部分。prepare 已按本案例的合同字段和论文章节生成 `draft.template.json`，照它填。

```json
{
  "contract": {
    "合同字段A": "你写的内容，事实性语句句末带锚点 [@B012.2]",
    "合同字段B": "@notes.sections",
    "合同字段C": {"@notes.sections": {"section_title": "title", "purpose": "role", "key_points": "points"}},
    "status": "@status"
  },
  "notes": {
    "card": {
      "research_question": "… [@B008.1]",
      "data_materials": "… [@B051.2]",
      "methods": "… [@B031.2]",
      "key_conditions": "… [@B044.4]",
      "main_findings": ["… 80.5% … [@B006.5]"],
      "conclusions": "… [@B118.3]",
      "limitations": ["【作者自述】… [@B010.2]", "【读者推断】… [@B051.2]"],
      "preconditions": ["… [@B051.2]"]
    },
    "sections": [
      {"sec": "S3", "role": "提出问题", "summary": "…", "points": ["… [@B009.1]"], "link": "为 S8 的方法给出动机"}
    ],
    "knowledge_points": [
      {"term": "掩码语言模型", "aliases": ["MLM", "masked language model"], "type": "method", "statement": "… [@B011.3]"}
    ]
  },
  "missing": [
    {"field": "funding_sources", "kind": "not_reported", "note": "全文未见资助说明", "searched": ["funding", "grant"]}
  ]
}
```

**contract**：合同的每个字段一个键，值有四种写法。

- 你写的内容。形状按任务要求，字符串、数组、对象都行；事实性语句句末带锚点。
- 指令，让程序放入它核验过的数据：`@notes`、`@notes.card`、`@notes.sections`、`@notes.knowledge_points`、
  `@evidence`（证据表：每条笔记的原文位置和逐字引文）、`@sources`（输入材料清单：文件、哈希、解析状态）、
  `@status`、`@uncertainty`、`@change_records`、`@verification`、`@outline`（论文目录）、`@artifacts`。
  每个指令放进结果的内容见 prepare 的输出。模板预填的指令是按字段名和说明选的，不合适就换，或自己写。
- 带字段映射的指令。任务规定了字段内部的键名时用它，左边是要输出的键名（可以是中文），右边是笔记包里的键名：
  `{"@notes.sections": {"section_title": "title", "purpose": "role", "key_points": "points"}}`、
  `{"@notes.card": {"研究问题": "research_question", "局限": "limitations"}}`。左边的键先输出；
  你写了内容而映射没列的键（如 `summary`、`link`）附在后面，不会丢。可读的键见 prepare 的输出，
  知识点另有 `locator`（陈述的出处）。
- 留空，并在 `missing` 里声明。空字段不声明等于没完成。例外：名为 `status`、`evidence`、`sources`、
  `uncertainty`、`change_records`、`verification`、`artifacts` 的字段留空时，程序自动填入它算出的数据。

**锚点**：`[@B037]` 引用整块，程序挑出最相关的句子；`[@B037.2]` 引用第 2 句；`[@B037.2-3]` 引用连续两句；
表格按行，`[@B059.3]` 是第 3 行；多个证据连写 `[@B012.1][@B040]`。只引用在 `show` 或 `find` 输出里
见过的块。引文由程序逐字复制，你不用写，也不要在笔记里自己加引号复述原文。

**数值**：照抄原文写法（`80.5%`、`2,500M`），不换算、不四舍五入。自己算出的值在句中写明“推算”。

**card**：八个字段都填。`key_conditions` 写让结论成立的方法条件和参数，`preconditions` 写结论成立的前提，
`limitations` 每条标【作者自述】或【读者推断】。

**sections**：`sec` 用模板给的编号，顺序不变，每个主要章节一条；可按目录再加小节。`role` 写该节在论证中的
作用，`points` 引用该节自己的块，`link` 写它与前后章节的承接关系。`summary` 不带锚点，只概括本节
`points` 已经说过的内容；它里面的数值必须出自本节原文，否则 `check` 报错。

**knowledge_points**：一个概念一条。缩写、全称、同义写法放进 `aliases`，不另起一条。
`type` 取 concept、method、variable、dataset、metric、finding、condition 之一。

**missing**：`kind` 取 `not_reported`（原文未报告）、`cannot_determine`（无法判断）、
`conflict`（材料冲突，例如案例标签与论文实际内容不符）、`material_missing`（材料缺失）。
声明未报告之前先 `find` 检索，把检索词写进 `searched`，程序会记下每个词的命中数。
每条声明都进入结果的不确定性清单；字段留空时，声明就是该字段的值。同一个字段可以有多条声明。
字段已经填了、只是其中一部分原文没有或自相矛盾，也照样声明，`field` 写成 `字段名.子项`。
案例标签与论文不符时，`field` 写标签的键名（见 prepare 的 CASE LABELS 一行，如 `domain`）。

**语言**：按任务要求；任务没说就与 task.md 同语言。专有名词保持原文。

**篇幅**：每次 write 不超过四千字，这是硬上限：单次回复最多 16384 token，写多了会被截断成坏 JSON。
第一份草稿写不下就分两次写：`draft.json` 放 `contract` 和 `card`，`draft.part2.json` 放 `sections`、
`knowledge_points`、`missing`，都写完再 `check`。所有 `draft*.json` 按文件名顺序合并：`contract` 和 `card`
里后写的非空内容覆盖先写的，`sections` 按 `sec` 合并（`points` 追加），其余列表追加。
合同字段的说明里写了篇幅（如“300 字以内”）时照办：字数按去掉锚点后的内容计，超出上限 `check` 报错；
这类字段里的锚点在结果中写成短形式 `[E7 p.6]`，每个约 9 个字符，连同锚点超限时 `check` 给出警告。

## Validation

`check` 逐项核对，`finalize` 把结果写进 `result.json` 的 `verification`：

1. 合同字段：每个必填字段有内容，或已在 `missing` 里声明；`无`、`N/A`、`待补充` 这类占位词不算内容。
2. 锚点存在：每个块号、句号都在索引里。
3. 引文逐字：证据表的 `quote` 由程序从原文复制，带页码、章节、段落、句号。
4. 数值一致：笔记里的每个数值都能在它引用的证据里找到；在同块相邻句里找到时自动并入并记录。
   章节 `summary` 里的数值要能在该章节的原文里找到。
5. 方向一致：笔记写“升”而证据句写“降”时提示复核。
   合同字段有篇幅上限时，去掉锚点后的字数不得超限。
6. 章节对齐：章节笔记的顺序与论文一致，主要章节没有遗漏，要点引用的是本节的块。
7. 关键笔记带锚点：卡片字段、章节要点、知识点陈述都有锚点。
8. 知识点不重复：同名或同别名的条目会被指出。
9. 缺失声明：声明“未报告”的检索词若在原文有命中，会提示复核。
10. 阅读覆盖：被引用却没展示过的块会被指出。

状态由校验决定，不由你声明：`success` 成功、`partial` 部分完成、`cannot_determine` 无法判断、
`refused` 拒答、`failed` 运行失败。`parse` 说明论文是否可读，`contract` 说明任务是否答完，两者分开。
`ERROR` 必须处理；`WARNING` 看一眼，确有问题再改。

## Failure modes

| 症状 | 动作 |
| --- | --- |
| prepare 报 `parse=failed`，原因是 `encrypted`、`scanned_no_ocr`、`garbled_text`、`no_pdf_extractor`、`damaged_or_unreadable`、`empty_file`、`unsupported_format` 或 `material_missing` | 不猜内容。在 `missing` 里逐个声明合同字段（`material_missing` 或 `cannot_determine`，note 写原因），`check` 后 `finalize`，汇报 human takeover 给出的接管位置 |
| prepare 报 `parse=partial`，提示还有页没提取或 OCR 没做完 | 再运行一次 `prepare`，它从断点继续；提示消失后再读原文 |
| 目录里没有章节，或提示未识别出标题 | 按页或按出现顺序组织要点，并在 `missing` 里用 `cannot_determine` 说明章节无法对齐 |
| 目录提示 `REFERRED TO BUT NOT EXTRACTED` | 那张图表的题注没提取到：相关结论引用正文里描述它的句子，并在 `missing` 里说明 |
| 阅读稿里表格或图内文字被折叠 | 需要其中的值时 `show --blocks B059 --full` |
| 论文很长，prepare 建议分多次读 | 先 `show --skim` 通读要点，再对要引用的章节 `show --section S5` 精读 |
| `show` 的输出开头没有 `SHOW B…` 行，或结尾没有 `NEXT`、`END` 行 | 输出被截断了：`show --max-chars 15000 --from 上次读到的块号` 重读 |
| 案例标签与论文实际内容不符 | 以论文为准，不按标签补造；在 `missing` 里声明 `conflict`，`field` 写标签的键名 |
| 论文不是任务要求的语言 | 笔记用任务要求的语言写，引文保留原文 |
| `check` 报 `JSON ERROR` | 按提示的行列用 edit 工具修正，不要整份重写 |
| `number_not_in_evidence` | 提示里给出了数值所在的块：改引那一块，或更正数值 |
| `number_not_in_source` | 原文没有这个数：核对后更正，或写明“推算” |
| `summary_number_unsupported` | 章节摘要里的数值不在该章节原文中：改成带锚点的 `points`，或删去该数值 |
| `contract_length` | 字段超过合同给的篇幅：压缩内容，保留锚点；`…_with_anchors` 只是警告 |
| `anchor_unknown_block`、`anchor_sentence_range` | 用 `find` 或 `show --blocks B030-B040` 确认块号和句号 |
| `anchor_equation`、`anchor_heading`（警告） | 公式块的文字会丢结构，标题不是证据：改引正文句 |
| `contract_field_empty` | 填写并加锚点；原文确实没有，就在 `missing` 里声明 |
| `section_order`、`section_missing`、`section_unknown` | 按 prepare 打印的目录调整 `sec` 的取值、顺序，补上漏掉的章节 |
| `directive_map` | 字段映射右边的键名写错了，按提示里列出的可读键改 |
| 时间或请求次数快用完 | 直接 `finalize`。结果会标为部分完成并列出未通过项，早期结果已经保底 |
| 任务要求编造数据，或材料根本不是论文 | 在草稿顶层写 `"refuse": {"reason": "…"}`，`finalize` 后状态为拒答 |
| 任何命令报 `ERROR in …` | 程序已写出状态为运行失败的 `result.json`；重试一次，仍失败就如实汇报 |

## 预算

每个案例最多 64 次模型请求、900 秒、每次回复 16384 token（含思考）。时间主要花在你写草稿上，
所以分两步走，先保证有一份通过校验的完整结果：

1. **先交一份精简而完整的**：合同字段全部写到，卡片八个字段各一两句，每个主要章节 2 到 3 条要点，
   知识点 5 到 8 条。写完立刻 `check`，通过后立刻 `finalize`。
2. **有时间再加厚**：`TIME` 行仍显示“时间充裕”时，把补充的要点和知识点写进 `draft.part3.json`
   （同一章节用同一个 `sec`，程序会合并），再 `check`、`finalize` 一次。

请求次数参考：prepare 1，show 1 到 4，写草稿 1 到 3，check 1 到 3，finalize 1 到 2，汇报 1。
命令几秒内返回。不要重复读同一段，不要在写草稿前长篇思考，写完就校验。

## 输出

`result.json` 的键依次是：`case_id`，合同的全部字段，然后是 `status`、`status_detail`、`uncertainty`、`sources`、
`verification`、`change_records`、`evidence`、`artifacts`、`skill_report`；合同字段没有引用笔记包时再加 `notes`。
`status` 是状态词；原因、`parse`、`contract` 和人工接管位置在 `status_detail`。只有合同把 `status` 定为对象时，
`status` 才是那个对象。证据表只写一份：合同有字段要它时就在那个字段里（`evidence`，或要“每条笔记的
原文位置”的 `sources`，这时输入材料清单另存在 `source_documents`），否则在 `evidence`。
笔记里的锚点会变成 `[E7 p.6 §3.2 ¶4 s2]`：证据编号、页码、章节、段落、句号，`E7` 对应证据表里的逐字引文；
`source_blocks.txt` 是带块号的原文分块，凭它可以独立复核每一条锚点。

最小示例在 `examples/minimal/`。自检：`python3 SK/scripts/anchornote.py selftest`。
