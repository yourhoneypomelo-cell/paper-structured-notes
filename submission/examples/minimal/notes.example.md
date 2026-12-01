> 示意输出：由自带示例输入（examples/minimal/input，虚构短文）和示例草稿（draft.example.json）实际运行生成，仅用于说明输出结构，不是任何正式评测案例的结果。

# 结构化笔记：Effect of Stirring Speed on the Yield of a Model Esterification (Synthetic Example)

- case_id：example-minimal-001
- 状态：成功（合同字段全部填写或已声明缺失；锚点全部解析，数值与所引证据一致；1 个字段原文未提供依据，已如实声明）
- 核验摘要：章节笔记 5 节（一级章节 5/5，顺序与论文一致）｜卡片字段 8/8｜知识点 2 条｜关键笔记带出处 19/19｜出处 24 处、无法定位 0 处｜数值核对 38 个、未通过 0 个｜引文 17 条由程序从原文逐字复制｜声明缺失：原文未报告 1
- 需人工确认：funding：声明为原文未报告，如需补全请查原文以外的来源（补充材料、数据集原始文献）
- 需人工确认：转述是否忠实于引文含义需人工确认：对照 evidence 表的 quote 逐条核对
- 来源：paper.md，无页码（按源文件行号定位），提取器 markdown reader (standard library)，sha256 1980af9fa40af70b
- 锚点写法：[E编号 页码 §章节 ¶段落 s句号]，引文见文末证据表

## 论文卡片

| 字段 | 内容 |
| --- | --- |
| 研究问题 | 搅拌速度达到多少时，产率不再受传质限制 [E3 L15 §1 ¶1 s3] |
| 数据/材料/样本 | 250 mL 间歇反应器中的模型酯化反应，每个条件重复三次 [E4 L21 §2 ¶1 s1][E5 L21 §2 ¶1 s4] |
| 方法 | 在 200、400、600、800 rpm 四个搅拌速度下比较产率 [E6 L21 §2 ¶1 s3] |
| 方法条件 | 80 °C 反应 120 min [E4 L21 §2 ¶1 s1]；酸醇摩尔比 1:3，催化剂用量 2.0 wt% [E7 L21 §2 ¶1 s2] |
| 主要发现 | 1. 产率从 200 rpm 时的 61.0% 升至 600 rpm 时的 84.5% [E8 L27 §3 ¶1 s2]<br>2. 800 rpm 时产率为 84.9%，与 600 rpm 的差别在 1.2 个百分点的实验误差之内 [E9 L27 §3 ¶1 s2-3] |
| 结论 | 对该模型酯化反应，600 rpm 的搅拌速度已经足够，继续加快没有额外收益 [E10 L47 §5 ¶1] |
| 局限 | 1. 【作者自述】只用了一种反应器尺寸，放大后阈值可能不同 [E11 L41 §4 ¶1 s2] |
| 结论成立的前提条件 | 1. 结论在文中所述的温度和催化剂用量下成立 [E12 L41 §4 ¶1 s3] |

## 章节笔记（按论文原有章节顺序）

### 1 Introduction（B006-B007）
- 作用：提出问题
- 摘要：两相混合不良时传质可能限制液相酯化速率，已有报道对搅拌是否重要说法不一。
  - 两相混合不良时，传质会限制液相酯化的速率 [E13 L15 §1 ¶1 s1]
  - 本文要回答产率在哪个搅拌速度下不再依赖传质 [E3 L15 §1 ¶1 s3]
- 承接：引出第 2 节按搅拌速度分组的实验设计

### 2 Methods（B008-B009）
- 作用：方法
- 摘要：给出反应器、温度、时间、配比、催化剂用量和四个搅拌速度。
  - 250 mL 间歇反应器，80 °C，120 min [E4 L21 §2 ¶1 s1]
  - 搅拌速度取 200、400、600、800 rpm [E6 L21 §2 ¶1 s3]
- 承接：这些条件是第 3 节结果成立的前提

