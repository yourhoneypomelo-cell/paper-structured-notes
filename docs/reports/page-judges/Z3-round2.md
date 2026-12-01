# Z3 round 2 — what the change of the program did on the 20 pages of set Z3

## 1. Header

**Who.** Reviewer Z3, an AI model working as a worker subagent (`WS_ROLE=worker`), the same reviewer as in the first pass (`.tmp/review/judge-zh/Z3.md`, left unchanged; SHA256 `9FB6D470EC6EA718B1ED5FF9A55FF3170324A241346D3A9605CB774AC1723699` before and after this pass). I had no part in writing or changing the program. Marks: **P** = read in the page picture, **T** = printed by the tool `page_blocks.py`, **M** = measured with code (the number is given).

**Material.** The same 20 pages, none sampled: cje-001 = cje-2026.04.04.001 p2, 6, 10, 13; cje-717 = cje-20260717 p1, 4, 5, 13; aps-683 = aps-20260683 p1, 3, 9, 10; aps-829 = aps-20260829 p1, 2, 9, 11; crad = crad-202660306 p1, 5, 8, 15. The overlay pictures `p<page>.png` are dated 12-01 12:49. Block numbers in this report are those of the new output; findings of the first report are matched by their text.

**How.** For each of the 20 pages I looked at the new overlay picture, ran `python .tmp/review/judge-zh/page_blocks.py <paper> <page> --full` again (the output of all 72 pages of the five papers is saved in `crops-Z3/r2/`; re-run twice later in the session, 72 of 72 pages identical each time, M), and read the page again in my own magnified renders of the PDF page (PyMuPDF `get_pixmap` only; the PDF text layer was never used to decide what a page says). For each of the 106 findings I compared the passage on the page with the new block text. For new defects I went through the list of checks of the task on every page (section 3). Non-ASCII, private-use and control code points were measured for every block of the 20 pages (`cp.py`), raised marks listed with `caret.py`; all tallies were computed by `build_round2.py` from `z3r2_data.py`, the first report's `z3_data.py` and the saved tool output (all in `.tmp/review/judge-zh/crops-Z3/`). That script also checks that every passage I quote from the tool output occurs in the saved output.

**Not read.** Nothing under `submission/`, `tests/`, `docs/`, `tools/`, `bench/`, `public/`, `.tmp/review/judge/`; no other reviewer's report or crops; not the program's code (`page_blocks.py` was run, not opened). No network. No `ws.py` command was run and no project file was changed; I wrote only this report and scratch files in `.tmp/review/judge-zh/crops-Z3/`.

**Counting rule.** As in the first pass: one cause once per page; high = wrong or lost information or wrong structure, medium = information there and readable but cut or typed wrongly, low = cosmetic. States: `gone` = page and blocks now agree on this point; `still there` = unchanged; `changed` = partly repaired or different but still wrong; `worse`. `left` = still there + changed + worse + new, counted with the severity it has now.

**Result.** `of 106 findings: 21 gone, 83 still there, 1 changed, 1 worse; 5 new; left: 14 high, 25 medium, 51 low on 19 of 20 pages; clean pages: aps-683 p10`

## 2. The 106 findings of the first report

