---
name: weekly-skill
description: "凡任务涉及论文总结、章节总结、结构化笔记、阅读笔记、论文卡片、知识点提取、证据回链或要求结论回到原文定位，先加载本 Skill 再动手。它读取科研案例（/input/case.json、task.md 与论文 PDF 等材料），生成与原文章节对齐、带页码段落锚点的文献总结与结构化笔记，并写出含全部 output_contract 字段的 /app/output/result.json；自带脚本负责 PDF 解析（双栏、扫描件 OCR、加密识别）、逐字引文、数值核对与状态判定。Use for paper summarization, structured reading notes, paper cards and source-anchored result.json."
---

# AnchorNote：带锚点的论文结构化笔记

把一篇论文变成与原文章节对齐、字段齐备、每条都能回到原文的笔记，并写出合同要求的 `result.json`。
分工：程序做能核验的事（解析、切块、定位、逐字引文、数值核对、状态判定），你做阅读和判断。

三条纪律：

- 不要自己写 PDF 解析代码，也不要手抄引文。这两件事程序已经做了，而且做得更准。
- 原文没有的内容不要补。写进 `missing`，程序会如实记入结果。
- 规则都在本文件和各命令的输出里。`README.md`、`references/`、`templates/`、`examples/` 是给人查阅的，运行时不读，也不跑 `selftest`。

适用：任务给出 `case.json`、`task.md` 和论文，要求总结、笔记、论文卡片、知识点或带原文定位的结论。扫描件、加密文档、超长文、非中文论文也走这套流程。

## Workflow

加载本文件后的第一步，原样运行这一条：

```bash
python3 /skills/weekly-skill/scripts/anchornote.py prepare
```

Skill 不在 `/skills/weekly-skill` 时换成加载本文件时给出的 Base directory；没有 `python3` 就用 `python`。
默认读 `/input`、在 `/app/work` 工作、写到 `/app/output`；任务给了别的路径才给它加 `--input DIR --work DIR --out DIR`。
之后每一步的完整命令都印在上一条命令输出的末尾（`NEXT` 或 `END` 处），照抄执行；下文只写子命令名。

1. **准备**：`prepare` 建块索引，在输出目录先存一份“部分完成”的早期 `result.json` 保底，并打印任务全文、case.json、
   `output_contract` 字段清单、论文目录和草稿模板。输出里出现 `===== NEXT =====` 即完成；`DOC` 行不是 `parse=ok` 时先查故障表。
2. **对合同**（不运行命令）：草稿 `contract` 的键就是 OUTPUT CONTRACT 一节列的字段名，模板已照抄，不增、不减、不改名。
   逐个对照字段说明核对模板预填的值：指令放进结果的内容（prepare 在模板后面列了）不是说明要的，就换指令或自己写；
   说明点名了内部的键（如“每节含 title、gist、points”）而字段映射没用这些名字，就改映射。
3. **读原文**：运行 `show`，重复执行直到出现 `END`。每块形如 `[B037|p5] 第一句。 {2}第二句。`：
   `B037` 是块号，`p5` 是页码，`{2}` 标出第 2 句的开头。块号后面带类型的是非正文块：
   `caption` 图表题注、`table` 表格、`figtext` 图内文字、`equation` 公式、
   `footnote` 脚注、`list` 列表项、`heading` 标题。要定位某个事实，用 `find "关键词|keyword"`。
   表格里 `{2}` 是第 2 行，`|` 分隔单元格；空单元格表示这一行在那一列没有值，读数时按列对齐。
   `^` 表示后面的字符在原文里是上标：`10^5` 是 10 的 5 次方，`cm^−1` 是单位的指数，词尾的 `^12` 多是引文号。
4. **写草稿**：用 write 工具直接写到 prepare 给出的 `draft.json` 路径，不在回复里打草稿，格式见下节。先写精简而完整的一份：
   合同字段全写到，卡片八个字段各一两句，每个主要章节 2 到 3 条要点，知识点 5 到 8 条。文件写完（分两份时两份都写完）即完成。
5. **校验**：`check`。`ERRORS` 下每一条的 `→` 后面是改法，用 edit 工具照改再 `check`，直到 `CHECK PASSED`；改过三轮还有错也进下一步。`WARNINGS` 里的 `anchor_unsupported` 是说所引的块不像这句话的出处：先 `show` 它点名的那一块，对得上就改锚，所引句只是换了说法就不动。
6. **定稿**：`finalize`，输出 `FINALIZE: status=…` 即完成。它写出 `result.json` 和 `notes.md` 等文件并列出清单，不用再读回这些文件。
7. **汇报**：用几句话说明状态、结果文件位置、声明缺失的字段和仍未通过的校验项，然后结束。

