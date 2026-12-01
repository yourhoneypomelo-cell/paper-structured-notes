# Z2, second pass: what the change of the program did (20 pages, set Z2)

## 1. Header

**Who.** Reviewer Z2, independent, role worker. Second pass over the same 20 pages of the same 5 papers, after the program was changed. The tool header still names the extractor as `pymupdf 1.27.2.3`.

**What I did.**

- Read all 20 new overlay pictures as wholes, and enlarged halves of them (`crops-Z2/r2ov-*.png`) where the whole was too small to follow the block borders (hgxb-44600 p1 and p13, buct-16450 p4, buct-16470 p7). Ran `python .tmp/review/judge-zh/page_blocks.py <paper> <page> --full` again for all 20 pages and read the output of each. The new outputs are saved in `crops-Z2/r2/`, those of the first pass are kept in `crops-Z2/r1/`.
- Compared the two outputs block by block, matching blocks by their text (M, `crops-Z2/cmp12.py`), and read every block that differs against the page, for formulas and tables on the magnified PDF crops (buct-16450 p2 and p4 in full; buct-16470 p2, p7; buct-16492 p7; hgxb-44600 p5).
- Went through the 139 findings of `Z2.md` one by one, then through the checklist of the task for new faults.
- For blocks that run on to another page and for what follows the reference lists I ran the tool for neighbour pages (hgxb-44600 p14; buct-16450 p3, p6; buct-16470 p13; buct-16480 p3, p4, p8, p9; buct-16492 p10, p15, p16) and looked at 8 PDF crops of them (7 new, one from the first pass). These pages have no overlay.

**How each statement is known.** As in the first report: **P** = read in the page picture (overlay PNG or a crop rendered from the PDF), **T** = printed by the tool, **M** = measured with code, number given. The PDFs are those of the first pass (M: five crops rendered again have the same SHA-256 as the crops of the first pass), so the magnified PDF crops of the first pass still show the pages; the overlays were all read anew. The text layer of the PDF was not used to decide what a page says. Every quote of block text in sections 2 and 3 was searched in the saved tool output by the script that built this report (`crops-Z2/build_round2.py`); all counts in the tables are computed by it.

**Rules kept.** Not read: `submission/`, `tests/`, `docs/`, `tools/`, `bench/`, `public/`, `.tmp/review/judge/`, the reports and crop folders of other reviewers, and the program's code. No network. `ws.py` was never run and no project file was edited. `Z2.md` was read and not changed. The only files written are this report and scratch files in `.tmp/review/judge-zh/crops-Z2/`.

**States.** `gone`: the page and the blocks now agree on this point. `still there`: the fault is as it was; where the quoted text differs in a detail that does not touch the fault, the detail is named. `changed`: partly repaired or different, but still wrong; the row says what is still wrong. `worse`: more harmful to a reader of the blocks than in the first pass.

**Severity.** High, medium and low as in the first pass, with the same two rules of my own for figure text and for flattened formulas. The rule for figure text has one consequence here: where garbage from a figure no longer reaches the blocks and only tick values and axis names are lost, the finding falls from medium to low (finding 104); where legends or sub-figure labels are lost it stays medium (56, 71, 84, 115); where steps or numbers are lost that no block holds it stays high (76, 108). One cause is counted once per page.

**Result.** of 139 findings: 25 gone, 98 still there, 14 changed, 2 worse; 4 new; left: 21 high, 37 medium, 60 low on 20 of 20 pages; clean pages: none.

Pages that have low findings only: hgxb-44600 p1, hgxb-44600 p13, buct-16470 p1, buct-16492 p3, buct-16492 p7, buct-16492 p9 (6 pages; first pass 2).

State of the 139 findings by their severity in the first report:

| severity in the first report | gone | still there | changed | worse | all |
| --- | --- | --- | --- | --- | --- |
| high | 5 | 16 | 6 | 1 | 28 |
| medium | 12 | 31 | 4 | 1 | 48 |
| low | 8 | 51 | 4 | 0 | 63 |
| all | 25 | 98 | 14 | 2 | 139 |

Severity now of the 114 findings that are not gone: 21 high, 37 medium, 56 low. 3 of them have another severity than in the first report: finding 77 (buct-16470 p7) high → medium; finding 98 (buct-16480 p2) high → medium; finding 104 (buct-16480 p2) medium → low.

Per page (h / m / l = high / medium / low):

| paper | page | first pass h / m / l | first pass all | gone | changed | worse | new | left now h / m / l | left now all |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hgxb-44600 | 1 | 0 / 0 / 3 | 3 | 0 | 0 | 0 | 0 | 0 / 0 / 3 | 3 |
| hgxb-44600 | 5 | 0 / 1 / 2 | 3 | 0 | 0 | 0 | 1 | 0 / 1 / 3 | 4 |
| hgxb-44600 | 9 | 2 / 1 / 2 | 5 | 0 | 0 | 0 | 0 | 2 / 1 / 2 | 5 |
| hgxb-44600 | 13 | 0 / 2 / 1 | 3 | 2 | 0 | 0 | 0 | 0 / 0 / 1 | 1 |
| buct-16450 | 1 | 0 / 2 / 7 | 9 | 0 | 1 | 0 | 0 | 0 / 2 / 7 | 9 |
| buct-16450 | 2 | 4 / 3 / 5 | 12 | 2 | 1 | 0 | 0 | 3 / 3 / 4 | 10 |
| buct-16450 | 4 | 6 / 6 / 3 | 15 | 1 | 0 | 1 | 0 | 5 / 6 / 3 | 14 |
| buct-16450 | 5 | 4 / 4 / 4 | 12 | 0 | 1 | 0 | 1 | 4 / 4 / 5 | 13 |
| buct-16470 | 1 | 0 / 0 / 4 | 4 | 0 | 1 | 0 | 0 | 0 / 0 / 4 | 4 |
| buct-16470 | 2 | 2 / 6 / 1 | 9 | 0 | 1 | 0 | 0 | 2 / 6 / 1 | 9 |
| buct-16470 | 7 | 2 / 1 / 4 | 7 | 3 | 2 | 0 | 0 | 1 / 1 / 2 | 4 |
| buct-16470 | 12 | 1 / 2 / 5 | 8 | 3 | 1 | 0 | 1 | 0 / 1 / 5 | 6 |
| buct-16480 | 1 | 0 / 2 / 4 | 6 | 0 | 1 | 0 | 0 | 0 / 2 / 4 | 6 |
| buct-16480 | 2 | 4 / 4 / 2 | 10 | 1 | 2 | 0 | 0 | 2 / 4 / 3 | 9 |
| buct-16480 | 5 | 2 / 4 / 2 | 8 | 2 | 2 | 0 | 0 | 2 / 3 / 1 | 6 |
| buct-16480 | 7 | 0 / 3 / 2 | 5 | 3 | 0 | 1 | 1 | 0 / 1 / 2 | 3 |
| buct-16492 | 1 | 0 / 2 / 3 | 5 | 0 | 1 | 0 | 0 | 0 / 2 / 3 | 5 |
| buct-16492 | 3 | 0 / 1 / 3 | 4 | 2 | 0 | 0 | 0 | 0 / 0 / 2 | 2 |
| buct-16492 | 7 | 1 / 2 / 4 | 7 | 4 | 0 | 0 | 0 | 0 / 0 / 3 | 3 |
| buct-16492 | 9 | 0 / 2 / 2 | 4 | 2 | 0 | 0 | 0 | 0 / 0 / 2 | 2 |
| all | 20 pages | 28 / 48 / 63 | 139 | 25 | 14 | 2 | 4 | 21 / 37 / 60 | 118 |

## 2. The 139 findings of the first report, now

Numbers, papers, pages, categories, first severities and causes are those of `Z2.md`. Block numbers in the column “now” are the new ones. Where the state is `changed` or `worse`, the column “cause” names what is left. “Unchanged” means that the quoted string stands in the saved tool output of both passes. M: the script that built this report searched every quote of this column in the new output and, for the rows that are `still there`, in the old output as well; 6 quotes of such rows differ from the old output in a detail that the row names.