| # | paper | page | cat | finding of the first report (short) | sev. 1 | state now | what the page and the program show now | sev. now | cause |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | cje-2026.04.04.001 | 2 | k | English affiliation 3) is cut: a footnote block and a para block `100083, China` | medium | still there | T: B013 footnote `3) Key Laboratory … Beijing, Beijing`, B014 para `100083, China`. P: one item on two lines | medium | affiliation-cut-mistyped |
| 2 | cje-2026.04.04.001 | 2 | k | affiliations 1) and 2) share a list block; 3) shares one with the corresponding-author line | low | still there | T: B004 `1) … 北京 100083 2) … 北京 100083`; B005 `3) … 北京 100083 ✉通信作者，E-mail: guoqifeng@ustb.edu.cn` | low | affiliations-joined |
| 3 | cje-2026.04.04.001 | 2 | b | three masthead lines are one para block before the title | low | still there | T: B001 para holds the three masthead lines, as before | low | masthead-as-paragraph |
| 4 | cje-2026.04.04.001 | 6 | g | 7 of 14 display formulas are inside para blocks without a label | medium | still there | T: (7) in B060, (8) in B061, (9) and (10) in B064, (16) in B071, (19) in B076, (20) in B079 | medium | formula-in-paragraph |
| 5 | cje-2026.04.04.001 | 6 | g | all 14 formulas are flat token strings; fractions, sums and indices displaced | high | still there | T: (16) `p^k j En^k j = （16） 3`; (19) `)^j (ln4 ln f ^k 9 j = （19） C^k j ^−Exk j ln 3En^k j` (one raised mark more than in the first pass, `)^j`). P: `En^k_j = p^k_j / 3`; `f^k_j = ln(ln4/9) / ln\|(C^k_j − Ex^k_j)/(3En^k_j)\|` | high | formula-garbled |
| 6 | cje-2026.04.04.001 | 6 | f | two table blocks that are a lead-in sentence plus a formula ((12), (17)); the page has no table | high | still there | T: B067 table = `第l 个随机云滴相对于第k 个评价等级的联 / 系度为： / −9 \| \| f ^k / ∑ \| j,l ^−Exk \| j / … µ^k \| \| （12）`; B073 table = `对于效益型指标，第k 等级的参数 \| p^k \| 可以按式 / \| j / 计算：` + (17) | high | formula-as-table |
| 7 | cje-2026.04.04.001 | 6 | g | 3 body paragraphs and 3 formulas inside one equation block; body text at the start of another | high | still there | T: B070 (label `Eq. (13)-(15)`) `通常情况下第j 个指标的第k 个等级的范围值 [ \| ] \| [ \| ] 存在 \| C^k \| 和 \| jmin,+∞ \| 两种情况. 对于半无 \| jmax \| …`; B065 (label `Eq. (11)`) starts `l=1 形成的分布，称为第k 个评价等级对应的 m 维联系云. …` | high | body-text-in-formula-block |
| 8 | cje-2026.04.04.001 | 6 | g | formulas (9) and (10) are split over neighbouring blocks | medium | still there | T: `( )T` of (9) ends para B063 and the rest starts B064; `{ }r X^k l （10）` ends B064 and its `l=1` starts equation block B065 | medium | formula-split-across-blocks |
| 9 | cje-2026.04.04.001 | 6 | j | inline symbols moved or stripped of their brackets | high | still there | T: B079 `当实测数据在k 等 [ ] 级的区间 C^k jmin,Ck jmax 内时`; B066 `评价指标联系 j 云的阶数`; B076 `指标j 的第k 等级的阶数^f ^k 可以按式计算：` (P: `阶数 f^k_j 可以按式计算:`) | high | inline-math-scrambled |
| 10 | cje-2026.04.04.001 | 10 | f | merged class cells of Table 3 were rows of their own inside each group | medium | gone | P: class cells Ⅰ…Ⅶ are merged over the 4 rows of each class. T: B116 has the class as first cell of the first row of its group (`Ⅰ \| σ/MPa \| 200 \| 10.000 \| 0.000 \| 1.703 \| 0.000 \| 0.01`), the 3 rows after it start with an empty cell; header + 28 rows, none lost; 168 of 168 numbers equal the page | – | merged-cell-own-row |
| 11 | cje-2026.04.04.001 | 10 | d | the first line of a paragraph is in a figure-text block of p9; the paragraph starts in mid-sentence | high | still there | T: B117 starts `模型输出结果与BP 神经网络算法[22] 所得结果…`; its first line `由表4 可知，除样本20、22、25 外，本文提出` is in figure-text block B113 (p9) with the legend of Fig. 6 | high | body-line-in-figure-text |
| 12 | cje-2026.04.04.001 | 10 | j | indices in the header of Table 3 flattened | low | still there | T: `Enleft \| Enright \| fleft \| fright` | low | subscript-flattened |
| 13 | cje-2026.04.04.001 | 13 | i | 23 reference entries in 9 blocks, cut inside 7 entries | medium | gone | T: 23 reference blocks B137–B159, one per entry. P: all 23 entries re-read: each complete in its own block, in order; [12] is joined over the column break (`…Blasting, 2025, 42（1）: 71 （柴修伟, 李成镇, 盛益明, 等. …`) | – | reference-entries-joined-and-cut |
| 14 | cje-2026.04.04.001 | 13 | a | the end of [21] and the end of [23] were attached to the wrong blocks at the page break | high | gone | T: B157 = [21] complete (`…2005, 24（3）: 468 （璩世杰…：468）`), B158 = [22], B159 = [23], marked `runs over pages 13-14` and complete (`…AHP-entropy weight coupling method[J]. Coal Sci Technol, 2022, 50（11）: 140 （左林霄…：140）`). P: top of p14 checked; [24] is its own block B160 | – | page-break-order-wrong |
| 15 | cje-2026.04.04.001 | 13 | d | conclusion item (4) crosses the page break as two para blocks | medium | still there | T: B134 (p12) `（4）岩石单轴抗压强度与岩体可爆性的相关` / B135 (p13) `性最强，炸药单耗最弱. …`; neither is marked as running over pages | medium | page-break-paragraph-not-joined |
| 16 | cje-2026.04.04.001 | 13 | j | a dash carries a superscript mark | low | still there | T: B137 `展望Ⅳ^—损伤评价`. P: `展望Ⅳ—损伤评价` | low | spurious-superscript-mark |
| 17 | cje-2026.04.04.001 | 13 | c | heading text with blanks between the characters | low | still there | T: B136 heading and section name `参 考 文 献` | low | letter-spaced-heading |
| 18 | cje-20260717 | 1 | j | envelope mark of the corresponding author garbled | low | still there | T: `�` ends B004 and B011 (M: U+FFFD, 1 each); `• ` (U+2022) starts B006 and B013. P: `✉` | low | symbol-garbled |
| 19 | cje-20260717 | 1 | b | editorial-office footer kept as blocks | low | still there | T: B015 para `地址：北京市海淀区学院路30 号 邮政编码：100083 电话：010−62333436`; B016 footnote `E-mail: xuebaozr@ustb.edu.cn http://cje.ustb.edu.cn` | low | page-footer-kept |
| 20 | cje-20260717 | 1 | b | two masthead lines are para blocks before the title | low | still there | T: B001 `《工程科学学报》录用稿，https://doi.org/… ©北京科技大学 2026`; B002 `《工程科学学报》编辑部` | low | masthead-as-paragraph |
| 21 | cje-20260717 | 4 | g | lead-in sentence inside the equation block of (3) | medium | still there | T: B034 (label `Eq. (3)`) `激光调谐角频率为公式3： ω ( ) t = 2π( f 0 + γ t ) 3(3)` | medium | body-text-in-formula-block |
| 22 | cje-20260717 | 4 | g | formula (5) is the tail of a para block | medium | still there | T: B037 `…得到公式5： φ ( ) t = 2π f t 0 + π γ t^2 + ϕ ( ) t 5(5)` (the exponent is marked now and the two phi letters are right; the formula is still inside the paragraph) | medium | formula-in-paragraph |
| 23 | cje-20260717 | 4 | g | formulas (4), (6), (7), (8), (9) cannot be rebuilt from the block text | high | still there | T: (4) `φ = ∫ t ω + φ ( ) t ( ) t dt 0 4(4) 0`; (9) `S x ( ) = ∑ i N = 1 w i ϕ ( x − x i ) + P x ( ) 9(9)` (norm bars lost); (7) `E t s ( ) = { R ( τ z ) }^1/2 ⋅ E t r ( − τ z )`. P: `φ(t) = ∫_0^t ω(t)dt + φ_0`; `S(x) = Σ_{i=1}^{N} w_i ϕ(‖x − x_i‖) + P(x)`; `E_s(t) = {R(τ_z)}^{1/2} · E_r(t − τ_z)` | high | formula-garbled |
| 24 | cje-20260717 | 4 | g | the equation blocks of (6) and (7) carried no label | low | worse | (6) and (7) are no longer equation blocks. T: ONE table block B039 = (6) + the body sentence `其中E0 为初始振幅。对于瑞利反射散射光，其电场表达式如公式7：` (a para block of its own in the first pass) + (7): `E t ( ) = E ⋅ e { j [ 2π f t 0 + π γ t^2 + ϕ ( ) t ] } 6(6) r 0 其中E0 为初始振幅。对于瑞利反射散射光，其电场表达式如公式7：`; a second table block B044 holds a piece of (8). P: the page has no table | high | formula-as-table (was equation-label-missing) |
| 25 | cje-20260717 | 4 | j | open and stroked phi were exchanged between body text and formulas | high | gone | M: U+03C6 ×4 (B036 twice = formula (4); B037 `φ0` and the left side of (5)), U+03D5 ×8 (B037 `相位项ϕ` and the last term of (5); B039 ×3 = (6) and (7) twice; B044 ×2 = (8); B049 = (9)). P (zoom crops): open phi in exactly those 4 places, stroked phi in the 8 others: 12 of 12 agree | – | phi-variants-swapped |
| 26 | cje-20260717 | 4 | j | private-use code points stood for the bracket pieces of (6), (7), (8) | low | gone | M: no private-use and no control character on the page. T: the brackets are printed as `{`, `[`, `]`, `}` | – | private-use-glyphs |
| 27 | cje-20260717 | 4 | j | indices flattened | low | still there | T: `f0`, `Er(t)`, `R(τz)`, `τz=2Zn/c`, `fb=γτ=2nzγ/c` | low | subscript-flattened |
| 28 | cje-20260717 | 4 | e | the Chinese and the English half of the Fig. 1 caption are two blocks on two pages | low | still there | T: B030 (p3) `图1 OFDR 的主要组成和工作原理`; B031 (p4) `Fig.1 Main Components and Working Principle of OFDR` | low | bilingual-caption-split-by-page-break |
| 29 | cje-20260717 | 5 | c | the body line `其中，w_i 为插值权重系数；…基函数选` was a level-2 heading | high | gone | T: B050 is a para block; the outline has no such line; B050–B052 are filed under `1.3.1 纯径向基函数（RBF）插值算法` | – | body-line-as-heading |
| 30 | cje-20260717 | 5 | d | two paragraphs are cut in mid-sentence next to formulas | medium | still there | T: B050 \| B051 \| B052 (cut after `基函数选` and after `全局连`); B060 \| B061 (cut after `拟合，其`) | medium | paragraph-cut-at-formula-line |
| 31 | cje-20260717 | 5 | g | formula (11) is the tail of a para block | medium | still there | T: B057 `…残差∆T(p,t)： Δ T p t ( , ) = T true ( , ) p t − T RBF ( , ) p t 11(11)` | medium | formula-in-paragraph |
| 32 | cje-20260717 | 5 | g | body sentences inside two equation blocks | medium | still there | T: B059 (label `Eq. (12)-(13)`) = (12) + `基于机器学习拟合残差映射关系：` + (13); B062 (label `Eq. (14)-(15)`) = (14) + `最终重构温度场：` + (15) | medium | body-text-in-formula-block |
| 33 | cje-20260717 | 5 | g | formulas (10), (12), (14) cannot be rebuilt from the block text | high | still there | T: (10) `∑ N ( ) T RBF ( , ) p t = λϕ i p − p i + P p ( ) 10(10) i = 1`; (14) `1 ( 1 ( ) )^2 MSE = M ∑ M j = 1 Δ T j − k ∑ k K = 1 h X \| j \| , \| Θ \| k \| (14)`. P: `T_RBF(p,t) = Σ_{i=1}^{N} λ_i ϕ(‖p − p_i‖) + P(p)`; `MSE = (1/M) Σ_{j=1}^{M} (ΔT_j − (1/k) Σ_{k=1}^{K} h(X_j, Θ_k))²` | high | formula-garbled |
| 34 | cje-20260717 | 5 | g | pieces of formula (14) were a list block | medium | gone | T: no list block on the page; the pieces `1 ( 1 ( ) )^2` now open equation block B062 (the garbling of (14) stays under finding 33) | – | formula-split-across-blocks |
| 35 | cje-20260717 | 5 | j | inline math scrambled: `φ ( ) r = r 2 (ln r − 1)` with unmarked exponent, norm bars lost, brackets displaced | high | changed | Repaired: the exponent is marked (`r^2`) and the letter is the stroked phi the page shows (M: U+03D5). Still wrong, T: B051 `ϕ ( ) r = r^2 (ln r − 1)` (argument outside its brackets); B050 ` x − x i  为目标插值点x 与已知测点xi 之间的欧氏距离` (norm bars lost); B055 `T RBF ( , ) p t`; B060 `{ h X ( , Θ k ) }`. P: `ϕ(r) = r²(ln r − 1)`; `‖x − x_i‖`; `T_RBF(p,t)`; `{h(X, Θ_k)}` | high | inline-math-scrambled |
| 36 | cje-20260717 | 5 | h | Fig. 2: none of the 6 box texts is in a block | low | still there | T: no figure-text block on the page; only caption B064 stands for the figure | low | figure-text-not-extracted |
| 37 | cje-20260717 | 5 | j | private-use code points stood for the large brackets of (14) | low | gone | M: no private-use character on the page | – | private-use-glyphs |
| 38 | cje-20260717 | 5 | j | indices flattened | low | still there | T: `wi`, `xi`, `Ttrue(p,t)`, `TRBF`, `∆TML` | low | subscript-flattened |
| 39 | cje-20260717 | 13 | c | heading `3.3.2 重构空间插值算法对比` was the tail of a paragraph on p12; the top of p13 was filed under 3.3.1 | high | gone | T: B125 (p12) is a level-3 heading `3.3.2 重构空间插值算法对比` and is in the outline; para B124 ends `…空间测量信息。`; B126–B129 on p13 are filed under 3.3.2. P: bottom of p12 checked | – | heading-joined-into-paragraph |
| 40 | cje-20260717 | 13 | h | Fig. 12: axis titles, legends and panel marks are in no block | low | still there | T: no figure-text block on the page; only caption B127 stands for the figure | low | figure-text-not-extracted |
| 41 | aps-20260683 | 1 | a | the CSTR identifier was glued into the first body paragraph, which was cut in two at the column break | high | gone | T: B011 is the whole first paragraph, joined over the column break (`…极化率低且对外场干扰不敏感的特性, …`), with no identifier inside; the CSTR now stands after the DOI in B009 (see new finding N5 for that block) | – | front-matter-line-inside-paragraph |
| 42 | aps-20260683 | 1 | j | `α` was printed as Latin `a` | high | gone | T: B011 `为探索基本常数α 随时空变化`. M: U+03B1 ×1. P: α | – | greek-letter-as-latin |
| 43 | aps-20260683 | 1 | j | a term symbol and an electron configuration lose part of their marks | medium | still there | T: B008 `Ar^9+的 1s^22s^22p^5 2P3/2 →^2P1/2 磁偶极跃迁`. P: `Ar⁹⁺的 1s²2s²2p⁵ ²P₃/₂ → ²P₁/₂ 磁偶极跃迁` | medium | superscript-run-ambiguous |
| 44 | aps-20260683 | 1 | k | the received and revised dates are appended to affiliation 4) | low | still there | T: B007 `4) (中国科学技术大学近代物理系, 合肥微尺度物质科学国家研究中心, 合肥 230026) (2026 年5 月13 日收到; 2026 年6 月17 日收到修改稿)` | low | dates-joined-to-affiliation |
| 45 | aps-20260683 | 1 | i | three footnotes are one block | low | still there | T: B012 `* 国家重点研发计划… † 通信作者. E-mail: wenweiqiang@impcas.ac.cn ‡ 通信作者. E-mail: xiao_jun@fudan.edu.cn` | low | footnotes-joined |
| 46 | aps-20260683 | 1 | b | page footer kept as blocks inside section 1 | low | still there | T: B013 footnote `© 2026 中国物理学会 Chinese Physical Society`, B014 para `http://wulixb.iphy.ac.cn`, both filed under `1 引 言` | low | page-footer-kept |
| 47 | aps-20260683 | 1 | b | journal column tag is a para block before the title | low | still there | T: B001 `仪器与测量 • 封面文章` | low | masthead-as-paragraph |
| 48 | aps-20260683 | 1 | c | heading text with blanks between the characters | low | still there | T: B010 heading and section name `1 引 言` | low | letter-spaced-heading |
| 49 | aps-20260683 | 3 | d | a paragraph that continues from p2 is a block of its own | medium | still there | T: B017 (p2) ends `…核心参数与主要研究方向.`; B020 (p3) `本文系统阐述SL-EBIT 的设计方案…` is a para block of its own, not marked as running over pages. P: no first-line indent at the top of the left column | medium | page-break-paragraph-not-joined |
| 50 | aps-20260683 | 3 | h | the rotated label `59 cm` of Fig. 1 is in no block | low | still there | T: figure-text block B026 holds 10 of the 11 labels | low | figure-text-partly-missing |
| 51 | aps-20260683 | 3 | j | a blank follows a dash at a line end | low | still there | T: B020 `40— 5000 eV` | low | blank-at-line-break |
| 52 | aps-20260683 | 3 | j | index flattened | low | still there | T: B025 `LaB6` | low | subscript-flattened |
| 53 | aps-20260683 | 9 | c | the unnumbered sub-heading `波长测量不确定度分析` is a paragraph | medium | still there | T: B089 para `波长测量不确定度分析`; not in the outline | medium | unnumbered-heading-as-paragraph |
| 54 | aps-20260683 | 9 | d | a paragraph is cut at the column break | medium | still there | T: B095 `校刻系统的不确定度 该分量即2.6 节给出` \| B096 `的1.78 pm, …` | medium | column-break-paragraph-not-joined |
| 55 | aps-20260683 | 9 | g | an unnumbered display formula starts a para block; the paragraph is cut there | medium | still there | T: B092 \| B093 `λ(p) = A + B · p + C · p^2, 其中 A, B, C 为拟合参数…` | medium | formula-in-paragraph |
| 56 | aps-20260683 | 9 | j | a range dash carries a superscript mark and a blank | low | still there | T: B103 `(80^— 8000 eV)`. P: `(80—` / `8000 eV)` | low | spurious-superscript-mark |
| 57 | aps-20260683 | 9 | j | indices flattened | low | still there | T: B092 `像素中心 pi , 以参考波长 λi` | low | subscript-flattened |
| 58 | aps-20260683 | 9 | c | heading text with blanks between the characters | low | still there | T: B101 heading and section name `4 结 论` | low | letter-spaced-heading |
| 59 | aps-20260683 | 10 | i | 48 reference entries in 19 blocks, cut inside 11 entries | medium | gone | T: 48 reference blocks B105–B152, one per entry. P: all 48 re-read: complete, in order; [22] is joined over the column break (`…Astrophys. J. 759 23`); [48] ends `…May, 2013 pp434–436` and nothing follows it in its block | – | reference-entries-joined-and-cut |
| 60 | aps-20260829 | 1 | a | the CSTR identifier is glued into a body sentence and the paragraph is cut in two at the column break | high | still there | Not repaired on this page (it is on aps-683 p1). T: B010 `…基础性数据[6], 故低能 CSTR: 32037.14.aps.75.20260829`; B011 = the right-column part `D-T 聚变反应截面实验数据, …` as a para block of its own | high | front-matter-line-inside-paragraph |
| 61 | aps-20260829 | 1 | j | a range dash carries a superscript mark | low | still there | T: B005 `难以用于20^—30 keV 以下能区的实验` | low | spurious-superscript-mark |
| 62 | aps-20260829 | 1 | j | index flattened | low | still there | T: B005 `Ed < 300 keV` | low | subscript-flattened |
| 63 | aps-20260829 | 1 | k | the received and revised dates are appended to the affiliation | low | still there | T: B004 `(中国工程物理研究院核物理与化学研究所, 中子科学与技术全国重点实验室, 绵阳 621900) (2026 年6 月7 日收到; 2026 年6 月30 日收到修改稿)` | low | dates-joined-to-affiliation |
| 64 | aps-20260829 | 1 | i | two footnotes are one block | low | still there | T: B012 `* 中子科学与技术全国重点实验室(批准号: NST202401016) 资助的课题. † 通信作者. E-mail: lxx5187@qq.com` | low | footnotes-joined |
| 65 | aps-20260829 | 1 | b | page footer kept as blocks inside section 1 | low | still there | T: B013 footnote `© 2026 中国物理学会 Chinese Physical Society`, B014 para `http://wulixb.iphy.ac.cn` | low | page-footer-kept |
| 66 | aps-20260829 | 1 | b | journal column tag is a para block before the title | low | still there | T: B001 `数据论文` | low | masthead-as-paragraph |
| 67 | aps-20260829 | 1 | c | heading text with blanks between the characters | low | still there | T: B008 heading and section name `1 引 言` | low | letter-spaced-heading |
| 68 | aps-20260829 | 2 | j | `σ` was printed as Latin `s` in 5 places of the body text | high | gone | T: `反应截面σ 与Ecm 之间的关系`, `激发函数σ(E) 的形状`, `反应截面σ 的绝对数值`, `峰值σmax` (twice). M: U+03C3 ×7 on the page = these 5 places and the 2 formulas. P: σ | – | greek-letter-as-latin |
| 69 | aps-20260829 | 2 | g | formulas (1) and (2) are inside para blocks | medium | still there | T: (1) is the tail of B017, (2) sits inside B019; no equation block on the page | medium | formula-in-paragraph |
| 70 | aps-20260829 | 2 | g | formulas (1) and (2) cannot be rebuilt from the block text | high | still there | T: (1) `( ) A σ(Ecm) = exp −^BG √Ecm . (1)`; (2) `1 σ(Ecm) = ^S(Ecm) ( ) (2) Ecm exp BG/√Ecm −1,`. P: `σ(E_cm) = (A/E_cm) exp(−B_G/√E_cm).`; `σ(E_cm) = [S(E_cm)/E_cm] · 1/[exp(B_G/√E_cm) − 1],` | high | formula-garbled |
| 71 | aps-20260829 | 2 | g | the denominator `E_cm` of formula (1) is a para block of its own | medium | still there | T: B018 para `Ecm` | medium | formula-split-across-blocks |
| 72 | aps-20260829 | 2 | d | the sentence that crosses p1→p2 is two blocks | medium | still there | T: B011 (p1) ends `通过对该领域发展脉络的`; B015 (p2) starts `梳理, 对实验技术的剖析, …`; B011 is not marked as running over pages | medium | page-break-paragraph-not-joined |
| 73 | aps-20260829 | 2 | j | a range dash carries a superscript mark | low | still there | T: B020 `(1934^—1952 年)` | low | spurious-superscript-mark |
| 74 | aps-20260829 | 2 | j | indices flattened | low | still there | T: `Ecm`, `BG`, `Ed`, `Et`, `σmax` (the last was `smax` in the first pass) | low | subscript-flattened |
| 75 | aps-20260829 | 9 | j | `σ`, `Ω`, `φ` were printed as `s`, `W`, `j` | high | gone | T: B089 `dσ/dΩ(0°) 与dσ/dΩ(φ) 的比较, 其中 φ 为实验系90°对应的质心系角度`; caption B097 `角度φ 数据` and `the angle φ data` (twice each). M: U+03C3 ×11, U+03A9 ×11, U+03C6 ×11 on the page. P (zoom): σ, Ω and the open phi in all these places, the legend included | – | greek-letter-as-latin |
| 76 | aps-20260829 | 9 | h | tick labels and legends of Fig. 7 are typed as a para block and two list blocks | medium | still there | T: B092 para `450`; B093 list `(a) Kobzev A P[44] 400 Liskien H[52]`; B095 list `(b) dσ/dΩ (0O) dσ/dΩ (φ) 1.2` (`0O` for `0°`; the Greek letters are right now) | medium | figure-text-as-body-block |
| 77 | aps-20260829 | 9 | h | the rotated y-axis titles of Fig. 6 and Fig. 7 are in no block | low | still there | T: unchanged: the x-axis titles and legends are in figure-text blocks B090, B094, B096, the y-axis titles are in none | low | figure-text-partly-missing |
| 78 | aps-20260829 | 9 | j | Greek capital Epsilon stands for Latin `E` in the axis title | low | still there | T: `Εd/keV`. M: U+0395 ×4 (B090 twice, B094, B096); the body text has Latin `Ed` | low | lookalike-letter |
| 79 | aps-20260829 | 9 | j | a blank inside a URL at a line break | low | still there | T: B099 `(https://www.doi.org/ 10.57760/sciencedb.41598)` | low | blank-at-line-break |
| 80 | aps-20260829 | 9 | j | index flattened | low | still there | T: B098 `Ed ≈ 600 keV` | low | subscript-flattened |
| 81 | aps-20260829 | 11 | i | 38 reference entries in 11 blocks, none a block of its own | medium | gone | T: 38 reference blocks B113–B150, one per entry. P: all 38 re-read: complete, in order; [6] is joined over the column break (`…2023 物理学报 72 015201]`); [38] is joined over p11-12 (`…A: Math. Phys. 218 432`; top of p12 checked, [39] is its own block) | – | reference-entries-joined-and-cut |
| 82 | aps-20260829 | 11 | j | a blank inside a URL at a line break | low | still there | T: B111 `https:// www.doi.org/10.57760/sciencedb.41598` | low | blank-at-line-break |
| 83 | aps-20260829 | 11 | j | index flattened | low | still there | T: `Ed` 4 times (B108, B109) | low | subscript-flattened |
| 84 | crad-202660306 | 1 | k | English affiliation 3 is cut; its post code is a para block | medium | still there | T: B015 para `3 （Engineering Research Center of Intelligent Technology for Agriculture, Ministry of Education, (Huazhong Agricultural University) Wuhan`; B016 para `430070）`; the other 11 affiliation lines are list blocks | medium | affiliation-cut-mistyped |
| 85 | crad-202660306 | 1 | b | the page header lines are one para block | low | still there | T: B001 `计算机研究与发展 https://crad.ict.ac.cn Journal of Computer Research and Development x（x）：xx−xx，xxxx` | low | masthead-as-paragraph |
| 86 | crad-202660306 | 1 | i | funding note and corresponding-author note are one footnote block | low | still there | T: B021 `收稿日期：2026-05-14；修回日期：2026-11-17`; B022 = the funding note in Chinese and English + `通信作者：黄勃（huangbosues@sues.edu.cn）` | low | footnotes-joined |
| 87 | crad-202660306 | 1 | k | the affiliation numbers of the Chinese author line were plain digits | low | gone | T: B003 `覃 妮^1 黄 勃^1,2,3 车延楠^4 陈 鑫^1 刘 进^5 朱莉琴^6`. P: the same six raised marks | – | superscript-flattened |
| 88 | crad-202660306 | 5 | b | running header and page number `5` were para blocks | low | gone | T: no block holds `覃妮等：基于冲突感知和语义对齐的多模态情感分析方法` or the page number; the page has 9 blocks B057–B065. P: the first and the last text line of both columns are in these blocks | – | running-header-kept |
| 89 | crad-202660306 | 5 | d | the sentence that crosses p4→p5 is cut; its first half is in a table block on p4 | medium | still there | T: B057 starts `的变换参数生成的残差调整项。`; the first half is the last row of table block B056 on p4 (`上标c 表示特征修正， \| ∆i \| 表示3 个模态采用相互独立`) | medium | page-break-paragraph-not-joined |
| 90 | crad-202660306 | 5 | g | all 6 display formulas are inside para blocks | medium | still there | T: (6) in B057, (7) in B060, (8) in B061, (9), (10), (11) in B065; no equation block on the page | medium | formula-in-paragraph |
| 91 | crad-202660306 | 5 | g | formulas (8), (9), (10) cannot be rebuilt from the block text | high | still there | T: (8) `ui hi = （8） ∥ui∥2 +ε，`; (9) `Pk qk = （9） ∥Pk∥2 +ε，`; (10) `si = h^T i ^qk， （10）`. P: `h_i = u_i / (‖u_i‖₂ + ε),`; `q_k = P_k / (‖P_k‖₂ + ε),`; `s_i = h_i^T q_k,` | high | formula-garbled |
| 92 | crad-202660306 | 5 | j | inline symbols are moved away from the words that define them | high | still there | T: B057 `∆i 表示模态i 的残差调整项，表示由模态冲突信息学习得到的可靠性权重， ri 用于动态调节当前样本中不同模态残差调整项的作用程度。表示残差调整强度系数，用于控制整体残 α 差的修正幅度`; B058 `可靠性权重是根据当前样本中 ri 不同模态之间`; B061 `为极小常数， ε 用于避免分母为零`. P: `r_i 表示由模态冲突信息学习得到的可靠性权重`; `α 表示残差调整强度系数`; `可靠性权重 r_i 是根据…`; `ε 为极小常数` | high | inline-math-scrambled |
| 93 | crad-202660306 | 5 | d | 2 and 3 paragraphs are joined with the formulas between them | medium | still there | T: B061 = 2 paragraphs + (8); B065 = 3 paragraphs + (9), (10), (11) | medium | paragraphs-joined-across-formula |
| 94 | crad-202660306 | 5 | j | indices flattened | low | still there | T: `fi`, `ri`, `Pk`, `qk`, `hi`, `si`, `Li`, `LLAS` | low | subscript-flattened |
| 95 | crad-202660306 | 8 | f | Table 4 is split at the column gutter; the right half has no row names and is filed under the next heading | high | still there | T: B104 = `模型` + the first 3 value columns; B108 = the last 4 value columns without row names (`50.92 \| 45.52 \| 60.31 \| 57.66` …), placed after the note B105, heading B106 `2.3.3 对比实验结果分析` and para B107, and filed under 2.3.3; `评价指标` is still appended to caption B103 (`…对比实验结果 % 评价指标`). P: one table over the full width; all 70 value cells equal the page, no row lost | high | table-split-at-column-gutter |
| 96 | crad-202660306 | 8 | f | row names stand on rows of their own above their values | medium | still there | T: 8 of 10 rows are two rows (`DialogueRNN [36]` / ` \| 76.97 \| 47.69 \| 20.41`); `模型` is a row of its own | medium | row-label-own-row |
| 97 | crad-202660306 | 8 | d | the sentence that crosses p8→p9 is two blocks | medium | still there | T: B107 ends `…区分仍有提升空间；`; B109 (p9) `在规模更大的MOSEI 上，…` is a para block of its own; neither is marked as running over pages | medium | page-break-paragraph-not-joined |
| 98 | crad-202660306 | 8 | b | the running header (`8`, `计算机研究与发展 xxxx，x（x）`) was two para blocks | low | gone | T: neither line is in a block. P: the first and the last text line of both columns are in B095 and B107 | – | running-header-kept |
| 99 | crad-202660306 | 8 | f | bold and underline of Table 4 are not carried, although the table note refers to them | low | still there | T: B104 and B108 carry no emphasis; note B105 `下划线表示次优结果，加粗表示最优结果`. P: e.g. `63.19` bold, `77.76` underlined | low | table-emphasis-lost |
| 100 | crad-202660306 | 15 | i | 25 reference entries in 17 reference blocks and 1 table block, cut inside 9 entries | medium | gone | T: 25 reference blocks B195–B219, one per entry. P: all 25 re-read: complete, in order; [12] ends `…2025, 115: 102745`; nothing follows [25] in its block (p16 starts with ［26］ as its own block) | – | reference-entries-joined-and-cut |
| 101 | crad-202660306 | 15 | f | the page number `15` and the last line of [12] formed a table block | medium | gone | T: no table block on the page; `102745` is the end of [12] in B206; the page number is in no block | – | stray-lines-as-table |
| 102 | crad-202660306 | 15 | j | the hyphen is dropped where a compound word breaks at a line end | low | still there | T: [7] `Transformerbased`, [17] `visualaudio content`, [20] `multimodal multiparty dataset`. P: `Transformer-` / `based`, `visual-` / `audio`, `multi-` / `party` | low | hyphen-dropped-at-line-break |
| 103 | crad-202660306 | 15 | j | a blank inside a page range at a line break | low | still there | T: [21] `2019: 6558− 6569` | low | blank-at-line-break |
| 104 | crad-202660306 | 15 | j | a raised apostrophe in a name is printed as ` , ` | low | still there | T: [25] `Qi Shi , ang`. P: `Qi Shi’ang` | low | symbol-garbled |
| 105 | crad-202660306 | 15 | b | the running header was a para block inside section 5 | low | gone | T: the header line and the page number `15` are in no block. P: the first and the last line of both columns are in B192 and B206, B207 and B219 | – | running-header-kept |
| 106 | crad-202660306 | 15 | c | heading text with blanks between the characters | low | still there | T: B194 heading and section name `参 考 文 献` | low | letter-spaced-heading |

