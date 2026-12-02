# 字段字典

草稿（模型写）和结果（程序写）里每个字段的含义、类型和校验方式。
运行 Skill 时不需要读本文件；它供核对结果、复用笔记和二次开发查阅。

“判定”一列说明该字段由谁保证：**机器** 表示程序校验或直接生成，**人工** 表示需要读者确认。

## 草稿 `draft.json`

顶层三个键，外加一个可选键。可以拆成 `draft.json`、`draft.part2.json` 等多个文件，程序按文件名顺序合并。

| 键 | 类型 | 含义 |
| --- | --- | --- |
| `contract` | 对象 | 输出合同的字段，键名与合同一致 |
| `notes` | 对象 | 笔记包：`card`、`sections`、`knowledge_points` |
| `missing` | 数组 | 缺失声明 |
| `refuse` | 对象，可选 | `{"reason": "…"}`，写了它状态就是拒答 |

### `contract` 的值

| 写法 | 含义 |
| --- | --- |
| 字符串、数组、对象 | 模型写的内容，事实性语句带锚点标记 |
| `"@notes"` | 整个笔记包 |
| `"@notes.card"`、`"@notes.sections"`、`"@notes.knowledge_points"` | 笔记包的一部分 |
| `{"@notes.sections": {"section_title": "title", "key_points": "points"}}` | 带字段映射的指令：左边是要输出的键名，右边是笔记包里的键名，见下 |
| `"@evidence"` | 证据表：每条笔记的原文位置和逐字引文 |
| `"@status"` | 状态词；带枚举时取枚举里对应的词，合同只用中文列出状态时给中文词；合同把该字段定为对象时给完整的状态对象 |
| `"@status.state"`、`"@status.label"` | 状态词（英文）、状态词（中文） |
| `"@sources"` | 输入材料清单：文件、哈希、页数、提取器、解析状态 |
| `"@uncertainty"`、`"@change_records"`、`"@verification"` | 对应的结果字段 |
| `"@outline"` | 论文目录：章节编号、标题、层级、页码、块范围 |
| `"@artifacts"` | 输出文件清单 |
| `"@paper.title"`、`"@paper.language"` | 识别出的标题、语言 |
| 留空并在 `missing` 声明 | 该字段写入缺失说明 |
| 留空且字段名是 `status`、`evidence`、`sources`、`uncertainty`、`change_records`、`verification`、`artifacts`（及常见同义名） | 程序填入它算出的数据，并在 `change_records` 里记一条 `field_filled_by_program` |

**字段映射**。合同规定了字段内部的键名时用它。可读的键：

| 指令 | 右边可写的键 |
| --- | --- |
| `@notes.sections` | `sec`、`title`、`pages`、`blocks`、`role`、`summary`、`points`、`link` |
| `@notes.card` | 八个卡片字段 |
| `@notes.knowledge_points` | `term`、`aliases`、`type`、`statement`、`locator`（陈述的出处，如 `E7 p.6 §3.2 ¶4 s2`） |
| `@evidence` | 证据表的列，见 `anchor-format.md` |
| `@outline` | `sec`、`title`、`level`、`kind`、`pages`、`blocks` |

映射列出的键按它的顺序先输出。模型写了内容、映射却没有列出的键（`role`、`summary`、`link`、卡片的其余字段、
`type`）不丢，附在映射键之后：映射的键名是中文时用中文名（作用、摘要、承接、研究问题、数据与材料、方法、
方法条件、主要发现、结论、局限、结论成立的前提、术语、别名、类型、陈述），否则用原名；
`change_records` 里记一条 `field_map_extra_keys`。空的键不附，程序补的 `sec`、`pages`、`blocks` 不附。

**模板的预填**。`prepare` 按合同给每个字段预填：字段名或说明表明它要的是章节笔记、论文卡片或知识点时，
填对应的指令；说明里点名了内部的键（“每节含 title、gist、points”“术语、缩写与同义写法、定义、出处”）、
而且每个名字在笔记包里各有对应时，填一份用这些名字的字段映射；有名字对不上时填不带映射的指令，
并在输出里指出是哪几个名字。预填只是建议，模型对照合同核对后可以改，也可以自己写这个字段。