| # | paper | page | cat | finding of the first report (short) | sev. 1 | state now | what the page and the program show now | sev. now | cause |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | hgxb-44600 | 1 | k | Masthead line `CIESC Journal` kept as a P block | low | still there | T: B001 P `CIESC Journal`, first block of the front matter. M: all 14 blocks of the page are identical to the first pass. | low | masthead-kept |
| 2 | hgxb-44600 | 1 | j | Line-end hyphen of `peak-to-peak` dropped | low | still there | T: B012 `the peakto-peak value of ressure pulsation`, unchanged. | low | linebreak-hyphen-dropped |
| 3 | hgxb-44600 | 1 | i | Four notes at the page foot are one FN block | low | still there | T: B014 is one FN block: `通信作者：及第一作者：肖军…基金项目：…引用本文：…Citation：…`, unchanged. | low | footnotes-joined |
| 4 | hgxb-44600 | 5 | e | Labels of sub-figures 3(b)–(e) are one EQ block, lines interleaved | medium | still there | T: B060 EQ `(b) 2-1A管路测 \| (c) 2-1B管路测 点1 \| 点1 (d) 2-1A管路测 \| (e) 2-1B管路测 点2 \| 点2`, unchanged. M: all 12 blocks of the page are identical to the first pass. | medium | subfigure-labels-as-equation |
| 5 | hgxb-44600 | 5 | e | Label `(a) 气缸附近排气管道` typed L | low | still there | T: B059 L `(a) 气缸附近排气管道`, unchanged. | low | subfigure-label-as-list |
| 6 | hgxb-44600 | 5 | h | Labels inside Fig. 2 and Fig. 3(a) (raster images) in no block | low | still there | P: `周向应变片`, `流向应变片`, tags `2-1B 2-1A 1-1B 1-1A`. T: in no block, unchanged (M: `周向应变片` and `流向应变片` occur 0 times in the output of the page). | low | figure-text-raster |
| 7 | hgxb-44600 | 9 | g | Root signs lost: a′ = √(K_eff/ρ) reads as a ratio | high | still there | T: B077 `并有a' = Keff/ρ , a = Kf/ρ`, unchanged. M: all 8 blocks of the page are identical to the first pass. | high | radical-lost |
| 8 | hgxb-44600 | 9 | g | Formula (13): stacked fractions flattened, numerators before denominators | high | still there | T: B078 `1 = ^1 + ^1 ∂F (x,p) (13) Keff Kf F ∂p`, unchanged. Both `^` of the page stand in front of numerators, not of superscripts. | high | formula-structure-lost |
| 9 | hgxb-44600 | 9 | h | About a hundred pressure values and the colour scales of Fig. 7 (raster) in no block | medium | still there | P: values such as `16.268`, `17.150`, `25.058` along the pipe drawings. T: in no block (M: `16.268` 0 occurrences). | medium | figure-text-raster |
| 10 | hgxb-44600 | 9 | j | Subscripts flattened: `Keff`, `Kf` | low | still there | T: `Keff为有效体积模量，Kf为气体本身体积模量`, unchanged. | low | subscript-flattened |
| 11 | hgxb-44600 | 9 | e | Labels of sub-figures 7(a)–(d) typed L | low | still there | T: B080–B083 are four L blocks, e.g. `(a) 2-1A管路，非刚性管道`, unchanged. | low | subfigure-label-as-list |
| 12 | hgxb-44600 | 13 | i | References [2], [7], [16], [17]: the last line is a REF block of its own | medium | gone | T: one REF block each, with its last line: B116 `…Applied Sciences, 2023, 13(7): 4478.`, B121 `…2024, 52(11): 39-46, 64.`, B130 `…2019, 9(5): 946.`, B131 `…2018, 232(6): 685-695.` P: the overlay draws one box per entry, also at the column break ([6] \| [7]). M: 20 entries, 20 REF blocks (first pass 24). | – | reference-entry-cut |
| 13 | hgxb-44600 | 13 | i | Reference [20] cut at the page break p13/p14 | medium | gone | T: B134 is marked `(runs over pages 13-14)` and ends `Applied Mechanics Reviews, 2001, 54(5): 455-481.`; the next block is [21] (T of p14; P of p14 checked on one crop). | – | reference-cut-at-page-break |
| 14 | hgxb-44600 | 13 | j | `fl uid-structure` (blank after the fl ligature) | low | still there | T: B134 `Fluid transients and fl uid-structure interaction`, unchanged. | low | blank-inside-word |
| 15 | buct-16450 | 1 | g | Formula (1) inside a P block, no EQ block for it | medium | still there | T: B020 `本文考虑如下非自治随机微分方程 dX (t) = f (t，X (t) )dt + g(t，X (t) )dB(t) （1）初值为…`, unchanged; the only EQ block of the page is still the running head B001. | medium | formula-in-paragraph |
| 16 | buct-16450 | 1 | d | Paragraph `初值为…` joined to the sentence before formula (1) | medium | still there | T: same P block B020. M: 6 body paragraphs printed, 5 body P blocks. | medium | paragraphs-joined |
| 17 | buct-16450 | 1 | k | Three of six running-head pieces kept as blocks, one typed EQ | low | still there | T: B001 EQ `第 53 卷 第 3 期`, B002 P `Vol. 53，No. 3`, B003 P (English journal name), unchanged. | low | masthead-kept |
| 18 | buct-16450 | 1 | j | Line-end hyphen kept with a blank: `equa⁃ tions`, `Sci⁃ ence` | low | still there | T: B005 `equa⁃ tions`, `Sci⁃ ence`; also B014 `Yamada⁃ Watanabe`; unchanged. | low | linebreak-hyphen-kept |
| 19 | buct-16450 | 1 | j | Hyphens written as U+2043 | low | still there | M: U+2043 ×7 on the page, as before (`Yamada⁃Watanabe`, `Euler⁃Maruyama`). | low | odd-hyphen-char |
| 20 | buct-16450 | 1 | j | Blank after the wide full stop: `O211. 6`, DOI, e-mail address | low | changed | T: B011 `中图分类号：O211.6 DOI：10.13543/j. bhxbzr. 2026.03.015`: the blank is gone where a digit follows the full stop (M: `digit. digit` 4 → 0). Still wrong: two blanks inside the DOI (after `j.` and `bhxbzr.`) and three inside the address, B016 `langq@ buct. edu. cn` (P: `10.13543/j.bhxbzr.2026.03.015`, `langq@buct.edu.cn`). | low | blank-in-doi-and-address |
| 21 | buct-16450 | 1 | i | Three notes at the page foot are one FN block | low | still there | T: B015 `收稿日期：2024-04-22 基金项目：…第一作者：女，2000年生，硕士生`, unchanged. | low | footnotes-joined |
| 22 | buct-16450 | 1 | j | Double-struck ℝ and script 𝓕 as plain letters | low | still there | T: `(Ω，F，P)`, `a，b ∈R`, unchanged. | low | math-font-lost |
| 23 | buct-16450 | 1 | j | Subscript flattened: `x0` | low | still there | T: `初值为X (0) = x0 ∈R`, unchanged. | low | subscript-flattened |
| 24 | buct-16450 | 2 | g | Six stretches of display formulas typed TAB ×4, FIG ×1, L ×1; cells and lines out of order | high | changed | T: the formula of Lemma 1 is now an EQ block of its own, B028 `E [ sup 0 ≤t ≤T\|X (t)\|p] < ∞` (was TAB). Still wrong: the other five stretches are unchanged, typed TAB ×3 (B036, B040, B042), FIG ×1 (B038), L ×1 (B032), with the same cuts, e.g. B040 `sup \| 0 ≤t ≤T\|XΔ (t)\|p ] ≤C，∀T > 0 \| （11）` / `0 < Δ ≤1 ^E [ sup`; Lemma 2, Theorem 1 and Assumptions 3 and 4 are still table rows. P: the page has no table, figure or list. | high | math-region-mistyped |
| 25 | buct-16450 | 2 | b | Formula number `（8）` in no block; `（9）` away from its formula | high | still there | M: `（8）` still has 0 occurrences in the output of the page. T: B034 (label `Eq. (7)`) still holds the last line of (7), the sentence `另一方面，由假设2易知` and formula (8); `（9）` is still the first cell of TAB B040, away from its formula in B039. | high | equation-number-lost |
| 26 | buct-16450 | 2 | g | Fractions and exponents of (3), (5), (6), (7), (8) flattened | high | still there | T: unchanged: `≤L1\|x - y\| 2 ^+ α （3）`; `0 ≤α ≤^1 2`; `xf (t，x) + ^p - 1 2 \| g(t，x)\|^2`; `sup \|f (t，x)\| 1 + \|x\| ≤φ(r) （6）`; `KΔ - ^1 2 (1 + \|x\|) （7）`; `≤2L^2 1\|x\|1 + 2α`. One spot differs: B033 now has `≤KΔ - ^1^2 (1 + \|x\| ∧φ^-1 (KΔ - ^1 2 )) ≤` (first pass `- ^1 2`), which is no nearer to KΔ^{−1/2}. M: 43 `^` on the page, 11 of them in front of something that is not a superscript (numerators, the indicator `1`, `E`, an overbar, a `+`). | high | formula-structure-lost |
| 27 | buct-16450 | 2 | g | Tall brackets of Lemma 1 arrive as letters `é ê ë ù ú û` | high | gone | T: B028 `E [ sup 0 ≤t ≤T\|X (t)\|p] < ∞`; the brace of Theorem 2 in B044 is `{`. M: the letters é ê ë ù ú û ì í î ï occur 0 times on the page (first pass 15). P: Lemma 1 has tall square brackets (the brace of Theorem 2 is printed on p3). | – | bracket-pieces-as-letters |
| 28 | buct-16450 | 2 | g | Display formulas (2)–(6), (9) and two more inside P blocks | medium | still there | T: unchanged, e.g. B026 `…使得 xf (t，x) + ^p - 1 2 \| g(t，x)\|^2 ≤C(1 + \|x\|^2 ) （5）对于所有的x ∈R，t ≥0均成立。` | medium | formula-in-paragraph |
| 29 | buct-16450 | 2 | g | Numerator `1` and subscript `\|x\| ≤r` are blocks of their own | medium | still there | T: B022 P `1`, B030 EQ `\|x\| ≤r`, unchanged. | medium | formula-fragment-as-block |
| 30 | buct-16450 | 2 | d | Three pairs of printed paragraphs are one P block each | medium | still there | T: unchanged: B021 `…成立。假设2 g满足Hölder连续条件`; B027 `…可得如下引理。引理1 若假设1 和假设2 成立…`; B035 `…因此不需截断。定义tk = kΔ…`. | medium | paragraphs-joined |
| 31 | buct-16450 | 2 | j | Overbar of X̄ detached: `Xˉ` and `^-X` | low | still there | T: `Xˉ \| Δ (t)` in B036/B038, `^-X Δ (t)` in B039, unchanged (M: U+02C9 ×6). | low | overbar-detached |
| 32 | buct-16450 | 2 | j | `It ô 过程` (blank inside the name) | low | still there | T: B039 `XΔ (t) 是一个It ô 过程`, unchanged. | low | blank-inside-word |
| 33 | buct-16450 | 2 | j | Blank after the wide full stop: `引理2. 3`, `定理2. 1` | low | gone | T: B027 `由文献［5］中引理2.3可得如下引理。`, B041 `…中的定理2.1，本文不再赘述。` P: `引理2.3`, `定理2.1`. M: `digit. digit` 2 → 0. | – | blank-in-decimal |
| 34 | buct-16450 | 2 | j | Double-struck ℝ as `R` | low | still there | T: `对于所有的x ∈R，t ≥0均成立`, unchanged. | low | math-font-lost |
| 35 | buct-16450 | 2 | j | Subscripts flattened: `LR`, `x0`, `tk`, `XΔ` | low | still there | T: `存在正数LR`, `定义tk = kΔ，此时XΔ (tk ) ≈X (tk )`, unchanged. | low | subscript-flattened |
| 36 | buct-16450 | 4 | g | First two lines of (25) typed TAB | high | still there | T: B059 TAB, unchanged: ` \| t ∧θ^Δ t ∧θ^Δ` / ` \| R \| R` / `J1 (t) ≤λ1∫0 \| \|eΔ (s)\| ds + ∫0 \| \| f (s，XΔ (s) ) -`. P: no table on the page. | high | math-region-mistyped |
| 37 | buct-16450 | 4 | g | Root sign lost: φ⁻¹(r) = ⁴√(r/3) | high | still there | T: B066 `则φ^-1 (r) = 3 。`, with `4 r` earlier in the line, unchanged. | high | radical-lost |
| 38 | buct-16450 | 4 | g | Slash lost: `1/ln(1/Δ)`, `1/2` | high | still there | T: B063 `若α = 0，令ε = 1 ln ( 1 Δ )`, `其中0 < εˉ < (2λ ∧1 2 )。`, unchanged. | high | slash-lost |
| 39 | buct-16450 | 4 | j | Exponents on the base line: `Δ1 2 - εˉ`, `)\|2ds`, `2r4 ≤3r4` | high | still there | T: unchanged: `Δγ + Δ1 2 - εˉ + Δ2λ - εˉ`, `Δ (s) )\|2ds`, `1 2 ^r + 2r4 ≤3r4`. | high | exponent-unmarked |
| 40 | buct-16450 | 4 | g | Formula structure lost: (30) out of order, KΔ^{−1/2} as `KΔ - ^1 2` | high | worse | T: (30) as before (`R )\| ≤C \| 1 \| （30） E\|eΔ (t ∧θ^Δ \| ln ( 1 Δ )`); the cases of (31) are still out of order. New: where an exponent is the small fraction 1/2, its denominator is now marked as the exponent while its numerator stands elsewhere in the block, so the text states a square where the page has a root: (28) ends `+ Δ^2 + Δ^γ （28）` (P: Δ^{1/2} + Δ^γ; first pass `Δ 2 + Δ^γ`); the Gronwall bound `≤C(ε + Δ^2 + Δ^γ + ^ε2α ln δ`; (32) `dX (t) = ( [ t(1 - t) ]^2 X ^2 (t) - 2X ^5 (t) )dt` (P: [t(1−t)]^{1/2}X²(t)); `2 ]^2ds` (P: ]^{1/2}ds); `KΔ - ^1^2`. `θ^Δ^R` marks the subscript R of θ as raised. The true superscript run `+ α` lost its mark in (29) and (32): `2 + αdB(t) （32）` (first pass `2 ^+ αdB(t)`). M: `^` on the page 64 → 70 (9 added, 3 removed); of the 9 added, 1 reads right (`∫0^t`), 1 is on a subscript, 7 are on one half of an exponent 1/2: 5 of these state another exponent outright (`Δ^2` twice, `]^2ds`, `]^2`, `X (t)^1`), 2 put the halves side by side (`- ^1^2`, `1^2`). | high | formula-structure-lost |
| 41 | buct-16450 | 4 | g | Brace of the two-case formula (31) arrives as letters `ì í î ï` | high | gone | T: B063 `得 { \| CΔ^α ∧γ， \| 4λ ≥2α + 1`; M: the letters ì í î ï occur 0 times on the page (first pass 5). The brace is a brace now; that the two cases of (31) are out of order belongs to finding 40. | – | bracket-pieces-as-letters |
| 42 | buct-16450 | 4 | g | Running text inside EQ blocks B057, B063, B065 | medium | still there | T: unchanged: B057 EQ is the body line `有\|^-X Δ (s)\| ≤R ≤…。`; B063 (label `Eq. (26)-(31)`) holds ten sentences (`式（22）两边取期望，得`, … `定理得证。`); B065 (label `Eq. (32)`) holds `考虑以下的一维非自治随机微分方程` and `显然方程系数为`. | medium | body-text-in-formula-block |
| 43 | buct-16450 | 4 | d | Sentence over the page break p3/p4 is two blocks | medium | still there | T: B057 `有\|^-X Δ (s)\| ≤R ≤φ^-1 (KΔ - ^1^2 )。` is still a block of its own, typed EQ (only the exponent is written differently, first pass `- ^1 2`); the first half ends a block of p3 with `Δ ∈(0，1]，` (T of p3; that block is now typed EQ with label `Eq. (24)`). | medium | sentence-cut-at-page-break |
| 44 | buct-16450 | 4 | g | Formulas (25) and (26) spread over blocks of different types | medium | still there | T: unchanged: (25) = TAB B059 + P B060; (26) = EQ B061 + P B062 + EQ B063. | medium | formula-split |
| 45 | buct-16450 | 4 | g | (26)–(31) share one EQ block, (32) and two more share another | medium | still there | T: labels `Eq. (26)-(31)` (B063) and `Eq. (32)` (B065), unchanged. M: 14 display formulas on the page, 4 EQ blocks. | medium | formulas-merged |
| 46 | buct-16450 | 4 | g | Display formulas inside P blocks B058, B060, B062, B066 | medium | still there | T: unchanged, e.g. B066 `…且有 1 2 x^2 - 2x^5\| sup 1 + \|x\| = sup f (t，x) \|[ t(1 - t) ] ≤ \|x\| ≤r …`. | medium | formula-in-paragraph |
| 47 | buct-16450 | 4 | d | Two printed paragraphs are one P block (B066) | medium | still there | T: B066 `接下来验证假设1~4。 f (t，x) 和g(t，x) 显然满足假设1和假设2，且有…`, unchanged. | medium | paragraphs-joined |
| 48 | buct-16450 | 4 | j | Overbar detached: `^-X Δ (s)`, `Xˉ Δ (s)` | low | still there | T: `^-X Δ (s)` in B057, `Xˉ Δ (s)` in B058/B060, unchanged (M: U+02C9 ×25). | low | overbar-detached |
| 49 | buct-16450 | 4 | j | Double-struck ℝ as `R` under `sup` | low | still there | T: B058 `又sup x ∈R \|ϕ'δε (x)\| ≤ 1`, unchanged. | low | math-font-lost |
| 50 | buct-16450 | 4 | j | Subscripts flattened: `t0`, `x0` | low | still there | T: B065 `t0 = 0，x0 = 1`, unchanged. | low | subscript-flattened |
| 51 | buct-16450 | 5 | g | Stacked fractions in running text flattened | high | still there | T: unchanged: `γ = λ = ^1 2 成立`; `近的收敛速率分别是^1 3 和1 2`; `为^1 3 和1 2 的参考线`. The `^` stand in front of numerators. | high | formula-structure-lost |
| 52 | buct-16450 | 5 | j | Exponent on the base line: `Δ = 2-10` for 2⁻¹⁰ | high | still there | T: B069 `选取小步长Δ = 2-10`, unchanged (the next block has `2^-9，2^-8`). | high | exponent-unmarked |
| 53 | buct-16450 | 5 | g | Sentence and two display formulas typed TAB (B067) | high | still there | T: B067 TAB, unchanged: `分别令α = ^1 \| 2，根据本文中定理2 的结` / `3 和1` / `论，有` / `1` / `E\|X (T ) - XΔ (T )\| ≤CΔ \| 3` / `1` / `E\|X (T ) - XΔ (T )\| ≤CΔ \| 2`. | high | math-region-mistyped |
| 54 | buct-16450 | 5 | f | Table 1, row labels 1/3 and 1/2 without slash | high | still there | T: B072 `1 3 \| 0.001 4 \| 0.002 9 \| …` and `1 2 \| 0.001 3 \| …`, unchanged. | high | slash-lost |
| 55 | buct-16450 | 5 | d | Two paragraphs cut into three P blocks each | medium | still there | T: unchanged: B068 `…截断欧拉逼` \| B069 `近的收敛速率…Δ = 2-10` \| B070 `时的数值解…`; B073 \| B074 \| B075. M: 5 paragraphs, 8 P blocks. | medium | paragraph-cut |
| 56 | buct-16450 | 5 | h | Fig. 1: one FIG block of shifted letters `MO ∆`; legend, axis names and sub-labels in no block | medium | changed | T: the FIG block is replaced by B081 typed EQ that holds one character, `∆` (the Δ of the axis name `lnΔ`; the shifted letters `MO` are left out). Still wrong: a one-character block typed EQ stands between reference [2] and the caption of Fig. 1; the legend (`截断欧拉方法`, `斜率为1/3的参考线`), the axis names, the tick values and the sub-labels `(a) α=1/3`, `(b) α=1/2` are in no block (P). | medium | figure-font-undecodable |
| 57 | buct-16450 | 5 | e | Last line of the English caption of Fig. 1 is a separate EQ block | medium | still there | T: CAP B082 ends `…truncating Euler’s method for`; B083 EQ `α = 1/3 and α = 1/2`; unchanged. | medium | caption-tail-cut |
| 58 | buct-16450 | 5 | c | Fig. 1 blocks stand between references [2] and [3], section `参考文献：` | medium | still there | T: B081 (EQ `∆`), B082 (CAP), B083 (EQ) stand between [2] (B080) and [3] (B084) and carry the section `参考文献：`; unchanged. P: Fig. 1 is cited in section 3. | medium | float-in-wrong-section |
| 59 | buct-16450 | 5 | f | Table 1 header: spanning cells on rows of their own | low | still there | T: B072 ` \|  \|  \| 误差` / `α` / ` \| Δ = 2^-9 \| … \| Δ = 2^-5`, unchanged. | low | table-header-merged-cells |
| 60 | buct-16450 | 5 | j | Line-end hyphen kept with a blank in references | low | still there | T: `Computa⁃ tional`, `differen⁃ tial`, `trun⁃ cated`, unchanged. | low | linebreak-hyphen-kept |
| 61 | buct-16450 | 5 | j | Hyphens written as U+2043 | low | still there | M: U+2043 ×12 on the page, as before (`步长⁃L^1误差`, `ln⁃ln图`). | low | odd-hyphen-char |
| 62 | buct-16450 | 5 | j | Subscripts flattened: `XΔ (T )`, `‖…‖L1` | low | still there | T: `‖X (T ) - XΔ (T )‖L1`, unchanged. | low | subscript-flattened |
| 63 | buct-16470 | 1 | k | Three of six running-head pieces kept as blocks, one typed EQ | low | still there | T: B001 EQ `第 53 卷 第 4 期`, B002 P `Vol. 53，No. 4`, B003 P (English journal name), unchanged. | low | masthead-kept |
| 64 | buct-16470 | 1 | j | Blank after the wide full stop: `31. 6%~51%`, DOI, e-mail address | low | changed | T: B009 `计算时间降低了约31.6%~51%`, B011 `中图分类号：TQ546 DOI：10.13543/j. bhxbzr. 2026.04.005` (M: `digit. digit` 4 → 0). Still wrong: two blanks inside the DOI and two inside the address, B015 `xsg@qust. edu. cn`. | low | blank-in-doi-and-address |
| 65 | buct-16470 | 1 | j | Line-end hyphen kept with a blank: `sum⁃ mation` | low | still there | T: B013 `MESH（material，equilibrium，sum⁃ mation，enthalpy）`, unchanged. | low | linebreak-hyphen-kept |
| 66 | buct-16470 | 1 | i | Three notes at the page foot are one FN block | low | still there | T: B014 `收稿日期：2026-02-01 基金项目：…第一作者：男，1979年生，博士生`, unchanged. | low | footnotes-joined |
| 67 | buct-16470 | 2 | g | (3), (4): root sign lost, bracket closed late | high | still there | T: B026 `Se，i = Si，1( Si，N + 1 + 0.25 - 0.5，i ∈C ) （3）`, B027 the same with A; unchanged. | high | radical-lost |
| 68 | buct-16470 | 2 | g | (5), (8), (9), (12): fractions and indices flattened | high | still there | T: unchanged: `ϕS，i = ^Se，i - 1 S^N + 1 - 1，i ∈C （5） e，i`; `H ^V j + 1 ^+ H L j - 1 ^- H V j ^- H L j = 0`; `vi，j + 1 + li，j - 1 - vi，j - li，j = 0`. M: 14 `^` on the page, 6 of them in front of a numerator or of an operator on the base line. | high | formula-structure-lost |
| 69 | buct-16470 | 2 | g | Body line typed EQ, with figure garbage behind it | medium | still there | T: B021 is still typed EQ: `对于图1 的塔板级联，定义以下变量以建立精 7/ 7/ K�/ K�/ 7/ � -/ 7/ � -/` (the garbage is one piece shorter, see finding 71). | medium | body-text-in-formula-block |
| 70 | buct-16470 | 2 | d | One paragraph cut by Fig. 1 into EQ, CAP, P | medium | still there | T: EQ B021, CAP B022, P B023 `馏区域的集总模型［12］。`, unchanged. | medium | paragraph-cut-by-float |
| 71 | buct-16470 | 2 | h | Fig. 1: only garbage reaches the blocks; labels and sub-labels in no block | medium | changed | T: the garbage inside B021 lost its last piece (` C �"&.`); M: U+FFFD 5 → 4. Still wrong: `7/ 7/ K�/ K�/ 7/ � -/ 7/ � -/` stands behind the body line in EQ block B021; the stream labels, `第2块到第N−1块塔板` and the sub-labels `(a) 塔板级联模型`, `(b) AEM` are in no block (P). | medium | figure-font-undecodable |
| 72 | buct-16470 | 2 | g | Display formulas (1), (2), (4) and the end of (14) inside P blocks | medium | still there | T: unchanged: B024 `Si，j = Ki，jVj/Lj = vi，j/li，j，…（1） Ai，j = 1/Si，j = …（2）式中：…`; B027 `…（4）采用相对解吸因子…`; B031 `LN - 1 （14）式中：…`. | medium | formula-in-paragraph |
| 73 | buct-16470 | 2 | g | (5)–(6) and (7)–(13) share one EQ block each | medium | still there | T: B028 label `Eq. (5)-(6)`, B030 label `Eq. (7)-(13)`, unchanged. M: 14 display formulas on the page, 4 EQ blocks. | medium | formulas-merged |
| 74 | buct-16470 | 2 | g | Formula (14) cut between EQ B030 and P B031 | medium | still there | T: B030 ends `TLN - 1 = T ^bubble`, B031 starts `LN - 1 （14）式中：…`, unchanged. | medium | formula-split |
| 75 | buct-16470 | 2 | j | Subscripts flattened: `Si，j`, `Ki，jVj`, `TV2` | low | still there | T: `Si，j = Ki，jVj/Lj`, `TV2表示第2 块板的汽相温度`, unchanged. | low | subscript-flattened |
| 76 | buct-16470 | 7 | h | Fig. 5 (flow sheet): `FEED` as EQ block `'&&%`; feed conditions and all labels in no block | high | changed | T: the EQ block `'&&%` is gone; no block of the page holds a piece of the figure. Still wrong: the feed conditions printed on the flow sheet (P: `温度:339.95 K`, `压力:2 101.32 kPa`, `流量:87 600.00 kg/h`) and all other labels (`FEED`, `T1`–`T3`, `S1`–`S8`, tray numbers) are in no block (M: `339.95` 0 occurrences). | high | figure-font-undecodable |
| 77 | buct-16470 | 7 | f | Tables 8 and 9: the two-line cell of row `冷凝器类型` becomes two extra rows | high | changed | T: the label moved from the middle row to the first of the three rows: `冷凝器类型 \|  \| 部分汽相采` / ` \| 全凝器 \|  \| 全凝器` / ` \|  \| 出，液相回流` (both tables). Nothing stands above the label any more. Still wrong: one printed row is three rows; the T2 cell is cut in two (`部分汽相采` \| `出，液相回流`) and the values of T1 and T3 (`全凝器`) stand on a row without label. P: one row, T1塔 `全凝器`, T2塔 `部分汽相采出，液相回流`, T3塔 `全凝器`. The other rows of both tables agree with the page, row by row. | medium | table-cell-split-into-rows |
| 78 | buct-16470 | 7 | d | Paragraph cut in front of the line that starts `10. 20%`; the rest typed L | medium | gone | T: one P block B095 `(runs over pages 7-9)`: `…相对偏差δ1 分别达到 10.20% 和7.67%，表12 中T1 塔顶组分丙烷的摩尔分数的δ1 为5.69%。…`; no L block on the page (M: L 1 → 0). | – | number-dot-line-start-as-list |
| 79 | buct-16470 | 7 | f | Tables 8 and 9 header: `项目` on a row of its own | low | gone | T: `项目 \|  \| 数值或名称` / ` \| T1塔 \| T2塔 \| T3塔`: `项目` is the first cell of the first header row, `数值或名称` stands above the three tower columns. P: `项目` spans both header rows, `数值或名称` spans T1塔–T3塔. | – | table-header-merged-cells |
| 80 | buct-16470 | 7 | j | Blank after the wide full stop: `0. 03%~0. 06%`, `5. 69%` | low | gone | T: `0.03%~0.06%`, `δ1=5.69%`, `10.20% 和7.67%`, `5.69%`, each as printed (P). M: `digit. digit` 6 → 0. | – | blank-in-decimal |
| 81 | buct-16470 | 7 | j | Hyphens written as U+2043 in Table 7 | low | still there | T: `1⁃丁烯`, `顺⁃2⁃丁烯`, unchanged (M: U+2043 ×8). | low | odd-hyphen-char |
| 82 | buct-16470 | 7 | j | Subscripts flattened: `δ1`, `δ2` | low | still there | T: `相对偏差δ2 均在2% 以内`, `相对偏差δ1 仅为`, unchanged. | low | subscript-flattened |
| 83 | buct-16470 | 12 | f | Table 14: row-group labels on the third row of their group | high | gone | T: `芳烃装置 \| 416 \| 479 \| 5 \| 27`, then four rows with an empty first cell; `催化裂化装置 \| 323 \| 413 \| 14 \| 45`, then four rows. P: checked row by row: 芳烃装置 covers 416/400/380/300/200, 催化裂化装置 covers 323/380/300/250/200; 10 data rows printed, 10 in the block. | – | table-rowgroup-label-misplaced |
| 84 | buct-16470 | 12 | h | Fig. 8: one EQ block of garbage; legends and sub-labels in no block | medium | changed | T: the EQ block `"! "!` is gone; no block of the page holds a piece of the figure. Still wrong: the legends (P: `塔顶异丁烷` / `塔底丙烷`, `塔顶丙烯` / `塔底丙烷`), the axis names `摩尔分数`, `回流比`, the tick values and the sub-labels `(a) T1塔`, `(b) T3塔` are in no block (M: `塔顶异丁烷` 0 occurrences). | medium | figure-font-undecodable |
| 85 | buct-16470 | 12 | i | References [3] and [8] cut into two REF blocks each | medium | gone | T: B125 `［3］BIASI L C K，…2020，140： 106937.`; B130 `［8］KAMATH R S，GROSSMANN I E，BIEGLER L T. Aggregate models…1312-1319.` M: 12 entries, 12 REF blocks (first pass 14). P: one box per entry in the overlay; [1] runs over the column break in one block; nothing follows [12] on the page. | – | reference-entry-cut |
| 86 | buct-16470 | 12 | f | Table 14 header: spanning cells on rows of their own | low | still there | T: ` \|  \|  \| 迭代次数` / `案例 \| TC/K \| TB/K` / ` \|  \|  \| AR \| MAEM`, unchanged. | low | table-header-merged-cells |
| 87 | buct-16470 | 12 | c | Fig. 8 and Table 14 filed under `3 结论` | low | still there | T: B119 (CAP Figure 8), B120 (CAP Table 14) and B121 (TAB) carry the section `3 结论`, unchanged. | low | float-in-wrong-section |
| 88 | buct-16470 | 12 | j | Line-end hyphen kept with a blank in references | low | still there | T: `computa⁃ tional`, `Chemi⁃ cal`, `technol⁃ ogy`, `Devel⁃ opment`, `IFAC⁃PapersOn⁃ Line`, unchanged. | low | linebreak-hyphen-kept |
| 89 | buct-16470 | 12 | j | Hyphens written as U+2043 | low | still there | M: U+2043 ×19 on the page, as before (`pressure⁃driven`, `stripping⁃factor`). | low | odd-hyphen-char |
| 90 | buct-16470 | 12 | j | Blank after the wide full stop: `31. 6%~51%` | low | gone | T: B118 `计算效率提高了约31.6%~51%。` P: `31.6%~51%`. | – | blank-in-decimal |
| 91 | buct-16480 | 1 | k | Author line typed EQ | medium | still there | T: B007 EQ `蒋博伟^1 邢长达^2 徐 军^1 李 新^1`, unchanged. | medium | author-line-as-equation |
| 92 | buct-16480 | 1 | d | Sentence over the page break p1/p2 is two P blocks, not marked as running | medium | still there | T: B017 `为提升无人机在三维复杂环境中的路径规划` (no `runs over pages`), B018 on p2 `性能，本文提出一种分阶段规划方法…`, unchanged. | medium | sentence-cut-at-page-break |
| 93 | buct-16480 | 1 | k | Three of six running-head pieces kept as blocks, one typed EQ | low | still there | T: B001 EQ `第 53 卷 第 5 期`, B002 P `Vol. 53，No. 5`, B003 P (English journal name), unchanged. | low | masthead-kept |
| 94 | buct-16480 | 1 | j | Blank after the wide full stop: `TP301. 6`, DOI | low | changed | T: B011 `中图分类号：TP301.6 DOI：10.13543/j. bhxbzr. 2026.05.012` (M: `digit. digit` 4 → 0). Still wrong: two blanks inside the DOI (after `j.` and `bhxbzr.`). | low | blank-in-doi-and-address |
| 95 | buct-16480 | 1 | i | Four notes at the page foot are one FN block | low | still there | T: B015 `收稿日期：2025-05-19 基金项目：…第一作者：男，1994年生，硕士 E⁃mail：popvich@163.com`, unchanged. | low | footnotes-joined |
| 96 | buct-16480 | 1 | j | `E⁃mail` with U+2043 | low | still there | T: `E⁃mail`, unchanged (M: U+2043 ×1). | low | odd-hyphen-char |
| 97 | buct-16480 | 2 | g | (1): closing norm bar and square stand in front of the formula | high | still there | T: B023 `引力势能函数为 ‖ 2 Uatt ( p) = ^1 2 ^katt‖ p - pgoal （1）`: the bars are now `‖`, the order is as before (closing bar and square first; both `^` stand in front of things that are not superscripts). P: U_att(p) = (1/2) k_att ‖p − p_goal‖². | high | formula-structure-lost |
| 98 | buct-16480 | 2 | g | Norm bars are the private-use code point U+E02E; one carried into a word | high | changed | M: U+E02E 22 → 0, `‖` (U+2016) 2 → 24. T: formula (2) now reads as printed apart from subscripts, `Fatt ( p) = ∇Uatt = katt‖ p - pgoal ‖ （2）`. Still wrong: in the sentence under (1) the closing bar stands eleven characters late, inside a phrase: `‖ p - pgoal 为无人机当前位置与目标 ‖ 点之间的欧式距离` (P: `‖p − p_goal‖为无人机当前位置与目标点之间的欧式距离`). | medium | norm-bar-displaced |
| 99 | buct-16480 | 2 | g | Formulas (3), (4) and two paragraphs are one TAB block | high | still there | T: B030 is still one TAB block with formula (3), the paragraph `式中，krep为…可以表示为`, formula (4) and the paragraph `当无人机所处的位置有n 个障碍物时，合势场模型如图3所示。`; the cells are arranged differently but the formulas are still cut, e.g. `2 ^krep( \| - ^1 \| ) \| ，‖ \| p - pobs \| ‖ \| < ρ0` / `Urep ( p) = \| ‖ \| p - pobs \| ‖ \| ρ0`. P: no table on the page. | high | math-region-mistyped |
| 100 | buct-16480 | 2 | g | Braces of (3) and (4) arrive as letters `ì í î ï` | high | gone | M: the letters ì í î ï occur 0 times on the page (first pass 23); two `{` instead. Where the braces stand inside the TAB block belongs to finding 99. | – | bracket-pieces-as-letters |
| 101 | buct-16480 | 2 | d | First and last sentence of the page cut at the page breaks | medium | still there | T: B018 is still a new P block; B031 `当无人机所在位置的附近存在n 个障碍物时，` is not continued: on p3 an EQ block and a CAP block come first, then P B034 `其总势能由…` (T of p3). | medium | sentence-cut-at-page-break |
| 102 | buct-16480 | 2 | g | Display formulas (1), (2) inside P blocks | medium | still there | T: B023 `…引力势能函数为 ‖ 2 Uatt ( p) = ^1 2 ^katt‖ p - pgoal （1）`; B024 `…可表示为 Fatt ( p) = ∇Uatt = katt‖ p - pgoal ‖ （2）`; both still P (the bars are `‖` now). | medium | formula-in-paragraph |
| 103 | buct-16480 | 2 | d | Paragraph cut by Fig. 1 and Fig. 2 into two P blocks | medium | still there | T: B026 ends `传统的斥`, B029 is `力场如下。`; the two caption blocks B027, B028 stand between them (first pass: four figure blocks). | medium | paragraph-cut-by-float |
| 104 | buct-16480 | 2 | h | Fig. 1, Fig. 2: two EQ blocks of garbage `:�N`; axis names and ticks in no block | medium | changed | T: both EQ blocks are gone; no block of the page holds a piece of the figures (M: U+FFFD 2 → 0). Still wrong: the axis names `X/m`, `Y/m`, `势能/(U·J⁻¹)` and the tick values are in no block (P). | low | figure-font-undecodable |
| 105 | buct-16480 | 2 | c | Caption of Fig. 1 filed under `1.2 传统的斥力场` | low | still there | T: B027 (CAP Figure 1) carries the section `1.2 传统的斥力场`, unchanged. P: Fig. 1 is cited in 1.1. | low | float-in-wrong-section |
| 106 | buct-16480 | 2 | j | Subscripts flattened: `pgoal`, `Uatt`, `katt`, `ρ0` | low | still there | T: `假设当前目标点的位置为pgoal`, `katt为引力增益系数`, unchanged. | low | subscript-flattened |
| 107 | buct-16480 | 5 | g | (13): numerator, exponent 3/2 and denominator out of order, squares unmarked | high | changed | T: B061 `\| x′( )s y″( )s - y′( )s x″( )s \| k ( s) = 3/2 ≤kmax （13） ( x′( )s^2 + y′( )s^2 )`: the two squares are now marked (P: x′(s)² + y′(s)²). Still wrong: numerator before `k ( s) =`, the exponent `3/2` before `≤kmax`, the denominator behind the number, `(s)` as `( )s`. | high | formula-structure-lost |
| 108 | buct-16480 | 5 | h | Fig. 7 (flow chart): only garbage reaches the blocks; the eight boxes in no block | high | changed | T: the garbage behind Table 1 is gone (M: U+FFFD 4 → 0). Still wrong: the eight boxes of the flow chart (P: `开始/初始化`, `距离终点是否小于阈值?`, `改进的人工势场法引导`, `传统的人工势场法引导`, `是否局部最优?`, `模拟退火算法`, `是否到达终点`, `结束`) and the branch labels `Y` / `N` are in no block (M: `是否局部最优` 0 occurrences). | high | figure-font-undecodable |
| 109 | buct-16480 | 5 | d | Sentence over the page break p4/p5 is two blocks | medium | still there | T: B061 still starts `入曲率约束条件`; its first half `为保证路径的动态可行性，在B 样条优化中引` ends the last block of p4 (T of p4; that block is now typed P, in the first pass it was a TAB row). | medium | sentence-cut-at-page-break |
| 110 | buct-16480 | 5 | g | Display formula (13) inside a P block | medium | still there | T: (13) stands inside P block B061 between `入曲率约束条件` and `式中，k（s）为…`, unchanged. | medium | formula-in-paragraph |
| 111 | buct-16480 | 5 | f | Table 1 typed EQ, rows run on in one line, garbage at the end | medium | gone | T: B070 is typed TAB with one row per line: `参数名称 \| 数值 \| 单位` / `引力系数katt \| 2 \| N/m` / … / `局部极小值触发上限Lmax \| 4 \| -`. P: 10 data rows, values and units as printed, row by row. | – | table-typed-as-equation |
| 112 | buct-16480 | 5 | d | Paragraph cut by two tables and a figure; second block is `棒性。` | medium | still there | T: B068 ends `稳定性与鲁`, B074 is `棒性。`; five blocks (two tables with captions, one figure caption) stand between them; unchanged. | medium | paragraph-cut-by-float |
| 113 | buct-16480 | 5 | j | Blank after the wide full stop: `p < 0. 01` | low | gone | T: B068 `在显著性水平p < 0.01下均显著`. P: `p < 0.01`. | – | blank-in-decimal |
| 114 | buct-16480 | 5 | j | Subscripts flattened: `kmax`, `katt`, `ρ0`, `T0` | low | still there | T: `kmax为无人机的最大允许曲率`, `引力系数katt`, `初始温度T0`, unchanged. | low | subscript-flattened |
| 115 | buct-16480 | 7 | h | Fig. 11–13: three FIG blocks of garbage; labels and ticks in no block | medium | worse | T: the three FIG blocks are gone; instead three blocks typed P, B093, B095, B097, each with the text `9` (the axis letter `X`, shifted by 31 code points), filed as body paragraphs of section `4.4 路径节点的优化分析` between B092 and the captions. In the first pass the same garbage (`3%` / `B% 9`) was typed FIG; now less of it is left, but what is left reads as body text: a note writer who takes the P blocks gets `…提升路径的质量。` `9` `9` `9` `为进一步验证…`. The labels `终点`, `起点`, the axis letters and the tick values are in no block (P). M: P blocks 4 → 7, FIG blocks 3 → 0. | medium | figure-font-undecodable |
| 116 | buct-16480 | 7 | d | Paragraph cut in front of the line that starts `10. 3%`; the rest typed L | medium | gone | T: one P block B099: `…在冗余节点数上平均减少 10.3%，路径曲率平均降低3.1%，且最大曲率始终低于无人机机动极限kmax…`; no L block on the page. | – | number-dot-line-start-as-list |
| 117 | buct-16480 | 7 | i | REF block holds [1] and the first two lines of [2] | medium | gone | T: B104 `(runs over pages 7-8)` holds [1] only and ends `…217- 223. （in Chinese）`; `［2］王旭，…` is the next REF block, whole (T of p8; P of p8 checked on one crop). | – | reference-entries-cut-and-joined |
| 118 | buct-16480 | 7 | j | Blank after the wide full stop: `10. 3%`, `3. 1%` | low | gone | T: `10.3%`, `3.1%`. P: the same. M: `digit. digit` 2 → 0. | – | blank-in-decimal |
| 119 | buct-16480 | 7 | j | Subscript flattened: `kmax` | low | still there | T: `无人机机动极限kmax`, unchanged. | low | subscript-flattened |
| 120 | buct-16492 | 1 | k | Author line cut inside the name 高乾: P + EQ | medium | still there | T: B007 P `王伟丞^1 张幸福^2，3 张 超^2，3 高` \| B008 EQ `乾^1 孙东旺^1 孙炜强^1 李尚燚^1*`, unchanged. | medium | author-line-as-equation |
| 121 | buct-16492 | 1 | k | Second affiliation line (`3. 中铁…`) is a block of its own, typed L | medium | still there | T: B010 L `3. 中铁投资集团有限公司，北京 100071）`, unchanged. This is the only one of the eight lines of the first pass that begin with a number and a full stop that is still typed L; the same happens to the English affiliation lines on the last pages of three papers (section 3.2). | medium | number-dot-line-start-as-list |
| 122 | buct-16492 | 1 | k | Three of six running-head pieces kept as blocks, one typed EQ | low | still there | T: B001 EQ `第 53 卷 第 6 期`, B002 P `Vol. 53，No. 6`, B003 P (English journal name), unchanged. | low | masthead-kept |
| 123 | buct-16492 | 1 | j | Blank after the wide full stop: `TU561. 65`, DOI, e-mail address | low | changed | T: B013 `中图分类号：TU561.65 DOI：10.13543/j. bhxbzr. 2026.06.001` (M: `digit. digit` 4 → 0). Still wrong: two blanks inside the DOI and two inside the address, B018 `lishangyi@buct. edu. cn`. | low | blank-in-doi-and-address |
| 124 | buct-16492 | 1 | i | Three notes at the page foot are one FN block | low | still there | T: B017 `收稿日期：2025-09-28 基金项目：国家自然科学基金（22206101）第一作者：男，2006年生，本科生`, unchanged. | low | footnotes-joined |
| 125 | buct-16492 | 3 | d | One paragraph cut into P + L + L at lines that start `4. 5%` and `6. 5%` | medium | gone | T: one P block B028: `…添加量达到 4.5% 时改性效果明显，适宜添加量为4.5% ~ 6.5%。随着人们对绿色环保的重视度越来越高…是可持续环保型改性剂的前沿方向。` M: 5 paragraphs, 5 P blocks, no L block (first pass 2). | – | number-dot-line-start-as-list |
| 126 | buct-16492 | 3 | j | Dash at a line end dropped in chemical names | low | still there | T: `α‑螺环环己基丙内酯`, `乙烯乙酸乙烯酯共聚物（EVA）`, unchanged (P: `α-螺环−` / `环己基丙内酯`, `乙烯−` / `乙酸乙烯酯共聚物(EVA)`). | low | linebreak-hyphen-dropped |
| 127 | buct-16492 | 3 | j | Blank after the wide full stop: `52. 5 ℃`, `58. 8 MPa` | low | gone | T: `52.5 ℃`, `74.9 ℃`, `58.8 MPa`, `19.59%`, each as printed (P). M: `digit. digit` 7 → 0. | – | blank-in-decimal |
| 128 | buct-16492 | 3 | j | Hyphens written as U+2011 | low | still there | T: `α‑螺环`, `ε‑己内酯`, `3‑羟基‑2‑螺环`, unchanged (M: U+2011 ×5). | low | odd-hyphen-char |
| 129 | buct-16492 | 7 | f | Tables 3–5: row-group labels on a row of their own or on the middle row | high | gone | T: each label is the first cell of the first row of its group: Table 3 `原材料 \| 沥青 \| 6 kg \| 0.899` … `能耗 \| 蒸汽热能 \| 6.36 MJ \| 0.734`; Table 4 `A 组分 \| 乳化沥青 \| 3.5 kg \| 1.33`; Table 5 `A组分 \| 乳化沥青 \| 11 kg \| 4.18` … `B组分 \| 丙烯酸酯 \| 1.33 kg \| 5.3`. P: checked row by row on three crops: 7 labels that cover more than one row, 7 on the first row of their group; the subtotal row of Table 3 (` \| 原材料 \|  \| 46.8`) has an empty first cell in print as well; 10, 7 and 9 data rows printed, the same in the blocks. | – | table-rowgroup-label-misplaced |
| 130 | buct-16492 | 7 | f | First line of a body paragraph is the last row of Table 5 | medium | gone | T: Table 5 (B098) ends with `总计 \|  \|  \| 31.5`; the line opens P block B099 `如表6 所示，常温干燥型冷涂型涂料的碳排放 31.3 kg CO2e，…`. | – | body-text-in-table |
| 131 | buct-16492 | 7 | d | Three paragraphs cut in front of lines that start `46. 8 kg`, `23. 3 kg`, `31. 3 kg`; the rest typed L | medium | gone | T: B090, B093 and B099 are one P block each, e.g. B090 `…其中原材料碳足迹 46.8 kg CO2e，生产能耗碳足迹1.98 kg CO2e。…`. M: 6 paragraphs, 6 P blocks, no L block (first pass 5 P + 3 L + 1 TAB row). | – | number-dot-line-start-as-list |
| 132 | buct-16492 | 7 | j | Blank after the wide full stop in running text: `48. 8 kg CO2e` | low | gone | T: `48.8 kg CO2e`, `0.899 kg CO2e`, `28.2%、38.9%、31.4%`, `31.7% 和31.2%`; all 23 numbers compared with the picture (P). M: `digit. digit` 23 → 0. | – | blank-in-decimal |
| 133 | buct-16492 | 7 | j | Subscripts flattened: `CO2e`, `CO2排放` | low | still there | T: `48.8 kg CO2e`, `CO2排放主要来自原材料中的大豆油`, unchanged (the table headers still have `CO₂排量/（kg CO2e）`). | low | subscript-flattened |
| 134 | buct-16492 | 7 | j | Line-end hyphen kept with a blank: `two com‑ ponent` | low | still there | T: B097 `water‑in‑oil two com‑ ponent cold‑applied coatings`, unchanged. | low | linebreak-hyphen-kept |
| 135 | buct-16492 | 7 | j | Hyphens written as U+2011, with blanks in `epoxy ‑ based two ‑ component` | low | still there | T: `non‑cured`, `epoxy ‑ based two ‑ component`, unchanged (M: U+2011 ×8). | low | odd-hyphen-char |
| 136 | buct-16492 | 9 | i | REF blocks cut between the Chinese and the English version and joined to the next entry ([2]–[5]) | medium | gone | T: B123 = [2], B124 = [3], B125 = [4], each with its Chinese and its English version and ending `（in Chinese）`; B122 = [1] as before. P: one box per entry in the overlay. | – | reference-entries-cut-and-joined |
| 137 | buct-16492 | 9 | i | Last line `13-17.` of [5] is a REF block of its own | medium | gone | T: B126 `(runs over pages 9-10)` = [5]: `…中国建筑防水，2020（8）： 13-17. LIU Z Y，…2020 （8）：13-17. （in Chinese）`; [6] is the next block (T of p10). M: 5 entries begin on the page, 5 REF blocks (first pass 6). | – | reference-entry-cut |
| 138 | buct-16492 | 9 | j | Line-end hyphen kept with a blank: `Materi‑ als`, `Chemi‑ cal` | low | still there | T: `Materi‑ als`, `Chemi‑ cal`, unchanged; B126, which now holds the p10 part of [5], adds `water‑ proof`. | low | linebreak-hyphen-kept |
| 139 | buct-16492 | 9 | j | Hyphens written as U+2011 | low | still there | T: `non‑curing`, unchanged (M: U+2011 ×5 in the output of the page, 3 in the first pass; the two more come with the p10 part of [5]). | low | odd-hyphen-char |

