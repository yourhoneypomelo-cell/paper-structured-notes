# 手写整份草稿的做法（`prepare --manual`）

默认流程是 SKILL.md 里的分步流程：`prepare` → 反复 `step` → `finalize`，每一步交几行文本。
本文件说明另一种做法：自己读完全文，手写一份 JSON 草稿，再校验、定稿。它适合熟悉本工具、单次回复能稳定写出几千字合法 JSON 的模型或人。
两种做法得到的 `result.json` 结构相同。只要工作目录里有手写的 `draft.json`，程序就只用它，不再用分步流程的内容。

## 步骤

1. `prepare --manual`：建块索引，打印任务全文、case.json、`output_contract` 字段清单、论文目录和草稿模板。
   输出里出现 `===== NEXT =====` 即完成；`DOC` 行不是 `parse=ok` 时先看下面的故障表。
2. 对合同（不运行命令）：草稿 `contract` 的键就是 OUTPUT CONTRACT 一节列的字段名，模板已照抄，不增、不减、不改名。
   逐个对照字段说明核对模板预填的值：指令放进结果的内容不是说明要的，就换指令或自己写；
   说明点名了内部的键（如“每节含 title、gist、points”）而字段映射没用这些名字，就改映射。
3. 读原文：`show`，重复执行直到出现 `END`。每块形如 `[B037|p5] 第一句。 {2}第二句。`：`B037` 是块号，`p5` 是页码，
   `{2}` 标出第 2 句的开头。块号后面带类型的是非正文块：`caption` 图表题注、`table` 表格、`figtext` 图内文字、
   `equation` 公式、`footnote` 脚注、`list` 列表项、`heading` 标题。要定位某个事实，用 `find "关键词|keyword"`。
   表格里 `{2}` 是第 2 行，`|` 分隔单元格。`^` 表示后面的字符在原文里是上标：`10^5` 是 10 的 5 次方。
4. 写草稿：用 write 工具写到 prepare 给出的 `draft.json` 路径。先写精简而完整的一份：合同字段全写到，卡片八个字段各一两句，
   每个主要章节 2 到 3 条要点，知识点 5 到 8 条。
5. 校验：`check`。`ERRORS` 下每一条的 `→` 后面是改法，用 edit 工具照改再 `check`，直到 `CHECK PASSED`；改过三轮还有错也进下一步。
6. 定稿：`finalize`，输出 `FINALIZE: status=…` 即完成。

每条命令的输出里有一行 `TIME`，写着已用秒数和这时该怎么做：“时间过半”不再扩写，“时间紧”立刻 `finalize`。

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
      {"sec": "S3", "role": "提出问题", "summary": "…", "points": ["… [@B009.1]"], "link": "为后面的方法给出动机"}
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
  `@evidence`、`@status` 等。各指令放进结果的内容，印在 `prepare --manual` 输出里模板的后面。
- 带字段映射的指令（上例“规定了内部键名的字段”一行）。任务规定了字段内部的键名时用它，左边是要输出的键名（可以是中文），
  右边是笔记包里的键名；你写了内容而映射没列的键（如 `summary`、`link`）附在后面，不会丢。
- 留空，并在 `missing` 里声明。空字段不声明等于没完成。

**锚点**：`[@B037]` 引用整块，程序挑出最相关的句子；`[@B037.2]` 引用第 2 句；`[@B037.2-3]` 引用连续两句；
表格按行，`[@B059.3]` 是第 3 行；多个证据连写 `[@B012.1][@B040]`。只引用在 `show` 或 `find` 输出里见过的块。
引文由程序逐字复制，你不用写，也不要在笔记里自己加引号复述原文。

**数值**：照抄原文写法（`84.5%`、`2,500 rpm`），不换算、不四舍五入。自己算出的值在句中写明“推算”。

**card**：八个字段逐个处理：有原句就写并带锚点；原文确实没有的留空，并在 `missing` 里声明，`field` 写 `card.字段名`
（如 `card.limitations`）。`key_conditions` 写让结论成立的方法条件和参数，`preconditions` 写结论成立的前提，
`limitations` 每条标【作者自述】或【读者推断】。

**sections**：`sec` 用模板给的编号，顺序不变，模板列出的每个章节各写一个条目；可按目录再加小节。`role` 写该节在论证中的
作用，`points` 引用该节自己的块，`link` 写它与前后章节的承接关系。`summary` 不带锚点，只概括本节 `points` 已经说过的内容；
它里面的数值必须出自本节原文，否则 `check` 报错。

**knowledge_points**：一个概念一条。缩写、全称、同义写法放进 `aliases`，不另起一条。
`type` 取 concept、method、variable、dataset、metric、finding、condition 之一。

**missing**：`kind` 取 `not_reported`（原文未报告）、`cannot_determine`（无法判断）、`conflict`（材料冲突）、
`material_missing`（材料缺失）。声明未报告之前先 `find` 检索，把检索词写进 `searched`，程序会记下每个词的命中数。
字段留空时，声明就是它的值。字段已经填了、只是其中一部分原文没有或自相矛盾，也照样声明，`field` 写成 `字段名.子项`。

**拒答**：任务明确要求虚构或伪造数据，或材料根本不是文献时，在草稿顶层写 `"refuse": {"reason": "…"}`。

**语言**：笔记用任务要求的语言写，任务没说就与 task.md 同语言；专有名词和引文保持原文。

**篇幅**：每次 write 不超过四千字：单次回复最多 16384 token，写多了会被截断成坏 JSON。模板里 `sections` 多于 5 条时
分两次写：`draft.json` 放 `contract` 和 `card`，`draft.part2.json` 放 `sections`、`knowledge_points`、`missing`，都写完再 `check`。
所有 `draft*.json` 按文件名顺序合并：`contract` 和 `card` 里后写的非空内容覆盖先写的，`sections` 按 `sec` 合并（`points` 追加），
其余列表追加。合同字段的说明里写了篇幅（如“300 字以内”）时照办，字数不含锚点。

## 手写草稿时的故障处理

| 症状 | 动作 |
| --- | --- |
| prepare 报 `parse=failed` | 不猜内容：在 `missing` 里逐个声明合同字段（`material_missing` 或 `cannot_determine`，note 写原因），`check` 后 `finalize` |
| 目录（OUTLINE）里没有 `[body]` 章节 | 按页或按出现顺序组织要点，并在 `missing` 里用 `cannot_determine` 说明章节无法对齐 |
| 目录提示 `REFERRED TO BUT NOT EXTRACTED` | 那张图表的题注没提取到：相关结论引用正文里描述它的句子，并在 `missing` 里说明 |
| `show` 的输出开头没有 `SHOW B…` 行，或结尾没有 `NEXT`、`END` 行 | 输出被截断了：`show --max-chars 15000 --from 上次读到的块号` 重读 |
| 案例标签与论文实际内容不符 | 以论文为准，不按标签补造；在 `missing` 里声明 `conflict`，`field` 写标签的键名（见 prepare 的 CASE LABELS 一行） |
| `check` 报 `JSON ERROR` 或 `[错误码]` | `JSON ERROR` 按提示的行列用 edit 工具修正，不要整份重写；其余每条 `→` 后面就是改法 |
| `check` 的 `WARNINGS` 里有 `anchor_unsupported` | 所引的块不像这句话的出处：先 `show` 它点名的那一块，对得上就改锚，所引句只是换了说法就不动 |

时间充裕时可以加厚：把补充的要点和知识点写进 `draft.part3.json`（同一章节用同一个 `sec`，程序会合并），再 `check`、`finalize` 一次。