名为 `sources` 的合同字段填什么，看合同怎么说：说明里要的是“每条笔记的原文位置、页码、章节、段落”，
或者合同里没有单独的证据字段，就填证据表（`@evidence`）；说明里要的是文件、材料清单，
或者合同另有 `evidence` 字段，就填输入材料清单（`@sources`）。模板按这条规则预填，可以改。

### `notes.card`（论文卡片，八个字段）

| 字段 | 类型 | 写什么 | 判定 |
| --- | --- | --- | --- |
| `research_question` | 字符串 | 论文要回答的问题 | 机器查锚点；内容人工 |
| `data_materials` | 字符串 | 数据、材料、样本及其规模 | 机器查锚点与数值 |
| `methods` | 字符串 | 做法 | 机器查锚点 |
| `key_conditions` | 字符串 | 关键参数、设置、适用条件 | 机器查锚点与数值 |
| `main_findings` | 字符串数组 | 主要发现，一条一句，带数值 | 机器查锚点与数值 |
| `conclusions` | 字符串 | 作者的最终主张 | 机器查锚点；内容人工 |
| `limitations` | 字符串数组 | 局限，每条以【作者自述】或【读者推断】开头 | 机器查锚点；推断是否合理人工 |
| `preconditions` | 字符串数组 | 结论成立的前提 | 机器查锚点；内容人工 |

八个字段固定，多篇论文的卡片可以并排比较。

### `notes.sections`（章节笔记，数组）

| 字段 | 类型 | 写什么 | 判定 |
| --- | --- | --- | --- |
| `sec` | 字符串 | 章节：程序给的编号 `S5`，也接受论文自己的编号 `3.2` 或标题 | 机器：必须存在，顺序与论文一致 |
| `role` | 字符串 | 该节在论证中的作用，如提出问题、方法、结果、讨论 | 人工 |
| `summary` | 字符串 | 该节概括，可不带锚点 | 人工 |
| `points` | 字符串数组 | 要点，每条带锚点，引用该节自己的块 | 机器查锚点、数值、是否落在本节 |
| `link` | 字符串 | 与前后章节的承接关系 | 人工 |

结果里每条还会带上程序补的 `title`（论文原标题）、`pages`、`blocks`。

### `notes.knowledge_points`（知识点，数组）

| 字段 | 类型 | 写什么 | 判定 |
| --- | --- | --- | --- |
| `term` | 字符串 | 术语的规范名 | 机器：与别名一起去重 |
| `aliases` | 字符串数组 | 缩写、全称、同义写法 | 机器：去重时计入 |
| `type` | 字符串 | `concept`、`method`、`variable`、`dataset`、`metric`、`finding`、`condition` | 人工 |
| `statement` | 字符串 | 定义或结论，带锚点 | 机器查锚点与数值 |

结果里每条还会带上程序补的 `locator`：陈述所引证据的编号和定位，供合同要求“出处”一栏时用。

去重规则：术语和别名忽略大小写、空格、连字符和词尾的 s 后相同，视为重复。

### `missing`（缺失声明，数组）

| 字段 | 类型 | 写什么 |
| --- | --- | --- |
| `field` | 字符串 | 合同字段名；`card.limitations` 这样的笔记路径；字段已填、只声明其中一部分时写 `字段名.子项`；案例标签冲突写标签的键名 |
| `kind` | 字符串 | `not_reported` 原文未报告，`cannot_determine` 无法判断，`conflict` 材料冲突，`material_missing` 材料缺失 |
| `note` | 字符串 | 说明，一句话 |
| `searched` | 字符串数组 | 检索过的词；程序统计每个词在全文的命中块数 |

`kind` 也接受中文：未报告、无法判断、冲突、材料缺失。
同一个 `field` 可以有多条声明，每一条都进入 `uncertainty`；字段留空时，这些声明依次写进该字段的值。
草稿声明了某个标签的冲突时，程序不再为同一个标签另记一条。

## 结果 `result.json`