## 3. New findings

### 3.1 On the 20 pages

4 new findings, 0 of them a regression, 4 missed before; all 4 are low. `regression` would mean: right in the first pass, wrong now. `missed before` means: wrong in both passes and not in the first report.

| # | paper | page | block(s) | cat | what the page shows (P) | what the program has (T) | severity | cause | kind | how I know |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N1 | hgxb-44600 | 5 | B052 | j | `在压缩机端应满足气缸-阀腔热动力模型` (the line is justified; the dash stands inside the compound term) | `在压缩机端应满足气缸- 阀腔热动力模型 [27, 28]`: a blank after the dash, inside the term | low | blank-around-hyphen | missed before | M: the same text is in the saved output of the first pass (B052 identical) |
| N2 | buct-16450 | 5 | B079, B080, B086, B088 | j | `Euler-Maruyama`, `Tamed-Euler` in references [1], [2], [5], [7] (justified lines) | `Euler ⁃ Maruyama` (three times), `Tamed ⁃ Euler`: a blank on both sides of the hyphen (M: 4 on the page; [6] has `Euler⁃Maruyama`) | low | blank-around-hyphen | missed before | M: the four blocks are identical to the first pass; the first report named only the hyphen character (finding 61) |
| N3 | buct-16470 | 12 | B128 | j | Reference [6]: `…by manual- and digital-` / `computer methods` | `by manual ⁃ and digital ⁃ computer methods`: a blank in front of each hyphen | low | blank-around-hyphen | missed before | M: the block is identical to the first pass (then B135) |
| N4 | buct-16480 | 7 | B104 | j | Reference [1], English version, on p8: the page range is broken at the line end, `217-` / `223.` | `2020，56（17）：217- 223. （in Chinese）`: a blank inside the page range | low | linebreak-hyphen-kept | missed before | M: the same string is in the saved output of the first pass (then B109); P: p8, one crop |

