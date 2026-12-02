---
name: weekly-skill
description: "凡任务涉及论文总结、章节总结、结构化笔记、阅读笔记、论文卡片、知识点提取、证据回链或要求结论回到原文定位，先加载本 Skill 再动手。它读取科研案例（/input/case.json、task.md 与论文 PDF 等材料），生成与原文章节对齐、带页码段落锚点的文献总结与结构化笔记，并写出含全部 output_contract 字段的 /app/output/result.json；自带脚本负责 PDF 解析（双栏、扫描件 OCR、加密识别）、逐字引文、数值核对与状态判定。Use for paper summarization, structured reading notes, paper cards and source-anchored result.json."
---

# AnchorNote：带锚点的论文结构化笔记

程序解析论文、定位原文、复制引文、核对数值、写出 `result.json`。你读程序给出的原文，写带出处的笔记。
你只按顺序运行命令：每条命令输出的最后几行，就是下一条要运行的命令。

## Workflow

1. 现在就原样运行这一条（任务给了别的目录才加 `--input DIR --work DIR --out DIR`）：

   ```bash
   python3 /skills/weekly-skill/scripts/anchornote.py prepare
   ```

   Skill 不在 `/skills/weekly-skill` 时，换成加载本文件时给出的 Base directory；没有 `python3` 就用 `python`。
   `prepare` 读 `/input` 下的 `case.json`、`task.md` 和论文，在 `/app/work` 建索引，并在 `/app/output` 先写好一份完整的保底
   `result.json`（含 `case_id` 和 `output_contract` 的全部字段，内容是程序按原句选的）。它的输出末尾给出 `show` 和 `step` 命令。
2. 先通读全文：照它说的重复运行 `show`，直到出现 `END`（长文它会改说用 `show --skim`）。跨节的数字、附录里的分组、图里的公式，
   只有读完全文才看得到。然后运行它给出的 `step` 命令。`step` 每次给一步：这一步的原文、几条写法、一条已经填好内容的命令。
3. 把那条命令里两行 `AN_END` 之间的内容改成你写的笔记，运行这条命令。它检查你写的，保存结果，给出下一步。
4. 重复第 3 步，直到输出里出现 `ALL UNITS DONE` 或“时间不够”，然后运行它给出的 `finalize` 命令。在这之前不要只用文字回复：
   每次回复都直接运行下一条命令，一段文字回复就会结束这一轮。
5. 把 `finalize` 输出里 `REPORT` 下面的几行作为你最后的回复，然后结束，不再运行命令。`result.json` 由程序写成并核对过，
   不要自己改它，也不要用脚本改；想改哪部分，就重新交那一步再运行 `finalize`。

一步交的内容是几行文本，不是 JSON。每一步的输出里都有按本论文填好的一份，照它改。样子如下：

```text
要点：
- 9 nm 催化剂在 240 °C 下 CO 转化率达到 87.5% [@B012.1]
- 温度降到 220 °C 时转化率降为 61.3% [@B012.2]
概括：这一节用一句话说了什么（不带出处）
作用：给出结果并加以分析
承接：这一节和前后章节的关系
```

## 四条规则

1. 一条要点写一句话、一个事实，句末写出处 `[@块号.句号]`。原文每块以 `[B012|p5]` 开头：`B012` 是块号，`p5` 是页码；
   `{2}` 标出第 2 句的开头，第一句是 1。出处只用命令输出里出现过的块号。
2. 引文由程序从原文逐字复制，所以你不用抄原文。数字和单位照原文的写法写，不换算、不四舍五入；
   原句里的限定词（约、可能、部分、在…条件下）要保留。
3. 原文里没有的内容，写“未报告（查过：词1、词2）”。这是正确答案，程序会如实记入结果；不要编。
4. 一次只做输出最后给出的那一步。不要自己解析 PDF，不要自己写 `result.json`：结果由程序写，每做完一步保存一次。

不确定做到哪一步：运行 `python3 /skills/weekly-skill/scripts/anchornote.py step --status`。
要查原文里有没有某个词：`find "词1|词2"`。要多看一段原文：`show --from B037`。

## Validation

`step` 当场检查你交的那一步：出处的块号和句号存在；数值在它所引的句子里；每条要点都带出处；“概括”里的数出自本节；
你声明“未报告”时查过的词在原文里确实没有（有的话，它把那几句给你看一次，由你决定）。
有问题的地方只让你改一次：它把你交的内容印回来，标出要改的行，你改好后运行它印出的命令。第二次仍有问题的条目被去掉，其余收下。
你没写的步骤保留程序按原句选的内容，结果里如实标明每一步是谁写的。`finalize` 把逐项核对的结果写进 `result.json` 的 `verification`。
程序核对位置和数值，核对不了转述是否忠于原意：写每条要点时，对着所引的那一句写。

