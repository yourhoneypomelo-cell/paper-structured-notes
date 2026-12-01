# AnchorNote：带锚点的论文结构化笔记 Skill

把一篇论文整理成与原文章节对齐、字段齐备、每条关键笔记都能回到原文位置的结构化笔记。
产品名 AnchorNote，仓库名 `paper-structured-notes`，版本 1.4.2，面向玻尔 Playground「阅读10｜文献总结与结构化笔记」。
`SKILL.md` 里的 `name` 是 `weekly-skill`：比赛把 Skill 装到 `/skills/weekly-skill`，而 Agent Skills 规范要求
`name` 与所在目录同名。装到别处时，把目录也叫 `weekly-skill`，或把目录名和 `name` 一起改掉。

Agent 的入口是 `SKILL.md`。本文件写给使用和维护它的人。

## 它解决什么问题

让 Agent 直接读论文写总结，常见四种毛病：

| 毛病 | 表现 | AnchorNote 的做法 |
| --- | --- | --- |
| 对不上 | 套用“背景、方法、结果、结论”的通用模板，丢掉论文自己的章节 | 程序从论文里识别章节树，草稿骨架按原章节生成，顺序错或漏节会被校验指出 |
| 留不住 | 只剩一段压缩摘要，方法条件、前提和局限被省掉 | 论文卡片固定八个字段，含方法条件、结论成立的前提、局限 |
| 找不回 | 出处只写“见第 3 节”，或者引文是模型凭印象写的 | 模型只写块号锚点，引文、页码、章节、段落、句号由程序从原文复制 |
| 用不上 | 一大段文字，没法检索和比较 | 输出 JSON、Markdown、TSV 三种形式，知识点按术语去重并带别名 |

核心思路：模型负责阅读和判断，程序负责一切能核验的事。模型写不出原文里没有的引文，
因为引文不是它写的；结果也不会在字段空着的时候自称成功，因为状态由校验计算。

1.4.0 起默认走分步流程：程序先按原句选好一份完整的保底笔记并写出 `result.json`，再一步一步带着模型写。
每一步只交几行文本（不是 JSON），当场检查，做完一步保存一次。这样参数小、预训练少的模型也能交出字段齐全、
出处可查的结果；模型没写的步骤保留程序选的原句，结果里标明每一步是谁写的。

## 对照与证据

下面每一项都能用仓库里的命令重跑，没有写不出来源的数字。

| 要证明的事 | 做法 | 结果 |
| --- | --- | --- |
| 校验查得出错 | `python3 scripts/an_faults.py`：往正确草稿里逐类注入错误 | 17 类注入错误查出 17 类；13 类错误级的都使状态不再是成功；“适用范围被夸大”“小整数计数写错”两类程序查不出，如实列在输出里 |
| 解析对得上别人的事实 | `tools/corpus_check.py`（21 篇 arXiv，DeepPaperNote 的期望文件）、`tools/zh_corpus_check.py`（15 篇中文期刊，出版社页面与 PDF 书签） | 图表编号 338/338，题注首尾 42/42；中文期刊章节标题 68/69、参考文献条目 243/243。细目见“适用范围与限制” |
| 模型什么都不做时也有完整结果 | `tests/test_guided.py`：`prepare` 之后直接 `finalize` | 章节笔记、卡片、知识点齐全且全部带出处，状态为 `partial`，原因写明“模型没有写任何一步” |
| 有无 Skill 的对照（同案例、同提示、同预算） | 仓库的 `bench/run_case.py --condition skill` 与 `--condition base`，在 DeepSeek Harness 里各跑一遍 | 运行记录与读法见仓库 `docs/reports/`；本文件不引用没有运行记录的分数 |

与“摘要模板”类方案的边界：模板只规定写什么，查不了写得对不对。AnchorNote 的出处由程序解析成页码、章节、段落和逐字引文，
数值逐个对到所引的句子，状态由校验计算；它不判断转述是否忠于原意，这一条在结果的 `verification.needs_human` 里写明。

## 目录