**Regressions.** The change made two things worse, and both are in section 2, not here, because each belongs to a cause that the first report had already counted on that page (one cause once per page):

- **Finding 40, buct-16450 p4, formula-structure-lost.** In the first pass the denominator of an exponent 1/2 stood unmarked on the base line (`Δ 2 + Δ^γ`), which a reader could see was broken. Now it carries the raised mark and its numerator stands elsewhere, so the block text states a square where the page has a root: `+ Δ^2 + Δ^γ （28）` (P: Δ^{1/2} + Δ^γ), `( [ t(1 - t) ]^2 X ^2 (t) - 2X ^5 (t) )dt` in (32) (P: [t(1−t)]^{1/2}X²(t)), `2 ]^2ds` (P: ]^{1/2}ds). How I know: M, the diff of the two saved outputs shows 9 `^` added and 3 removed on this page; P, three crops of the formulas.
- **Finding 115, buct-16480 p7, figure-font-undecodable.** In the first pass the garbage from Fig. 11–13 was typed FIG; now three blocks typed P hold `9` each (the axis letter `X`, shifted) and stand in the body of section 4.4. How I know: M, block types of the page P 4 → 7, FIG 3 → 0; P, the overlay draws B093, B095 and B097 on the axis letter `X` of the three plots.

Checked without a finding on any of the 20 pages (how: M = comparison of the two saved outputs, P = picture):

