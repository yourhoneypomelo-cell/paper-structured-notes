# AnchorNote：带锚点的论文结构化笔记 Skill

`paper-structured-notes`（产品名 AnchorNote，当前 1.4.2）是一个 Agent Skill：把一篇论文整理成与原文章节对齐、字段齐备、
每条都能回到原文的结构化笔记，并写出案例合同要求的 `result.json`。
它为 Bohrium Playground 赛题“阅读10｜文献总结与结构化笔记”而写，也可以装进其他支持 Skill 的 Agent 单独使用。

**提交的 Skill 就是 [`submission/`](submission/) 这个目录。** 入口是
[`submission/SKILL.md`](submission/SKILL.md)，给人看的说明是 [`submission/README.md`](submission/README.md)。

## 做法

模型读论文、做判断；能核验的事交给程序。

1. 程序把论文切成带编号的块（`B037`），每块带页码、章节、段落和句号。
2. 模型写笔记时只在句末写块号（`[@B037.2]`），不抄引文。
3. 程序按块号把原文逐字复制成引文，核对笔记里的每个数值是否出现在所引的句子里，
   检查合同字段是否齐全、章节顺序是否与论文一致、知识点是否重复。
4. 结果的状态（成功、部分完成、无法判断、拒答、运行失败）由这些校验算出，模型不能自己声明成功。
5. 1.4.0 起默认分步进行：程序先按原句选好一份完整的保底笔记并写出结果，再一步一步带着模型写。每一步模型只交几行文本，
   当场检查，做完一步保存一次；模型没写的步骤保留程序选的原句，结果里标明每一步是谁写的。
   这样做是为了让参数小的模型也能交出字段齐全、出处可查的结果。

方法的每一步和它的边界写在 [`submission/references/method.md`](submission/references/method.md)。

## 仓库里有什么

| 路径 | 内容 |
| --- | --- |
| [`submission/`](submission/) | Skill 本体：`SKILL.md`、11 个 Python 脚本、方法说明、字段字典、锚点格式、异常对照表、手写草稿的做法、笔记模板、最小示例 |
| [`tests/`](tests/) | pytest 用例：合同读取、版面与章节、锚点与数值核对、异常输入、提交格式、分步流程（`test_guided.py`）；`test_page_truth.py` 的断言是对着页面图写的 |
| [`bench/`](bench/) | 在 DeepSeek Harness 上做有无 Skill 对照的脚本，和三个自拟案例（论文从 arXiv 下载，不随仓库分发） |
| [`tools/`](tools/) | 生成并核对示例输出、导出本仓库、核对公开链接；`page_overlay.py` 把索引的块画回页面，`corpus_check.py` 对照别人写的期望文件计数，`zh_corpus_check.py` 在十五篇中文期刊论文上对照出版社页面、PDF 书签和元数据计数（清单在 `zh_corpus.json`），`check_survey.py` 核对调研里的出处 |
| [`docs/reports/blind-runs.md`](docs/reports/blind-runs.md) | 四次试跑的记录：发现了什么，因此改了什么，还有什么没解决 |
| [`docs/reports/multimodal-review.md`](docs/reports/multimodal-review.md) | 对着页面图的复核：查了哪几层、19 项发现（11 项已改，8 项列为限制）、每种提取器下的计数 |
| [`docs/reports/oss-survey.md`](docs/reports/oss-survey.md) | 对 49 个开源项目的调研：维护情况是测的，27 条经验各带源码出处，哪些采纳了、哪些没有、为什么 |

## 试一下

脚本本身只用 Python 标准库（3.8 及以上）。读 PDF 需要下列之一：PyMuPDF、poppler 的 `pdftotext`、
pdfplumber、pdfminer.six、pypdf，按这个顺序探测，用第一个读得出文字的。

```bash
python submission/scripts/anchornote.py selftest        # 用自带示例走完 准备、校验、定稿
python submission/scripts/anchornote.py doctor          # 列出本机可用的 PDF 提取器和 OCR
python submission/scripts/anchornote.py prepare \
    --input submission/examples/minimal/input --work work --out output
```

`prepare` 会打印任务、合同字段、论文目录、草稿模板和下一步命令；之后照它说的做：
`show` 读原文，写 `work/an/draft.json`，`check` 校验，`finalize` 写出 `output/result.json` 和笔记文件。
示例输入和它的示例输出在 [`submission/examples/minimal/`](submission/examples/minimal/)。

## 验证到什么程度

以下数字是 2026-12-01 在 Windows、Python 3.11、PyMuPDF 1.27 上跑出来的，命令写在前面，可以重跑。

