# Review Z1, round 2: what the change of the program did (set Z1, 21 pages of 化工学报)

## 1. Header

**Who.** Z1, independent reviewer (role: worker), second pass over the same 21 pages as in `.tmp/review/judge-zh/Z1.md`. That file is unchanged (same SHA-256 before and after this pass). I changed no project file; I wrote this report and scratch files in `.tmp/review/judge-zh/crops-Z1/` (round 2 in the sub-folder `r2/`). The tables and totals of this report are computed by `crops-Z1/r2/build_round2.py` from `crops-Z1/findings.txt` (the 89 findings of the first report), `crops-Z1/r2/states.txt` (their state now) and the tool output of this round.

**Material.** hgxb-44573 pages 1, 7, 11, 14, 19; hgxb-44578 pages 1, 5, 10, 14; hgxb-44586 pages 1, 4, 5, 9; hgxb-44591 pages 1, 10, 12, 13; hgxb-44595 pages 1, 3, 12, 14. All 21 pages were reviewed again; none was sampled.

**How.** I read all 21 new page pictures (all dated 2026-12-01 12:49), ran `python .tmp/review/judge-zh/page_blocks.py <paper> <page> --full` for all 21 pages and compared every block with the page again. For what the page prints I used the pictures and my own renders of `input/materials/paper.pdf` (PyMuPDF, picture only). I did not use the text layer to decide what a page says. The tool output of all 21 pages was taken at about 12:55 and again at about 14:50 and was the same, line for line; three pages were run once more at 15:02. Blocks were matched with the first report by their text; block numbers in this report are the new ones.

**Marks.** P = read in the page picture, T = printed by the tool, M = measured with code.

**Not read.** Nothing under `submission/`, `tests/`, `docs/`, `tools/`, `bench/`, `public/` or `.tmp/review/judge/`; not `Z2.md`, `Z3.md` or any other report; not the program's code and not the source of `page_blocks.py`. No network. `ws.py` was not run.

**Rules of counting.** As in the first report: one cause once per page; severity scale and categories a to k unchanged. A finding is `gone` when page and blocks now agree on its point; `changed` when a part is repaired or it is different but still wrong (the row says what is still wrong and gives the severity now); `worse` when the note writer loses more than before. No finding is `worse`.

**Result.** `of 89 findings: 19 gone, 65 still there, 5 changed, 0 worse; 2 new; left: 8 high, 28 medium, 36 low on 20 of 21 pages; clean pages: hgxb-44586 p9`

Of the 10 high findings of the first report 2 are gone, of the 44 medium ones 17, of the 35 low ones 0. 5 pages still have a high finding (44573 p14, 44578 p5, 44586 p4, 44595 p3, 44595 p12; first pass: 7). 6 pages have low findings only (44573 p11, 44573 p19, 44578 p10, 44578 p14, 44586 p5, 44591 p13; first pass: 2).

What the change did on these pages, in short: reference lists are right now (85 of 85 entries one block, first pass 61); raised runs (unit exponents, ion charges, author marks) carry "^" in the body text; the missed sub-section heading is a heading and the blocks under it have their section; brace and bracket pieces are no longer accented letters. It did not touch the table of hgxb-44573 p14, the structure of formulas, items printed across both columns, figure text, footnotes and subscripts. One thing is new and wrong: cell separators inside the block of Eq. (20) on hgxb-44578 p5.

## 2. The 89 findings of the first report

