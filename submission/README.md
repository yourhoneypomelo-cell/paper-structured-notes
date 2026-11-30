# AnchorNote：带锚点的论文结构化笔记 Skill

把一篇论文整理成与原文章节对齐、字段齐备、每条关键笔记都能回到原文位置的结构化笔记。
产品名 AnchorNote，仓库名 `paper-structured-notes`，版本 1.1.0，面向玻尔 Playground「阅读10｜文献总结与结构化笔记」。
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

## 目录

```text
SKILL.md                     Agent 读的操作说明：流程、草稿格式、校验、故障处理、预算
README.md                    本文件
GITHUB_URL.txt               公开仓库链接
scripts/anchornote.py        命令行入口：prepare show find check finalize doctor selftest
scripts/an_case.py           读取 case.json、task.md、输出合同、材料清单
scripts/an_extract.py        PDF 多后端提取、OCR、其他格式分发
scripts/an_formats.py        文本、Markdown、HTML、LaTeX、DOCX、JSON 读取与标题识别
scripts/an_index.py          版面分析、章节树、块与句的索引、阅读稿
scripts/an_draft.py          草稿格式、锚点标记、指令、模板
scripts/an_verify.py         锚点解析、数值核对、合同覆盖、章节对齐、知识点去重
scripts/an_result.py         状态判定、result.json 与笔记文件
scripts/an_common.py         路径、文件读写、容错 JSON、文本归一化
scripts/an_faults.py         错误注入基准：往正确草稿里注入错误，统计校验的检出率
references/method.md         方法说明：切块、锚点、校验各步怎么做，边界在哪
references/field-dictionary.md  字段字典：草稿与 result.json 的每个字段
references/anchor-format.md  锚点格式：草稿里的写法和结果里的写法
references/failure-handling.md  异常输入的识别与处置对照表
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
python3 scripts/anchornote.py prepare     # 读案例，建索引，先存一份部分完成的早期结果
python3 scripts/anchornote.py show        # 分块读原文，重复到出现 END
# Agent 写 /app/work/an/draft.json
python3 scripts/anchornote.py check       # 校验，有 ERROR 就改草稿
python3 scripts/anchornote.py finalize    # 写 result.json 与笔记文件
```

其他路径：`prepare --input DIR --work DIR --out DIR`，之后的命令带 `--work DIR` 即可，
prepare 打印的“下一步”命令已经带好。

| 命令 | 作用 | 常用参数 |
| --- | --- | --- |
| `prepare` | 读 case.json、task.md 与论文，建块索引，写早期结果，打印任务、合同字段、目录、草稿模板 | `--paper FILE` 指定论文；`--backend NAME` 指定提取器；`--password PW`；`--no-ocr`；`--time-budget 秒` |
| `show` | 打印下一段原文，每块带块号、页码、句号 | `--section S5`；`--blocks B030-B045`；`--from B120`；`--skim` 只看每段首句和含数值的句子；`--full` 不截断表格 |
| `find` | 按词检索句子，返回带句号的锚点，并记录命中数 | `"词一\|词二"`；`--regex`；`--max N` |
| `check` | 校验草稿，打印错误、警告和修正提示 | 无 |
| `finalize` | 解析锚点，写出全部结果文件 | 无 |
| `doctor` | 列出可用的提取器、OCR 和目录 | 无 |
| `selftest` | 用自带示例跑通全流程 | 无 |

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
| `result.json` | `case_id`、合同的全部字段，然后是 `status`、`status_detail`、`uncertainty`、`sources`、`verification`、`change_records`、`evidence`、`artifacts`、`skill_report` |
| `notes.md` | 给人读的笔记：论文卡片、按原章节的笔记、知识点清单、缺口、证据表 |
| `notes.json` | 结构化笔记包与证据表，供程序复用 |
| `evidence.tsv` | 证据表，一行一条锚点，可用表格软件筛选；PDF 的每条另带 `bbox`（引文所在块在页面上的矩形） |
| `knowledge_points.tsv` | 知识点清单，可与其他论文的清单合并比较 |
| `verification_report.json` | 逐项校验结果，含未通过项的路径与提示 |
| `source_blocks.txt` | 论文的分块阅读稿，带块号、页码和句号；证据表的每条锚点都能在这里查到，复核不依赖本 Skill |

状态取值：`success` 成功、`partial` 部分完成、`cannot_determine` 无法判断、`refused` 拒答、`failed` 运行失败。
`status.parse` 说明论文是否读得出来，`status.contract` 说明任务是否答完，两者分开记录。
`status` 里只放状态词，原因、解析情况和人工接管位置放在紧随合同字段的 `status_detail`；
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