```text
SKILL.md                     Agent 读的操作说明：分步流程、四条规则、校验、故障处理、预算
README.md                    本文件
GITHUB_URL.txt               公开仓库链接
scripts/anchornote.py        命令行入口：prepare show find check finalize doctor selftest
scripts/an_case.py           读取 case.json、task.md、输出合同、材料清单
scripts/an_extract.py        PDF 多后端提取、OCR、其他格式分发
scripts/an_formats.py        文本、Markdown、HTML、LaTeX、DOCX、JSON 读取与标题识别
scripts/an_index.py          版面分析、章节树、块与句的索引、阅读稿
scripts/an_draft.py          草稿格式、锚点标记、指令、模板
scripts/an_guide.py          分步流程：程序自选的保底草稿、步骤计划、每一步的文本读写
scripts/an_verify.py         锚点解析、数值核对、合同覆盖、章节对齐、知识点去重
scripts/an_result.py         状态判定、result.json 与笔记文件
scripts/an_common.py         路径、文件读写、容错 JSON、文本归一化
scripts/an_faults.py         错误注入基准：往正确草稿里注入错误，统计校验的检出率
references/method.md         方法说明：切块、锚点、校验各步怎么做，边界在哪
references/field-dictionary.md  字段字典：草稿与 result.json 的每个字段
references/anchor-format.md  锚点格式：草稿里的写法和结果里的写法
references/failure-handling.md  异常输入的识别与处置对照表
references/manual-draft.md   手写整份 JSON 草稿的做法（`prepare --manual`）
references/changelog.md      各版本的变化
templates/draft.template.json   草稿模板（通用形态）
templates/paper-card.md         论文卡片模板，可多篇并排比较
templates/section-notes.md      章节笔记模板
examples/minimal/            最小调用示例：输入、示例草稿、示意输出
```

## 安装

把整个目录放到 Agent 的 skills 目录下，目录名随意，Skill 名取自 `SKILL.md` 的 frontmatter。

| 宿主 | 位置 |
| --- | --- |
| DeepSeek Harness | `<项目>/.dsh/skills/<目录>/`、`<项目>/.agents/skills/<目录>/` 或 `~/.dsh/skills/<目录>/` |
| 本赛题评测环境 | 平台安装到 `/skills/weekly-skill` |
| Claude Code、Cursor、Codex 等 | 各自的 skills 目录，例如 `~/.claude/skills/<目录>/` |

依赖：

| 项 | 要求 | 说明 |
| --- | --- | --- |
| Python | 3.8 及以上 | 程序本身只用标准库 |
| PDF 提取 | 以下任意一个 | PyMuPDF、poppler 的 `pdftotext`、pdfplumber、pdfminer.six、pypdf；按此顺序探测，用第一个可用的 |
| OCR | 可选 | `tesseract` 命令，加 PyMuPDF 或 `pdftoppm` 用于把页面渲染成图片；没有时扫描件如实报告为不可读 |
| 其他格式 | 无 | 文本、Markdown、HTML、XML、LaTeX、DOCX、JSON 只用标准库 |

查看当前机器有什么：`python3 scripts/anchornote.py doctor`。

## 调用

评测环境里不用任何参数，合同路径就是默认值：输入 `/input`，工作目录 `/app/work`，输出 `/app/output`。

```bash
python3 scripts/anchornote.py prepare     # 读案例，建索引，写出一份完整的保底结果，给出步骤计划
python3 scripts/anchornote.py step        # 给出第 1 步：原文、写法、一条填好内容的命令
python3 scripts/anchornote.py step <<'AN_END'
要点：
- 一句话一个事实，句末带出处 [@B012.1]
概括：这一节的一句总括
AN_END
# ……每交一步，它检查、保存结果并给出下一步，直到 ALL UNITS DONE
python3 scripts/anchornote.py finalize    # 写 result.json 与笔记文件，打印可直接汇报的 REPORT
```

其他路径：`prepare --input DIR --work DIR --out DIR`，之后的命令带 `--work DIR` 即可，程序打印的下一条命令已经带好。
步骤最多九个：至多六个章节步骤（相邻的小节合在一步里），然后是合同里要模型自己写的字段、论文卡片、知识点。