- **Order of blocks.** M (`crops-Z2/order2.py`): on 20 of 20 pages the blocks that can be matched to a block of the first pass come in the order of the first pass. 5 blocks have no match: the four remainders of figure garbage, which stand where the garbage stood, and reference [5] of buct-16492 p9, the last block of its page, most of whose text now comes from p10. P: merged blocks stand where their first part stood (overlays).
- **Text in no block or in the wrong block.** M: taking every character of the first-pass output of a page as a multiset, the only characters missing now are garbage from the figure-label font, the accented letters that stood for brackets, the private-use code point, and on buct-16480 p7 the head of reference [2], which was wrongly in the block of [1] and is now in its own block on p8. No readable character of the 20 pages was lost.
- **Headings on the 20 pages.** 28 H blocks, the same text and level as in the first pass (M); no body line or formula row became a heading, none is missing (P).
- **Section of each block.** M: no block that can be matched by its text carries another section than in the first pass (0 changes on 20 pages).
- **Merged paragraphs.** The 6 paragraphs in which a P block and one or two L blocks (once also a TAB row) became one P block read on in the printed order at all 7 joins (P); no printed list or new paragraph was merged into a paragraph (the 20 pages have no printed list; the ten numbered conclusions are still one P block each).
- **Reference entries.** Nothing that is not part of an entry was merged into one: not at a column break (hgxb-44600 p13, buct-16450 p5 with Fig. 1 between [2] and [3], buct-16470 p12), not at a page break (hgxb-44600 p13/p14, buct-16450 p5/p6, buct-16480 p7/p8, buct-16492 p9/p10), and not after the last entry of a list (buct-16470 p12, [12]).
- **Decimals.** M: 58 places where the first pass had a blank between a full stop and a digit; all are joined now (0 left). P: each of the 58 is a decimal, a digit group of a DOI or a lemma number on the page; no sentence end was glued to a following number. M: `digit.digit` 132 → 190, exactly 58 more; a full stop behind a letter is treated as before (`Fig. 1`, `et al. 3D`: 24 places in both passes).
- **Greek letters and symbols.** The letters Δ α γ δ ε θ λ π τ φ ϕ ρ and the signs ≤ ≥ ∈ ∧ ∨ ∑ ∫ ∂ ∇ ∞ stand where they stood (M: blocks identical or changed only as listed in section 2). New characters are right: `‖` for the norm bars, `{`, `[`, `]` for tall brackets.
- **Pieces left out with the undecodable font.** M: what was dropped is `'&&%`, `"! "!`, `:�N` (twice), `MO` (twice) with one of two `∆`, `C �"&.`, `C.3% : : ��E%0" � �D3% :`, `3%` and `B%` (three times each). None of it was readable as printed. Nothing readable went with it; the figure text itself was already absent in the first pass.
- **First pages.** Title, authors, affiliations, abstract, keywords, classification and DOI line, footnotes: the blocks are identical to the first pass on 5 of 5 pages, except for the blanks removed in the DOI line (4 pages) and in the abstract of buct-16470 (`31.6%~51%`).