Categories: a = reading order; b = lost or wrongly kept text; c = headings and sections; d = paragraph integrity; e = captions; f = tables; g = formulas; h = text inside figures; i = footnotes and references; j = text fidelity; k = front matter.

State by severity in the first report:

| severity in the first report | findings | gone | still there | changed | worse |
| --- | --- | --- | --- | --- | --- |
| high | 21 | 8 | 12 | 1 | 0 |
| medium | 31 | 7 | 24 | 0 | 0 |
| low | 54 | 6 | 47 | 0 | 1 |
| **total** | 106 | 21 | 83 | 1 | 1 |

State by paper: cje-001 17 findings: 3 gone, 14 still there, 0 changed, 0 worse; cje-717 23 findings: 6 gone, 15 still there, 1 changed, 1 worse; aps-683 19 findings: 3 gone, 16 still there, 0 changed, 0 worse; aps-829 24 findings: 3 gone, 21 still there, 0 changed, 0 worse; crad 23 findings: 6 gone, 17 still there, 0 changed, 0 worse.

Gone, by number: 10, 13, 14, 25, 26, 29, 34, 37, 39, 41, 42, 59, 68, 75, 81, 87, 88, 98, 100, 101, 105. Changed: 35. Worse: 24.

## 3. New findings

`regression` = the point was right in the first pass and is wrong now; `missed before` = wrong now and not reported in the first pass. The tool output of the first pass was not saved to files, so what the blocks held then is known only from the quotes, block names and block-type counts of the first report and from my first-pass notes; the last column says what each mark rests on.