| 命令 | 作用 | 常用参数 |
| --- | --- | --- |
| `prepare` | 读 case.json、task.md 与论文，建块索引，写保底结果，打印任务、合同字段和步骤计划 | `--paper FILE` 指定论文；`--backend NAME` 指定提取器；`--password PW`；`--no-ocr`；`--time-budget 秒`；`--manual` 改走手写草稿 |
| `step` | 收下刚交的一步（标准输入，或工作目录 `an/units/` 下的同名文件），检查，保存结果，给出下一步 | `--skip` 这一步保留程序的选择；`--status` 看计划和进度 |
| `show` | 打印一段原文，每块带块号、页码、句号 | `--section S5`；`--blocks B030-B045`；`--from B120`；`--skim`；`--full` 不截断表格 |
| `find` | 按词检索句子，返回带句号的出处，并记录命中数 | `"词一\|词二"`；`--regex`；`--max N` |
| `check` | 校验草稿，打印错误、警告和修正提示（手写草稿时用） | 无 |
| `finalize` | 解析出处，写出全部结果文件 | `--refuse "原因"` 拒答 |
| `doctor` | 列出可用的提取器、OCR 和目录 | 无 |
| `selftest` | 用自带示例跑通全流程 | 无 |

手写整份 JSON 草稿的做法（`prepare --manual`、`show`、写 `draft.json`、`check`、`finalize`）见 `references/manual-draft.md`。

## 输入

| 文件 | 内容 | 读取方式 |
| --- | --- | --- |
| `case.json` | `case_id`、`output_contract`、材料路径、语言、标签等 | 形状未公开，所以按多种形状容错读取，读到什么都会打印出来 |
| `task.md` | 任务说明 | 全文打印给 Agent |
| 论文材料 | PDF、DOCX、Markdown、HTML、XML、LaTeX、文本、JSON、图片 | 先看 case.json 里点名的文件，再扫描输入目录；按文件内容而不是扩展名判断类型 |

`output_contract` 支持的形状：字段名列表、对象列表（`name`、`type`、`description`、`required`、`enum`）、
字段名到说明的映射、JSON Schema、含 `fields` 或 `required` 的对象、带反引号字段名的文字。
case.json 里没有合同时，取 task.md 中 JSON 示例的键，并在不确定性里注明。

## 输出

全部写在输出目录。

| 文件 | 内容 |
| --- | --- |
| `result.json` | `case_id`、`status`、`status_detail`，然后是合同的全部字段（装证据表的那个排在合同字段的最后），再后是 `uncertainty`、`sources`、`verification`、`change_records`、`evidence`、`artifacts`、`skill_report` |
| `notes.md` | 给人读的笔记：论文卡片、按原章节的笔记、知识点清单、缺口、证据表 |
| `notes.json` | 结构化笔记包与证据表，供程序复用 |
| `evidence.tsv` | 证据表，一行一条锚点，可用表格软件筛选；PDF 的每条另带 `bbox`（引文所在块在页面上的矩形） |
| `knowledge_points.tsv` | 知识点清单，可与其他论文的清单合并比较 |
| `verification_report.json` | 逐项校验结果，含未通过项的路径与提示 |
| `source_blocks.txt` | 论文的分块阅读稿，带块号、页码和句号；证据表的每条锚点都能在这里查到，复核不依赖本 Skill |

状态取值：`success` 成功、`partial` 部分完成、`cannot_determine` 无法判断、`refused` 拒答、`failed` 运行失败。
`status.parse` 说明论文是否读得出来，`status.contract` 说明任务是否答完，两者分开记录。
`status` 里只放状态词，紧跟其后的 `status_detail` 放原因、解析情况、核对计数（`notes`、`anchors`）、证据表所在的键、用时和人工接管位置；
只有合同把 `status` 定为对象时，`status` 才是那个对象。合同用 `sources` 这个名字要每条笔记的原文位置时，
它装的是证据表，输入材料清单另存为 `source_documents`。证据表占结果的六成左右，所以全文只写一份：
合同有字段装了它就不再另写 `evidence`，`skill_report.evidence_field` 指明它在哪个键下。
合同规定了字段内部键名时，模板按合同的用词预填字段映射；映射没列出而笔记里有内容的键附在后面，不丢。
字段逐项解释见 `references/field-dictionary.md`，锚点写法见 `references/anchor-format.md`。

## 方法要点