| 命令 | 结果 |
| --- | --- |
| `python -m pytest tests -q` | 579 项通过（其中 20 项需要 `python bench/fetch_papers.py` 下载的三篇论文，15 项需要 `python tools/zh_corpus_check.py --papers bench/zh-papers --fetch` 下载的十五篇中文期刊论文，没有就跳过） |
| `python tools/corpus_check.py --expectations DeepPaperNote/evals/expectations --papers DIR --fetch` | DeepPaperNote 语料中的 21 篇 arXiv 论文：图表编号 338 个找到 338 个，题注首尾 42 条全对，标题对 19 篇。1.0.0 是 335、37、19。只用 `pdftotext` 是 337、40、18；只用 pypdf 是 336、题注结尾 21、15 |
| `python tools/zh_corpus_check.py --fetch --papers DIR` | 十五篇大陆中文期刊论文（化工学报、北京化工大学学报、工程科学学报、物理学报、计算机研究与发展）。用 PyMuPDF：标题 8/8，PDF 书签里的章节标题 68/69、多认 0 个，图 79/80，表 20/20，题注文字与出版社页面一致 100/100，参考文献条目 243/243（1.2.0 是 228），摘要 15/15。1.1.0 在同一批论文上：章节标题 63/69、多认 12 个，带编号的论文里另有 21 行正文被当成标题，同一编号的题注块多出 202 块，参考文献一节 15 篇只认出 9 篇。只用 `pdftotext`：标题 8/8，章节标题 63/69，题注文字 98/100（之前 0/8、64/69、75/100，且有 220 行正文被当成标题）。只用 pdfplumber 或 pdfminer 时题注文字只有 21/100、24/100。逐项结果在 `docs/reports/zh-corpus-pymupdf.json` 和 `zh-corpus-pdftotext.json` |
| `python tools/check_survey.py` | 调研的 27 处源码引用都能在所引的行里找到 |
| `python submission/scripts/an_faults.py` | 在自带示例上注入 17 类错误，全部检出；其中 13 类是报错级，都使状态不为“成功”。另演示 2 类程序看不出的错误（结论范围被夸大、小整数计数写错） |
| `python submission/scripts/anchornote.py selftest` | 通过 |

版面和章节的规则是对照十篇真实论文写的：六篇英文（单栏、双栏、一篇 68 页的长综述），
四篇中文（期刊模板、LaTeX 双栏、含大量公式的物理论文、繁体综述）。这些论文不在仓库里；
`tests/` 用程序生成的 PDF 或按真实页面坐标写出的行来复现它们的版面，所以除 `test_page_truth.py` 外不依赖下载的文件。
每项改动都有一条在改动之前不通过的测试。`tests/test_review_fixes.py` 的 70 项里有 54 项在 1.0.0（提交 c016083）上不过，
另外 16 项守住不该变的行为；`tests/test_page_truth.py` 的 20 项里有 11 项在 1.0.0 上不过。1.2.0 的三个测试文件在它之前的脚本上：
`test_zh_journals.py` 41 项有 39 项不过，`test_caption_labels.py` 86 项有 52 项不过，`test_anchor_support.py` 7 项全不过。
1.2.0 的来由：题目把“非中文论文”列为特殊情况，而此前的检验用的多是英文论文；换到中文期刊上，1.1.0 的问题见上表。
1.3.0 的来由：1.2.0 在中文期刊上只用程序对过出版社给的事实，没有人对着页面读过。三位只看页面图和块文字的评审读了
这十五篇里的 61 页：第一轮 334 处问题（高 59），没有一页干净；改后第二轮剩 280 处（高 43），其中 27 处高等级是行间公式，
规则修不了。评审报告在 `docs/reports/page-judges/Z1.md` 到 `Z3-round2.md`，经过在 `docs/reports/multimodal-review.md` 最后一节。
`tests/test_zh_page_truth.py` 的 42 项里有 40 项在 1.2.0 的脚本上不过，另 2 项守住不该变的行为；其中 7 项针对第二轮评审
发现的变差和回退，在评审第二轮看到的脚本上不过。
1.4.0 的来由：到 1.3.0 为止，模型要读完全文、一次写出一两万字的 JSON 草稿、再在“校验、修改”里打转，中间什么都不保存；
能力弱的模型在这四处都会栽。1.4.0 把流程改成分步（见上面第 5 条），`SKILL.md` 从 13.9 KB 减到 8.5 KB，只讲这一个循环；
`result.json` 里状态和核对计数紧跟 `case_id`，不再排在占文件六成的证据表后面。这些改动参照了对 154 份论文、文档和帖子的阅读
（弱模型在多步工具任务上怎么失败、带出处的摘要怎么核对、评审模型看重什么），每项采纳的做法都有测试；
`tests/test_guided.py` 的 34 项在 1.3.0 上没有可比的命令。分步流程在弱模型上的实际表现还没有测，见下面第一条。

没有做到的，直说：

- 还没有在官方 DeepSeek Harness 上测过有无 Skill 的差别，也还没有用弱模型跑过分步流程。四次试跑用的是另一个模型充当代理，
  只能说明流程走得通、哪里让代理为难，不能说明得分。`bench/` 里的脚本用来补这次测量。分步流程里已经验证的是程序这一侧：
  用一个不含语言模型、只会照输出最后给出的命令去做的脚本（`bench/mock_model.py`）在 DeepSeek Harness 0.2.2 里跑了三个自拟案例，
  14 到 16 次请求走完全程、工具调用零错误、结果状态为成功；让它原样交回、什么都不交、做三步就停，结果都完整并如实标为部分完成。
  这只说明打印出的指令能被机械地照做，不说明弱模型会照做。
- 程序核对的是位置、引文和数值，不判断转述是否忠实于原意。这一条和其他限制列在
  [`submission/README.md`](submission/README.md) 的“适用范围与限制”里。
- 公式的文字层会丢掉分式和根号：一条“逐字”的公式引文可能与页面上的公式不一样，而每项校验都通过。
  程序只能提醒，不能发现。扫描件靠 OCR 读，结构明显变差（一篇 12 页中文论文：15 个标题认出 11 个，表格认不成表格）。
- 对着页面图看过的只有 5 篇论文的 9 页；独立语料的 21 篇都是机器学习论文，只钉住了标题、图表编号和题注首尾。
- 比赛的正式案例和它们的 `case.json` 形状没有公开。Skill 在运行时读合同，按多种形状容错；
  三个自拟案例的合同形状是猜的。

## 许可证

MIT，见 [`LICENSE`](LICENSE)。论文版权归各自作者，本仓库不分发论文。