### 3 Results（B010-B013）
- 作用：结果
- 摘要：产率随搅拌速度升高，到 600 rpm 后趋于平台。
  - 400 rpm 时产率为 75.3% [E14 L32 §3 table row3]
  - 600 rpm 时为 84.5%，800 rpm 时为 84.9% [E15 L32 §3 table row4][E16 L32 §3 table row5]
- 承接：平台现象交给第 4 节解释

### 4 Discussion（B014-B015）
- 作用：讨论
- 摘要：把 600 rpm 以上的平台解释为不再受传质限制，并说明局限。
  - 600 rpm 以上出现平台，说明反应不再受传质限制 [E17 L41 §4 ¶1 s1]
- 承接：由此得到第 5 节的结论

### 5 Conclusion（B016-B017）
- 作用：结论
- 摘要：600 rpm 已足够。
  - 600 rpm 的搅拌速度已足够，更快没有进一步收益 [E10 L47 §5 ¶1]
- 承接：回应引言提出的问题

## 知识点清单

| 术语 | 别名与缩写 | 类型 | 陈述 |
| --- | --- | --- | --- |
| 液相酯化 | LPE、liquid-phase esterification | concept | 两相混合不良时，其速率可能受传质限制 [E13 L15 §1 ¶1 s1] |
| 传质限制的消失 | mass transfer limitation | finding | 搅拌速度高于 600 rpm 后产率出现平台，表明反应不再受传质限制 [E17 L41 §4 ¶1 s1] |

## 未报告、不确定与冲突

- 【原文未报告】（funding） 全文没有资助或经费说明；已检索：funding 命中 0 处、grant 命中 0 处、supported by 命中 0 处
- 【解析局限】 paper.md 没有页码信息，锚点用章节、段落和源文件行号定位

## 证据表

| 编号 | 位置 | 原文引文 |
| --- | --- | --- |
| E1 | L9 §Abstract ¶1 s2 | Raising the stirring speed from 200 rpm to 600 rpm increased the yield from 61.0% to 84.5%. |
| E2 | L9 §Abstract ¶1 s3 | Above 600 rpm the yield did not improve further. |
| E3 | L15 §1 ¶1 s3 | This work asks at which stirring speed the yield stops depending on mass transfer. |
| E4 | L21 §2 ¶1 s1 | Reactions were run in a 250 mL batch reactor at 80 °C for 120 min. |
| E5 | L21 §2 ¶1 s4 | Each condition was repeated three times. |
| E6 | L21 §2 ¶1 s3 | Stirring speeds of 200, 400, 600 and 800 rpm were tested. |
| E7 | L21 §2 ¶1 s2 | The acid to alcohol molar ratio was 1:3 and the catalyst loading was 2.0 wt%. |
| E8 | L27 §3 ¶1 s2 | The yield rose from 61.0% at 200 rpm to 84.5% at 600 rpm. |
| E9 | L27 §3 ¶1 s2-3 | The yield rose from 61.0% at 200 rpm to 84.5% at 600 rpm. At 800 rpm the yield was 84.9%, which is within the experimental error of 1.2 percentage points. |
| E10 | L47 §5 ¶1 | For this model esterification a stirring speed of 600 rpm is sufficient; faster stirring gives no further gain in yield. |
| E11 | L41 §4 ¶1 s2 | A limitation of this study is that only one reactor size was used, so the threshold may differ at larger scale. |
| E12 | L41 §4 ¶1 s3 | The results hold for the stated temperature and catalyst loading. |
| E13 | L15 §1 ¶1 s1 | Mass transfer can limit the rate of liquid-phase esterification (LPE) when the two phases mix poorly. |
| E14 | L32 §3 table row3 | 400 \| 75.3 |
| E15 | L32 §3 table row4 | 600 \| 84.5 |
| E16 | L32 §3 table row5 | 800 \| 84.9 |
| E17 | L41 §4 ¶1 s1 | The plateau above 600 rpm indicates that the reaction is no longer limited by mass transfer. |