1. **切块定位**。PDF 逐行取文字、坐标、字号、粗体；去掉页眉页脚和页码；判断双栏并按栏重排；
   按行距、字号、缩进合并成段；跨栏跨页的断段接回去；识别标题、题注、表格、公式、脚注、参考文献。
   每块得到块号、页码、章节、段落序号，段内再分句编号。
2. **骨架来自原文**。草稿模板里的章节清单取自识别出的章节树，不是通用模板。
3. **锚点由模型写，引文由程序抄**。模型在句末写 `[@B037.2]`，程序把它换成
   `[E12 p.5 §3.2 ¶4 s2]`，并在证据表里放上逐字引文。
4. **数值核对**。笔记里的数值必须出现在它引用的证据里；数值在同块相邻句时自动并入并记入变更记录；
   全文都找不到的数值报错。
5. **缺失要声明**。原文没有的内容写进 `missing`，带类型和检索词；程序统计检索词在全文的命中数，
   命中不为零会提示复核。
6. **状态靠算**。字段空着、锚点解析不了、数值对不上，状态就不是成功。
7. **保底在先，分步在后**。`prepare` 就写出完整结果；`step` 每步只让模型处理一个单元，规则印在用到它的那一步里，
   交的是几行文本；退回只有一次，退回时把模型交的内容印回去并标出要改的行；模型原样交回程序的原句时，记为程序的选择。
8. **“未报告”是省事的那条路**。卡片或事实类字段找不到原句时，程序预填“未报告（查过：…）”；模型照交时，
   若查过的词在原文里出现过，把那几句给它看一次再定。

完整说明和每一步的边界见 `references/method.md`。

## 适用范围与限制

适用：单篇或少数几篇论文的总结、章节笔记、论文卡片、知识点提取、带出处的问答式字段。
中英文论文都可以，笔记语言按任务要求。

版面规则是对照真实论文写的：六篇英文 arXiv 论文（单栏、双栏、带长附录、小型大写标题）和
四篇中文论文（期刊模板、LaTeX 双栏、含大量行内公式的物理论文、通篇一种字体的繁体综述，
章节用“一、二、三”加“1. 2.”编号）。每条规则来自其中一次具体的失败，见 `references/method.md` 第 3、4 节。

1.2.0 又加了十五篇大陆中文期刊的论文（化工学报、北京化工大学学报、工程科学学报、物理学报、计算机研究与发展，
方正飞翔或 SoWise 排版）。这类版面有英文语料里见不到的东西：窄栏双栏、每张图表中英两条题注、与正文同字号的
黑体标题、“1. 1”式的编号、横排的大表、通栏图下面接双栏、用“.”结句。1.1.0 在这批论文上的表现比在英文
论文上差得多，下表“之前”一列就是它的数字。

1.3.0：这批论文在 1.2.0 上只用程序对过出版社给的事实，没有人对着页面读过。于是请三位只看页面图和块文字的评审
读了其中 61 页（每篇 4 到 5 页，按固定规则取页）：334 处问题，高等级 59 处，61 页没有一页干净。程序数得出来的东西
（图表编号、书签里的标题、题注、有没有参考文献一节）大体是对的，数不出来的不对：公式、希腊字母、上标、表格的
行分组、参考文献一条一条的边界。能用规则修的在 1.3.0 修了，修不了的写进下面的限制。

结果（2026-12-01，Windows，PyMuPDF 1.27；逐项的做法和数字在 `references/method.md` 第 11 节）：

| 查法 | 结果 |
| --- | --- |
| 中文期刊 15 篇，对照出版社页面与 PDF 书签里的事实（`tools/zh_corpus_check.py`） | PyMuPDF：标题 8/8，章节标题 68/69，图 79/80，表 20/20，题注文字 100/100，参考文献条目 243/243，摘要 15/15 |
| 21 篇 arXiv 论文，对照 DeepPaperNote 回归语料的期望文件（`tools/corpus_check.py`） | PyMuPDF：图表编号 338/338，题注首尾 42/42，标题 19/21；只有 `pdftotext`、pdfplumber、pdfminer、pypdf 时略低，数字见方法说明 |
| 三位只看页面图和块文字的评审读中文期刊 61 页，两轮（报告在仓库 `docs/reports/page-judges/`） | 第一轮 334 处问题，没有一页干净；改后剩 280 处，高等级 43 处，其中 27 处是行间公式。剩下的写进下面的限制 |
| 出处指错地方：四次真实运行的 345 对“论断加出处”，把出处换到别的块再查 | `anchor_unsupported` 在真实出处上零误报；换到别的块时查出 44% 到 80%，换到相邻块时 28% 到 75%，查不出的归人工 |