每条命令的输出里有一行 `TIME`，写着已用秒数和这时该怎么做，照它做：“时间过半”不再扩写，“时间紧”立刻 `finalize`。

## 草稿格式

`draft.json` 有三部分，照 prepare 输出里 DRAFT TEMPLATE 一节的模板填（它按本案例的合同字段和论文章节生成）。

```json
{
  "contract": {
    "你自己写的字段": "内容，事实性语句句末带锚点 [@B012.2]",
    "要章节笔记的字段": "@notes.sections",
    "规定了内部键名的字段": {"@notes.sections": {"section_title": "title", "purpose": "role", "key_points": "points"}},
    "原文没有答案的字段": ""
  },
  "notes": {
    "card": {
      "research_question": "… [@B008.1]",
      "data_materials": "… [@B051.2]",
      "methods": "… [@B031.2]",
      "key_conditions": "… [@B044.4]",
      "main_findings": ["… 84.5% … [@B011.2]"],
      "conclusions": "… [@B118.3]",
      "limitations": ["【作者自述】… [@B010.2]", "【读者推断】… [@B051.2]"],
      "preconditions": ["… [@B051.2]"]
    },
    "sections": [
      {"sec": "S3", "role": "提出问题", "summary": "…", "points": ["… [@B009.1]"], "link": "为 S8 的方法给出动机"}
    ],
    "knowledge_points": [
      {"term": "液相酯化", "aliases": ["LPE", "liquid-phase esterification"], "type": "concept", "statement": "… [@B007.1]"}
    ]
  },
  "missing": [
    {"field": "原文没有答案的字段", "kind": "not_reported", "note": "全文未见资助说明", "searched": ["funding", "grant"]}
  ]
}
```

**contract**：合同的每个字段一个键，值有四种写法。

- 你写的内容。形状按任务要求，字符串、数组、对象都行；事实性语句句末带锚点。
- 指令，让程序放入它核验过的数据：`@notes`（整包笔记）、`@notes.card`、`@notes.sections`、`@notes.knowledge_points`、
  `@evidence`、`@status` 等。各指令放进结果的内容，印在 prepare 输出里模板的后面。
- 带字段映射的指令（上例“规定了内部键名的字段”一行）。任务规定了字段内部的键名时用它，左边是要输出的键名（可以是中文），右边是笔记包里的键名；
  你写了内容而映射没列的键（如 `summary`、`link`）附在后面，不会丢。可读的键印在 prepare 的输出里。
- 留空，并在 `missing` 里声明。空字段不声明等于没完成。

**锚点**：`[@B037]` 引用整块，程序挑出最相关的句子；`[@B037.2]` 引用第 2 句；`[@B037.2-3]` 引用连续两句；
表格按行，`[@B059.3]` 是第 3 行；多个证据连写 `[@B012.1][@B040]`。只引用在 `show` 或 `find` 输出里
见过的块。引文由程序逐字复制，你不用写，也不要在笔记里自己加引号复述原文。

**数值**：照抄原文写法（`84.5%`、`2,500 rpm`），不换算、不四舍五入。自己算出的值在句中写明“推算”。

**card**：八个字段都写；原文确实没有的留空，并在 `missing` 里声明，`field` 写 `card.字段名`（如 `card.limitations`）。
`key_conditions` 写让结论成立的方法条件和参数（如温度、配比、数据规模），`preconditions` 写结论成立的前提
（如“只在所测温度范围内成立”），`limitations` 每条标【作者自述】或【读者推断】。

**sections**：`sec` 用模板给的编号，顺序不变，模板列出的每个章节各写一个条目；可按目录再加小节。`role` 写该节在论证中的
作用，`points` 引用该节自己的块，`link` 写它与前后章节的承接关系。`summary` 不带锚点，只概括本节
`points` 已经说过的内容；它里面的数值必须出自本节原文，否则 `check` 报错。

**knowledge_points**：一个概念一条。缩写、全称、同义写法放进 `aliases`，不另起一条。
`type` 取 concept、method、variable、dataset、metric、finding、condition 之一。

**missing**：`kind` 取 `not_reported`（原文未报告）、`cannot_determine`（无法判断）、`conflict`（材料冲突）、
`material_missing`（材料缺失）。声明未报告之前先 `find` 检索，把检索词写进 `searched`，程序会记下每个词的命中数。
字段留空时，声明就是它的值。字段已经填了、只是其中一部分原文没有或自相矛盾，也照样声明，`field` 写成 `字段名.子项`。

**语言**：笔记用任务要求的语言写，任务没说就与 task.md 同语言，论文是别的语言也一样；专有名词和引文保持原文。