状态由程序判定，不由你声明：`success` 成功、`partial` 部分完成、`cannot_determine` 无法判断、`refused` 拒答、`failed` 运行失败。
缺失声明有四种：`not_reported` 原文未报告、`cannot_determine` 无法判断、`conflict` 材料冲突、`material_missing` 材料缺失。
你写“未报告（查过：…）”就是第一种；其余三种由程序在解析失败、案例标签与论文不符时记入。

## Failure modes

| 情况 | 怎么认出 | 你做什么 |
| --- | --- | --- |
| 扫描件、加密或权限受限的文档 | `prepare` 的 `DOC` 行不是 `parse=ok` | 不猜内容。`parse=failed`：照输出末尾说的运行 `finalize`，把 `REPORT` 如实汇报。`parse=partial`（还有页没读完）：再运行一次 `prepare`，它从断点继续。OCR 读出的页照常分步，结果里会标明 |
| 双栏错序、页眉页脚混入 | 某一步的原文读起来前后不接（程序已按栏重排、去掉页眉页脚，个别页仍可能错） | 只引用读得通的句子；要多看一段，运行 `show --from 块号` |
| 图表或公式缺失 | `prepare` 写着 `REFERRED TO BUT NOT EXTRACTED`，或那一步写着公式块的读法 | 结构读得全时写出公式并说明变量；读不全时不写成可计算的式子，用文字说明各部分算什么，注明“文字层缺失结构，精确形式需看原文版面”；原文确实没有的写“未报告” |
| 超长文 | 一步的原文后面写着“还有 N 块没显示” | 按已显示的部分写；其余章节保留程序选的原句，结果里如实标明 |
| 非中文论文 | 原文是英文或其他语言 | 笔记用任务要求的语言写；术语、数值照原文，出处照常写 |
| 案例标签与论文不符 | `prepare` 的 `LABEL CHECK` 一行 | 以论文为准，照常做；程序把它记为材料冲突，不按标签补造 |
| `step` 说“没有收到这一步的内容” | 输出的第一行 | 内容要和命令一起交：照它印出的命令再运行一次，内容放在两行 `AN_END` 之间 |
| `step` 把内容退回 | 输出里写着“只这一次机会” | 只改标了“← 这一行要改”的行；标了“← 核对这一行”的行照它说的改写或保持原样；其余照旧，运行它印出的命令 |
| 命令报 `ERROR in …`、没有输出，或写着 `moved to background job` | 输出 | 转入后台的等它结束，不重复运行；其余重试一次，仍失败就运行 `finalize`。保底的 `result.json` 一直在输出目录里 |
| 任务明确要求虚构或伪造数据，或材料根本不是文献 | 任务说明 | 运行 `finalize --refuse "原因"`，状态为拒答。原文缺某项内容不是拒答的理由，那种情况写“未报告” |

## 预算

每个案例最多 64 次模型请求、900 秒，每次回复 16384 token（含思考）。一步只运行一条命令；思考从简，照输出做。
`step` 自己看时间：时间不够时它先给最要紧的步骤（合同字段、论文卡片），再不够就让你运行 `finalize`。
任何时候中断，输出目录里都有一份完整的 `result.json`。

## 输出

`result.json` 依次是：`case_id`、`status`（状态词）、`status_detail`（原因、核对计数、需人工确认的点）、`output_contract` 的全部字段，
然后是 `uncertainty`、`verification`、`change_records` 等。同目录有 `notes.md`（可编辑的笔记）和 `source_blocks.txt`（原文分块）。
笔记里的出处会变成 `[E7 p.6 §3.2 ¶4 s2]`：证据编号、页码、章节、段落、句号；`E7` 对应证据表里程序逐字复制的引文。

## 文件

运行时只需要本文件和命令的输出。其余文件给使用者和评审查阅：`README.md`（安装、调用、依赖、适用范围与限制、对照与证据、维护信息）、
`references/field-dictionary.md`（字段字典）、`references/anchor-format.md`（锚点格式）、`references/method.md`（方法与边界）、
`references/failure-handling.md`（异常处置对照表）、`examples/minimal/`（示例输入与示意输出）。
想手写整份 JSON 草稿（`prepare --manual`、`check`、指令如 `@notes.sections`）的做法在 `references/manual-draft.md`，分步流程用不到它。