限制，如实列出：

| 限制 | 影响 | 处置 |
| --- | --- | --- |
| 程序只核对位置、数值和用词，不判断转述是否忠实于原意 | 语义上的偏差查不出来；锚点指到讲同一话题的邻近块也多半查不出；笔记和论文不同语言且没保留原文术语的论断无从比对 | `verification.needs_human` 列出需人工确认的项，证据表给出引文供对照；`check` 的 `support:` 一行写明比对了多少条、多少条无从比对 |
| 小于等于 12 且不带百分号的整数不核对 | “3 种催化剂”这类计数可能写错而不报 | 已在 `needs_human` 中注明 |
| 图片里的内容读不到 | 只在图中出现的数值无法引用 | 目录会列出“正文提到但未提取到题注”的图表；相关结论引用正文句子 |
| 复杂表格只按行还原 | 多层表头可能错位；一个单元格里折成几行的字各占一行，落到别的列下面（横排的大表尤其如此）；通栏的表格在双栏页面上可能被栏缝切成两块，右半块没有行名。竖向居中的分组标签（“A组分”管四行）在认得出的版式下归到该组第一行，认不出时留在原处 | 表格按行引用，引文是该行原文；需要精确表格结构时请人工核对 |
| 公式按文本提取 | 上标用 `^` 标出（需 PyMuPDF；文件没标出上标时按字号和基线判断）；下标、分式、根号和求和号的结构不保留：三次根号下的分式会读成一串符号，公式块的“逐字引文”与页面上看到的公式不一样。评审读过的 61 页中文期刊上有 106 个行间公式，能从块里读回原式的 14 个，都是不含分式的一行式；公式多的页面上，公式之间的正文句子可能被卷进公式块，通栏的公式会被栏缝切开；行内公式的角标和符号可能离开原位几个字 | 笔记写出能从正文和公式块确认的公式本体和变量含义，读不全的部分注明“据原文重建，需核对”；锚点指向公式块时 `check` 给出 `anchor_equation` 警告提醒核对 |
| 扫描件依赖 OCR | 没有 tesseract 时读不了。有 tesseract 时结构明显变差：一篇 12 页中文期刊论文按 150 dpi 转成图片后，正文字符与文字层的相似度 0.83，15 个标题认出 11 个，5 张表格一张也没认成表格，标题为空；耗时约 60 秒，分两次 `prepare` 做完 | 无 OCR 报 `scanned_no_ocr`；OCR 页在来源和不确定性里标出，证据带 `from_ocr` |
| 文字层与页面不一致的 PDF | 引文逐字取自文字层。个别 PDF 的文字层标点与页面显示不同（样本里的繁体综述：页面上没有的逗号、缺失的句号） | 通篇几乎没有句号时 `prepare` 给出警告；用“.”结句的期刊不算。其余无法由程序发现，对照页面复核时以页面为准 |
| 方正排版的文字层里多出的空格 | “48. 8 kg”“1. 1 引言”“， 2026”：页面上没有这些空格 | 全文小数都这样写时合上；行首的章节编号总是合上；逗号、句号旁和括号内侧的空格去掉。括号外侧的空格不动 |
| 横排的表格页 | 整页文字转了 90 度 | PyMuPDF 和 `pdftotext` 下按文字的方向读，矩形仍是印刷页面上的位置；别的提取器读不了，报警告，不送 OCR |
| 网站加的封面页 | 第一页是引用信息和“您可能感兴趣的其他文章” | 整页略去并报警告 |
| 没有字符映射的字体 | 图内标签、公式里的个别符号读出来是无法解码的字符；以字符映射命名的绘图字体读出来是字形编号（“FEED”读成“'&&%”） | 成片无法解码的片段略去，五片以上报警告；这类绘图字体在全文里一并略去，图里的文字只能从题注和正文得到；夹在公式里的保留原样 |
| pdfplumber、pdfminer 读中文期刊 | 章节标题与 PyMuPDF 相当，但中文题注的文字多半不完整 | 来源里写明所用提取器；建议装 PyMuPDF 或 poppler |
| 三栏版面 | 只识别单栏、双栏，以及单栏页面上与图表或另一段文字并排的一段 | 三栏页面可能错序；来源里的 `two_column_pages` 可供判断 |
| 没有题注的表格 | 靠单元格的样子判断，符号多的表格可能被当成公式 | 引用其中的值时对照页面 |
| 字体编码解不出的 PDF 依赖别的后端或 OCR | 只有 pypdf 时，部分中文 PDF 的文字层读出来是乱码 | 自动换后端或 OCR；都不行时报 `garbled_text`，乱码整体丢弃，不会被引用 |
| `pdftotext` 不给粗体信息 | 与正文同字号、只靠加粗区分的小标题可能认不出 | 一级标题和带编号的标题不受影响；来源里写明所用提取器 |
| 章节识别靠编号、字号、粗体 | 没有编号又没有字体信息的文档可能识别不出章节 | 如实报告“未识别出章节”，笔记改按页或顺序组织 |
| 仅有 pypdf 时拿不到行宽 | 双栏靠内容流顺序，个别页面可能错序 | 来源里写明所用提取器；建议装 PyMuPDF 或 poppler |
| 加密且没有密码 | 读不了 | 报 `encrypted`，给出人工接管点；密码可用 `--password` 或 case.json 的 `password` |