键的顺序：`case_id`、`status`、`status_detail`，合同字段按合同的顺序（装证据表的那个排在合同字段的最后），然后是下表其余各项。
合同里已有同名字段时不重复。这样排是因为证据表占文件的六成左右：排在它后面的状态和不确定项，读文件开头的人和程序都看不到。

| 键 | 类型 | 含义 | 判定 |
| --- | --- | --- | --- |
| `case_id` | 与输入一致 | 输入标识，取自 case.json | 机器 |
| 合同字段 | 按合同 | 模型写的内容（锚点已换成引用），或指令放入的程序数据，或缺失说明 | 见上 |
| `status` | 字符串 | 状态词：`success`、`partial`、`cannot_determine`、`refused`、`failed`。合同把 `status` 定为对象时，这里是下面的状态对象 | 机器 |
| `status_detail` | 对象 | 完整的状态对象，见下，紧跟在 `status` 之后；`status` 本身已是对象时不出现 | 机器 |
| `uncertainty` | 数组 | 不确定项，见下 | 机器汇总 |

下面五个块和 `status_detail` 里的计数（`anchors`、`notes`、`evidence`、`effort`）是本次运行自己的记录。合同没点名时，它们不放进 result.json，而写在同目录 `verification_report.json` 的 `result_record` 下：读笔记的人用不到，复核的人从那里取。`status_detail.check` 一句话写明程序核对了什么、没核对什么。

| 键 | 类型 | 含义 | 判定 |
| --- | --- | --- | --- |
| `sources` | 数组 | 材料清单：文件、角色、类型、sha256、字节数、页数、提取器、语言、标题、块数、解析状态 | 机器 |
| `source_documents` | 数组 | 同一份材料清单；仅当合同字段 `sources` 装的是证据表时出现 | 机器 |
| `verification` | 对象 | `checks` 逐项校验结果，`machine_checked` 机器判定的项，`needs_human` 需人工确认的项 | 机器 |
| `change_records` | 数组 | 处理记录：提取、去页眉页脚、双栏重排、OCR、校验轮次、锚点扩展、缺失声明、状态判定 | 机器 |
| `notes` | 对象 | 笔记包；仅当合同字段没有用指令引用它时出现 | 见上 |
| `evidence` | 数组 | 证据表，字段见 `anchor-format.md`；PDF 的条目带 `bbox`（块在页面上的矩形，`[页码, x0, y0, x1, y1]`，原点左上）。全文只写一份：合同有字段装了它（`evidence`，或要“原文位置”的 `sources`）时就在那个字段里，这里不再重复；`skill_report.evidence_field` 写明它在哪个键下 | 机器 |
| `artifacts` | 数组 | 输出文件清单 | 机器 |
| `skill_report` | 对象 | Skill 名称与版本、锚点格式说明、路径、所用提取器、阅读覆盖、用时（`timing`：各命令次数、程序自身秒数 `script_seconds`、从首次 prepare 起的 `wall_seconds`、退回修改的步数 `units_sent_back`）；分步流程另有 `guided`：`units` 全部步骤，`written_by_model` 模型写的，`program_choice` 保留程序所选原句的，`repaired` 去掉了有问题条目的，`handed_back_unchanged` 模型原样交回程序原句的 | 机器 |

### `status_detail`（状态对象）

| 字段 | 含义 |
| --- | --- |
| `state` | `success`、`partial`、`cannot_determine`、`refused`、`failed` |
| `label` | 成功、部分完成、无法判断、拒答、运行失败 |
| `reasons` | 判定原因，逐条 |
| `parse.state`、`parse.reason` | 论文解析：`ok`、`partial`、`failed`，及原因代码 |
| `contract` | `required` 必填数，`filled` 已填数，`declared_missing` 声明缺失数，`unfilled` 未填字段名 |
| `anchors` | 引用数、已解析数、未解析数、证据条数、核对的数值数、未通过数 |
| `notes` | 笔记的计数：`sections_noted` 写了笔记的章节数，`main_sections_covered` 一级章节覆盖数，`section_order` 顺序是否与论文一致，`card_fields_filled` 卡片字段，`knowledge_points` 知识点数，`key_notes_with_anchor` 带出处的关键笔记数，`declared_missing` 各类缺失声明的条数 |
| `human_takeover` | 人工可以接手的位置，逐条 |
| `evidence` | 证据表在哪个键下（`field`）、多少条（`entries`）；引文由程序从原文逐字复制 |
| `effort` | 实测的代价：`wall_seconds` 从首次 prepare 到写出结果的秒数（含模型的时间），`commands` 命令次数，`sent_back_for_correction` 退回修改的次数，`points_for_a_person` 留给人的确认点数 |