### 3.2 Seen on neighbour pages (outside the 20 pages, not counted)

What follows the reference list is on no reviewed page. I ran the tool for the pages that hold it and looked at a PDF crop of each; the last two rows of the table rest on the tool output alone. These pages have no overlay and were not reviewed line by line.

| paper | page | block(s) | what the page shows (P) | what the program has (T) | first pass | my grade |
| --- | --- | --- | --- | --- | --- | --- |
| buct-16450; buct-16470; buct-16480; buct-16492 | 6; 13; 9; 16 | B092; B135; B123; B214 | After the last reference: the English title of the paper in bold display type, then the English authors, affiliations, abstract, key words and the editor's note | The English title is typed H level 1 and is a new last entry of the outline that the tool prints with every page of the paper, e.g. `B135 L1 p13 A shortcut digital twin model for flexible distillation towers based on the adapted Edmist…`; the five or six blocks after it carry it as their section | M: the outline had one entry fewer in each of the four papers (6, 18, 17, 16 entries; now 7, 19, 18, 17), so the title was not a heading. How it was typed I cannot say: the output of these pages was not saved in the first pass | low: a title typed as a section heading; the outline shows a level-1 section that the paper does not have. In return the English abstract and what stands with it are not filed under `参考文献：` |
| buct-16470; buct-16480; buct-16492 | 13; 9; 16 | B138; B126; B217, B218 | The English affiliation is printed in two or three lines; the second and third begin with `2.` and `3.` | Each of these lines is a block of its own typed L, e.g. `2. College of Chemical Engineering，Beijing University of Chemical Technology，Beijing 100029，China）` (4 lines, 4 L blocks) | not known (pages not saved); the same cause as finding 121, which is unchanged | medium (number-dot-line-start-as-list): the rule no longer cuts body paragraphs at a decimal, but it still cuts where a word follows the number and the full stop |
| buct-16470; buct-16492 | 13; 16 | B140; B220 | buct-16492 p16: `（责任编辑：李 蕾）` stands on a line of its own at the right margin, below the key words (buct-16470 p13: outside my crop) | Joined to the key-words block: `…two-layer solution （责任编辑：于少云）`, `…life cycle assess‑ ment （责任编辑：李 蕾）`. On buct-16450 p6 (B097) and buct-16480 p9 (B129) the note is a block of its own | not known (pages not saved) | medium: two printed paragraphs in one block |
| hgxb-44600 | 14 | B135 | Reference [21]: `One-dimensional fluid–` / `structure interaction models` (the dash ends the line) | `One-dimensional fluid– structure interaction models`: a blank after the dash | not looked at in the first pass | low (linebreak-hyphen-kept) |
| buct-16450 | 3 | B056 | not read on a crop | The last block of the page is typed EQ with the label `Eq. (24)` and ends with running text: `…（24）由φ^-1 (KΔ^-1 2 ) = R，故对于∀s ≤θ^Δ R，Δ ∈(0，1]，` | my first report (finding 43) names B056 of p3 as a P block that ends `Δ ∈(0，1]，`; its full text was not saved | medium (body-text-in-formula-block), with the reserve that the comparison rests on one line of my first report |
| buct-16480 | 4 | B060 | not read on a crop | The last block of the page, which holds formula (12) and the line `为保证路径的动态可行性，在B 样条优化中引`, is typed P | M: in the saved output of the first pass this line was the last row of a TAB block | better than before; the sentence is still cut at the page break (finding 109) |

Also seen there, and right: the English abstract is typed ABS and complete on 4 of 4 last pages; the last entry of each of the five reference lists holds only its own text (T: hgxb-44600 p14 [30], buct-16450 p6 [10], buct-16470 p12 [12], buct-16480 p9 [19], buct-16492 p15 [91]); every entry on the neighbour pages I printed is one REF block (hgxb-44600 p14: 11 of 11; buct-16450 p6: 3 of 3; buct-16480 p8 and p9: 19 of 19 with [1] and [15] running over the page breaks).

## 4. Counts per page, now

Left of each slash: what the page shows (P, my count, as in the first report). Right: blocks of that type in the tool output now (M). Where the number of blocks differs from the first pass, the old number follows in brackets.

| paper | page | body paragraphs on the page / para blocks | headings / heading blocks | captions / caption blocks | display formulas / equation blocks | tables / table blocks | reference entries / reference blocks | note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hgxb-44600 | 1 | 0 / 9 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | all 9 P blocks are front matter |
| hgxb-44600 | 5 | 6 / 6 | 2 / 2 | 2 / 2 | 0 / 1 | 0 / 0 | 0 / 0 | the EQ block holds sub-figure labels |
| hgxb-44600 | 9 | 2 / 2 | 0 / 0 | 1 / 1 | 1 / 1 | 0 / 0 | 0 / 0 | 4 L blocks are sub-figure labels |
| hgxb-44600 | 13 | 6 / 6 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 20 / 20 (24) | one REF block per entry now |
| buct-16450 | 1 | 6 / 13 | 2 / 2 | 0 / 0 | 1 / 1 | 0 / 0 | 0 / 0 | 5 body + 8 front-matter P blocks; the EQ block is the running head, formula (1) is in a P block |
| buct-16450 | 2 | 32 text runs* / 15 | 1 / 1 | 0 / 0 | 22 / 3 (2) | 0 / 3 (4) | 0 / 0 | the new EQ block is the formula of Lemma 1 (was TAB); also 1 L and 1 FIG block, both formula stretches |
| buct-16450 | 4 | 20 text runs* / 4 | 1 / 1 | 0 / 0 | 14 / 4 | 0 / 1 | 0 / 0 |  |
| buct-16450 | 5 | 5 / 8 | 2 / 2 | 2 / 2 | 2 / 2 (1) | 1 / 2 | 7 / 7 | the EQ blocks are a caption line and one character of figure text (first pass: a FIG block); 1 TAB block is a formula stretch |
| buct-16470 | 1 | 2 / 10 | 1 / 1 | 0 / 0 | 0 / 1 | 0 / 0 | 0 / 0 | 2 body + 8 front-matter P blocks; the EQ block is the running head |
| buct-16470 | 2 | 8 (10 text runs*) / 10 | 2 / 2 | 1 / 1 | 14 / 4 | 0 / 0 | 0 / 0 | 1 EQ block is a body line + figure garbage |
| buct-16470 | 7 | 2 / 2 | 0 / 0 | 4 / 4 | 0 / 0 (1) | 3 / 3 | 0 / 0 | no L block and no block of figure garbage any more |
| buct-16470 | 12 | 1 / 1 | 1 / 1 | 2 / 2 | 0 / 0 (1) | 1 / 1 | 12 / 12 (14) | no block of figure garbage any more |
| buct-16480 | 1 | 4 / 11 | 1 / 1 | 0 / 0 | 0 / 2 | 0 / 0 | 0 / 0 | 4 body + 7 front-matter P blocks; EQ blocks = running head, author line |
| buct-16480 | 2 | 7 (9 text runs*) / 8 | 3 / 3 | 2 / 2 | 4 / 0 (2) | 0 / 1 | 0 / 0 | formulas (1), (2) are in P blocks; the TAB block holds formulas (3), (4) and two paragraphs; no block of figure garbage any more |
| buct-16480 | 5 | 6 (7 text runs*) / 7 | 3 / 3 | 3 / 3 | 1 / 0 (1) | 2 / 2 (1) | 0 / 0 | formula (13) is in a P block; Table 1 is a TAB block now |
| buct-16480 | 7 | 4 / 7 (4) | 2 / 2 | 3 / 3 | 0 / 0 | 0 / 0 | 1 / 1 | 3 of the 7 P blocks are figure garbage (`9`); no L and no FIG block any more |
| buct-16492 | 1 | 3 / 11 | 1 / 1 | 0 / 0 | 0 / 2 | 0 / 0 | 0 / 0 | 3 body + 8 front-matter P blocks; EQ blocks = running head, half of the author line; 1 L block = affiliation line |
| buct-16492 | 3 | 5 / 5 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | no L block any more (first pass 2) |
| buct-16492 | 7 | 6 / 6 (5) | 1 / 1 | 3 / 3 | 0 / 0 | 3 / 3 | 0 / 0 | no L block any more (first pass 3) |
| buct-16492 | 9 | 9 / 9 | 3 / 3 | 0 / 0 | 0 / 0 | 0 / 0 | 5 / 5 (6) | one REF block per entry now |
| all | 20 | n/a / 150 (146) | 28 / 28 | 23 / 23 | 59 / 21 (24) | 10 / 16 | 45 / 45 (52) |  |

\* Text runs = stretches of running text between two display formulas, counted as in the first report.

Blocks of every type on the 20 pages (M), first pass → now: TITLE 5 → 5, H 28 → 28, ABS 6 → 6, P 146 → 150, L 14 → 7, CAP 23 → 23, TAB 16 → 16, FIG 5 → 1, EQ 24 → 21, FN 9 → 9, REF 52 → 45; all 328 → 311.

Where the 59 printed display formulas are now (P and T):

| place | first pass | now |
| --- | --- | --- |
| in an EQ block of its own | 2 | 3 |
| in an EQ block shared with other formulas or with sentences | 21 | 21 |
| inside a P block | 16 | 16 |
| inside a TAB block | 14 | 13 |
| spread over blocks of different types | 4 | 4 |
| inside a FIG block | 1 | 1 |
| inside an L block | 1 | 1 |
| all | 59 | 59 |

The one formula that moved is the formula of Lemma 1 on buct-16450 p2 (TAB → EQ).

What the blocks of four types hold now (M for the number of blocks, P for the content):

| type | first pass | now | of these, now |
| --- | --- | --- | --- |
| EQ | 24 | 21 | 3 hold exactly one display formula (hgxb-44600 p9 B078, buct-16470 p2 B026, buct-16450 p2 B028); 7 hold formula material merged with other formulas or sentences, or only a fragment; 11 hold no display formula: 4 running heads, 2 author lines, 1 caption line, 1 group of sub-figure labels, 1 body line with figure garbage, 1 body line, 1 character of figure text (`∆`). Gone: 4 blocks of figure garbage; the table typed EQ is a TAB block now |
| TAB | 16 | 16 | 10 are the 10 printed tables (first pass 9 of 10); 6 are stretches of formulas and sentences (first pass 7) |
| L | 14 | 7 | 0 are printed lists: 5 are sub-figure labels, 1 is a formula, 1 is an affiliation line that begins with `3.` (first pass: 8 lines that begin with a number and a full stop; the 7 body lines among them are part of their paragraphs now) |
| FIG | 5 | 1 | 1 is a formula with a sentence (buct-16450 p2 B038); the 4 blocks of figure garbage are gone, but a remainder of them is typed EQ (buct-16450 p5) and P (buct-16480 p7, three blocks) |

## 5. Category by severity of everything that is left

Left = still there + changed + worse + new = 98 + 14 + 2 + 4 = 118. The last column is the number of findings of the category in the first report.

| category | high | medium | low | all left | first pass |
| --- | --- | --- | --- | --- | --- |
| a reading order | 0 | 0 | 0 | 0 | 0 |
| b lost or wrongly kept text | 1 | 0 | 0 | 1 | 1 |
| c headings and sections | 0 | 1 | 2 | 3 | 3 |
| d paragraph integrity | 0 | 11 | 0 | 11 | 15 |
| e captions | 0 | 2 | 2 | 4 | 4 |
| f tables | 1 | 1 | 2 | 4 | 9 |
| g formulas | 15 | 14 | 0 | 29 | 32 |
| h text inside figures | 2 | 5 | 2 | 9 | 9 |
| i footnotes and references | 0 | 0 | 5 | 5 | 11 |
| j text fidelity | 2 | 0 | 42 | 44 | 47 |
| k front matter of first page | 0 | 3 | 5 | 8 | 8 |
| all | 21 | 37 | 60 | 118 | 139 |

## 6. Causes of what is left

Count = number of findings left, which is the number of pages, because a cause is counted once per page. “First pass” is the number of findings with that cause in the first report.