## 失败处理

所有异常都以“如实的状态加原因加人工接管点”收场，不编内容。对照表见 `references/failure-handling.md`。
两条兜底：`prepare` 一开始就写出含全部合同字段的早期结果；`prepare` 或 `finalize` 崩溃时写一份
状态为运行失败的 `result.json`，并把堆栈存到工作目录的 `crash.log`。

## 自查

```bash
python3 scripts/anchornote.py selftest    # 自带示例走完 prepare、check、finalize
python3 scripts/an_faults.py              # 错误注入基准：打印每类错误的检出情况
```

仓库里另有 `tests/` 下的 pytest 用例和 `bench/` 下的对照脚本，见仓库首页说明。

## 维护信息

| 项 | 内容 |
| --- | --- |
| 版本 | 1.4.2，2026-12-01 |
| 1.4.0 的变化 | 分步流程成为默认：`prepare` 写出程序自选的完整保底草稿和步骤计划；新命令 `step` 一次带模型做一个单元（原文、写法、一条填好内容的命令），内容随命令经标准输入交回，当场检查并保存结果；`SKILL.md` 从 13.9 KB 减到 7 KB，只讲这一个循环，手写草稿的做法移到 `references/manual-draft.md`；`result.json` 里状态和核对计数紧跟 `case_id`，证据表排在合同字段的最后；`notes.md` 开头加一行核验摘要；`finalize` 末尾打印可直接汇报的 REPORT |
| 1.4.2 的变化 | 论文卡片的四个核心字段（研究问题、方法、主要发现、结论）程序不再预填“未报告”，没有线索词时按章节位置给候选句；这四个字段被声明为未报告时状态为部分完成。英文论文的线索词补全（prepared、measured、were used 等）；讲前人工作的句子、关键词行不再当作本文的内容。任务要求英文笔记时，每一步的键名和冒号用英文 |
| 1.4.1 的变化 | `prepare` 单次运行的默认时间预算从 50 秒降到 40 秒：DeepSeek Harness 的一条前台命令在 headless 配置下只有 60 秒，超时会被转入后台；读不完的页照旧在下一次 `prepare` 接着读 |
| 更早的版本 | 见 `references/changelog.md` |
| 许可证 | MIT |
| 兼容性 | Python 3.8 至 3.13；Linux、macOS、Windows |
| 结果格式版本 | 证据条目与状态对象的字段见字段字典；新增字段只追加，不改已有含义 |
| 反馈 | 在公开仓库提 issue，附 `verification_report.json` 和 `doctor` 的输出 |