| # | paper | page | cat | finding of the first report (short) | sev. 1 | state now | what the page and the program show now | sev. now | cause |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | hgxb-44573 | 1 | b | Header word "CIESC Journal" is the first paragraph of the paper. | low | still there | T: B001 para "CIESC Journal" (the URL of the header is in no block). | low | masthead-kept |
| 2 | hgxb-44573 | 1 | k | The Chinese affiliation, one paragraph of two lines, is two para blocks. | medium | still there | T: B005 "…^3 湖北工业大学理学院，" and B006 "湖北 武汉 430068）". | medium | affiliation-split |
| 3 | hgxb-44573 | 1 | i | Five footnote items (通信作者, 第一作者, 基金项目, 引用本文, Citation) are one footnote block. | medium | still there | T: B015 "…基金项目：国家自然科学基金项目（52103339）引用本文：张晨阳, 顾春鹏, 韩长存. …". | medium | footnotes-joined |
| 4 | hgxb-44573 | 1 | j | Raised affiliation marks after the author names were plain digits ("张晨阳 1"). | low | changed | T: the author lines are right now: B004 "张晨阳^1，顾春鹏^2，韩长存^3", B011 "ZHANG Chenyang^1, GU Chunpeng^2, HAN Changcun^3". Still wrong: the English affiliation B012 "( 1 College of Chemical Engineering, …; 2 College of New Energy and Materials, …; 3 College of Science, …" has plain digits where the page has raised ¹ ² ³ (the Chinese affiliation B005 has "^1"). | low | author-superscript-flattened |
| 5 | hgxb-44573 | 1 | j | Subscripts are plain characters ("In2S3"). | low | still there | T: B007 and B013 "In2S3", "ZnIn2S4". | low | subscript-flattened |
| 6 | hgxb-44573 | 7 | c | Heading "2.3 硫化锌(ZnS)" was a list block; the paragraphs under it carried only the chapter. | high | gone | T: B052 heading level 2 "2.3 硫化锌（ZnS）"; B053–B056 are filed under it, B050 and the caption B051 under "2.2 硫化铟（In2S3）". The outline now has 2.1 to 2.5. | - | heading-as-list |
| 7 | hgxb-44573 | 7 | j | Exponents and ion charge plain ("mmol·h -1", "H +"). | medium | gone | T: B054 "19.2 mmol·h^-1", B056 "6401.06 μmol·g^-1·h^-1", "将H^+还原产生H2"; all 4 marks are raised runs on the page (P). | - | exponent-unmarked |
| 8 | hgxb-44573 | 7 | j | "ZnIn₂S₄/CNTs/ZnS" came out as "ZnIn2S 4/^CNTs/ZnS". | medium | still there | T: B055 "ZnIn2S 4/^CNTs/ZnS", unchanged: the page has no raised run here (P: "4/" is printed low at the start of the line), so this "^" marks nothing that is raised. | medium | script-marks-inconsistent |
| 9 | hgxb-44573 | 7 | j | Subscripts are plain characters ("P-In2S3", "Na2S"). | low | still there | T: B051 "P-In2S3", B056 "Na2S和Na2SO3", "H2". | low | subscript-flattened |
| 10 | hgxb-44573 | 11 | j | Exponents plain ("62.4 m 2·g -1"). | medium | gone | T: B076 "62.4 m^2·g^-1", "1395 μmol·g^-1·h^-1", B078 "59.3 mmol·g^-1·h^-1", "72.8 mmol·g^-1·h^-1"; the 12 marks of B076 and B078 are raised runs on the page (P). | - | exponent-unmarked |
| 11 | hgxb-44573 | 11 | j | Subscripts are plain characters ("ZnS(en)0.5"). | low | still there | T: B076, B077 "ZnS(en)0.5", "Cd0.5Zn0.5S(en)x". | low | subscript-flattened |
| 12 | hgxb-44573 | 14 | f | Table 1: every printed line is a table row (32 rows for 1 header row and 22 data rows); wrapped lines stand in the wrong column. | high | still there | T: B092 is the same, row by row: header in 7 rows (" \|  \|  \| 相对" / "催化" / …), " \|  \|  \| 化", " \| 中空CdS（{101}晶面） \|  \| 子迁移距离 \|  \| 可见光 \|  \|  \| [31]". | high | table-cell-lines-as-rows |
| 13 | hgxb-44573 | 14 | f | Table 1: the label of a row group is a cell of one middle row; 5 of 22 rows stand before the label of their group. | high | still there | T: unchanged: "CdS \|  \|  \| 移" (on the wrap row after the 2nd CdS system), "In2S3 \| CoSx@Vs-In2S3 \| …" (2nd row of its group), "ZnIn2S4 \| M-ZIS-S（硫空位修饰） \| …" (3rd row). No label moved, no row lost: all 22 data rows are there. | high | table-rowspan-label-on-middle-row |
| 14 | hgxb-44573 | 14 | j | Column head "mmol·g⁻¹·h⁻¹" without marks. | medium | still there | T: B092 "析氢速率/" and one row below "mmol·g-1·h-1": the marks that the body text now has were not added in the table. | medium | exponent-unmarked |
| 15 | hgxb-44573 | 14 | j | Subscripts are plain characters ("Ni@NiSx-CdS"). | low | still there | T: B092 "Ni@NiSx-CdS", "CoSx@Vs-In2S3", "Na2S". | low | subscript-flattened |
| 16 | hgxb-44573 | 19 | a | Reference [14] had the first lines of page 20 (tail of [17], all of [18]) in its middle. | high | gone | T: B133 "[14] … CIESC Journal, 2025, 76(6): 2983- 2994. [万方]" is whole; B136 (runs over pages 19-20) is "[17] Mansour S, … from ethanol: the effect of BiVO4 and Pt on the photocatalytic efficiency[J]. New Journal of Chemistry, 2021, 45(9): 4481-4495. [LinkOut]"; [18] is B137 on page 20 (T; P: own render of page 20). | - | wrong-cross-page-join |
| 17 | hgxb-44573 | 19 | i | 17 entries were 18 blocks; from [4] on a block began with the tail of the entry before. | medium | gone | T: 17 reference blocks B120–B136, each begins with its number and holds the whole entry, also [5] (three pieces around the column break) and the four entries with a Chinese and an English version. | - | reference-entry-cut |
| 18 | hgxb-44573 | 19 | j | Line-end hyphen lost or blank kept ("Celement", "2667- 2682"). | low | still there | T: B133 "by Celement modified", "2983- 2994."; B124 "44(5): 2667- 2682.". | low | linebreak-join |
| 19 | hgxb-44573 | 19 | j | Ion charges plain ("H +吸附", "Cl -/SO4 2-"). | medium | gone | T: B115 "降低H^+吸附能垒", B117 "Cl^-/SO4^2-"; raised on the page (P). | - | exponent-unmarked |
| 20 | hgxb-44573 | 19 | j | Subscripts are plain characters ("g-C3N4/γ-Al2O3/TiO2"). | low | still there | T: B120 "g-C3N4/γ-Al2O3/TiO2", B135 "ZnO/UiO-66-NH2@ZnIn2S4". | low | subscript-flattened |
| 21 | hgxb-44578 | 1 | b | Header word "CIESC Journal" is the first paragraph of the paper. | low | still there | T: B001 para "CIESC Journal". | low | masthead-kept |
| 22 | hgxb-44578 | 1 | i | Five footnote items are one footnote block. | medium | still there | T: B014 "…基金项目：国家重点研发计划(2021YFB4001701) 引用本文：宁文婧, 陈黎, 陶文铨. …". | medium | footnotes-joined |
| 23 | hgxb-44578 | 1 | j | Blank inside the DOI at the line break. | low | still there | T: B014 "DOI: 10.11949/0438- 1157.20251287". | low | linebreak-join |
| 24 | hgxb-44578 | 5 | g | Eq. (21), printed across both columns, is three pieces in three places, none an equation block. | high | still there | T: B068 para "JDP = ∑ kmax ( α1JSOC (k) + … + α5Jbat,loss (k)" (read before Eq. (19), Eq. (20) and its lead-in B072); "k = 1" at the head of B069; B073 para ") (21)". | high | fullwidth-item-cut-by-columns |
| 25 | hgxb-44578 | 5 | d | The end of a paragraph ("状态变量") is inside the block of Eq. (19). | high | still there | T: B067 para ends "而SOC 作为"; B069 equation "k = 1 状态变量 { u = { Pfc } (19) x = { SOC }". | high | body-text-in-formula-block |
| 26 | hgxb-44578 | 5 | g | Eq. (20), a fraction with a root, was an equation block without label plus a para block, in one row without bar and root. | high | changed | T: now one equation block with the right label, B071 "Eq. (20)": "SOC(k + 1) = SOC(k) - (  \|  \|  \| ) (20) Ubat - \| U \| 2 \| bat ^- 4Rbat^Pbat (k) dt 3600 ⋅Qbat ⋅2Rbat". Still wrong: no fraction bar and no root sign; numerator and denominator in one row, now both after the number and outside the parentheses, which are empty; "^" before "- 4Rbat" and before "Pbat", where the page has nothing raised; the exponent of U² has no mark. (The "\|" are counted as new finding N1.) | high | fraction-flattened |
| 27 | hgxb-44578 | 5 | g | The tall brace of Eq. (19) came out as the letters ì ï í î. | medium | gone | T: B069 "… { u = { Pfc } (19) x = { SOC }": one "{" before the first line. (The number still stands between the two lines; the foreign words in this block are finding 25.) | - | brace-glyph-garbled |
| 28 | hgxb-44578 | 5 | j | Subscripts are plain characters ("Pfc", "Ubat"). | low | still there | T: B067 "Pfc", B068 "JDP", "α1JSOC", B071 "Ubat", "Qbat". | low | subscript-flattened |
| 29 | hgxb-44578 | 10 | j | Subscripts in the column heads of Table 6 are plain. | low | still there | T: B125 "Pfc平均值/W", "mH2/g", "Pbat标准差/W"; the 36 cells are otherwise as printed. | low | subscript-flattened |
| 30 | hgxb-44578 | 14 | i | The last line of [10] and of [15] was a block of its own. | medium | gone | T: 15 reference blocks B145–B159 for 15 entries; B154 "[10] … Renewable Energy, 2024, 227: 120538.", B159 "[15] … Energy, 2024, 304: 131769.". | - | reference-entry-cut |
| 31 | hgxb-44578 | 14 | j | Line-end hyphen lost ("multistack", "learningbased"). | low | still there | T: B148 "for a multistack fuel cell", B159 "Deep reinforcement learningbased"; also "2021, 25 (6)" in B147 and "2018, 43 (6)" in B157, where the page has "25" / "(6)" over a line break. | low | linebreak-join |
| 32 | hgxb-44586 | 1 | b | Header word "CIESC Journal" is the first paragraph of the paper. | low | still there | T: B001 para "CIESC Journal". | low | masthead-kept |
| 33 | hgxb-44586 | 1 | k | The English affiliation, two lines, is two para blocks. | medium | still there | T: B011 "(Northwest Electric Power Design Institute … Shaanxi Province" and B012 "710075)". | medium | affiliation-split |
| 34 | hgxb-44586 | 1 | i | Five footnote items are one footnote block. | medium | still there | T: B016 "…基金项目：陕西省重点研发计划项目（2024CY-GJHX-28）引用本文：马小琴, 赵晓辉, …". | medium | footnotes-joined |
| 35 | hgxb-44586 | 1 | j | Exponent plain ("177.2 mS cm -1") in both abstracts. | medium | gone | T: B006 and B013 "177.2 mS cm^-1". | - | exponent-unmarked |
| 36 | hgxb-44586 | 1 | j | Blank inside the DOI at the line break. | low | still there | T: B016 "DOI: 10.11949/ 0438-1157.20251392". | low | linebreak-join |
| 37 | hgxb-44586 | 4 | g | Eq. (2) and Eq. (3) are one equation block. | medium | still there | T: B040, label "Eq. (2)-(3)". | medium | formulas-joined |
| 38 | hgxb-44586 | 4 | g | Eq. (2) and (3): fractions in one row. | high | still there | T: B040 "WU = ^Mwet - Mdry Mdry × 100% (2) SR = ^lwet - ldry × 100% (3) ldry", unchanged; the two "^" stand before numerators, which are not raised runs. | high | fraction-flattened |
| 39 | hgxb-44586 | 4 | j | Exponent plain ("220 m 2 g −1"). | medium | gone | T: B043 "220 m^2 g^−1". | - | exponent-unmarked |
| 40 | hgxb-44586 | 4 | j | Subscripts are plain characters ("Mdry", "N2"). | low | still there | T: B039 "Mdry和ldry", B043 "N2", B045 "CH2基团". | low | subscript-flattened |
| 41 | hgxb-44586 | 5 | j | Blank kept after a line-end hyphen ("5- 7nm"). | low | still there | T: B050 "5- 7nm". | low | linebreak-join |
| 42 | hgxb-44586 | 5 | j | Subscript plain ("N2吸附"). | low | still there | T: B048 "N2吸附/解吸等温线". | low | subscript-flattened |
| 43 | hgxb-44586 | 9 | i | The last line of [2], [5] and [7] was a block of its own. | medium | gone | T: 9 reference blocks B072–B080 for 9 entries; B073 "[2] … 2025, 97: 160-213.", B076 "[5] … 2025, 337: 119900.", B078 "[7] … 2024, 18(47): 32694-32704.". | - | reference-entry-cut |
| 44 | hgxb-44586 | 9 | i | Reference [6] was a table block. | medium | gone | T: B077 reference "[6] Wang Z Y, Sun G, Lewis N H C, et al. Water-mediated ion transport in an anion exchange membrane[J]. Nature Communications, 2025, 16: 1099."; the page has no table block. | - | reference-as-table |
| 45 | hgxb-44586 | 9 | j | Exponents plain ("mS cm -1", "mW cm -2", "A cm -2"). | medium | gone | T: B069 "177.2 mS cm^-1", "751 mW cm^-2", "2.0 A cm^-2". | - | exponent-unmarked |
| 46 | hgxb-44591 | 1 | b | Header word "CIESC Journal" is the first paragraph of the paper. | low | still there | T: B001 para "CIESC Journal". | low | masthead-kept |
| 47 | hgxb-44591 | 1 | i | The two citation footnotes (引用本文, Citation) are one block. | medium | still there | T: B014 "…化工学报, DOI: 10.11949/0438- 1157.20250566 Citation：WEI Jiyuan, …". | medium | footnotes-joined |
| 48 | hgxb-44591 | 1 | i | The citation footnotes are typed para. | low | still there | T: B014 para (the dates line above them is B013 footnote). | low | footnote-as-para |
| 49 | hgxb-44591 | 1 | j | Blank inside the DOI at the line break. | low | still there | T: B014 "DOI: 10.11949/0438- 1157.20250566". | low | linebreak-join |
| 50 | hgxb-44591 | 1 | j | Raised affiliation marks after the author names were plain digits ("魏纪元 1，2"). | low | changed | T: the author lines are right now: B004 "魏纪元^1，2，李盛平^2，…", B010 "WEI Jiyuan^1,2, LI Shengping^2, …". Still wrong: the English affiliation B011 "( 1 School of Automotive Engineering, …; 2 School of Energy and Power Engineering, …" has plain digits (the Chinese affiliation B005 has "^1"). | low | author-superscript-flattened |
| 51 | hgxb-44591 | 10 | d | One paragraph is two para blocks with the blocks of Figure 9 and Figure 10(a) between them. | medium | still there | T: B153 "上文提到的进气辅助加热在实际应用时需要" and B159 "增加额外的辅助设备对气体进行加热，…"; B154–B158 between. | medium | paragraph-cut-by-float |
| 52 | hgxb-44591 | 10 | a | Figure 10 lies across both columns; its two panels are read with their columns. | medium | still there | T: text of panel (a) (B157, B158) before the right-column paragraphs B159–B161, text of panel (b) (B162–B164) after them. | medium | fullwidth-item-cut-by-columns |
| 53 | hgxb-44591 | 10 | h | Tick values and legend of the plot of Figure 10(a) are a table block. | medium | still there | T: B157 table: "(a)" / "0.6 \|  \|  \|  \| 283 K" / … / "0 \| 20 \| 40 \| 60 \| 80 \| 100". | medium | figure-text-as-table |
| 54 | hgxb-44591 | 10 | h | Axis title "时间(s)" and panel mark "(b)" are para blocks. | medium | still there | T: B155, B158, B164 "时间(s)"; B162 "(b)". | medium | figure-text-as-body |
| 55 | hgxb-44591 | 10 | h | Rotated axis titles "温度(K)", "电压(V)" are in no block. | low | still there | P: no rectangle on them; T: not in B154, B157 or B163. | low | rotated-axis-label-lost |
| 56 | hgxb-44591 | 10 | j | "V^c_mass = V^in_mass": the mark is on c only. | medium | still there | T: B160 "(V ^c mass=V in mass)", the same in B161, B166, B167: "in" is raised on the page and has no mark. | medium | script-marks-inconsistent |
| 57 | hgxb-44591 | 10 | j | Exponent plain ("A/cm 2"). | medium | gone | T: B161 "I=0.2 A/cm^2", B166 "I= 0.4 A/cm^2". | - | exponent-unmarked |
| 58 | hgxb-44591 | 10 | j | Subscripts are plain characters ("Tin", "Vc=Vin"). | low | still there | T: B160 "Vc=Vin", B161 "Tc=283 K". | low | subscript-flattened |
| 59 | hgxb-44591 | 12 | a | The blocks of Figure 14 come after the heading "3 结论" and the first conclusion paragraph, in section "3 结论". | medium | still there | T: B195 heading "3 结论", B196, then B197 figtext, B198 "时间(s)", B199 caption Figure 14, all with section "3 结论"; P: the figure stands at the top of the right column, above the heading. | medium | float-read-after-next-heading |
| 60 | hgxb-44591 | 12 | h | Text of the plots of Figure 12(a) and Figure 13 is two table blocks. | medium | still there | T: B184 table "100" / "283 K \| 0.15" / "75" / …; B192 table "20" / "10" / … / "0 \| 20 \| 40 \| 60 \| 80 \| 100 \| 120 \| 140 \| 160"; Figure 12(b) is figtext (B187). | medium | figure-text-as-table |
| 61 | hgxb-44591 | 12 | h | Panel marks, axis titles and a note of the figures are para and list blocks. | medium | still there | T: B183 "(a)", B186 "(b)", B185, B188, B193, B198 "时间(s)" (para); B191 list "0.4 电流密度影响". | medium | figure-text-as-body |
| 62 | hgxb-44591 | 12 | h | Rotated axis titles ("冰含量(%)", "电压 (V)", …) are in no block. | low | still there | P: no rectangle on them; T: in no block. | low | rotated-axis-label-lost |
| 63 | hgxb-44591 | 13 | i | [1] was cut between its Chinese and English version; the last line of [3] and of [15] was a block of its own. | medium | gone | T: 26 reference blocks B204–B229 for 26 entries; B204 "[1] 陈琪, 许骏龙. … 827-830. Chen Q, Xu J L. …", B206 "[3] … 2021, 46(62): 31788-31797.", B218 "[15] … 2008, 155(7): B743.". | - | reference-entry-cut |
| 64 | hgxb-44591 | 13 | j | Line-end hyphen lost ("nonhomogeneity", "selfheating", "Comanagement"). | low | still there | T: B205 "nonhomogeneity", B211 "selfheating", B216 "Comanagement", B224 "deadended". | low | linebreak-join |
| 65 | hgxb-44595 | 1 | b | Header word "CIESC Journal" is the first paragraph of the paper. | low | still there | T: B001 para "CIESC Journal". | low | masthead-kept |
| 66 | hgxb-44595 | 1 | k | The English abstract is cut at the page end and not marked as running over. | medium | still there | T: B012 abstract ends "…superior overall performance. To further", no mark; its rest is B017 on page 2, typed para (T). | medium | abstract-cut-at-page-break |
| 67 | hgxb-44595 | 1 | i | The footnote items are one footnote block. | medium | still there | T: B014 "…基金项目：国家自然科学基金项目(52406195)；引用本文：邢刚, 杨涵, …". | medium | footnotes-joined |
| 68 | hgxb-44595 | 1 | i | The DOI of the 引用本文 item is a block of its own. | medium | still there | T: B014 ends "化工学报, DOI:"; B015 "10.11949/0438-1157.20251480". | medium | footnote-cut |
| 69 | hgxb-44595 | 1 | i | Two footnote lines are typed para. | low | still there | T: B015 and B016 ("Citation：XING Gang, …") are para. | low | footnote-as-para |
| 70 | hgxb-44595 | 1 | j | Raised affiliation marks after the author names were plain digits ("邢刚 1"). | low | changed | T: the author lines are right now: B004 "邢刚^1，杨涵^2，王天堃^1，…", B010 "XING Gang^1, YANG Han^2, …". Still wrong: the English affiliation B011 "( 1 GD Power Development Co.,Ltd., …; 2 School of Power and Energy, …; 3 National Institute …" has plain digits (the Chinese affiliation B005 has "^1"). | low | author-superscript-flattened |
| 71 | hgxb-44595 | 1 | j | Subscript plain ("S-CO2"). | low | still there | T: B003, B006, B012 "S-CO2". | low | subscript-flattened |
| 72 | hgxb-44595 | 3 | g | Eq. (1) and the momentum equation: fractions in one row. | high | still there | T: B032 "∂( ρbui ) = 0 (1) ∂xi"; B034 "∂( ρbuiuj ) [ ∂xj = - ∂P ∂xi + ∂ ∂xj ( μ + μt )( ∂ui ∂xj + ∂uj ∂xi ) - ^2 3 ( μ +": no fraction bars, "^2 3" for 2/3; the bracket stands before "∂xj =", on the page it opens after ∂/∂x_j. | high | fraction-flattened |
| 73 | hgxb-44595 | 3 | g | The tall bracket of the momentum equation came out as the letters é, êêê, ë. | medium | gone | T: B034 has one "[" and no accented letters (M: the block is 5 characters shorter than in the first pass). Where the "[" stands in the row belongs to finding 72. | - | brace-glyph-garbled |
| 74 | hgxb-44595 | 3 | g | The momentum equation, broken by the page end, was an equation block without label on page 3 and a para block on page 4. | medium | changed | T: the half on page 4 is now an equation block with the label "Eq. (2)": B035 "] μt ) ∂uk ∂xk + ρbgi (2)". Still wrong: the formula is two blocks, and B034 on page 3 has no label and no mark that it runs over. | medium | formula-cut-at-page-break |
| 75 | hgxb-44595 | 3 | j | Exponent plain ("8360 kg/m 3"). | medium | gone | T: B026 "8360 kg/m^3". | - | exponent-unmarked |
| 76 | hgxb-44595 | 3 | j | Subscripts are plain characters ("S-CO2", "cp"). | low | still there | T: B025, B030 "S-CO2", B026 "比热容cp". | low | subscript-flattened |
| 77 | hgxb-44595 | 12 | g | Eq. (21), (22), (23): numerators, denominators and sum limits in one row. | high | still there | T: B147 "max (yj ) - yij xij = max (yj ) - min (yj ) (21)"; B149 "… xij (22) Pij = ∑i = 1^m xij" (the upper limit m now has a mark, right on the page); B151 "… lnm∑ m ej = - ^1 Pij·lnPij (23) i = 1 …" ("^" before the numerator 1). | high | fraction-flattened |
| 78 | hgxb-44595 | 12 | d | The lines "步骤2：…" and "步骤3：…" open the equation blocks. | medium | still there | T: B149 "步骤2：计算数据xij的比值 xij (22) …", B151 "步骤3：计算各指标的信息熵和信息效用值 lnm∑ m …". | medium | body-text-in-formula-block |
| 79 | hgxb-44595 | 12 | g | Eq. (23) and Eq. (24) are one equation block. | medium | still there | T: B151, label "Eq. (23)-(24)". | medium | formulas-joined |
| 80 | hgxb-44595 | 12 | d | Two one-line paragraphs are one para block. | medium | still there | T: B146 "步骤1：数据标准化。标准化处理如下：". | medium | paragraphs-joined |
| 81 | hgxb-44595 | 12 | d | One paragraph is two para blocks with a list block between them. | medium | still there | T: B152 "…Z 型PCHE 的综合性能", B153 list "(a) Nu (b) f", B154 "达到最优。". | medium | paragraph-cut-by-float |
| 82 | hgxb-44595 | 12 | a | The sub-captions of Figure 13, one line across both columns, are two list blocks in two sections. | medium | still there | T: B153 list "(a) Nu (b) f" (section 4.4), B159 list "(c) PEC" (section 5.1). | medium | fullwidth-item-cut-by-columns |
| 83 | hgxb-44595 | 12 | j | Subscripts are plain characters ("yij", "A1B1C1"). | low | still there | T: B148 "yij", "xij", B152 "A1B1C1". | low | subscript-flattened |
| 84 | hgxb-44595 | 14 | d | The 24 entries of the symbol list on this page are two para blocks of running text. | medium | still there | T: B182 "…gi ——重力加速度分量，m/s^2 h，hc，hh ——分别为对流传热系数…" (10 entries), B183 (14 entries). | medium | symbol-list-as-paragraph |
| 85 | hgxb-44595 | 14 | c | "符 号 说 明" is a level-3 heading under "6.2 展望". | low | still there | T: B182 and B183 have the section "符 号 说 明 L3"; the outline has "B180 L3 p13 符 号 说 明". | low | back-matter-heading-level |
| 86 | hgxb-44595 | 14 | i | The last line of [8] was a block of its own. | medium | gone | T: 18 reference blocks B185–B202 for 18 entries; B192 "[8] … Applied Thermal Engineering, 2024, 247: 123015.". | - | reference-entry-cut |
| 87 | hgxb-44595 | 14 | j | Exponents plain ("m/s 2", "W/m 2", "kg/m 3"). | medium | gone | T: B182 "m/s^2", B183 "W/m^2", "m^2", "kg/m^3". | - | exponent-unmarked |
| 88 | hgxb-44595 | 14 | j | Blank kept at line breaks ("m/ s", "3979- 3994."). | low | still there | T: B183 "m/ s", B185 "3979- 3994.", B186 "1092- 1105.". | low | linebreak-join |
| 89 | hgxb-44595 | 14 | j | Subscripts are plain characters ("fc", "Kij"). | low | still there | T: B182 "fc", "Kij", B183 "Pin", "Twc". | low | subscript-flattened |

