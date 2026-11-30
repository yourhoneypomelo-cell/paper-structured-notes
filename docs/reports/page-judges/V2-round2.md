# V2 round 2: the same 18 pages after the program was changed

Reviewer V2, role worker. I read all 18 pictures again and ran `page_blocks.py <paper> <page> --full` again for all
18 pages. Blocks are matched with the first report by their text, not by number. `ws` was not run; nothing under
`submission/`, `tests/`, `docs/` or `tools/` was read; `V1.md` (another report in the same folder) was not read; the
network was not used. This file is the only file written; `V2.md` is unchanged.

Result: of the 44 findings of the first report 8 are gone, 31 are still there, 3 have changed and 2 are worse.
1 finding is new (missed before). 37 findings are left: 7 high, 15 medium, 15 low. One page is clean (optics 6), as before.

How a statement is known:

- **P**: read in the page picture.
- **T**: printed by `page_blocks.py`.
- **M**: measured with code, on the `page_blocks.py` output (code points, counts, last characters) or on the picture
  (pixel positions, in px of the PNG).

Block numbers below are the numbers of this round. In the cells, `\|` is a literal vertical bar (the cell separator
of a table block) and `[U+FFFD]` stands for one character with that code point.

## 1. The 44 findings of the first report

"sev. 1" is the severity in the first report. "sev. now" is the severity of what is left.