| group | cause | pages | count | first pass | worst severity | states | what a note writer loses |
| --- | --- | --- | --- | --- | --- | --- | --- |
| display mathematics | formula-structure-lost | hgxb-44600 p9; buct-16450 p2/p4/p5; buct-16470 p2; buct-16480 p2/p5 | 7 | 7 | high | 5 still there, 1 changed, 1 worse | Stacked fractions, limits, exponents and index sums arrive as a flat run of tokens in another order; a formula copied into notes states a different relation. Worse on buct-16450 p4: an exponent 1/2 now reads `^2`. |
| display mathematics | math-region-mistyped | buct-16450 p2/p4/p5; buct-16480 p2 | 4 | 4 | high | 3 still there, 1 changed | A stretch of display formulas and the sentences between them is typed TAB, FIG or L and cut into cells; lemmas, theorems and assumptions sit in table rows. 8 such stretches are left of 9. |
| display mathematics | radical-lost | hgxb-44600 p9; buct-16450 p4; buct-16470 p2 | 3 | 3 | high | 3 still there | The root sign leaves no trace: √(K/ρ) reads as K/ρ, S = √(…) − 0.5 as a plain product, ⁴√(r/3) as `3`. |
| display mathematics | exponent-unmarked | buct-16450 p4/p5 | 2 | 2 | high | 2 still there | An exponent stands on the base line (`2-10`, `2r4`): 2⁻¹⁰ reads as 2 − 10. |
| display mathematics | slash-lost | buct-16450 p4/p5 | 2 | 2 | high | 2 still there | `1/3` arrives as `1 3`: a rate, a bound or a table row label is no longer a number. |
| display mathematics | equation-number-lost | buct-16450 p2 | 1 | 1 | high | 1 still there | The number `（8）` is in no block and `（9）` stands away from its formula; a later pointer to formula (8) finds nothing. |
| display mathematics | formula-in-paragraph | buct-16450 p1/p2/p4; buct-16470 p2; buct-16480 p2/p5 | 6 | 6 | medium | 6 still there | A display formula is glued into the paragraph with its number; there is no formula block to cite, and the text after it runs on. |
| display mathematics | body-text-in-formula-block | buct-16450 p4; buct-16470 p2 | 2 | 2 | medium | 2 still there | Sentences of the body or of a proof are inside a block typed EQ. |
| display mathematics | formula-split | buct-16450 p4; buct-16470 p2 | 2 | 2 | medium | 2 still there | One formula is spread over two or three blocks of different types. |
| display mathematics | formulas-merged | buct-16450 p4; buct-16470 p2 | 2 | 2 | medium | 2 still there | Several numbered formulas share one EQ block and one label such as `Eq. (26)-(31)`. |
| display mathematics | formula-fragment-as-block | buct-16450 p2 | 1 | 1 | medium | 1 still there | A stray numerator or a subscript is a block of its own. |
| display mathematics | norm-bar-displaced | buct-16480 p2 | 1 | 0 | medium | 1 changed | The norm bars are `‖` now, but the closing bar of ‖p − p_goal‖ stands inside the next phrase, so the norm is not closed where it ends. |
| figures | figure-font-undecodable | buct-16450 p5; buct-16470 p2/p7/p12; buct-16480 p2/p5/p7 | 7 | 7 | high (2 high, 4 medium, 1 low) | 6 changed, 1 worse | Labels inside vector figures of the BUCT papers are in no block: legends, sub-figure labels, the eight boxes of a flow chart, the feed conditions of a flow sheet. Most garbage from these labels is gone; a remainder is typed EQ (`∆`), stands behind a body line inside an EQ block, or is typed P (`9`, three times). |
| figures | figure-text-raster | hgxb-44600 p5/p9 | 2 | 2 | medium (1 medium, 1 low) | 2 still there | Text that is part of a raster picture is in no block: annotation labels on photos, and on hgxb-44600 p9 all values printed in Fig. 7. |
| figures | caption-tail-cut | buct-16450 p5 | 1 | 1 | medium | 1 still there | The last line of a caption is a separate block typed EQ. |
| figures | subfigure-labels-as-equation | hgxb-44600 p5 | 1 | 1 | medium | 1 still there | Four sub-figure labels are one EQ block with their lines interleaved. |
| figures | subfigure-label-as-list | hgxb-44600 p5/p9 | 2 | 2 | low | 2 still there | A sub-figure label is typed L. |
| paragraphs, floats and page breaks | sentence-cut-at-page-break | buct-16450 p4; buct-16480 p1/p2/p5 | 4 | 4 | medium | 4 still there | A sentence that runs over a page break is two blocks, sometimes with other blocks between them. |
| paragraphs, floats and page breaks | float-in-wrong-section | buct-16450 p5; buct-16470 p12; buct-16480 p2 | 3 | 3 | medium (1 medium, 2 low) | 3 still there | A figure or table printed at a column top carries the section that follows it in print: the reference list, the conclusions, the next subsection. |
| paragraphs, floats and page breaks | paragraph-cut-by-float | buct-16470 p2; buct-16480 p2/p5 | 3 | 3 | medium | 3 still there | A paragraph that continues in the next column below a figure or table is two blocks with the float blocks between; the second can be one word (`棒性。`). |
| paragraphs, floats and page breaks | paragraphs-joined | buct-16450 p1/p2/p4 | 3 | 3 | medium | 3 still there | Two printed paragraphs (assumption 1 and assumption 2, a lemma and its lead-in) are one block. |
| paragraphs, floats and page breaks | paragraph-cut | buct-16450 p5 | 1 | 1 | medium | 1 still there | One paragraph is three blocks, cut around a line that holds stacked fractions. |
| tables | table-cell-split-into-rows | buct-16470 p7 | 1 | 1 | medium | 1 changed | A cell with two printed lines is still two rows. The row label is now on the first of the three rows, so they can be read together, but the values of the other two columns stand on a row without label. |
| tables | table-header-merged-cells | buct-16450 p5; buct-16470 p12 | 2 | 3 | low | 2 still there | A header cell that spans rows or columns stands on a row of its own; values are in the right columns. |
| first page | author-line-as-equation | buct-16480 p1; buct-16492 p1 | 2 | 2 | medium | 2 still there | The author line, or its second half, is typed EQ; on buct-16492 the cut falls inside a name (高 \| 乾). |
| first page | number-dot-line-start-as-list | buct-16492 p1 | 1 | 5 | medium | 1 still there | An affiliation line that begins with `3.` is a block of its own typed L. The body paragraphs that were cut at a decimal are whole again. |
| first page | footnotes-joined | hgxb-44600 p1; buct-16450 p1; buct-16470 p1; buct-16480 p1; buct-16492 p1 | 5 | 5 | low | 5 still there | The notes at the foot of the first page are one FN block. |
| first page | masthead-kept | hgxb-44600 p1; buct-16450 p1; buct-16470 p1; buct-16480 p1; buct-16492 p1 | 5 | 5 | low | 5 still there | Three of six running-head pieces of the first page are blocks, one typed EQ. |
| characters | subscript-flattened | hgxb-44600 p9; buct-16450 p1/p2/p4/p5; buct-16470 p2/p7; buct-16480 p2/p5/p7; buct-16492 p7 | 11 | 11 | low | 11 still there | Subscripts stand on the base line (`Keff`, `x0`, `XΔ`, `CO2e`); usually still readable. |
| characters | odd-hyphen-char | buct-16450 p1/p5; buct-16470 p7/p12; buct-16480 p1; buct-16492 p3/p7/p9 | 8 | 8 | low | 8 still there | Hyphens are U+2043 or U+2011, so a search for `Euler-Maruyama` with a plain hyphen fails. |
| characters | linebreak-hyphen-kept | buct-16450 p1/p5; buct-16470 p1/p12; buct-16480 p7; buct-16492 p7/p9 | 7 | 6 | low | 6 still there, 1 new | A word or a page range broken at a line end keeps hyphen and blank (`equa⁃ tions`, `217- 223`). |
| characters | blank-in-doi-and-address | buct-16450 p1; buct-16470 p1; buct-16480 p1; buct-16492 p1 | 4 | 0 | low | 4 changed | What is left of the blank after the wide full stop: the DOI reads `10.13543/j. bhxbzr. 2026.03.015` and the address `langq@ buct. edu. cn`; neither can be copied as it stands. Decimals are right now. |
| characters | blank-around-hyphen | hgxb-44600 p5; buct-16450 p5; buct-16470 p12 | 3 | 0 | low | 3 new | A hyphen inside a compound has a blank beside it where the printed line is spaced out (`Euler ⁃ Maruyama`, `气缸- 阀腔`). |
| characters | math-font-lost | buct-16450 p1/p2/p4 | 3 | 3 | low | 3 still there | Double-struck and script letters arrive as plain letters (`∈R`). |
| characters | blank-inside-word | hgxb-44600 p13; buct-16450 p2 | 2 | 2 | low | 2 still there | A blank inside a word (`fl uid`, `It ô`). |
| characters | linebreak-hyphen-dropped | hgxb-44600 p1; buct-16492 p3 | 2 | 2 | low | 2 still there | A real hyphen or dash at a line end is dropped (`peakto-peak`, `乙烯乙酸乙烯酯`). |
| characters | overbar-detached | buct-16450 p2/p4 | 2 | 2 | low | 2 still there | An overbar arrives as `Xˉ` in one block and `^-X` in another for the same symbol. |

Causes of the first report that are left under their name on no page (9): blank-in-decimal (buct-16450 p1/p2; buct-16470 p1/p7/p12; buct-16480 p1/p5/p7; buct-16492 p1/p3/p7; a remainder is left as blank-in-doi-and-address on buct-16450 p1; buct-16470 p1; buct-16480 p1; buct-16492 p1); body-text-in-table (buct-16492 p7); bracket-pieces-as-letters (buct-16450 p2/p4; buct-16480 p2); norm-bar-as-private-use-char (buct-16480 p2; a remainder is left as norm-bar-displaced on buct-16480 p2); reference-cut-at-page-break (hgxb-44600 p13); reference-entries-cut-and-joined (buct-16480 p7; buct-16492 p9); reference-entry-cut (hgxb-44600 p13; buct-16470 p12; buct-16492 p9); table-rowgroup-label-misplaced (buct-16470 p12; buct-16492 p7); table-typed-as-equation (buct-16480 p5).