State by page:

| paper | page | findings in the first report | gone | still there | changed | worse | new | left: high | left: medium | left: low | left: all |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hgxb-44573 | 1 | 5 | 0 | 4 | 1 | 0 | 0 | 0 | 2 | 3 | 5 |
| hgxb-44573 | 7 | 4 | 2 | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| hgxb-44573 | 11 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| hgxb-44573 | 14 | 4 | 0 | 4 | 0 | 0 | 0 | 2 | 1 | 1 | 4 |
| hgxb-44573 | 19 | 5 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 2 |
| hgxb-44578 | 1 | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 1 | 2 | 3 |
| hgxb-44578 | 5 | 5 | 1 | 3 | 1 | 0 | 1 | 3 | 1 | 1 | 5 |
| hgxb-44578 | 10 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| hgxb-44578 | 14 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| hgxb-44586 | 1 | 5 | 1 | 4 | 0 | 0 | 0 | 0 | 2 | 2 | 4 |
| hgxb-44586 | 4 | 4 | 1 | 3 | 0 | 0 | 0 | 1 | 1 | 1 | 3 |
| hgxb-44586 | 5 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 2 | 2 |
| hgxb-44586 | 9 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| hgxb-44591 | 1 | 5 | 0 | 4 | 1 | 0 | 0 | 0 | 1 | 4 | 5 |
| hgxb-44591 | 10 | 8 | 1 | 7 | 0 | 0 | 0 | 0 | 5 | 2 | 7 |
| hgxb-44591 | 12 | 4 | 0 | 4 | 0 | 0 | 0 | 0 | 3 | 1 | 4 |
| hgxb-44591 | 13 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| hgxb-44595 | 1 | 7 | 0 | 6 | 1 | 0 | 0 | 0 | 3 | 4 | 7 |
| hgxb-44595 | 3 | 5 | 2 | 2 | 1 | 0 | 1 | 1 | 1 | 2 | 4 |
| hgxb-44595 | 12 | 7 | 0 | 7 | 0 | 0 | 0 | 1 | 5 | 1 | 7 |
| hgxb-44595 | 14 | 6 | 2 | 4 | 0 | 0 | 0 | 0 | 1 | 3 | 4 |
| all | 21 pages | 89 | 19 | 65 | 5 | 0 | 2 | 8 | 28 | 36 | 72 |