| # | paper | page | block(s) | cat | what the page shows (P) | what the program has (T, M) | severity | cause | mark | how I know |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N1 | cje-2026.04.04.001 | 6 | B061, B067, B073, B075, B079 | j | the tall bar between `X^k_{j,l}` and `Ẽn^k_{j,l}` in formula (8); the large round brackets of formulas (12) and (20) and the large curly brackets of (17) and (18) | M: B061 has 4 × U+FFFD where the bar is (`随机取值：����˜En^k [ )2] X^k j.l j,l ∼N Ex^k j,l, (˜En^k j,l （8）`); the bracket pieces are private-use code points U+F8EB–U+F8F8: B067 22, B073 7, B075 7, B079 22 characters (58 on the page); they print as nothing or as empty boxes | low | private-use-glyphs | missed before | I did not measure code points on this page in the first pass, and the first-pass tool output is not kept, so it cannot be shown either way whether the characters were there then; the block types on this page are unchanged, and the passages the first report quotes from it read the same now but for one raised mark in formula (19). The repair that removed the private-use bracket pieces on cje-717 p4 and p5 (findings 26, 37) does not reach these |
| N2 | cje-2026.04.04.001 | 6 | B067, B068, B079, B080 | j | the same Greek letter four times: `μ^k_l` in formula (12) and in `式中, μ^k_l 表示…`, `μ` in formula (20) and in `式中, μ 为实测样本的综合联系度` | M: U+00B5 MICRO SIGN in B067, B068 and B079 (3 places: `µ^k \| \| （12）`, `式中， µ^k l 表示`, `（20） µ = exp`), U+03BC GREEK SMALL LETTER MU in B080 (1 place: `式中，μ 为实测样本的综合联系度`) | low | lookalike-letter | missed before | not measured on this page in the first pass; the first report already quotes `µ^k` with U+00B5 from the same table block (finding 6; M: 1 × U+00B5 in that row of the first report), so it was there then |
| N3 | cje-20260717 | 4 | B042, B043, B044 | g | formula (8) is one display formula on two lines: `I(t) = \|E_r(t) + E_s(t)\|²` / `= E_0² {1 + R(τ_z) + 2√R(τ_z) cos[2π(f_0τ_z + f_b t − ½γτ_z² + ϕ(t) − ϕ(t − τ_z))]}` | three blocks of three types: B042 equation (label `Eq. (8)`) `I t ( ) = E t ( ) + E t ( )^2 r s { [ 1 ] } 8(8) = E 0`; B043 para `2 1 + R ( τ z ) + 2 R ( τ z ) cos 2π( f 0 τ z + f t b − γτ z`; B044 table `2 \| ϕ \| t \| ϕ \| − \| τ` / `+ ( )- ( \| t \| z \| ))` / `2` | medium | formula-split-across-blocks | regression | in the first pass (8) was one equation block with the right label (first report: findings 23 and 26 name one block for (8), finding 24 says that all equation blocks but those of (6) and (7) have labels, section 3 counts 6 equation blocks and no table block on this page; the page now has 4 equation blocks and 2 table blocks) |
| N4 | cje-20260717 | 5 | B057, B059, B060, B062, B063 | j | one capital delta in body text and formulas alike: `残差 ΔT(p,t)`, `ΔT ≈ g_ML(X)`, `ΔT_ML` | M: U+2206 INCREMENT in the body text (3 places: B057 `残差∆T(p,t)`, B060 `残差∆T 拟合`, B063 `∆TML 捕捉`), U+0394 GREEK CAPITAL LETTER DELTA in the formula text (4 places: B057 formula (11), B059 formula (13), B062 formulas (14) and (15)) | low | lookalike-letter | missed before | not measured in the first pass; the first report already quotes both code points from this page (finding 31: `残差∆T(p,t)： Δ T p t`; M: 1 × U+2206 and 1 × U+0394 in that row), so it was there then |
| N5 | aps-20260683 | 1 | B009 | k | the keyword line `关键词: 电子束离子阱, 高电荷态离子, 精密光谱, 禁戒跃迁`, and under it one line with `DOI: 10.7498/aps.75.20260683` at the left and `CSTR: 32037.14.aps.75.20260683` at the right | one para block B009 `关键词: 电子束离子阱, 高电荷态离子, 精密光谱, 禁戒跃迁 DOI: 10.7498/aps.75.20260683 CSTR: 32037.14.aps.75.20260683` | low | keywords-joined-to-identifier-line | regression | in the first pass the keywords and the DOI were para blocks of their own (first report, section 3: 7 para blocks on this page, 4 of them front-matter lines = column tag, authors, keywords, DOI; my first-pass notes list `keywords, DOI` under what is right; now 5 para blocks, 3 of them front-matter lines). On aps-829 p1 they are still two blocks (B006, B007) |