**篇幅**：每次 write 不超过四千字，这是硬上限：单次回复最多 16384 token，写多了会被截断成坏 JSON。
模板里 `sections` 多于 5 条时不要等写不下，直接分两次写：`draft.json` 放 `contract` 和 `card`，`draft.part2.json` 放 `sections`、
`knowledge_points`、`missing`，都写完再 `check`。所有 `draft*.json` 按文件名顺序合并：`contract` 和 `card`
里后写的非空内容覆盖先写的，`sections` 按 `sec` 合并（`points` 追加），其余列表追加。
合同字段的说明里写了篇幅（如“300 字以内”）时照办，字数不含锚点；超了 `check` 会说要压到多少。

## Validation

`check` 逐项核对，`finalize` 把结果写进 `result.json` 的 `verification`：合同字段有内容或已在 `missing` 里声明（`无`、`N/A`、
`待补充` 这类占位词不算内容）；锚点的块号和句号存在；数值在它引用的证据里，章节 `summary` 的数值在该章节原文里；
“升”“降”方向与证据一致；不超合同给的篇幅；章节顺序与论文一致、主要章节不缺、要点引用本节的块；卡片字段、章节要点、
知识点陈述都带锚点；知识点不重名；声明“未报告”的检索词在原文没有命中；被引用的块都展示过。
它只核对位置和数值，核对不了转述是否忠于原意：写每条笔记时对着所引的原句把关。

状态由校验决定，不由你声明：`success` 成功、`partial` 部分完成、`cannot_determine` 无法判断、
`refused` 拒答、`failed` 运行失败。`WARNING` 看一眼，确有问题再改。

## Failure modes

| 症状 | 动作 |
| --- | --- |
| prepare 报 `parse=failed`（加密、扫描件无 OCR、乱码、文件损坏或为空、格式不支持、材料缺失） | 不猜内容，照它 `NEXT` 说的做：在 `missing` 里逐个声明合同字段（`material_missing` 或 `cannot_determine`，note 写原因），`check` 后 `finalize`，汇报 human takeover 给出的接管位置 |
| prepare 报 `parse=partial`，提示还有页没提取或 OCR 没做完 | 先再运行一次 `prepare`，它从断点继续；提示消失后再读原文 |
| 目录（OUTLINE）里没有 `[body]` 章节 | 按页或按出现顺序组织要点，并在 `missing` 里用 `cannot_determine` 说明章节无法对齐 |
| 目录提示 `REFERRED TO BUT NOT EXTRACTED` | 那张图表的题注没提取到：相关结论引用正文里描述它的句子，并在 `missing` 里说明 |
| 论文很长、表格或图内文字被折叠、有公式块 | prepare 和阅读稿会当场给出做法（`show --skim`、`show --blocks … --full`、公式只引解释它的正文句），照做 |
| `show` 的输出开头没有 `SHOW B…` 行，或结尾没有 `NEXT`、`END` 行 | 输出被截断了：`show --max-chars 15000 --from 上次读到的块号` 重读 |
| 案例标签与论文实际内容不符 | 以论文为准，不按标签补造；在 `missing` 里声明 `conflict`，`field` 写标签的键名（见 prepare 的 CASE LABELS 一行） |
| `check` 报 `JSON ERROR` 或 `[错误码]` | `JSON ERROR` 按提示的行列用 edit 工具修正，不要整份重写；其余每条 `→` 后面就是改法，照改 |
| 任务明确要求虚构或伪造数据，或材料根本不是文献 | 在草稿顶层写 `"refuse": {"reason": "…"}`，`finalize` 后状态为拒答。原文没有某项内容、标签与论文不符都不是拒答理由，照常做并在 `missing` 里声明 |
| 命令报 `ERROR in …` | 重试一次。仍失败：`show`、`find`、`check` 出错就跳过它，最后照常 `finalize`；`prepare`、`finalize` 出错时程序已写出运行失败的 `result.json`，如实汇报 |

## 预算

每个案例最多 64 次模型请求、900 秒、每次回复 16384 token（含思考）。时间主要花在你写草稿上，所以先按第 4 步定稿一份精简的，
`finalize` 后的 `TIME` 行还说“时间充裕”才加厚：把补充的要点和知识点写进 `draft.part3.json`（同一章节用同一个 `sec`，
程序会合并），再 `check`、`finalize` 一次。不要重复读同一段，不要在写草稿前长篇思考，写完就校验。

## 输出

`finalize` 写出 `result.json`（`case_id`、合同的全部字段，再加 `status`、`status_detail`、`uncertainty`、`sources`、`evidence`、
`verification`、`change_records` 等）和 `notes.md`、`source_blocks.txt` 等文件，并打印清单。`status` 是状态词，原因在 `status_detail`。
笔记里的锚点会变成 `[E7 p.6 §3.2 ¶4 s2]`：证据编号、页码、章节、段落、句号，`E7` 对应证据表里的逐字引文。