State by cause of the first report:

| cause | findings in the first report | gone | still there | changed | worse |
| --- | --- | --- | --- | --- | --- |
| reference-entry-cut | 5 | 5 | 0 | 0 | 0 |
| brace-glyph-garbled | 2 | 2 | 0 | 0 | 0 |
| heading-as-list | 1 | 1 | 0 | 0 | 0 |
| reference-as-table | 1 | 1 | 0 | 0 | 0 |
| wrong-cross-page-join | 1 | 1 | 0 | 0 | 0 |
| exponent-unmarked | 10 | 9 | 1 | 0 | 0 |
| subscript-flattened | 14 | 0 | 14 | 0 | 0 |
| linebreak-join | 8 | 0 | 8 | 0 | 0 |
| footnotes-joined | 5 | 0 | 5 | 0 | 0 |
| masthead-kept | 5 | 0 | 5 | 0 | 0 |
| fraction-flattened | 4 | 0 | 3 | 1 | 0 |
| author-superscript-flattened | 3 | 0 | 0 | 3 | 0 |
| fullwidth-item-cut-by-columns | 3 | 0 | 3 | 0 | 0 |
| affiliation-split | 2 | 0 | 2 | 0 | 0 |
| body-text-in-formula-block | 2 | 0 | 2 | 0 | 0 |
| figure-text-as-body | 2 | 0 | 2 | 0 | 0 |
| figure-text-as-table | 2 | 0 | 2 | 0 | 0 |
| footnote-as-para | 2 | 0 | 2 | 0 | 0 |
| formulas-joined | 2 | 0 | 2 | 0 | 0 |
| paragraph-cut-by-float | 2 | 0 | 2 | 0 | 0 |
| rotated-axis-label-lost | 2 | 0 | 2 | 0 | 0 |
| script-marks-inconsistent | 2 | 0 | 2 | 0 | 0 |
| abstract-cut-at-page-break | 1 | 0 | 1 | 0 | 0 |
| back-matter-heading-level | 1 | 0 | 1 | 0 | 0 |
| float-read-after-next-heading | 1 | 0 | 1 | 0 | 0 |
| footnote-cut | 1 | 0 | 1 | 0 | 0 |
| formula-cut-at-page-break | 1 | 0 | 0 | 1 | 0 |
| paragraphs-joined | 1 | 0 | 1 | 0 | 0 |
| symbol-list-as-paragraph | 1 | 0 | 1 | 0 | 0 |
| table-cell-lines-as-rows | 1 | 0 | 1 | 0 | 0 |
| table-rowspan-label-on-middle-row | 1 | 0 | 1 | 0 | 0 |