5 new findings: 2 regressions (N3, N5) and 3 missed before (N1, N2, N4). One more regression is counted in section 2 as `worse` (finding 24), not here.

What I checked on every page for new defects, and what came of it:

- **Order of blocks**: read against the picture for all 369 blocks the tool lists on the 20 pages (a block that runs over a page break is listed on both pages, so B103 of aps-683, on p9 and p10, is in this number twice). No block is out of place that was in place before; the two pieces that were out of order at page or column breaks and are repaired are findings 14 and 41; still out of place: the CSTR line on aps-829 p1 (finding 60) and the right half of Table 4 on crad p8 (finding 95).
- **Text in no block**: on the three inner pages of crad the running header and the page number are no longer in the blocks (findings 88, 98, 105 gone). I compared the first and the last printed line of each column of these pages with the blocks: nothing but header and page number was removed (crad p15: `102745`, the last line of the left column, is in [12]; the first line of the right column, `[13] Xu Qinfu, …`, starts B207). On the other 17 pages the top and the foot are as the first report describes them: running headers, page numbers and the watermark of cje-717 are out of the blocks on the inner pages, masthead and footer lines are kept on the first pages (findings 3, 19, 20, 46, 47, 65, 66, 85), and no body line, table cell or reference number is missing there. Text of figures that is in no block is as before (findings 36, 40, 50, 77).
- **Text in the wrong block**: new on cje-717 p4 (finding 24 worse, N3) and aps-683 p1 (N5); nowhere else.
- **Headings and outline**: the five outlines printed by the tool were compared with the headings on the pages. The false heading on cje-717 p5 is gone, `3.3.2 重构空间插值算法对比` (cje-717 p12) is a level-3 heading now, no body line or formula row is a heading on any of the 20 pages, and no heading that was a heading block before is missing. Still not a heading: `波长测量不确定度分析` (aps-683 p9, finding 53).
- **Section labels**: every block of the 20 pages is filed under the heading that governs it on the page, with the exceptions already reported (right half of Table 4 under 2.3.3 on crad p8; footer blocks under `1 引 言` on the two aps first pages). The blocks at the top of cje-717 p13 are now filed under 3.3.2.
- **Reference entries**: all 136 entries on the 5 reference pages were read again against their blocks: 136 reference blocks, one per entry, complete and in order. No entry swallowed foreign text: not at the column breaks (cje-001 p13 [12], aps-683 p10 [22] and aps-829 p11 [6] cross the column break and are joined rightly; on crad p15 the break falls between [12] and [13]), not at the page breaks (cje-001 p13 [23], cje-717 p13 [2], aps-829 p11 [38] are joined rightly with their ends on the next page; aps-683 p10 [48] and crad p15 [25] end on the page), and not after the last entry of a list (see the observations on the pages after the lists in section 7).
- **Tables**: cje-001 p10 Table 3 checked row by row: 7 class labels, each on the first of its 4 rows, 28 rows, 168 numbers equal. aps-683 p9 Table 3: 5 rows equal. crad p8 Table 4: 10 rows, 70 value cells equal; structure as before (findings 95, 96, 99). No row lost in any table.
- **Raised marks `^`**: 189 on the 20 pages (M, `caret.py`; cje-001 p2 12, cje-001 p6 74, cje-001 p10 14, cje-001 p13 1, cje-717 p1 10, cje-717 p4 9, cje-717 p5 2, aps-683 p1 17, aps-683 p3 1, aps-683 p9 9, aps-683 p10 1, aps-829 p1 7, aps-829 p2 9, aps-829 p9 6, aps-829 p11 3, crad p1 12, crad p5 2). Outside display formulas and inline math each one was read against the picture: author marks, isotopes, charge states, units (`m^−3`) and powers of ten are right, the author marks on crad p1 are right now (finding 87); wrong as before: 4 dashes (findings 16, 56, 61, 73) and the term symbol on aps-683 p1 (finding 43). Inside the garbled formulas and inline math the marks are part of findings 5, 9, 23, 33, 35, 70, 91; one mark is new there (cje-001 p6, formula (19), `)^j`), and some exponents that were unmarked are marked now (cje-717 p4 `t^2`, cje-717 p5 `r^2`).
- **Greek letters**: code points measured on every page that has Greek letters and compared with the picture: cje-717 p4 open phi U+03C6 ×4; cje-717 p4 stroked phi U+03D5 ×8; cje-717 p5 stroked phi U+03D5 ×2; aps-683 p1 α U+03B1 ×1; aps-829 p2 σ U+03C3 ×7; aps-829 p9 σ U+03C3 ×11; aps-829 p9 Ω U+03A9 ×11; aps-829 p9 φ U+03C6 ×11: all 55 are the letters the page shows, including both forms of phi on cje-717 p4 (finding 25 gone). The other Greek letters I met while comparing the text are the letters the page shows (γ, η, σ in Table 3 of cje-001 p10; Θ on cje-001 p6; ω, γ, π, τ, α on cje-717 p4; λ, Θ on cje-717 p5; μ on aps-683 p1; λ, σ on aps-683 p9; α, ε on crad p5). Two spellings of one symbol on one page: findings 78, N2, N4.
- **Bracket pieces**: no private-use or control code point is left on cje-717 p4 and p5 (findings 26, 37 gone); on cje-001 p6 there are 58 private-use characters and 4 × U+FFFD (N1). No private-use character on the other 17 pages; U+FFFD only on cje-717 p1 (finding 18).
- **First pages** (cje-001 p2, cje-717 p1, aps-683 p1, aps-829 p1, crad p1): title, authors, affiliations, abstract, keywords, identifier lines and footnotes were read again block by block. Changed: aps-683 p1 (CSTR line out of the body paragraph, α right, keywords now joined to the DOI/CSTR line) and crad p1 (author marks). Unchanged: the other three, including the CSTR line inside the paragraph on aps-829 p1.
- **What follows the reference list**: on none of the 20 pages does anything follow the list (all five lists run on to pages outside the set). I looked at those pages for this point; observations in section 7, not counted.

## 4. Counts per page, now

Left number = on the page (P; the pages are the same PDF pages as in the first pass, so these are the numbers of the first report, which I checked again in the pictures), right number = blocks of that type the tool prints for the page now (T, counted by `build_round2.py` in the saved output). `seg` = text segments, as in the first report. A block that runs over from the page before is counted on both pages. **Bold** = the right number differs from the first report (given in brackets).

| paper | page | body paragraphs on the page / para blocks | headings / heading blocks | captions / caption blocks | display formulas / equation blocks | tables / table blocks | reference entries / reference blocks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cje-2026.04.04.001 | 2 | 0 / 8 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| cje-2026.04.04.001 | 6 | 22 seg / 15 | 2 / 2 | 0 / 0 | 14 / 3 | 0 / 2 | 0 / 0 |
| cje-2026.04.04.001 | 10 | 5 / 5 | 0 / 0 | 1 / 1 | 0 / 0 | 1 / 1 | 0 / 0 |
| cje-2026.04.04.001 | 13 | 1 / 1 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 23 / **23** (9) |
| cje-20260717 | 1 | 0 / 8 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| cje-20260717 | 4 | 10 seg / 9 | 3 / 3 | 1 / 1 | 7 / **4** (6) | 0 / **2** (0) | 0 / 0 |
| cje-20260717 | 5 | 10 seg / **11** (10) | 1 / **1** (2) | 1 / 1 | 6 / 3 | 0 / 0 | 0 / 0 |
| cje-20260717 | 13 | 4 / 4 | 2 / 2 | 1 / 1 | 0 / 0 | 0 / 0 | 2 / 2 |
| aps-20260683 | 1 | 1 / **5** (7) | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| aps-20260683 | 3 | 6 / 6 | 2 / 2 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| aps-20260683 | 9 | 11 seg / 13 | 2 / 1 | 1 / 1 | 1 / 0 | 1 / 1 | 0 / 0 |
| aps-20260683 | 10 | 1 / 1 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 48 / **48** (19) |
| aps-20260829 | 1 | 2 / 9 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| aps-20260829 | 2 | 10 seg / 10 | 1 / 1 | 0 / 0 | 2 / 0 | 0 / 0 | 0 / 0 |
| aps-20260829 | 9 | 3 / 4 | 0 / 0 | 2 / 2 | 0 / 0 | 0 / 0 | 0 / 0 |
| aps-20260829 | 11 | 3 / 3 | 2 / 2 | 0 / 0 | 0 / 0 | 0 / 0 | 38 / **38** (11) |
| crad-202660306 | 1 | 0 / 7 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| crad-202660306 | 5 | 12 seg / **6** (8) | 1 / 1 | 1 / 1 | 6 / 0 | 0 / 0 | 0 / 0 |
| crad-202660306 | 8 | 3 / **4** (6) | 2 / 2 | 1 / 1 | 0 / 0 | 1 / 2 | 0 / 0 |
| crad-202660306 | 15 | 2 / **2** (3) | 1 / 1 | 0 / 0 | 0 / 0 | 0 / **0** (1) | 25 / **25** (17) |
| **sum** | 20 pages | – | 23 / 22 (23) | 10 / 10 | 36 / 10 (12) | 3 / 8 (7) | 136 / 136 (58) |

Remarks to the rows:

- cje-001 p2: front page: the 8 para blocks are front-matter lines (masthead, authors, keywords, class number, English title and authors, affiliation tail, corresponding author); abstracts 2 / 2 abstract blocks; footnotes 2 / 3 footnote blocks; nothing changed.
- cje-001 p6: unchanged: the 3 equation blocks hold 5 formulas, the 2 table blocks hold 2, para blocks hold 7.
- cje-001 p10: the first line of one paragraph is still in a figure-text block of p9; the table has its class labels on the first row of each group now.
- cje-001 p13: 23 entries, 23 reference blocks, each entry its own block (first pass: 9 blocks).
- cje-717 p1: front page: the 8 para blocks are front-matter lines, 3 of them masthead or footer; abstracts 2 / 2; footnotes 0 / 1 footnote block (footer line); nothing changed.
- cje-717 p4: the caption block is the English half of the Fig. 1 caption; of the 10 segments 8 are para blocks, 1 is inside the equation block of (3) and 1 inside table block B039; the ninth para block (B043) is a row of formula (8); the 4 equation blocks hold (3), (4), a part of (8) and (9); the 2 table blocks hold (6), (7) and a piece of (8) (first pass: 6 equation blocks, no table block).
- cje-717 p5: 8 of the 10 segments are para blocks (one as 3 blocks, one as 2), 2 lead-in sentences are inside equation blocks; the 3 equation blocks hold 5 formulas; the false heading and the list block of the first pass are gone.
- cje-717 p13: the heading that governs the top of the page (3.3.2, on p12) is a heading block now.
- aps-683 p1: 2 of the 5 para blocks are in the body (the one paragraph B011 and the footer URL B014), 3 are front-matter lines (column tag, authors, keywords with DOI and CSTR); abstract 1 / 1; footnotes 3 / 2 footnote blocks (first pass: 7 para blocks).
- aps-683 p3: 1 figure-text block; nothing changed.
- aps-683 p9: 13 = 11 + the unnumbered heading + one split at the column break; nothing changed.
- aps-683 p10: 48 entries, 48 reference blocks, each entry its own block (first pass: 19 blocks).
- aps-829 p1: 4 of the 9 para blocks are in the body (B009, the two halves of the second paragraph B010 and B011, the footer URL B014), 5 are front-matter lines; abstract 1 / 1; footnotes 2 / 2 footnote blocks; nothing changed.
- aps-829 p2: one para block is a formula piece, one holds two segments; nothing changed but the letter σ.
- aps-829 p9: one para block is a figure tick; figure text: 3 figure-text blocks and 2 list blocks; nothing changed but the Greek letters.
- aps-829 p11: 38 entries, 38 reference blocks, each entry its own block (first pass: 11 blocks).
- crad p1: front page: the 7 para blocks are front-matter lines; abstract 1 / 1 (English); footnotes 3 / 2 footnote blocks; nothing changed but the author marks.
- crad p5: 9 paragraphs by first-line indent; the 6 para blocks hold all 12 segments and the 6 formulas; 1 figure-text block (first pass: 8 para blocks, 2 of them running header and page number).
- crad p8: 4 = 3 + the table note (first pass: 6, with 2 running-header blocks).
- crad p15: 25 entries, 25 reference blocks, each entry its own block; no table block, no header block (first pass: 17 reference blocks, 1 table block, 3 para blocks).

Blocks of the other types on the 20 pages now (T): title 5, abstract 7, list 25, footnote 10, figtext 5; all types together 369.

## 5. Category by severity of what is left

Left = still there + changed + worse + new, with the severity it has now. The last two columns give the first report's total and the difference.

| category | high | medium | low | total | first report | difference |
| --- | --- | --- | --- | --- | --- | --- |
| a reading order | 1 | 0 | 0 | 1 | 3 | -2 |
| b lost or wrongly kept text | 0 | 0 | 8 | 8 | 11 | -3 |
| c headings and sections | 0 | 1 | 5 | 6 | 8 | -2 |
| d paragraph integrity | 1 | 8 | 0 | 9 | 9 | +0 |
| e captions | 0 | 0 | 1 | 1 | 1 | +0 |
| f tables | 2 | 1 | 1 | 4 | 6 | -2 |
| g formulas | 7 | 11 | 0 | 18 | 18 | +0 |
| h text inside figures | 0 | 1 | 4 | 5 | 5 | +0 |
| i footnotes and references | 0 | 0 | 3 | 3 | 7 | -4 |
| j text fidelity | 3 | 1 | 25 | 29 | 32 | -3 |
| k front matter | 0 | 2 | 4 | 6 | 6 | +0 |
| **total** | 14 | 25 | 51 | 90 | 106 | -16 |

First report: 21 high, 31 medium, 54 low = 106. Now: 14 high, 25 medium, 51 low = 90 (83 still there, 1 changed, 1 worse, 5 new).

Left per paper: cje-001 16 (5 high, 4 medium, 7 low; first report 17); cje-717 19 (4 high, 6 medium, 9 low; first report 23); aps-683 17 (0 high, 5 medium, 12 low; first report 19); aps-829 21 (2 high, 4 medium, 15 low; first report 24); crad 17 (3 high, 6 medium, 8 low; first report 23).

Left per page (first report in brackets): cje-001 p2 3 (3); cje-001 p6 8 (6); cje-001 p10 2 (3); cje-001 p13 3 (5); cje-717 p1 3 (3); cje-717 p4 7 (8); cje-717 p5 8 (10); cje-717 p13 1 (2); aps-683 p1 7 (8); aps-683 p3 4 (4); aps-683 p9 6 (6); aps-683 p10 0 (1); aps-829 p1 8 (8); aps-829 p2 6 (7); aps-829 p9 5 (6); aps-829 p11 2 (3); crad p1 3 (4); crad p5 6 (7); crad p8 4 (5); crad p15 4 (7).

## 6. Causes of what is left

A cause name describes what is seen in the output, not how the program works inside (I did not read the code). Count = number of pages on which the cause occurs. Sorted by worst severity, then count.

| cause | pages | count | worst severity | what a note writer who sees only the blocks loses |
| --- | --- | --- | --- | --- |
| formula-garbled | cje-001 p6, cje-717 p4, cje-717 p5, aps-829 p2, crad p5 | 5 | high | The formula cannot be rebuilt from the block text: fraction bars, limits, brackets and indices are flattened or moved, so a note that quotes or explains the formula is wrong or must leave it out. |
| body-text-in-formula-block | cje-001 p6, cje-717 p4 (medium), cje-717 p5 (medium) | 3 | high | Lead-in sentences, and on one page three whole paragraphs, are hidden inside formula blocks, so they are missing from the body text the writer reads. |
| inline-math-scrambled | cje-001 p6, cje-717 p5 [changed], crad p5 | 3 | high | Symbols inside a sentence are moved or lose their brackets, so the sentence defines the wrong quantity or gives an interval without its bounds. |
| formula-as-table | cje-001 p6, cje-717 p4 [worse] | 2 | high | A body sentence and one or two formulas are presented as a table; the writer may report a table that does not exist and misses the sentence in the running text. |
| body-line-in-figure-text | cje-001 p10 | 1 | high | The first line of a paragraph sits in the figure-text block of the page before; the paragraph starts in mid-sentence and its subject is lost. |
| front-matter-line-inside-paragraph | aps-829 p1 | 1 | high | The CSTR identifier is glued into the middle of a body sentence and the paragraph is cut there into two blocks. |
| table-split-at-column-gutter | crad p8 | 1 | high | The right half of the result table is a separate block without row names, three blocks later and under the next heading; its values can be tied to models only by counting rows. |
| formula-in-paragraph | cje-001 p6, cje-717 p4, cje-717 p5, aps-683 p9, aps-829 p2, crad p5 | 6 | medium | The formula has no block and no label of its own, so it cannot be found or cited by number, and the paragraph text is interrupted by formula tokens. |
| page-break-paragraph-not-joined | cje-001 p13, aps-683 p3, aps-829 p2, crad p5, crad p8 | 5 | medium | A sentence or paragraph that crosses a page break is two blocks; a writer who works block by block gets two fragments. |
| formula-split-across-blocks | cje-001 p6, aps-829 p2, cje-717 p4 [new] | 3 | medium | Pieces of one formula sit in two or three blocks (an equation block, a paragraph, a table), so no block holds the whole formula. |
| affiliation-cut-mistyped | cje-001 p2, crad p1 | 2 | medium | Post code and country of an affiliation are a separate block of another type. |
| column-break-paragraph-not-joined | aps-683 p9 | 1 | medium | A sentence that crosses the column break is two blocks. |
| figure-text-as-body-block | aps-829 p9 | 1 | medium | Tick labels and legends of a figure are typed as a paragraph and list items in the body. |
| paragraph-cut-at-formula-line | cje-717 p5 | 1 | medium | One paragraph is cut into two or three blocks in mid-sentence next to a formula. |
| paragraphs-joined-across-formula | crad p5 | 1 | medium | Two or three paragraphs and the formulas between them are one block; the paragraph structure is lost, the words are all there. |
| row-label-own-row | crad p8 | 1 | medium | Each row name stands on a row of its own above its values; a row-wise reader gets names without values. |
| superscript-run-ambiguous | aps-683 p1 | 1 | medium | A term symbol and an electron configuration lose part of their marks; `2P3/2` and `1s^22s^22p^5` can be read wrongly. |
| unnumbered-heading-as-paragraph | aps-683 p9 | 1 | medium | An unnumbered sub-heading is a plain paragraph; the outline misses it, the order of the text is right. |
| subscript-flattened | cje-001 p10, cje-717 p4, cje-717 p5, aps-683 p3, aps-683 p9, aps-829 p1, aps-829 p2, aps-829 p9, aps-829 p11, crad p5 | 10 | low | Indices are printed on the line (`Ecm`, `ri`, `σmax`); readable for someone who knows the notation, but they look like words. |
| letter-spaced-heading | cje-001 p13, aps-683 p1, aps-683 p9, aps-829 p1, crad p15 | 5 | low | Heading text and section name carry blanks between the characters (`参 考 文 献`), so a search by section name fails. |
| masthead-as-paragraph | cje-001 p2, cje-717 p1, aps-683 p1, aps-829 p1, crad p1 | 5 | low | Journal header lines stand as a paragraph before the title; noise the writer must ignore. |
| blank-at-line-break | aps-683 p3, aps-829 p9, aps-829 p11, crad p15 | 4 | low | A blank appears inside a number range or a URL, so the URL as copied does not work. |
| spurious-superscript-mark | cje-001 p13, aps-683 p9, aps-829 p1, aps-829 p2 | 4 | low | A range dash gets a superscript mark (`20^—30 keV`), which can be read as an exponent. |
| footnotes-joined | aps-683 p1, aps-829 p1, crad p1 | 3 | low | Funding note and corresponding-author note are one block. |
| lookalike-letter | aps-829 p9, cje-001 p6 [new], cje-717 p5 [new] | 3 | low | The same symbol is spelled with two code points on one page (Greek Ε for Latin E; µ U+00B5 beside μ U+03BC; ∆ U+2206 beside Δ U+0394); invisible to the eye, but a search finds only part of the places. |
| page-footer-kept | cje-717 p1, aps-683 p1, aps-829 p1 | 3 | low | Footer lines of the first page stand as blocks, on two pages inside section 1. |
| dates-joined-to-affiliation | aps-683 p1, aps-829 p1 | 2 | low | The received and revised dates are appended to the last affiliation. |
| figure-text-not-extracted | cje-717 p5, cje-717 p13 | 2 | low | Nothing printed inside the figure (box texts, axis titles, legend) is in the blocks; the writer knows the figure only from its caption. |
| figure-text-partly-missing | aps-683 p3, aps-829 p9 | 2 | low | Rotated labels and axis titles are absent, so the quantity and unit of the y-axes are not in the blocks. |
| symbol-garbled | cje-717 p1, crad p15 | 2 | low | A mark is replaced by another character (`�`, `•`, ` , `); the corresponding-author mark or an apostrophe in a name is lost. |
| affiliations-joined | cje-001 p2 | 1 | low | Two affiliations, or an affiliation and the corresponding-author line, share one block. |
| bilingual-caption-split-by-page-break | cje-717 p4 | 1 | low | The Chinese and the English half of one caption are two blocks on two pages. |
| hyphen-dropped-at-line-break | crad p15 | 1 | low | Compound words in cited titles lose their hyphen (`Transformerbased`). |
| keywords-joined-to-identifier-line | aps-683 p1 [new] | 1 | low | The keyword line and the DOI/CSTR line are one block, so the last keyword runs into the identifiers. |
| private-use-glyphs | cje-001 p6 [new] | 1 | low | Bracket pieces arrive as private-use code points and a tall bar as U+FFFD; noise inside formula text that shows as empty boxes or `�`. |
| table-emphasis-lost | crad p8 | 1 | low | Bold and underline, which the table note uses for best and second-best results, are not carried. |