| # | paper | page | cat | finding of the first report | sev. 1 | state now | what the page and the program show now | sev. now |
|---|---|---|---|---|---|---|---|---|
| 1 | novelty | 4 | j | Blank after "−" in the first of three expressions "t =−…" only (B031) | low | still there | T unchanged: "（t =− 22.724, p<0.001）", "（t =−20.611, p<0.001）", "（t =−8.121, p<0.001）". M: on the picture the gap after "−" is 7 px in the second and third expression, as wide as the gap between "t" and "=". | low |
| 2 | novelty | 6 | f | Note line "*均差为组 2 的均值减组 1 的均值。" is the last row of table B041 | low | still there | Unchanged. | low |
| 3 | novelty | 8 | f | Note line "*控制变量为研究领域、发表年份，(…)" is the last row of table B051 | low | still there | Unchanged. | low |
| 4 | novelty | 8 | j | Three replacement characters in that note | low | still there | "(*[U+FFFD]p< 0.05, **[U+FFFD]p< 0.01, ***[U+FFFD]p< 0.001)" (M: 3 × U+FFFD). | low |
| 5 | novelty | 9 | i | 25 reference entries in 9 blocks, every cut inside an entry | medium | still there | B059 to B067 unchanged, e.g. B060 = "342(6157): 468-72. [2] LEE Y-N, WALSH J P, WANG J. … Research Policy,". | medium |
| 6 | novelty | 10 | f | Group names of table B075 stand after the second data row of their group | high | still there | Unchanged: " \| Health Sciences \| 1848 \| 26.11 \| 9.23", then the lone row "影响力组", then " \| Social Sciences \| 1258 \| 17.78 \| 6.28". | high |
| 7 | novelty | 10 | c | 附录, 附录A and 附录B are all level 1 | low | still there | B069, B070, B073: level 1. | low |
| 8 | novelty | 10 | e | Labels "Appendix Table 1" and "Appendix Table 2" for the captions "表1 …" and "表2 …" | low | still there | Unchanged (B071, B074). | low |
| 9 | zhreview | 3 | h (c) | Paper title, author and affiliation are one figtext block; the header prints "title: None" | medium | still there | B015 figtext; header still "title: None". | medium |
| 10 | zhreview | 3 | c | Abstract text typed para | low | still there | B017 para. | low |
| 11 | zhreview | 3 | j | No "。" and no "、" in any block of the page; extra "，" before "（" and "「" | high | still there | M: 0 "。" and 0 "、" in 1,244 characters; "，（" 4 times, "，「" once. B021 still reads "寬廣 涵蓋紫外 可見至近紅外區（約300 至2500 nm） 無論…" where the page has "寬廣，涵蓋紫外、可見至近紅外區（約 300 至 2500 nm）。無論…". | high |
| 12 | zhreview | 3 | j | Units M⁻¹ cm⁻¹ read "M1 cm1" | high | gone | B021: "（10^5 M^−1 cm^−1）" (M: minus is U+2212, each exponent has its caret). The extra "，" before "（" stays under 11. | – |
| 13 | zhreview | 3 | j | η printed as nothing (private-use character) | high | gone | B022: "conversion efficiency， η）" (M: U+03B7). The "，" after "）", where the page has "。", stays under 11. | – |
| 14 | zhreview | 5 | j | No "。" and no "、"; caption and heading lose "、" | high | still there | M: 0 and 0 in 682 characters. "…軌域躍遷， 如圖一(b)所示， 在…" (page: "…軌域躍遷。如圖一(b)所示，在…"); caption "圖一 吸光…"; heading "二 全光譜…". | high |
| 15 | zhreview | 5 | j | Unit M⁻¹cm⁻¹ read "M1cm1" | high | gone | B031 ends "…可達數萬至數十萬M^−1cm^−1". The missing final "。" stays under 14. | – |
| 16 | zhreview | 5 | g | Body sentence "太陽能電池效率可用以下公式描述[4]：" inside the equation block | medium | still there | B033, equation, Eq. (1), still begins with that sentence. | medium |
| 17 | zhreview | 12 | d | List item (d) and the body line after it are one list block | medium | still there | B059: "…提升𝐽𝑆𝐶然而 推－拉型分子設計也存在潛在挑戰：". | medium |
| 18 | zhreview | 12 | j | No "。" and no "、"; "，：", "，；", "，（" | high | still there | M: 0 and 0 in 1,450 characters. "(a) 能階帶來的不穩定，：為了獲得更大紅位移， 往往…過低 進而…穩定性". | high |
| 19 | zhreview | 12 | j | cm⁻² read "cm2" | high | gone | B063: "19.7 mA cm^−2" and "13.6 mA cm^−2". | – |
| 20 | zhreview | 12 | j | "partially charge-" / "separated" joined as "chargeseparated" | low | still there | Unchanged. | low |
| 21 | zhreview | 20 | j | No "。" and no "、" | high | still there | M: 0 and 0 in 2,975 characters. B083: "…[79–81]， 實務上， …扭曲基元，（twisted units） 螺環，（spiro linkages） 氮雜環，（aza-fusion）或…"; caption "圖十一 單紫質…[78]". | high |
| 22 | zhreview | 28 | j | No "。" and no "、" in B111; heading "五 結語" | high | still there | Unchanged. | high |
| 23 | zhreview | 28 | i | Entries [3] and [7] are two reference blocks each | medium | still there | B116 = "2244–2259.", B121 = "2005, 44, 6841–6851.". | medium |
| 24 | zhreview | 28 | j | Page range "652–" / "680." joined as "652– 680." | low | still there | Unchanged (B118). | low |
| 25 | optics | 3 | g | Block with formulas (1) and (2) labelled Eq. (1) only | high | gone | B014 is labelled "Eq. (1)-(2)": both numbers are in the label. The two formulas are still one equation block. | – |
| 26 | optics | 3 | g | Block with formulas (4) to (7) and part of (8) labelled Eq. (7) | high | changed | B018 is labelled "Eq. (4)-(7)", so (4), (5), (6) and (7) are all named. Still wrong: the block ends with the first pieces of formula (8) ("… (7) g N 2 … γ − i ( ω − δ ) … i ω Λ ( ) ω = 2 … ( )"), which the label does not name. | medium |
| 27 | optics | 3 | g | Rest of formula (8) typed list and figtext; no block labelled Eq. (8) | medium | still there | B019 list ("0 … − (8) c …"), B020 figtext; no block of the page is labelled Eq. (8). | medium |
| 28 | optics | 3 | d | Two paragraphs in one para block B017 | medium | still there | "…相位涨落。 A 依据参考文献 [16]中提出的方法，输出探测光的正交振幅噪声为：" is still inside B017. | medium |
| 29 | optics | 3 | j | ω and φ printed as nothing; † and the subscript A misplaced | high | changed | ω and φ are readable (M: U+03C9, U+03C6). Still wrong: "a 是产 † 生算符" († stands inside the word 产生, not on a) and "X 对应经典场的振幅涨落，Xφ对应经典场的相位涨落。 A 依据…" (the subscript A stands after the sentence, so the amplitude quadrature reads "X"). | high |
| 30 | zhcv | 2 | d | List item 4 cut after "…是什么样子”。" | medium | gone | B014 holds the whole item and ends "具有极高的诊断价值。". | – |
| 31 | zhcv | 2 | d | One paragraph cut before "Barrett 和Keat" | medium | still there | B018 ends "…（blooming artifacts）。", B019 starts "Barrett 和Keat [2] …". M: that line starts at x = 74 px (indented first lines: 108 px), the line above is full, line spacing 27 px. | medium |
| 32 | zhcv | 4 | d | Bullet item cut after "…拼接。" | medium | gone | B054 holds the whole item and ends "如血管壁的精确边界。". | – |
| 33 | zhcv | 4 | d | List item 2 cut after its first line | medium | still there | B063 = "2. 推理与修复：网络有效地将钙化区域视为“缺失数据”。"; the two lines after it are para B064. M: they stand at the hanging indent (x = 551 to 552 px), line spacing 26 px, and the first line of the item is full. | medium |
| 34 | mace | 6 | j | S^ν read "Sν" | high | gone | B071: "correlation order ν as S^ν." | – |
| 35 | mace | 6 | c | Run-in titles inside the paragraph text without separator | low | still there | "Learning Curves We study…", "Chemical Elements A significant…". | low |
| 36 | mace | 9 | j | α, β, γ missing in the figure text B090 | low | still there | "=71.0°, =120.0° \| =67.0°, \| =150.0° \| =151.0°, =180.0°" and "[°]". | low |
| 37 | mace | 9 | j | "3-" / "(benzyloxy)…" joined as "3- (benzyloxy)pyridin-2-amine" | low | still there | Unchanged (B091). | low |
| 38 | mace | 16 | g | Second line of a prose sentence typed equation | medium | still there | B222 para "where L ≡(L2, .., LN), … and"; B223 equation, no label, "Mi ∈{mi\| −li ≤mi ≤li}.". | medium |
| 39 | mace | 16 | e | Caption of Algorithm 1 stops after line 2 of 6; lines 3 to 6 were one para block | medium | worse | Caption B226 unchanged. Lines 3 to 6 are now two para blocks, cut in mid-sentence after "for": B227 = line 3 ("of size [Ncoupling,˜ν] × … Ncoupling,˜ν] for", followed by a piece of listing line 7, see 41); B228 = lines 4 to 6 ("a given correlation order ˜ν. …"). M: on the picture the rectangle of B227 (1/2) lies on line 3 only, that of B228 on lines 4 to 6. The outer exponent of "[(lmax + 1)^2]˜ν" still has no caret. | medium |
| 40 | mace | 16 | f (h) | Algorithm listing in three blocks of three types | medium | still there | Line 1 = para B229; lines 2 to 7 = table B230; lines 8 to 10 = figtext B231. | medium |
| 41 | mace | 16 | a | Piece of listing line 7 read after listing line 1 | medium | worse | The piece ("i,l1m1,...,l˜ν−1m˜ν−1 ←[U+FFFD] i,l1m1,...,l˜νm˜ν^Ai,kl˜νm˜ν l˜νm˜ν") is now the second part of B227, a paragraph of the head text. It is read between "…for" and "a given correlation order", before the whole listing, and a prose block now holds a formula piece. First block out of order on the page: B227 (2/2). Listing line 1 (B229) is free of it now. | medium |
| 42 | mace | 16 | j | Tilde printed before its letter | low | still there | B232: "˜cν", "˜ν", "˜c". | low |
| 43 | mace | 17 | f | Table of tensor shapes: equation labelled "Eq. (10)" + para + one-row table | high | changed | The first block is now typed table (B235) and has no equation label; "[(l^max + 1)^2]^ν" has its caret. Still wrong: the table is three blocks (B235 table = header and rows h to B; B236 para = row W; B237 table = row m, no header). The header has four cells ("Tensor \| Shapes \|  \| Equation") against three columns on the page, so in the rows R, C, C^LM and B the equation number stands under the empty header cell. In the rows h and A the shape is cut in two cells ("(l^max \| + 1)^2]"). The index of each tensor is a row of its own ("i,kl2m2 \|  \| 2"). | medium |
| 44 | mace | 17 | j | Accent printed before its letter | low | still there | B243: "ˆEb the predicted energy", "α ∈{ˆx, ˆy, ˆz}". | low |