## 3. New findings

`regression` = it was right in the first pass; `missed before` = it was the same in the first pass and I did not report it.

| # | paper | page | block(s) | cat | what the page shows (P) | what the program has (T) | severity | cause | kind | how I know |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N1 | hgxb-44578 | 5 | B071 | g | Eq. (20) has no vertical bar: SOC(k+1) = SOC(k) − [ (U_bat − √(U_bat² − 4·R_bat·P_bat(k))) · dt ] / [ 3600 · Q_bat · 2R_bat ]  (20). | B071 equation "SOC(k + 1) = SOC(k) - (  \|  \|  \| ) (20) Ubat - \| U \| 2 \| bat ^- 4Rbat^Pbat (k) dt 3600 ⋅Qbat ⋅2Rbat": six "\|" inside the formula, three of them between the now empty parentheses and three around "U" and "2", where they read like bars of an absolute value. | medium | cell-separators-in-formula | regression | The first report quotes both pieces of this formula in full (finding 26: "SOC(k + 1) = SOC(k) - (" and "Ubat - U 2 bat ^- 4Rbat^Pbat (k) dt ) (20) 3600 ⋅Qbat ⋅2Rbat"); neither has a "\|". M: the listing of the first pass gives 23 + 60 = 83 characters for the two pieces, the block now has 99. |
| N2 | hgxb-44595 | 3 | B026 | j | "…417 J/(kg·" / "K) 和 21 W/(m·K)": the unit J/(kg·K) is broken at the line end. | B026 "417 J/(kg· K) 和21 W/(m·K)": a blank inside the unit. | low | linebreak-join | missed before | The same text stood in the first pass: the first report quotes "8360 kg/m 3、417 J/(kg· K)" in finding 75 and counts only the exponent. M: B026 has 424 characters in both passes. |

What I checked for new faults on every page, and what came of it:

- **Order of blocks.** The same as in the first pass on 20 pages; on hgxb-44573 p19 it is right now (the lines of page 20 are no longer inside reference [14]). No block changed its place for the worse.
- **Text in no block or in the wrong block.** Nothing new. M: I compared the length of every block with the listing of the first pass (block number, type, length and first 46 characters of each of the 303 blocks): all blocks that sections 2 and 3 do not name have the same length as before. The 21 pages had 54748 characters in blocks and have 54561 now; the difference comes from the reference blocks (the lines of page 20 are no longer inside B132, pieces are joined), the letters of brace pieces that are gone and the new separators in Eq. (20).
- **Headings and outline.** On the 21 pages 19 of 19 printed headings are heading blocks now. No body line and no formula row is a heading on these pages, and every entry of the five outlines reads like a heading. New in the outlines: 2.1 to 2.5 of hgxb-44573, and 1.3.2 and 1.3.3 of hgxb-44591 (with 1.3.1 now without the body sentence); see section 8 for the pages outside the set.
- **Sections.** Every block is filed under the heading that is in force where it is printed, except the blocks of Figure 14 on hgxb-44591 p12 (finding 59, unchanged). On hgxb-44573 p7 and p11 the blocks now carry "2.2", "2.3" and "2.5" instead of the chapter.
- **Reference entries.** One block per entry on all five reference pages; no entry holds text of another entry or of anything else, also at the column breaks ([5] of hgxb-44573, [7] of hgxb-44578, [2] of hgxb-44586) and at the page breaks ([17] of hgxb-44573, [9] of hgxb-44586, [26] of hgxb-44591).
- **Tables.** Table 1 of hgxb-44573 p14 is the same as before, row by row: no group label moved, none is on the right row now, no row is lost. Table 6 of hgxb-44578 p10 is still right in all 36 cells.
- **Raised marks.** M: the blocks of the 21 pages hold 106 "^". 8 of them are in lines printed on a neighbouring page (blocks that run over a page break: B079 and B090 of hgxb-44573, the first one of B115 of hgxb-44573, B151 of hgxb-44591) and were not judged. Of the other 98, 91 are raised runs on the page and stand before the right run (P). 7 are not: "^CNTs" (hgxb-44573 p7, finding 8) and 6 in flattened formulas, before numerators or under a root ("^- 4Rbat^Pbat", "^Mwet", "^lwet", "^2 3", "^1"; findings 26, 38, 72, 77). All 7 were there in the first pass. Raised runs that still have no mark: "in" of "V in mass" (finding 56), the unit in the head of Table 1 (finding 14), the digits before the English affiliations (findings 4, 50, 70), the exponent of U² in Eq. (20) (finding 26). Citation marks such as "[38]" are raised on the page and plain in the blocks, as in the first pass (not counted then or now).
- **Greek letters and symbols.** μ, λ, γ, α, Δ, σ, ρ, ∂, ∑, ≤, ×, ⋅, °, ℃ and − in the blocks are the characters of the page on all pages where they occur (P against T, every occurrence listed with code). The letters ì ï í î é ê ë that stood for brace pieces are gone; the accented letters of names ("Jiménez", "Fernández-García", "Lü") are kept.
- **First pages.** Title, authors, affiliations, both abstracts, keywords, DOI line and footnotes are as in the first pass, block for block, except the "^" in the author lines of hgxb-44573, hgxb-44591 and hgxb-44595.
- **After the reference list.** In these five papers nothing is printed after the last reference entry (section 8).

## 4. Counts per page, now

Left of the slash: what the page shows, counted in the picture (P; the same numbers as in the first report). Right of the slash: blocks of that type in the tool output of this round (M).

| paper | page | body paragraphs on the page / para blocks | headings / heading blocks | captions / caption blocks | display formulas / equation blocks | tables / table blocks | reference entries / reference blocks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hgxb-44573 | 1 | 0 / 10 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| hgxb-44573 | 7 | 5 / 5 | 1 / 1 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| hgxb-44573 | 11 | 4 / 4 | 0 / 0 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| hgxb-44573 | 14 | 0 / 1 | 0 / 0 | 1 / 1 | 0 / 0 | 1 / 1 | 0 / 0 |
| hgxb-44573 | 19 | 4 / 4 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 17 / 17 |
| hgxb-44578 | 1 | 0 / 9 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| hgxb-44578 | 5 | 5 / 7 | 2 / 2 | 2 / 2 | 3 / 2 | 0 / 0 | 0 / 0 |
| hgxb-44578 | 10 | 2 / 2 | 0 / 0 | 2 / 2 | 0 / 0 | 1 / 1 | 0 / 0 |
| hgxb-44578 | 14 | 0 / 0 | 1 / 1 | 1 / 1 | 0 / 0 | 0 / 0 | 15 / 15 |
| hgxb-44586 | 1 | 0 / 11 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| hgxb-44586 | 4 | 4 / 4 | 3 / 3 | 1 / 1 | 2 / 1 | 0 / 0 | 0 / 0 |
| hgxb-44586 | 5 | 2 / 2 | 0 / 0 | 2 / 2 | 0 / 0 | 0 / 0 | 0 / 0 |
| hgxb-44586 | 9 | 1 / 1 | 1 / 1 | 1 / 1 | 0 / 0 | 0 / 0 | 9 / 9 |
| hgxb-44591 | 1 | 0 / 10 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| hgxb-44591 | 10 | 6 / 11 | 1 / 1 | 2 / 2 | 0 / 0 | 0 / 1 | 0 / 0 |
| hgxb-44591 | 12 | 4 / 10 | 1 / 1 | 3 / 3 | 0 / 0 | 0 / 2 | 0 / 0 |
| hgxb-44591 | 13 | 2 / 2 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 26 / 26 |
| hgxb-44595 | 1 | 0 / 11 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| hgxb-44595 | 3 | 8 / 8 | 3 / 3 | 1 / 1 | 2 / 2 | 0 / 0 | 0 / 0 |
| hgxb-44595 | 12 | 12 / 10 | 3 / 3 | 1 / 1 | 4 / 3 | 0 / 0 | 0 / 0 |
| hgxb-44595 | 14 | 0 / 2 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 18 / 18 |
| all | 21 pages | 59 / 124 | 19 / 19 | 19 / 19 | 11 / 8 | 2 / 5 | 85 / 85 |
| all, first pass | 21 pages | 59 / 125 | 19 / 18 | 19 / 19 | 11 / 8 | 2 / 6 | 85 / 94 |

Notes to the table:

- 44573 p1: first page: the 10 para blocks are front-matter items.
- 44573 p14: the para block is B090, which runs over pages 13-15 and has no line on this page.
- 44573 p19: 17 of 17 entries are one whole block (first pass: 3 of 17).
- 44578 p1: first page: the 9 para blocks are front-matter items.
- 44578 p5: 2 of the 7 para blocks are pieces of Eq. (21) (B068, B073); Eq. (20) is one equation block now (first pass: 8 para blocks, 3 of them formula pieces).
- 44578 p14: 15 of 15 entries are one whole block (first pass: 13 of 15).
- 44586 p1: first page: the 11 para blocks are front-matter items.
- 44586 p9: 9 of 9 entries are one whole block; no table block (first pass: 5 of 9, and [6] a table block).
- 44591 p1: first page: the 10 para blocks are front-matter items (one of them the citation footnotes).
- 44591 p10: 4 of the 11 para blocks are figure text, 2 are the halves of one paragraph; the table block is figure text; 2 figtext blocks.
- 44591 p12: 6 of the 10 para blocks are figure text; 1 list block and both table blocks are figure text; 3 figtext blocks.
- 44591 p13: 26 of 26 entries are one whole block (first pass: 23 of 26).
- 44595 p1: first page: the 11 para blocks are front-matter items (2 of them footnote lines).
- 44595 p3: the 2nd formula is the first half of Eq. (2), which ends on page 4.
- 44595 p12: 2 list blocks hold the sub-captions of Figure 13.
- 44595 p14: the 2 para blocks hold the 24 entries of the symbol list; 18 of 18 entries are one whole block (first pass: 17 of 18).
- Two blocks are on two of my pages and are counted on both: B047 of hgxb-44586 (pages 4 and 5) and B201 of hgxb-44591 (pages 12 and 13).
- Blocks of other types on the 21 pages (M): abstract 10, figtext 5, footnote 9, list 3, title 5. All blocks listed for the 21 pages: 292 (first pass: 303; abstract 10, figtext 5, footnote 9, list 4, title 5).