How the causes hang together now, as far as picture and tool output show it (the mechanism behind each is inferred; the program's code was not read):

- **Display mathematics** holds 19 of the 21 high findings that are left (12 causes). As in the first pass, at least one of them occurs on every page that has a display formula (8 of 8). The change touched this group in three places: pieces of tall brackets are brackets now (3 findings gone); the norm bars are `‖` (formula (2) of buct-16480 p2 reads as printed, one closing bar is still displaced); and raised marks were added and removed on buct-16450 p4, which made that page worse (finding 40). Everything else in this group is as it was.
- **Raised marks.** M: 189 `^` in the output of the 20 pages (first pass 180). P and T: 47 of them stand in front of something that is not raised on the page: a numerator of a stacked fraction, a sign or letter on the base line next to a fraction, an overbar, a subscript. All of these are on six of the seven pages with formula-structure-lost; outside formulas (author lines, powers of ten in tables) every mark is right. Table in section 7.
- **The figure-label font of the BUCT papers.** The labels are still not decoded, so figure text is absent as before. What changed is the garbage: of 10 places on 7 pages where it reached the blocks, 5 are clean (buct-16470 p7, p12; buct-16480 p2 twice, p5); at 5 a remainder is left (buct-16450 p5 `∆` typed EQ; buct-16470 p2 behind a body line; buct-16480 p7 `9` typed P, three times). M: U+FFFD 11 → 4.
- **A line that begins with a number and a full stop.** 7 of the 8 lines of the first pass are part of their paragraph again (6 paragraphs). The eighth, the affiliation line `3. 中铁投资集团有限公司…`, is still an L block, and so are four English affiliation lines on last pages (section 3.2): the rule now spares a number that goes on as a decimal, not a number followed by a full stop and a word.
- **Cells that span rows.** Labels of row groups are on the first row of their group (7 of 7 labels, 4 tables). Left over from the same picture: a cell with two printed lines is two rows (Tables 8 and 9 of buct-16470), and a header cell that spans rows or columns is on a row of its own in 2 tables (Table 1 of buct-16450, Table 14 of buct-16470; repaired in Tables 8 and 9).
- **Floats at a column top.** Unchanged: paragraph-cut-by-float (buct-16470 p2; buct-16480 p2/p5) and float-in-wrong-section (buct-16450 p5; buct-16470 p12; buct-16480 p2).
- **Reference entries.** All three causes of the first report are gone: 45 of 45 entries of the 20 pages are exactly one REF block (first pass 33 of 45).
- **The wide full stop.** Decimals, lemma numbers and the digit groups of DOIs are joined (M: 58 of 58 places). The blank is left where a letter stands on one side: inside DOIs and e-mail addresses on the four first pages of the BUCT papers.

The five causes that now do the most damage to a note writer (same ranking as in the first report: what changes the content of a note comes first, then how many pages are touched):

1. **formula-structure-lost** (hgxb-44600 p9; buct-16450 p2/p4/p5; buct-16470 p2; buct-16480 p2/p5): buct-16450 p4, formula (28) ends `+ Δ^2 + Δ^γ （28）` where the page has Δ^{1/2} + Δ^γ; the model equation (32) has `[ t(1 - t) ]^2 X ^2 (t)` where the page has [t(1−t)]^{1/2}X²(t).
2. **math-region-mistyped** (buct-16450 p2/p4/p5; buct-16480 p2): buct-16480 p2, formula (3) for U_rep(p) is rows of a TAB block: `2 ^krep( | - ^1 | ) | ，‖ | p - pobs | ‖ | < ρ0` / `Urep ( p) = | ‖ | p - pobs | ‖ | ρ0`.
3. **radical-lost** (hgxb-44600 p9; buct-16450 p4; buct-16470 p2): buct-16470 p2, formula (3) S_{e,i} = √(S_{i,1}(S_{i,N} + 1) + 0.25) − 0.5 arrives as `Se，i = Si，1( Si，N + 1 + 0.25 - 0.5，i ∈C ) （3）`.
4. **figure-font-undecodable** (buct-16450 p5; buct-16470 p2/p7/p12; buct-16480 p2/p5/p7): buct-16470 p7, the feed conditions on the flow sheet of Fig. 5, `温度:339.95 K 压力:2 101.32 kPa 流量:87 600.00 kg/h`, are in no block; buct-16480 p5, the eight boxes of the flow chart of Fig. 7 are in no block; buct-16480 p7, three body paragraphs read `9`.
5. **exponent-unmarked** (buct-16450 p4/p5): buct-16450 p5, `选取小步长Δ = 2-10` for Δ = 2⁻¹⁰.

Next in line are slash-lost (buct-16450 p4/p5; Table 1 of buct-16450 has the row labels `1 3` and `1 2` for α = 1/3 and 1/2) and equation-number-lost (buct-16450 p2). The fourth place of the first report, table-rowgroup-label-misplaced, is gone, and so is number-dot-line-start-as-list as a fault of body paragraphs.

## 7. What works now, and limits

### 7.1 What works now

The same checks as in section 6 of the first report; “first pass” gives the number reported there.

- **Block order.** The blocks follow the printed reading order on 20 of 20 pages (first pass 20 of 20); category a has no finding.
- **Headings.** 28 printed headings on 17 pages, 28 H blocks, same text, level as printed; no body line is typed H and no heading is missed (first pass the same). The outline has one more level-1 entry in each of the four BUCT papers, the English title on the last page (section 3.2).
- **Captions.** 23 printed captions (13 figures, 10 tables), 23 CAP blocks with the right label and with the Chinese and the English line in one block; one still has its last English line cut off (buct-16450 p5).
- **Running heads and page numbers.** None is in a block on the 15 inner pages (15 of 15); on the 5 first pages part of the journal's head is kept (5 of 5). Unchanged.
- **First pages.** TITLE block = printed title 5 of 5; abstract typed ABS and complete 5 of 5 (hgxb-44600 has two); keywords, classification number and DOI present 5 of 5; notes at the page foot typed FN 5 of 5. Unchanged, except that the classification numbers and the digit groups of the DOIs have no blank now (4 of 4 BUCT first pages).
- **Tables.** The 10 printed tables are 10 TAB blocks (first pass 9; Table 1 of buct-16480 was typed EQ). 153 numeric cells: no wrong digit, every numeric cell in its printed column (M: the table blocks differ from the first pass only in the place of labels, in the row breaks of Table 1 of buct-16480 with the garbage dropped behind it, and in the body line that left Table 5 of buct-16492). Powers of ten marked 11 of 11. Labels of row groups on the first row of their group: 7 of 7 (first pass 0 of 7). Data rows that agree with the page row by row, labels included and flattened subscripts apart: 7 of 10 tables (first pass 2 of 10); not Tables 8 and 9 of buct-16470 (split cell) and not Table 1 of buct-16450 (row labels `1 3`, `1 2`). Header cells that span rows or columns on a row of their own: 2 tables (first pass 4).
- **Paragraphs cut at a line that begins with a decimal.** 0 (first pass 6 paragraphs at 7 lines). The 6 paragraphs are one P block each and read on in the printed order.
- **Paragraphs over a column break.** Joined rightly in 7 of 10 cases (first pass 7 of 10); the same 3 misses, each with a figure or table at the top of the next column.
- **Blocks over a page break.** M: 19 blocks of the reviewed pages are marked as running over a page break (first pass 17); all 19 read rightly on the reviewed page (first pass 16; the seventeenth was the reference block that held parts of two entries). 4 sentences are still cut at a page break (findings 43, 92, 101, 109).
- **Chinese running text.** No wrong, missing or added Chinese character outside formulas (first pass the same). M: no readable character of the first-pass output of any of the 20 pages is missing from the new output (section 3.1).
- **Names with diacritics.** `Hölder`, `ILIUŢĂ`, `RÖßLER`, `HÄFELE`, `LÜTHJE`, `PaïDoussis` are right, as before (the last is stored as i + combining diaeresis).
- **Numbered conclusions.** `（1）` to `（5）` are one P block each on hgxb-44600 p13 and buct-16492 p9 (10 of 10, as before).
- **One-line formulas without fractions.** 10 of the 59 display formulas keep the printed relation apart from subscripts (first pass 9): the nine of the first report and formula (2) of buct-16480 p2, `Fatt ( p) = ∇Uatt = katt‖ p - pgoal ‖ （2）`. Every formula with a stacked fraction, a root, a tall bracket or an index sum that I compared is still altered.
- **References.** 45 of 45 entries are exactly one REF block (first pass 33 of 45): hgxb-44600 p13 20 of 20, buct-16450 p5 7 of 7, buct-16470 p12 12 of 12, buct-16480 p7 1 of 1, buct-16492 p9 5 of 5. Entries with a Chinese and an English version hold both.
- **Decimals.** M: 58 of 58 blanks between a full stop and a digit are gone and no number is wrong for it (P, each place). Left: 8 blanks inside 4 DOIs and 7 blanks inside 3 e-mail addresses.
- **Characters that stood for something else.** M: accented letters for bracket pieces 43 → 0; private-use U+E02E for the norm bar 22 → 0 (`‖` 6 → 28); U+FFFD 11 → 4. Unchanged: U+2043 48 → 48, U+2011 16 → 18 (two more only because a reference block now includes its part on the next page).
- **Faithful to the print, not faults of the program.** As in the first report: `ressure pulsation` (hgxb-44600 p1), `欧氏距离` next to `欧式距离` (buct-16480 p2), straight quotes in `精准支撑"非固化"功能` (buct-16492 p3).

Raised marks, page by page (M for the number of `^` in the output of the page; P and T for the last two columns). A mark counts as “on a raised glyph” when the glyph after it is set above the base line of its own term on the page, also when the raised run is longer than the token (`|x|^l + 1` for |x|^{l+1}) and when the other half of a small fraction is elsewhere.

| paper | page | `^` in the output | on a raised glyph | not raised on the page | what the marks that are not raised stand in front of |
| --- | --- | --- | --- | --- | --- |
| hgxb-44600 | 9 | 2 | 0 | 2 | both in front of numerators of (13): `1 = ^1 + ^1 ∂F (x,p) (13)` |
| buct-16450 | 2 | 43 | 32 | 11 | numerators (`≤^1 2`, `^p - 1 2`, `记^x \|x\|`), the indicator `1` (`k ^1[ tk，tk + 1 )`), `E` (`^E [ sup`), the overbar (`^-X`), a `+` on the base line (`X Δ k ^+ fΔ`) |
| buct-16450 | 4 | 70 | 53 | 17 | numerators (`= ^1 2 ∫0`, `≤^1`), base-line signs and letters next to a fraction (`ln δ ^+ ε ln δ ^Δ ε ln δ ^Δ2λ`, `^ε2α`, `^xθ`, `1 2 ^r`), the overbar, the subscript R (`θ^Δ^R`, new) |
| buct-16450 | 5 | 26 | 20 | 6 | numerators: `γ = λ = ^1 2`, `α = ^1`, `^1 3 和1 2` (three times), and `1 2 ^r` |
| buct-16470 | 1 | 5 | 5 | 0 | author marks, all right |
| buct-16470 | 2 | 14 | 8 | 6 | numerators (`= ^Se，i - 1`, `= ^Ae，i - 1`) and operators on the base line (`H ^V j + 1 ^+ H L j - 1 ^- H V j ^- H L j`); four superscripts of the same formulas are unmarked (`T L j`, `H L j - 1`, `H V j`, `H L j`) |
| buct-16470 | 7 | 11 | 11 | 0 | powers of ten in Tables 7 and 8, all right |
| buct-16480 | 1 | 4 | 4 | 0 | author marks, all right |
| buct-16480 | 2 | 5 | 0 | 5 | numerators and base-line factors: `= ^1 2 ^katt‖`, `2 ^krep( \| - ^1 \| )`; the square of (1) and (3) is unmarked |
| buct-16480 | 5 | 2 | 2 | 0 | the two squares of (13), new and right |
| buct-16492 | 1 | 7 | 7 | 0 | author marks, all right |
| all | 11 pages | 189 | 142 | 47 | the other 9 pages have no `^` |

Against the first pass (M): 180 → 189 marks; 12 were added (1 on buct-16450 p2, 9 on buct-16450 p4, 2 on buct-16480 p5) and 3 were removed (buct-16450 p4). Of the 12 added, 3 read right (`∫0^t`, `x′( )s^2`, `y′( )s^2`); 8 stand on one half of a small fraction 1/2 in an exponent, and the fraction is not expressed: 5 of them state another exponent outright (`Δ^2` twice, `]^2ds`, `]^2`, `X (t)^1`), 3 put the halves side by side (`- ^1^2` twice, `1^2`); 1 marks a subscript (`θ^Δ^R`). The 3 removed stood in front of the true superscript run `+ α`. The block B066 of buct-16450 is printed with p4 and with p5; its 10 marks are in both rows.

### 7.2 Limits

- **Unchanged blocks.** Where a block is identical in both saved outputs (M) I did not collate it against the page a second time character by character; I read it again against the new overlay for order, type, section and extent, and relied on the first pass for its text. A fault that I missed inside such a block in the first pass can therefore still be missed. The four new findings come from patterns that I searched by code this time (a blank beside a hyphen, after a ligature, inside a page range, in front of punctuation).
- **Regression or not.** To call something a regression I need the first-pass output. It is saved for the 20 pages and for three neighbour pages (buct-16480 p3, p4, p8). For the other neighbour pages I can say what the program has now, not whether it is new.
- **Neighbour pages.** Looked at through the tool output, and on a PDF crop where a list ends or a title follows (hgxb-44600 p14, buct-16450 p6, buct-16470 p13, buct-16480 p8 and p9, buct-16492 p15 and p16); without overlay and not line by line. What I saw there is in section 3.2 and is not counted.
- **Raised marks.** Whether a glyph is raised is my reading of the magnified crops; second-level indices are small even at zoom 4.2. The split into “raised” and “not raised” does not say that a formula reads right: on the formula pages most marked runs sit in formulas whose order is lost.
- **Reading the pictures.** The image reader scales every picture to about 1000 pixels. In a whole overlay the block borders, types and numbers can be read, small type cannot; for that I used enlarged halves of four overlays and the PDF crops. I did not enlarge the overlays of the other 16 pages.
- **Counts on formula pages.** The numbers of display formulas and text runs on buct-16450 p2 and p4 are my counts from the picture, as in the first report.
- **Severity.** Three grades moved because of what is left, not because the scale moved: finding 77 high → medium (the row label now stands on the first of the three rows and nothing stands above it), finding 98 high → medium (the bars are real bars; one is displaced), finding 104 medium → low (no garbage; only axis names and tick values are lost). A stricter reader could keep 77 at high, because the values of two columns stand on a row without label.
- **The two `worse`.** Finding 115 is graded worse because of the type (figure garbage as body paragraphs), although less garbage is left than before; finding 40 because the block text now states wrong exponents, although the glyphs that carry the new marks are raised on the page. Both stay at the severity they had.
- **Not assessed.** Bold and italic, font sizes, heading numbering beyond the level, the rectangles of the overlay other than to see which printed lines a block covers, and blanks between Chinese and Latin text or digits (`表11 和表12 中`), in both passes.
- **What the tool shows.** It prints EQ and P blocks on one line; line breaks inside such a block cannot be seen.
- **Causes.** Named by what picture and tool output show; why the program does it is inferred from the pattern, not read in code.