## 2. New findings

| # | paper | page | block | cat | what the page shows | what the program has | severity | right before or missed before |
|---|---|---|---|---|---|---|---|---|
| N1 | mace | 9 | B090 | j | The tick labels −10 (left panel), −20 and −40 (middle panel) carry a minus sign (M: a bar about 5 px wide before the digits). | The figure text has "10", "20" and "40" without sign: rows "20 \| 10", " … \| 40 \| …" and "10". | low | Missed before: the block text is the same as in round 1. It is of the same kind as finding 36. |

I found nothing that was right before and is wrong now, with one exception that I count under findings 39 and 41 and
not again here: on mace page 16 the head text of Algorithm 1 was one paragraph block (lines 3 to 6) and is now cut
after "for", with the stray piece of listing line 7 inside it.

## 3. Counts

The 44 findings of the first report, split by the severity of the first report (M):

| state now | high | medium | low | total |
|---|---|---|---|---|
| gone | 6 | 2 | 0 | 8 |
| still there | 6 | 11 | 14 | 31 |
| changed | 3 | 0 | 0 | 3 |
| worse | 0 | 2 | 0 | 2 |
| total | 15 | 15 | 14 | 44 |

- Gone: 12, 13, 15, 19, 25, 30, 32, 34.
- Changed: 26 (high, now medium), 29 (high, still high), 43 (high, now medium).
- Worse: 39 and 41 (medium, still medium). Both come from the same change on mace page 16.
- Finding 25 is counted as gone because type and label of the block now match the checklist. If one block per formula
  is required, it is "changed" instead, and the first two rows read gone 7 and changed 4.