完整说明和每一步的边界见 `references/method.md`。

## 适用范围与限制

适用：单篇或少数几篇论文的总结、章节笔记、论文卡片、知识点提取、带出处的问答式字段。
中英文论文都可以，笔记语言按任务要求。

版面规则是对照真实论文写的：六篇英文 arXiv 论文（单栏、双栏、带长附录、小型大写标题）和
四篇中文论文（期刊模板、LaTeX 双栏、含大量行内公式的物理论文、通篇一种字体的繁体综述，
章节用“一、二、三”加“1. 2.”编号）。每条规则来自其中一次具体的失败，见 `references/method.md` 第 3、4 节。

1.1.0 另用两种办法查过，结果如下（2026-11-30，Windows，PyMuPDF 1.27；做法见 `references/method.md` 第 11 节）：

| 查法 | 结果 |
| --- | --- |
| 别人写的标准答案：DeepPaperNote 回归语料里 21 篇 arXiv 论文的期望文件（标题、全部图表编号、部分题注的首尾） | 用 PyMuPDF：图表编号 338 个找到 338 个，题注首尾 42 条全对，标题 21 篇对 19 篇（另两篇是文字层自身与期望不同）。只有 `pdftotext` 时：337、40、18。只有 pdfplumber：335、36 至 39、17。只有 pypdf：336、题注开头 33 结尾 21、15 |
| 对着页面图看：把索引的块画在渲染出的页面上，把看到的事实写成断言 | 三篇自拟案例论文的 14 项断言全部通过；同样的断言在 1.0.0 上有 7 项不过 |

限制，如实列出：

| 限制 | 影响 | 处置 |
| --- | --- | --- |
| 程序只核对位置和数值，不判断转述是否忠实于原意 | 语义上的偏差查不出来 | `verification.needs_human` 列出需人工确认的项，证据表给出引文供对照 |
| 小于等于 12 且不带百分号的整数不核对 | “3 种催化剂”这类计数可能写错而不报 | 已在 `needs_human` 中注明 |
| 图片里的内容读不到 | 只在图中出现的数值无法引用 | 目录会列出“正文提到但未提取到题注”的图表；相关结论引用正文句子 |
| 复杂表格只按行还原 | 合并单元格、多层表头可能错位 | 表格按行引用，引文是该行原文；需要精确表格结构时请人工核对 |
| 公式按文本提取 | 上标用 `^` 标出（需 PyMuPDF）；下标、分式、根号和求和号的结构不保留：三次根号下的分式会读成一串符号，公式块的“逐字引文”与页面上看到的公式不一样 | `prepare` 提醒不要照公式块重写公式；锚点指向公式块时 `check` 给出 `anchor_equation` 警告；公式类结论引用其文字说明 |
| 扫描件依赖 OCR | 没有 tesseract 时读不了。有 tesseract 时结构明显变差：一篇 12 页中文期刊论文按 150 dpi 转成图片后，正文字符与文字层的相似度 0.83，15 个标题认出 11 个，5 张表格一张也没认成表格，标题为空；耗时约 60 秒，分两次 `prepare` 做完 | 无 OCR 报 `scanned_no_ocr`；OCR 页在来源和不确定性里标出，证据带 `from_ocr` |
| 文字层与页面不一致的 PDF | 引文逐字取自文字层。个别 PDF 的文字层标点与页面显示不同（样本里的繁体综述：页面上没有的逗号、缺失的句号） | 无法由程序发现；对照页面复核时以页面为准 |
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
| 版本 | 1.1.0，2026-11-30 |
| 1.1.0 的变化 | `name` 改为 `weekly-skill`；索引和证据表带页面矩形 `bbox`；单栏页面上与图表并排的文字不再和题注串行；拉丁文段落按版面跨栏跨页接续；跨页表格并成一块；题注不再在小型大写、加粗首句、公式结尾处被截断；首页页脚的收稿与基金信息归为脚注；看起来是综述的论文给出卡片字段的含义（作为提示，模型可以否决）；公式块和标题作证据时警告；OCR 页的页眉按相似度去除，图片经标准输入交给 tesseract（工作目录含中文也能用）；只有 `pdftotext` 时用 `pdfinfo` 的标题核对 |
| 许可证 | MIT |
| 兼容性 | Python 3.8 至 3.13；Linux、macOS、Windows |
| 结果格式版本 | 证据条目与状态对象的字段见字段字典；新增字段只追加，不改已有含义 |
| 反馈 | 在公开仓库提 issue，附 `verification_report.json` 和 `doctor` 的输出 |