## 5. Category by severity of what is left

Still there (65), changed (5), worse (0) and new (2): 72 findings.

| category | high | medium | low | all | first report: all |
| --- | --- | --- | --- | --- | --- |
| a reading order | 0 | 3 | 0 | 3 | 4 |
| b lost or wrongly kept text | 0 | 0 | 5 | 5 | 5 |
| c headings and sections | 0 | 0 | 1 | 1 | 2 |
| d paragraph integrity | 1 | 5 | 0 | 6 | 6 |
| e captions | 0 | 0 | 0 | 0 | 0 |
| f tables | 2 | 0 | 0 | 2 | 2 |
| g formulas | 5 | 4 | 0 | 9 | 10 |
| h text inside figures | 0 | 4 | 2 | 6 | 6 |
| i footnotes and references | 0 | 6 | 2 | 8 | 14 |
| j text fidelity | 0 | 3 | 26 | 29 | 37 |
| k front matter of first page | 0 | 3 | 0 | 3 | 3 |
| all | 8 | 28 | 36 | 72 | 89 |

## 6. Causes of what is left

| cause | pages | count | worst severity | of these: still there / changed / new | what a note writer who sees only the blocks loses now |
| --- | --- | --- | --- | --- | --- |
| fraction-flattened | 44578 p5, 44586 p4, 44595 p3, 44595 p12 | 4 | high | 3 / 1 / 0 | Numerator, denominator, sum limits and the content of a root still arrive as one row of symbols, with "^" before numerators that are not raised: 8 of the 11 display formulas on these pages cannot be restated from their block. |
| fullwidth-item-cut-by-columns | 44578 p5, 44591 p10, 44595 p12 | 3 | high (1 high, 2 medium) | 3 / 0 / 0 | An item printed across both columns (a formula, a figure with two panels, a line of sub-captions) is cut at the column gutter and each half is read with its column; the formula is never seen whole. |
| body-text-in-formula-block | 44578 p5, 44595 p12 | 2 | high (1 high, 1 medium) | 2 / 0 / 0 | Words of a sentence, or a whole lead-in line, sit inside an equation block: the paragraph before the formula stops in mid-sentence, or a step of a procedure is missing from the prose. |
| table-cell-lines-as-rows | 44573 p14 | 1 | high | 1 / 0 / 0 | Wrapped lines of a cell are rows of their own and their text stands under another column head; header names and second halves of cells cannot be matched to column and row. |
| table-rowspan-label-on-middle-row | 44573 p14 | 1 | high | 1 / 0 / 0 | The group of a table row is not stated: the label of a row group is a cell of one middle row, so 5 of 22 rows stand before the label of their own group. |
| footnotes-joined | 44573 p1, 44578 p1, 44586 p1, 44591 p1, 44595 p1 | 5 | medium | 5 / 0 / 0 | Corresponding author, first author, funding and the two citation lines are one run of text without a separator; each item has to be cut out by its keyword. |
| figure-text-as-table | 44591 p10, 44591 p12 | 2 | medium | 2 / 0 / 0 | Tick values and legend entries of a plot arrive as a table block, which a writer may report as tabulated data (3 of the 5 table blocks on these pages are figure text). |
| figure-text-as-body | 44591 p10, 44591 p12 | 2 | medium | 2 / 0 / 0 | Axis titles and panel marks of a plot ("时间(s)", "(b)") stand as paragraphs or list items among the body text. |
| script-marks-inconsistent | 44573 p7, 44591 p10 | 2 | medium | 2 / 0 / 0 | A "^" on a run that is not raised ("ZnIn2S 4/^CNTs"), or on one of two raised runs only ("V ^c mass=V in mass"): now that "^" is the general mark of a raised run, a wrong one is believed. |
| paragraph-cut-by-float | 44591 p10, 44595 p12 | 2 | medium | 2 / 0 / 0 | A sentence is cut into two blocks with figure blocks between them; read in block order the first half has no end. |
| formulas-joined | 44586 p4, 44595 p12 | 2 | medium | 2 / 0 / 0 | Two numbered formulas are one block with a range label, so a formula cannot be picked by its own number. |
| affiliation-split | 44573 p1, 44586 p1 | 2 | medium | 2 / 0 / 0 | The end of an affiliation (province, city, post code) is a paragraph of its own. |
| cell-separators-in-formula | 44578 p5 | 1 | medium | 0 / 0 / 1 | Six "\|" that the page does not have stand inside a formula; around "U" and "2" they read like bars of an absolute value. |
| exponent-unmarked | 44573 p14 | 1 | medium | 1 / 0 / 0 | Only one place is left: the unit in the head of Table 1 reads "mmol·g-1·h-1", while the same unit in the body text is now "mmol·g^-1·h^-1". |
| float-read-after-next-heading | 44591 p12 | 1 | medium | 1 / 0 / 0 | A figure of section 2.4 is filed under "3 结论", between the lead-in sentence of the conclusions and conclusion (1). |
| abstract-cut-at-page-break | 44595 p1 | 1 | medium | 1 / 0 / 0 | The English abstract stops in mid-sentence; its rest is an ordinary paragraph on the next page. |
| footnote-cut | 44595 p1 | 1 | medium | 1 / 0 / 0 | The DOI of the citation footnote is separated from the item that it ends. |
| formula-cut-at-page-break | 44595 p3 | 1 | medium | 0 / 1 / 0 | A formula that the print breaks at the page end is two equation blocks; the first half has no number and no mark that it goes on. |
| paragraphs-joined | 44595 p12 | 1 | medium | 1 / 0 / 0 | Two one-line paragraphs are one block; no word is lost. |
| symbol-list-as-paragraph | 44595 p14 | 1 | medium | 1 / 0 / 0 | The symbol list is running text: where one entry ends and the next symbol begins is marked by a blank only ("m/s^2 h，hc，hh"). |
| subscript-flattened | 44573 p1, 44573 p7, 44573 p11, 44573 p14, 44573 p19, 44578 p5, 44578 p10, 44586 p4, 44586 p5, 44591 p10, 44595 p1, 44595 p3, 44595 p12, 44595 p14 | 14 | low | 14 / 0 / 0 | Subscripts are plain characters ("In2S3", "Pfc", "xij"): readable for chemical formulas, ambiguous for indexed variables. Raised runs now have a mark, lowered runs have none. |
| linebreak-join | 44573 p19, 44578 p1, 44578 p14, 44586 p1, 44586 p5, 44591 p1, 44591 p13, 44595 p14, 44595 p3 | 9 | low | 8 / 0 / 1 | A word, number or unit broken at a line end keeps a blank or loses its hyphen ("0438- 1157", "learningbased", "J/(kg· K)"); DOIs and page ranges need repair before they are reused. |
| masthead-kept | 44573 p1, 44578 p1, 44586 p1, 44591 p1, 44595 p1 | 5 | low | 5 / 0 / 0 | The words "CIESC Journal" from the page header are the first paragraph of every paper. |
| author-superscript-flattened | 44573 p1, 44591 p1, 44595 p1 | 3 | low | 0 / 3 / 0 | The marks ¹ ² ³ in front of the English affiliations are plain digits ("( 1 College …"), while the author lines and the Chinese affiliation now have "^". |
| footnote-as-para | 44591 p1, 44595 p1 | 2 | low | 2 / 0 / 0 | Lines below the footnote rule are typed as paragraphs of the front matter. |
| rotated-axis-label-lost | 44591 p10, 44591 p12 | 2 | low | 2 / 0 / 0 | The vertical axis titles of vector plots ("电压(V)") are in no block, so the figure text has values without their quantity. |
| back-matter-heading-level | 44595 p14 | 1 | low | 1 / 0 / 0 | The symbol list is a level-3 child of "6.2 展望" and not a section of its own. |