New findings: 1 (0 high, 0 medium, 1 low).

Findings left now, by severity now (M): 36 of the first report (7 high, 15 medium, 14 low) + 1 new (low) = 37
(7 high, 15 medium, 15 low). By category: a 1, c 3, d 4, e 2, f 5, g 4, h 1, i 2, j 15.

Per page. The last column names the sentences compared character by character in this round (check j).

| paper | page | first report | left now | sentences compared in this round |
|---|---|---|---|---|
| novelty | 4 | 1 low | 1 low | B029 first sentence, B032 whole: identical. |
| novelty | 6 | 1 low | 1 low | B043 last two sentences, B045 whole: identical. |
| novelty | 8 | 2 low | 2 low | B053 last sentence, B054 "从各组论文…有关，": identical. |
| novelty | 9 | 1 medium | 1 medium | B057 whole, entry [12]: identical. |
| novelty | 10 | 1 high, 2 low | 1 high, 2 low | Entry [26], caption of 表 1: identical. |
| zhreview | 3 | 3 high, 1 medium, 1 low | 1 high, 1 medium, 1 low | B021 whole, B022 clause with η: punctuation differs (11); units and η agree. |
| zhreview | 5 | 2 high, 1 medium | 1 high, 1 medium | B031 first and last sentence: punctuation differs (14); the unit agrees. |
| zhreview | 12 | 2 high, 1 medium, 1 low | 1 high, 1 medium, 1 low | B060 whole, B063 sentence with the two current densities: punctuation differs (18); numbers and units agree. |
| zhreview | 20 | 1 high | 1 high | B083 whole, last three sentences of B082: punctuation differs (21). |
| zhreview | 28 | 1 high, 1 medium, 1 low | 1 high, 1 medium, 1 low | B111 whole: finding 22. Entries [2] and [10]: identical. |
| optics | 3 | 3 high, 2 medium | 1 high, 3 medium | B017 whole: finding 29. Captions B011 and B012: identical. |
| optics | 6 | clean | clean | Last sentence of B030, caption B031: identical. |
| zhcv | 2 | 2 medium | 1 medium | B014 whole, B027 whole: identical. |
| zhcv | 4 | 2 medium | 1 medium | B054 whole, B067 whole: identical. |
| mace | 6 | 1 high, 1 low | 1 low | B071 first sentence, last two sentences of B069: identical. |
| mace | 9 | 2 low | 3 low | B089 whole, B093 whole: identical. |
| mace | 16 | 4 medium, 1 low | 4 medium, 1 low | B218 whole: identical. B228 whole: identical apart from finding 42. |
| mace | 17 | 1 high, 1 low | 1 medium, 1 low | B239 whole, B244 second and third sentence: identical. |

## 4. The seven points to re-check