36 cause names are left (first report: 46); 7 of them reach high, 11 medium, 18 low.

Groups of causes that belong together as seen from the output (same groups as in the first report; `first report` = number of findings then):

| group | causes left | left | high | medium | low | pages | first report | gone |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Display formulas | formula-garbled, formula-in-paragraph, formula-as-table, body-text-in-formula-block, formula-split-across-blocks, paragraph-cut-at-formula-line, paragraphs-joined-across-formula, private-use-glyphs | 22 | 8 | 13 | 1 | 6 | 23 | 3 |
| Symbols and marks inside running text | inline-math-scrambled, superscript-run-ambiguous, subscript-flattened, spurious-superscript-mark, symbol-garbled, lookalike-letter | 23 | 3 | 1 | 19 | 15 | 26 | 5 |
| Line, column and page breaks | page-break-paragraph-not-joined, column-break-paragraph-not-joined, body-line-in-figure-text, blank-at-line-break, hyphen-dropped-at-line-break, bilingual-caption-split-by-page-break | 13 | 1 | 6 | 6 | 11 | 14 | 1 |
| Headings and sections | unnumbered-heading-as-paragraph, letter-spaced-heading | 6 | 0 | 1 | 5 | 5 | 8 | 2 |
| References | – | 0 | 0 | 0 | 0 | 0 | 5 | 5 |
| Tables | table-split-at-column-gutter, row-label-own-row, table-emphasis-lost | 3 | 1 | 1 | 1 | 1 | 4 | 1 |
| Figure text | figure-text-as-body-block, figure-text-not-extracted, figure-text-partly-missing | 5 | 0 | 1 | 4 | 4 | 5 | 0 |
| Front matter and page furniture | front-matter-line-inside-paragraph, affiliation-cut-mistyped, affiliations-joined, dates-joined-to-affiliation, footnotes-joined, masthead-as-paragraph, page-footer-kept, keywords-joined-to-identifier-line | 18 | 1 | 2 | 15 | 5 | 21 | 4 |

Effect of the change on each cause of the first report (causes with at least one finding that is gone, changed or worse; the other 31 causes are unchanged on every page):

| cause in the first report | findings | gone | changed | worse | still there | pages where it is gone |
| --- | --- | --- | --- | --- | --- | --- |
| reference-entries-joined-and-cut | 4 | 4 | 0 | 0 | 0 | cje-001 p13, aps-683 p10, aps-829 p11, crad p15 |
| greek-letter-as-latin | 3 | 3 | 0 | 0 | 0 | aps-683 p1, aps-829 p2, aps-829 p9 |
| running-header-kept | 3 | 3 | 0 | 0 | 0 | crad p5, crad p8, crad p15 |
| private-use-glyphs | 2 | 2 | 0 | 0 | 0 | cje-717 p4, cje-717 p5 |
| body-line-as-heading | 1 | 1 | 0 | 0 | 0 | cje-717 p5 |
| formula-split-across-blocks | 3 | 1 | 0 | 0 | 2 | cje-717 p5 |
| front-matter-line-inside-paragraph | 2 | 1 | 0 | 0 | 1 | aps-683 p1 |
| heading-joined-into-paragraph | 1 | 1 | 0 | 0 | 0 | cje-717 p13 |
| merged-cell-own-row | 1 | 1 | 0 | 0 | 0 | cje-001 p10 |
| page-break-order-wrong | 1 | 1 | 0 | 0 | 0 | cje-001 p13 |
| phi-variants-swapped | 1 | 1 | 0 | 0 | 0 | cje-717 p4 |
| stray-lines-as-table | 1 | 1 | 0 | 0 | 0 | crad p15 |
| superscript-flattened | 1 | 1 | 0 | 0 | 0 | crad p1 |
| equation-label-missing | 1 | 0 | 0 | 1 | 0 | – |
| inline-math-scrambled | 3 | 0 | 1 | 0 | 2 | – |

Causes of the first report that no longer occur on any of the 20 pages (10): `merged-cell-own-row`, `reference-entries-joined-and-cut`, `page-break-order-wrong`, `phi-variants-swapped`, `body-line-as-heading`, `heading-joined-into-paragraph`, `greek-letter-as-latin`, `superscript-flattened`, `running-header-kept`, `stray-lines-as-table`. `equation-label-missing` no longer occurs either, because the two blocks it named are a table block now (finding 24, worse). `private-use-glyphs` is gone on the two pages where the first report had it (cje-717 p4 and p5) and is reported on another page now (N1, cje-001 p6). New cause name: `keywords-joined-to-identifier-line`.

**The five causes that now do the most damage to a note writer** (my judgement, as in the first report: how much content of the paper becomes wrong or unusable, and whether the writer can notice it):

1. `formula-garbled` — cje-001 p6, cje-717 p4, cje-717 p5, aps-829 p2, crad p5. 31 of the 36 display formulas on the pages cannot be read from the blocks, the same number as in the first pass. Example: aps-829 p2, formula (1): the page has `σ(E_cm) = (A/E_cm) exp(−B_G/√E_cm).`, the blocks have `( ) A σ(Ecm) = exp −^BG √Ecm . (1)` and a separate paragraph block `Ecm`.
2. `inline-math-scrambled` — cje-001 p6, cje-717 p5, crad p5. Definitions of symbols, which a note writer copies first, come out attached to the wrong symbol or without their brackets; nothing marks the sentence as damaged. Example: crad p5, B057: the page has `Δ_i 表示模态 i 的残差调整项, r_i 表示由模态冲突信息学习得到的可靠性权重`, the blocks have `∆i 表示模态i 的残差调整项，表示由模态冲突信息学习得到的可靠性权重， ri 用于动态调节…`, so the reliability weight is said of Δ_i.
3. `table-split-at-column-gutter` — crad p8. 40 of the 70 value cells of the paper's MELD result table have no row name and stand under the next heading. Example: crad p8, Table 4: block B108 is `Joy -F1 | Anger -F1 | Acc-7 | w-F1` / `50.92 | 45.52 | 60.31 | 57.66` … without model names, filed under `2.3.3 对比实验结果分析`.
4. `body-text-in-formula-block` — cje-001 p6, cje-717 p4, cje-717 p5. Sentences, and on one page three whole paragraphs, are hidden inside equation blocks and are missing from the body text the writer reads. Example: cje-001 p6, B070: the page has `范围值存在[C^k_jmin, C^k_jmax]和[C^k_jmin, +∞]两种情况. 对于半无限范围…`, the equation block has `范围值 [ | ] | [ | ] 存在 | C^k | 和 | jmin,+∞ | 两种情况. 对于半无 | jmax | …`.
5. `formula-as-table` — cje-001 p6, cje-717 p4. Four table blocks on two pages hold formulas, three of them together with a body sentence; this cause now reaches a second page, where two formulas that were equation blocks and a sentence that was a paragraph became one table. Example: cje-717 p4, B039 (table): `E t ( ) = E ⋅ e { j [ 2π f t 0 + π γ t^2 + ϕ ( ) t ] } 6(6) r 0 其中E0 为初始振幅。对于瑞利反射散射光，其电场表达式如公式7：` followed by formula (7).

`greek-letter-as-latin`, second in the first report, is gone on all three pages. Next in line now: `body-line-in-figure-text` (cje-001 p10: a paragraph starts in mid-sentence, its first line `由表4 可知，除样本20、22、25 外，本文提出` sits in a figure-text block of p9), `front-matter-line-inside-paragraph` (aps-829 p1), `formula-in-paragraph` (6 pages) and `page-break-paragraph-not-joined` (5 pages).

## 7. What works now, and limits

The same checks as in section 6 of the first report, side by side. Numbers of the first report are recomputed from its data file.

| check | first report | now |
| --- | --- | --- |
| pages without a high finding | 8 of 20 | 12 of 20 |
| pages with low findings only | 1 of 20 | 4 of 20, and 1 clean |
| two-column pages read left column first | 14 of 14 | 14 of 14 |
| pages with a finding of category a (reading order) | 3 | 1 |
| first pages with one right title block | 5 of 5 | 5 of 5 |
| abstract blocks / abstracts | 7 / 7 | 7 / 7 |
| inner pages with running header and page number out of the blocks | 12 of 15 | 15 of 15 |
| headings on the pages that are heading blocks of the right level | 22 of 23 | 22 of 23 |
| heading blocks on the pages / of them not a heading | 23 / 1 | 22 / 0 |
| captions with a caption block and the right label | 10 of 10 | 10 of 10 |
| captions complete in one block | 9 of 10 | 9 of 10 |
| value cells of the 3 real tables equal to the page | 243 of 243 | 243 of 243 |
| table blocks for the 3 tables / of them not a table | 7 / 3 | 8 / 4 |
| reference blocks for the 136 entries | 58 | 136 |
| reference entries that are a block of their own | 17 of 136 | 136 of 136 |
| reference entries without a character defect | 130 of 136 | 130 of 136 |
| reference pages with the entries in the right order | 4 of 5 | 5 of 5 |
| text units crossing a page break that are joined rightly | 15 of 24 | 17 of 24 |
| paragraphs crossing the column break that are one block | 6 of 9 | 7 of 9 |
| display formulas whole inside equation blocks | 16 of 36 (in 12 blocks) | 13 of 36 (in 10 blocks) |
| display formulas inside paragraph blocks | 18 | 18 |
| display formulas inside table blocks | 2 | 4 |
| display formulas spread over blocks of different types | 0 | 1 |
| display formulas that can be read from their block | 5 of 36 | 5 of 36 |
| equation blocks that hold exactly one whole formula and no body text | 7 of 12 (5 with the right label) | 4 of 10 (4 with the right label) |
| figures whose labels are in figure-text blocks apart from the body | 3 of 6 | 3 of 6 |