27 causes, 72 findings. Causes of the first report that no longer occur on these pages: heading-as-list (1), wrong-cross-page-join (1), reference-entry-cut (5), brace-glyph-garbled (2), reference-as-table (1).

## 7. What works now, and limits

The same checks as in section 6 of the first report, with the numbers of both passes:

| check | first pass | now |
| --- | --- | --- |
| Running header and page number in no block | 21 of 21 pages (the word "CIESC Journal" kept on the 5 first pages) | 21 of 21 pages (the same exception) |
| No printed text missing from the blocks (rotated axis titles of vector figures and text inside bitmap figures excepted) | 21 of 21 pages | 21 of 21 pages |
| Paragraphs, headings and reference entries in the printed reading order | 19 of 21 pages | 20 of 21 pages (not hgxb-44578 p5: pieces of Eq. (21)); figure blocks out of place on 3 further pages, as before |
| Printed headings that are heading blocks with the level their number shows | 18 of 19 | 19 of 19 |
| Printed captions that are caption blocks with the right label and both languages | 19 of 19 | 19 of 19 |
| Printed body paragraphs that are one para block with the whole text | 52 of 59 | 52 of 59 (the same 7 are wrong: findings 25, 51, 78, 80, 81) |
| Blocks marked as running over a page break that read right on my page | 21 of 23 (1 wrong, 1 without a line on my page) | 22 of 23 (0 wrong, 1 without a line on my page) |
| Printed tables that are right cell by cell | 1 of 2 | 1 of 2 |
| Table blocks that are tables of the page | 2 of 6 (3 figure text, 1 a reference entry) | 2 of 5 (3 figure text) |
| Printed reference entries that are one reference block with the whole entry | 61 of 85 | 85 of 85 |
| Entries with a Chinese and an English version that keep both in one block | 12 of 17 | 17 of 17 |
| Display formulas whose number is in the block text next to the formula | 10 of 10 printed numbers | 10 of 10 |
| Display formulas that are one equation block of their own (right label, no other text in the block) | 2 of 11 (Eq. (1) of hgxb-44595 p3, Eq. (21) of hgxb-44595 p12) | 3 of 11 (also Eq. (20) of hgxb-44578 p5) |
| Display formulas that can be read as printed from their block | 0 of 11 (8 with a flattened fraction or root) | 0 of 11 (the same 8) |
| Brace or bracket pieces printed as accented letters | on 2 pages | on 0 pages |
| Pages where unit exponents or ion charges are plain text without a mark | 10 | 1 (hgxb-44573 p14: the head of Table 1) |
| First pages with all printed items present and in the printed order | 5 of 5 | 5 of 5 |
| English abstract one block, whole or marked as running over | 4 of 5 | 4 of 5 |
| First pages whose author lines (Chinese and English) mark the raised affiliation digits | 0 of the 3 that have such digits | 3 of 3 |
| Bitmap figures that leak no text into blocks (M: 14 images on 10 pages, 0 text-layer characters inside) | 14 of 14 | 14 of 14 |
| Oddities of the print kept as printed ("顾问基团", "；；", "«…»", "Zhao H Let al.", "SCO2/molten salt", "−20 ° C") | all | all |

Limits:

- I have no copy of the full tool output of the first pass and the pictures of the first pass no longer exist. Whether something is a regression was decided from the quotes in the first report and from the listing that my scratch script printed in the first pass (number, type, length and first 46 characters of every block). A change inside a block that kept its length and its first 46 characters, other than a "^" in place of a blank, would not show in that listing; I found none when comparing the blocks with the page.
- As in the first pass, long paragraphs were compared by reading the rendered page against the tool output, not character by character with code. Numbers, units, formula symbols, table cells, every "^", every Greek letter and all reference entries were checked item by item.
- Text painted inside the 14 bitmap figures is not in the text layer and was not judged.
- A join over a page break could be checked only on the side that is in my set, except where I rendered the neighbouring page myself (section 8). The 8 "^" in lines printed on neighbouring pages were not judged.
- Blanks that the join of two lines leaves after a dash or between Chinese and Latin text ("表现突出—— 燃料电池" on hgxb-44586 p9, "A =1 mm" on hgxb-44595 p12) were not counted in either pass; I counted a blank or a lost hyphen only where it breaks a word, a number, a unit or a DOI. A reviewer who counts every such blank has one low finding on hgxb-44586 p9, and that page is not clean for him.
- Plain subscripts are counted as low on every page where they occur (14 pages), as in the first pass; none of them changed.
- I did not look for the reason of any fault in the program.

## 8. Side observations outside the 21 pages (not counted)

Made to see where blocks of my pages go on, what follows the reference lists and what the new entries of the outlines are. P means that I rendered that page myself; these pages have no annotated picture.

- **End of the reference lists** (P and T): hgxb-44573 p20 and p21 ([17] to [70]), hgxb-44578 p15 ([16] to [35]), hgxb-44586 p10 ([9] to [33]), hgxb-44591 p14 ([26] to [41]), hgxb-44595 p15 ([19] to [34]). Every entry is one reference block and the last block of each paper is its last entry. Nothing is printed after the lists (no English title, abstract or author notes at the end of these papers), so no entry could take such text.
- **hgxb-44573, new headings** (P and T; p10 seen in the first pass): "2.1 硫化镉（CdS）" (p3), "2.2 硫化铟（In2S3）" (p4), "2.4 硫铟锌（ZnIn2S4）" (p8), "2.5 硫锌镉（CdZnS）" (p10) are level-2 headings now and are printed as bold headings. "1 实验材料和方法" (p2) is a heading in print as well.
- **hgxb-44573 p3** (P and T): "增强 H⁺吸附" is "增强H + 吸附" in B034: a charge without a mark is left on a page outside the set.
- **hgxb-44573 p4 and p10** (P and T): the last line of a caption is still para blocks: B038 "NCPP" and B039 "[30]" after the caption of Figure 2 (print: "…loaded with PANI and" / "NCPP" with a raised "[30]"); B071 "图" and B072 "[47]" between the two caption blocks of Figure 11 (the first report named the second case).
- **hgxb-44591, new headings** (P and T for p4 and p5, T for p6): "1.3.1 物质传输模型" and "1.3.2 电化学模型" are printed as run-in headings, with a body sentence on the same line. Both are heading blocks without that sentence now (B043 and B044 para; B062 and B063 para), and "1.3.3 热力学模型" (p6) is in the outline. In the first pass B043 held the body sentence and 1.3.2 and 1.3.3 were not in the outline.
- **hgxb-44591 p4** (P and T): Eq. (4), printed across both columns, is cut: equation block B038 stands inside list item (4) (B037 list "…且由于毛细作", B038, B039 para "用，液态水优先在多孔介质内部留存或结冰，…"), and its number is in a table block (B052). The same cause as findings 24, 52 and 82. On p5 further formula pieces are table blocks (B075, B081, B084, B088).
- **hgxb-44595 p2** (T): B017, the rest of the English abstract, is still a para block (finding 66).
- **hgxb-44595 p4** (T): B035 "] μt ) ∂uk ∂xk + ρbgi (2)" is an equation block with the label Eq. (2) now (finding 74). Eq. (3) is B037 "∂( ρbuicpT ) [ ) ∂(cpT ) ] ∂xi = ∂ ∂xi ( ^μ Pr ^+ μt Prt ∂xi (3)": still flattened, the brackets no longer letters.