**(i) zhreview page 3, units and η.** B021 now reads "…葉綠素， 胡蘿蔔素與膽素等高吸收係數，（10^5 M^−1 cm^−1）組成的光捕獲天線…".
Both units read with a real minus sign (U+2212) and a caret: M^−1 and cm^−1. That agrees with the page
(10⁵ M⁻¹ cm⁻¹). η is readable: B022 reads "…光電轉換效率（photo-to-electricity conversion efficiency， η）， 因此， 材料設計…"
(η is U+03B7). What is still wrong in both places is punctuation only: the extra "，" before "（", and "，" where the
page has "。" after "）".

**(ii) optics page 3, the defining sentence.** B017 reads:
"其中k 是波数，z 是电磁场沿z 轴方向传播上的距离，ω是角频率，a 是湮灭算符， a 是产 † 生算符。 X 对应经典场的振幅涨落，Xφ对应经典场的相位涨落。 A 依据参考文献 [16]中提出的方法，输出探测光的正交振幅噪声为："

- Readable now: ω (angular frequency) and φ (in "Xφ", the phase quadrature).
- Still misplaced: † stands inside the word 产生 and not on the second a (page: "a† 是产生算符"), so both operators read
  "a". The subscript A of X_A stands after the following sentence (" A 依据…"), so the amplitude quadrature reads "X"
  and a stray "A" opens the next sentence.
- No symbol is lost any more. The second paragraph ("依据参考文献[16]…") is still in the same block (finding 28).

**(iii) mace page 6.** B071 reads "…chemical elements S and correlation order ν as S^ν. Data-driven…". The six characters
after "correlation order" are " ν as " (blank, U+03BD, blank, a, s, blank); the six after "as S" are "^ν. Da"
(U+005E, U+03BD, full stop, blank, D, a). The page shows S with ν raised: they agree.

**(iv) mace page 17.** The block that holds the table of tensor shapes is B235, type **table** (in round 1: equation,
label "Eq. (10)"). Its first three rows, as printed:

```text
Tensor | Shapes |  | Equation
h(t) | [N_atoms, N_channels, (l^max | + 1)^2] | (8)
i,kl2m2 |  | 2
```

B235 holds the header and the rows h, R, C, A, C^LM, B. The row W is still a para block (B236:
"WzikL,ην [N_channels, N_elements, N_path] (10)") and the row m is a second table block (B237). See finding 43.

**(v) zhcv pages 2 and 4, list items.**

- Page 2, item 4: whole now. B014 ends "具有极高的诊断价值。".
- Page 4, bullet item: whole now. B054 ends "如血管壁的精确边界。".
- Page 4, item 2: still cut after its first line. B063 ends "域视为“缺失数据”。"; the rest of the item is para B064,
  which ends "血管管腔来填补空白。".

**(vi) optics page 3, equation labels.** B014: "Eq. (1)-(2)". B016: "Eq. (3)". B018: "Eq. (4)-(7)". No block is labelled
Eq. (8): formula (8) is in three places, at the end of B018, in B019 (typed list) and in B020 (typed figtext).

**(vii) zhreview, a warning about punctuation.** Nothing. The header line is
"PAPER zhreview | title: None | pages 37 | extractor pymupdf 1.27.2.3 | two-column pages []", and each block prints
number, type, level or label, section and text. No line on any of the five pages says that the punctuation is
unreliable, and the pictures carry no such mark. A reader can only infer it from the text itself: the 37 blocks of the
five pages hold 8,072 characters with 217 "，", no "。" and no "、" (M), and sequences such as "，（" and "，：".

## 5. What I could not check

- **Other pages.** Parts of blocks that lie on pages outside the 18. Example: in the page-19 part of zhreview B082,
  "nearinfrared" of round 1 now reads "near-infrared"; I have no picture of page 19. Whether the changes helped or
  harmed the other pages of these papers is not covered.
- **Round 1 material.** The pictures and block data of round 1 were replaced. "Unchanged" rests on the block text
  quoted in `V2.md` and on the round-1 output kept in this conversation.
- **Small glyphs.** As before: full-width against half-width brackets, commas and colons; blanks between Chinese and
  Latin text; the glyph before "p" in the note of novelty B051; indices in formulas, in the algorithm of mace page 16
  and in the table of mace page 17 (read as present or absent only).
- **Formula text.** Not compared, as instructed. So the private-use bracket pieces left in the optics formulas
  (B016, B018, B019, B020) and the new "^" in mace Eq. (15) ("L = ^λE") are not findings.
- **Intent.** The code and the project documents were not read, so I do not know which remaining behaviours are
  intended, for example the range labels "Eq. (1)-(2)" for one block with two formulas.