In words:

- **Pages**: 12 of 20 pages have no high finding now (cje-001 p2, cje-001 p13, cje-717 p1, cje-717 p13, aps-683 p1, aps-683 p3, aps-683 p9, aps-683 p10, aps-829 p9, aps-829 p11, crad p1, crad p15); 4 have low findings only (cje-717 p1, cje-717 p13, aps-829 p11, crad p15); clean: aps-683 p10. Pages that still have a high finding: cje-001 p6, cje-001 p10, cje-717 p4, cje-717 p5, aps-829 p1, aps-829 p2, crad p5, crad p8.
- **Reference lists** are the clearest repair: all 5 reference pages have one block per entry in the right order, the article number `102745` is back in entry [12] of crad p15, and the two entries that were mixed up at a page break (cje-001 p13) are whole. What is left in the entries are the 6 character defects of the first pass (cje-001 p13 [1] spurious `^` before a dash; crad p15 [7] hyphen dropped; crad p15 [17] hyphen dropped; crad p15 [20] hyphen dropped; crad p15 [21] blank inside a page range; crad p15 [25] apostrophe printed as a comma).
- **Greek letters and phi**: every Greek letter I measured is the letter the page shows; the three pages with Latin letters in their place and the page with the two phi forms exchanged are right. The raised affiliation marks of crad p1 are there.
- **Running headers** of crad are out of the blocks on its 3 inner pages, and nothing else went with them; the false table on crad p15 is gone with them.
- **Headings**: the false heading (cje-717 p5) and the heading lost in a paragraph (cje-717 p12, governing p13) are right; every heading block on the 20 pages is a heading. One unnumbered sub-heading is still a paragraph (aps-683 p9); letter-spaced headings still carry blanks (5 pages).
- **Tables**: all value cells equal the page as before; Table 3 of cje-001 p10 now has its class labels on the right rows. Table 4 of crad p8 is unchanged (split in two, row names on rows of their own). Table blocks that are not tables: 4 now (cje-001 p6 B067, cje-001 p6 B073, cje-717 p4 B039, cje-717 p4 B044); in the first pass 3 (two on cje-001 p6, one on crad p15).
- **Joins over a page break**: right now: cje-001 p2→p3 English abstract B016; cje-001 p5→p6 paragraph B060; cje-001 p10→p11 paragraph B121; cje-717 p1→p2 English abstract B014; cje-717 p5→p6 paragraph B065; cje-717 p13→p14 reference [2] B134; aps-683 p3→p4 paragraph B029; aps-683 p9→p10 paragraph B103; aps-829 p2→p3 paragraph B025; aps-829 p8→p9 paragraph B089; aps-829 p9→p10 paragraph B099; aps-829 p10→p11 paragraph B108; crad p1→p2 English abstract B020; crad p7→p8 paragraph B095; crad p14→p15 paragraph B192; cje-001 p13→p14 reference [23] B159 (new); aps-829 p11→p12 reference [38] B150 (new). Not right: cje-001 p9→p10 paragraph B117 (first line in figure-text block B113); cje-001 p12→p13 paragraph B134 / B135; cje-717 p3→p4 caption of Fig. 1 (B030 / B031); aps-683 p2→p3 paragraph B017 / B020; aps-829 p1→p2 paragraph B011 / B015; crad p4→p5 sentence (table block B056 / B057); crad p8→p9 sentence B107 / B109.
- **Joins over the column break**: one block: cje-001 p10 B119; aps-683 p3 B025; aps-829 p2 B020; aps-829 p9 B098; crad p8 B095; crad p8 B107; aps-683 p1 B011 (new). Two blocks: aps-683 p9 B095 / B096; aps-829 p1 B010 / B011 (CSTR line between).
- **Formulas**: this is where the change did not help and in one place hurt. 31 of 36 display formulas are still not readable from their block (readable, as before: cje-717 p5 (13) `Δ T ≈ g ML ( X )`; aps-683 p9 `λ(p) = A + B · p + C · p^2`; crad p5 (6) `fi = Fi +αri∆i`, (7) `ui = Wi fi + bi`, (11) `Li = 1−si`). On cje-717 p4 the number of equation blocks fell from 6 to 4: (6) and (7) are in one table block with a body sentence, (8) is spread over an equation, a paragraph and a table block. Repaired inside formula text: the two phi forms, the private-use bracket pieces on cje-717 p4 and p5 (now `{ [ ] }`), the list block with pieces of (14) on cje-717 p5, and some exponents are marked now (`t^2`, `r^2`, `)^2`).
- **Figure text**: unchanged: 3 of 6 figures have their labels in figure-text blocks (crad p5 Fig. 3; aps-683 p3 Fig. 1, 10 of 11 labels; aps-829 p9 Fig. 6); Fig. 7 on aps-829 p9 still has part of its text typed as body blocks (its Greek letters are right now); Fig. 2 and Fig. 12 of cje-717 have no text in any block.
- **Titles, abstracts, body words**: as in the first pass: 5 of 5 titles, 7 of 7 abstracts complete (3 joined over a page break), and in the body paragraphs I read again I found no wrong, missing or doubled Chinese or English word outside formulas, inline symbols and the breaks listed.

**Pages outside the set: what follows the reference lists** (observations, not counted in any number of this report):

- aps-683 p11 (P: full-page render; T): after the last entry [61] (its own block B165, nothing swallowed) the column tag `INSTRUMENTATION AND MEASUREMENT • COVER ARTICLE` is a para block B166 filed under `参考文献`; the English title is a level-1 heading B167 and stands in the outline (`Development of the high-temperature superconducting electron beam ion trap SL-EBIT and precision spectroscopy of highly charged argon ions`); authors B168 with their marks (`ZHOU Xiaopeng ^1)2) LIU Xin ^3) …`); the fourth affiliation and the line `( Received 13 May 2026; revised manuscript received 17 June 2026 )` are one list block B172; `Abstract` is a level-1 heading B173, so the abstract text B174 (joined over p11-12), the three footnotes (one block B175) and, on p12, `Keywords: …` (B176) and `DOI: … CSTR: …` (B177; p12 read in T only) are filed under a section `Abstract`. The footnote mark `*` that the page prints after the English title is not in B167.
- aps-829 p13 (P: full-page render; T): `DATA PAPERS` is a para block B182 filed under `参考文献`; the English title is a level-1 heading B183 in the outline; authors B184; affiliation and the `( Received … )` line are one para B185; `Abstract` is a level-1 heading B186; abstract B187, keywords B188, `DOI: … CSTR: …` B189 (one printed line), footnotes B190 (two notes, one block). The marks `*` after the English title and `†` after `LU Xinxin` are on the page and not in B183, B184 (`SUN Junjie DENG Chunfeng HAN Zijie LU Xinxin`). The last list entry [69] on p12 is its own block B181 and swallowed nothing. The blocks of the appended information page p14 (B191–B202, e.g. `低能氘氚聚变反应截面实验测量及数据评价孙君杰 邓春凤 韩子杰 鹿心鑫`) are filed under `Abstract` too (T only; I did not read p14 in the picture).
- crad p16–p17 (P: full-page render of p16; T): entries ［26］–［43］ are one block each (B220–B237); [43] ends `…2023: 16051−16069` and swallowed nothing; the 6 author biographies that follow are one para block each (B238–B243), English and Chinese text of one author joined in one block, all filed under `参 考 文 献`; the running header of p16 is in no block; the author photos have no block.
- cje-001 p14 and cje-717 p15 (P: full-page renders; T): the reference list is the end of the paper; the last entries ([28] of cje-001, block B164; [32] of cje-717, block B164) are blocks of their own with nothing after them.

**Limits**

- **No saved first-pass output.** The tool output of the first pass was not kept as files. `gone`, `still there`, `changed` and `worse` compare the new output with the page and with what the first report says the blocks held; a regression is argued from the first report's quotes, block names and block-type counts. A change that left the block types and the passages I quoted alone, in a place where the first pass found nothing, can only be found by reading the page again, which I did, but I cannot show from files that such a place was right before. For N1 the mark `missed before` is the likely case, not a shown one.
- **Same reviewer.** Both passes are mine, so this is not an independent second opinion on the first report: a defect I misjudged then I may misjudge again. I read pictures and output again for every finding and did not copy a verdict from memory; the page-side counts of section 4 are those of the first report.
- **Reading by picture.** The truth side is my reading of rendered page pictures; small indices in formulas and very small figure labels can be misread. Formulas in the P passages are my transcription in a plain notation (`_` index, `^` exponent).
- **Not a character diff.** Text was compared by reading. Code points were listed for every block of the 20 pages this time, but I compared them with the picture only for Greek letters, look-alike symbols, private-use characters and U+FFFD. Consistent substitutes that read the same are not findings: U+2206 for Δ and U+2225 for ‖ on crad p5, U+0387 for the middle dot in the units of Table 3 on cje-001 p10 (14 places), U+02DC for the tilde on cje-001 p6.
- **One cause once per page.** Counts understate repetition, as before; they also understate repair inside a finding that is still there (for example the exponent marks inside the garbled formulas, or the Greek letters inside the figure text that is still typed as body blocks).
- **Severity is a judgement** on the task's scale, applied as in the first report: a foreign line inside a sentence is high; formulas and a body sentence inside a table block are high (as finding 6); a formula spread over blocks is medium (as findings 8, 71); front-matter lines joined in one block are low (as findings 44, 63). Finding 35 stays high although two of its defects are repaired, because the displaced brackets and the lost norm bars are the ones that change what the sentence says.
- **Neighbouring pages** were read only at their top or bottom edge for joins, and in full-page renders at reading size for what follows the reference lists; their defects are not counted. Three of them still change blocks of pages of the set: the body line in a figure-text block of cje-001 p9, the sentence start in a table block on crad p4, the first half of the Fig. 1 caption on cje-717 p3.
- **Not checked.** Bold, italic and underline (except where Table 4 of crad depends on them), the rows and columns of false tables, and the pictures themselves.
- **Process.** The request reached me three times with the instruction to start again if an earlier copy had been cut off; the session also went through context compactions. I kept working notes per page in `crops-Z3/round2-notes.md` and, after each repeat, re-ran the tool on all 72 pages and compared it with the saved output (identical each time) before going on, so that every verdict rests on the material dated 12-01 12:49.
- **Workspace protocol.** As in the first pass and as the task says: no `ws.py` command, nothing read under `docs/`.