判定规则：

| 条件 | 状态 |
| --- | --- |
| 草稿含 `refuse` | `refused` |
| 论文读不出来 | `cannot_determine`（有材料但不可读）或 `failed`（没有材料） |
| 有校验错误、有未填字段、或论文只读出一部分 | `partial` |
| 分步流程里模型一步没写、论文卡片是程序的选择、或三分之一以上的章节步骤是程序的选择 | `partial` |
| 必填字段中一半以上声明缺失 | `cannot_determine` |
| 以上都不是 | `success` |

解析原因代码：`encrypted` 加密，`scanned_no_ocr` 扫描件且无 OCR，`garbled_text` 文字层解不出（字体编码）
且无 OCR，`no_pdf_extractor` 没有 PDF 提取器，
`damaged_or_unreadable` 损坏，`empty_file` 空文件，`unsupported_format` 不支持的类型，`no_text` 无文字，
`material_missing` 文件不存在，`time_budget` 本次时间用完尚有页未读，`some_pages_unread` 部分页无文字。

### `uncertainty` 的条目

每条含 `kind`、`label`（中文类别名）、`detail`；按情况还有 `field`（涉及的字段）、
`searched`（检索词与命中数）、`path`（涉及的笔记路径）。

| `kind` | 含义 |
| --- | --- |
| `not_reported` | 原文未报告，附检索词与命中数 |
| `cannot_determine` | 无法判断 |
| `conflict` | 材料冲突，例如案例标签与论文不符 |
| `material_missing` | 材料缺失或 case.json 不可读 |
| `parse_limit` | 解析局限：OCR、无文字页、未识别出章节、图表题注未提取 |
| `unverified` | 校验未通过的笔记 |
| `needs_review` | 建议复核：推算值、方向词、检索词有命中、重复知识点 |
| `reading_coverage` | 模型只读了部分原文 |
| `run_failed` | 程序异常 |

## 其他输出文件

| 文件 | 列或结构 |
| --- | --- |
| `evidence.tsv` | `ref`、`locator`、`page`、`section`、`paragraph`、`block`、`sentences`、`type`、`quote`、`used_in` |
| `knowledge_points.tsv` | `term`、`aliases`、`type`、`statement`、`locator` |
| `notes.json` | `case_id`、`notes`、`evidence` |
| `notes.md` | 论文卡片表、按章节的笔记、知识点表、缺口清单、证据表 |
| `verification_report.json` | `errors`、`warnings`（各含 `code`、`path`、`message`、`hint`）、`stats`、`coverage`、`alignment`、`reading`、`missing`、`changes` |
| `source_blocks.txt` | 论文的分块阅读稿：每块一行，形如 `[B037\|p5] 第一句。 {2}第二句。`，按章节分组。证据表里的 `block` 和 `sentences` 指向这里，不装本 Skill 也能逐条复核锚点 |

## 带篇幅限制的合同字段

合同字段的说明里写了篇幅（`300 字以内`、`不超过 200 词`、`at most 150 words`、`约 500 字`）时：

| 行为 | 说明 |
| --- | --- |
| 计数 | 去掉锚点后计数；中文按字（不计空白），`词`、`words` 按空白分词 |
| 上限（以内、不超过、at most 等） | 超出记为错误 `contract_length`，状态不会是成功 |
| 目标（约、左右） | 超出三成记为警告 `contract_length` |
| 锚点 | 该字段里的锚点用短写法 `[E7 p.6]`，完整定位在证据表里按 `E7` 查 |
