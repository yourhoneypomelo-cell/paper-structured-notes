# S5 — Rule-based post-processing in MinerU, pymupdf4llm, PDFMathTranslate and pdfplumber

Worker report, 2026-11-30. Source-level read of the non-ML post-processing in four local clones, judged against product version 1.1.0.
Ideas only: every algorithm is described in my own words and no excerpt is longer than six lines.
No ws state was written and no project file was edited; this file is the only output.

## Bottom line

1. **Formula test.** The only rule-based formula logic in the four tools is PDFMathTranslate's per-character test: a font-name regex, a Unicode-category test and a size ratio of 0.79. Measured on 13 local papers, the regex as written is too wide for classification: italic text fonts are 41–98% of what it matches in 10 papers, and it also matches CM bold and typewriter. A narrowed list (CMMI, CMSY, CMEX, MSAM, MSBM, `*Math`, `*Sym`, …) marks 0.2–2.9% of the characters and is usable as positive evidence. Font names fix prose tails, not symbol tables; those need an alignment test first. Size ratio plus baseline direction is the only readable script rule (pymupdf4llm, 0.8); MuPDF's superscript flag alone is unreliable (measured).
2. **Borderless tables.** pdfplumber's text strategy is x-clustering with three anchors (left, right, centre; tolerance 1 pt; at least 3 words), largest-cluster-first overlap removal, one row per text line, then 3 pt snapping, joining and intersection. It is a superset of left-edge clustering, but only works on a cropped table, splits two-line cells and script glyphs into rows (measured once). Take the three-anchor idea and the support threshold, not the whole pipeline.
3. **Three columns.** pymupdf4llm has two readable algorithms with no fixed column count: a bottom-up union of blocks into column rectangles (`column_boxes`) and a top-down stripes-then-columns sweep (`find_reading_order`). The sweep is the direct generalisation of our one-gutter band.
4. **Header levels.** pymupdf4llm takes the most frequent rounded size (by characters) as body, with a floor of 12 pt, and ranks up to six larger sizes. Measured: in all 13 papers the floor wins, section headings (12 pt bold in 8 papers) are missed, and the rotated arXiv stamp (20 pt) takes level 1 in 10 papers.
5. **Text-layer checks.** Per page: pymupdf4llm (U+FFFD in more than 10% of characters and of text area; old OCR layer by font name or invisible text). Per span: MinerU (at least 2 private-use characters and a run of 2 or a share of 5%).
6. **MinerU 4.2.3** keeps paragraph merging, list detection, caption association, the deterministic cross-page table merge, script classification and the txt/ocr decision in the dependency `docvortex`, which is not in the clone. Reading order comes from the layout model. Those behaviours cannot be read here; section 0.2 lists them.

## 0. Conventions

- Paths are relative to each repository root; line numbers refer to the clones in 0.1.
- Excerpts are verbatim except that leading indentation is removed and alignment spaces before a trailing comment are collapsed. A line `…` marks skipped lines.
- How a statement is known: **read** (in the cloned code), **measured** (read-only one-off command on local files, section 7), **inferred** (my conclusion; the gap is named).
- Grades: **A** implementable in stdlib Python from spans with boxes and font names; **B** needs an optional library; **C** not feasible within our constraints.
- Against 1.1.0: **new**, **partly there**, **already there**.

### 0.1 Clones and licences

| Repo | Commit, date | In the clone | Licence stated in the clone |
| --- | --- | --- | --- |
| opendatalab/MinerU | 097de7f6, 2026-11-18, version 4.2.3 (`mineru/version.py`) | `mineru/`, `README.md`, `LICENSE.md`; shallow, depth 1 | `LICENSE.md` L1–3: "MinerU Open Source License" = Apache License 2.0 plus additional terms |
| pymupdf/pymupdf4llm | 6e2675f3, 2026-11-25 | full | `LICENSE` L1–2: GNU AGPL v3; `src/helpers/pymupdf_rag.py` L27–35 adds commercial licensing by Artifex |
| PDFMathTranslate/PDFMathTranslate | 52189770, 2026-11-30 | `pdf2zh/`, `README.md` | no LICENSE file in the clone; README L42–44 is a badge only. The brief says AGPL: not confirmed here |
| jsvine/pdfplumber | af4c1b14, 2026-11-20 | `pdfplumber/`, `README.md` | no LICENSE file in the clone; README L528–534 names licences of other libraries only. The brief says MIT: not confirmed here |

MinerU's additional terms (`LICENSE.md`, read): a separate commercial licence is required when consolidated monthly active users exceed 100 million or monthly revenue exceeds USD 20 million (L5–10); an online service built on MinerU must state prominently that it uses MinerU (L12–14); the licence ends automatically on breach (L16–18). `README.md` L1058–1060 says the same. This version is not AGPL. The sparse list also names `/LICENSE`, but only `LICENSE.md` exists.

### 0.2 What cannot be read in the cloned MinerU Python

`docvortex` is imported in 82 files of `mineru/`; it is not in the clone and not installed on this machine (`find_spec` returns None). A comment in `mineru/backend/analysis/pdf/text/native.py` L638 says part of it runs in Rust. The following behaviours are calls into it and are therefore unread:

| Behaviour asked for | Call site in the clone | Unread implementation |
| --- | --- | --- |
| Joining the lines of one block into paragraph text | `mineru/backend/analysis/pdf/text/content.py` L437 | `docvortex.content.text.merge_text_line_contents` |
| Paragraph merge across blocks, columns, pages; list grouping; caption and footnote association; deterministic cross-page table merge | `mineru/backend/postprocess/document.py` L14 | `docvortex.postprocess.document.model_json_to_middle_json`; `docvortex.content.table.merge_table`, `can_merge_by_structure`, `detect_table_headers` (names re-exported in `mineru/backend/postprocess/table_merge/__init__.py` L4–12) |
| Sub/superscript classification, tight spacing, CJK generated spaces | `mineru/backend/analysis/pdf/text/native.py` L1036–1041, L1185–1186, L1204 | `docvortex.analyzers.pdf.classify_char_script_roles`, `needs_tight_space`, … |
| txt or ocr mode for a document | `mineru/backend/analysis/pdf/pipeline.py` L58–59 | `PDFDocument.classify()` |
| Rule-based "flash" parser (README L53: uses Tagged PDF structure for reading order) | `mineru/backend/analysis/pdf/window.py` L805–810 | `docvortex.analyzers.native.PdfModel` |
| Table recovery from PDF text and vector primitives | `mineru/backend/analysis/pdf/tables.py` L277–312 | `prepare_table_page`, `recover_table_region` |
| Schema of Middle JSON (pages, blocks, fields) | `mineru/types.py` L6–85 | `docvortex.schema` |

Model-aided parts that are readable but not rule-based: title levels and cross-page cell merge by an external LLM (`mineru/backend/postprocess/title_leveling.py`, `mineru/backend/postprocess/table_merge/llm_cell_merge.py`; both off by default, `mineru/config.py` L477–478); reading order from the layout model (lesson C6). No XY-cut exists in the clone: a search for `xy.?cut`, `recursive_xy`, `block_sort` finds nothing.

### 0.3 What 1.1.0 already has (lessons that only repeat it)

| 1.1.0 capability | Lessons that repeat it |
| --- | --- |
| Blocks keep page rectangles in the index | X14 (only the 0–1000 normalisation is different) |
| Side-by-side reading in a band with one gutter | C5 (the multi-gutter sweep is the new part) |
| Paragraph continues over column or page (full last row and no indent, or hyphen plus lower case) | X8, X12 hyphen rules; MinerU's rule is unreadable |
| Next-page table without caption and with equal column count is joined | X4 (header repetition and boundary-row continuation are the new parts) |
| Display formula with its number, number may be a separate piece | F7 |
| Private-use characters count as undecodable per page | O3 (the per-span thresholds are the new part) |
| Repeated headers and footers removed | X11 |
| Bookmarks used for headings | H3 |

---

## 1. Gap 1 — the formula test

None of the four tools classifies a display equation by rules. MinerU takes `display_formula` from its layout model, pymupdf4llm takes the class "formula" from its layout network and renders it as an image (`src/helpers/document_layout.py` L1092–1113), PDFMathTranslate takes `isolate_formula` from a layout model (`pdf2zh/high_level.py` L198–204). The readable rules work per character or per span (read).

### F1 — Font-name pattern for formula characters · Grade A · new

- Source: `pdf2zh/converter.py` L197–215 (read).
- Excerpt (L203, L204, L212):

```python
font = font.split("+")[-1]  # 字体名截断
if re.match(r"\(cid:", char):
…
r"(CM[^R]|MS.M|XY|MT|BL|RM|EU|LA|RS|LINE|LCIRCLE|TeX-|rsfs|txsy|wasy|stmary|.*Mono|.*Code|.*Ital|.*Sym|.*Math)",
```

- Algorithm: the subset tag is cut off (everything up to the last `+`). A character whose text is pdfminer's undecoded placeholder `(cid:N)` is a formula character. Otherwise the font name is tested with `re.match`, which anchors at the start and is case-sensitive, against a user regex (`--vfont`, `pdf2zh/pdf2zh.py` L54–59, default empty) or the default above. The default accepts names that begin with `CM` followed by any character except `R`, with `MS`, any one character and `M`, with `XY`, `MT`, `BL`, `RM`, `EU`, `LA`, `RS`, `LINE`, `LCIRCLE`, `TeX-`, `rsfs`, `txsy`, `wasy` or `stmary`, and names that contain `Mono`, `Code`, `Ital`, `Sym` or `Math` anywhere.
- Purpose in the source: decide what the translator must leave untouched. Hence the width: italic and monospace text is protected too.
- Inferred (the source does not explain the prefixes): `MS.M` = MSAM/MSBM, `EU` = Euler, `LA` = LASY, `RS` = RSFS, `MT` = MathTime, `RM` = RMTMI.
- Measured (M1, M2; 13 local papers, PyMuPDF 1.27.2.3):
  - PyMuPDF span font names carry no subset tag (0 names with `+`); pdfminer and pdfplumber names do, so strip defensively.
  - The pattern matches 0.7–9.9% of all characters. In 10 papers the italic text font is 41–98% of the match (`NimbusRomNo9L-ReguItal`, `TimesNewRomanPS-ItalicMT`, `LMRoman10-Italic`). `CM[^R]` also matches `CMBX9/10/12` (bold text, 323 characters in one paper) and `CMTT10` (175).
  - Without the italic, monospace and CM text faces the match is 0.2–2.9% of the characters: `CMMI*`, `CMSY*`, `CMEX*`, `CMMIB*`, `MSAM10`, `MSBM10`, `CambriaMath`, `Cambria Math`, `SymbolMT`, `LibertineMathMI*`, `txsys`, `DejaVuMathTeXGyre`.
  - Missed math fonts: `rtxmi` (90 characters), `LinLibertineI7` and `LinLibertineI` (340), `dsrom10`; and `CMR*` by design. `CMR10` alone has 141–891 characters in each of the seven LaTeX papers set in Times, where it can only come from math mode (digits, brackets, operators; inferred from the font, not checked glyph by glyph).
  - Fonts without usable names occur: `Type3 (962 0 R)` (367 characters), `TT94o00` (1302).
- For us: use a narrowed list as positive evidence, never the default as is. Narrowing (ours, inferred): keep `CMMI|CMSY|CMEX|CMMIB|CMBSY`, `MS.M`, `EU`, `RS|rsfs`, `LA`, `txsy`, `wasy`, `stmary`, `.*Math`, `.*Sym`; drop `.*Ital`, `.*Mono`, `.*Code` and the other `CM` faces; count `CMR*` as math only when the document's dominant font does not start with `CM`; count an italic span only when it holds one or two letters. A block needs positive evidence to be an equation, which removes prose tails. The rule is silent on the pdftotext path, on Type3 or renamed fonts and on OCR layers; F2 is the fallback there.

### F2 — Character classes that mark a formula character · Grade A · partly there

- Source: `pdf2zh/converter.py` L216–231 (read).
- Excerpt (L225–227):

```python
unicodedata.category(char[0])
in ["Lm", "Mn", "Sk", "Sm", "Zl", "Zp", "Zs"]  # 文字修饰符、数学符号、分隔符号
or ord(char[0]) in range(0x370, 0x400)  # 希腊字母
```

- Algorithm: independent of the font. A non-empty character other than a plain space is a formula character when the general category of its first code point is modifier letter, non-spacing mark, modifier symbol, math symbol or a separator (so no-break and thin spaces count), or when it lies in U+0370–U+03FF (Greek and Coptic). A user regex `--vchar` replaces the rule.
- For us: we already count math characters; the exact category list and the Greek block are the part to copy. `stdlib unicodedata` suffices.

### F3 — Script characters by size ratio 0.79 · Grade A · partly there

- Source: `pdf2zh/converter.py` L247–253; paragraph size L299–305 (read).
- Excerpt (L249–252):

```python
cls == 0  # 1. 类别为保留区域
or (cls == xt_cls and len(sstk[-1].strip()) > 1 and child.size < pstk[-1].size * 0.79)  # 2. 角标字体，有 0.76 的角标和 0.799 的大写，这里用 0.79 取中，同时考虑首字母放大的情况
or vflag(child.fontname, child.get_text())  # 3. 公式字体
or (child.matrix[0] == 0 and child.matrix[3] == 0)  # 4. 垂直字体
```

- Algorithm: a character joins the formula group when it lies in a region the layout model reserved (class 0: figure, table, isolated formula, formula caption, discarded; `pdf2zh/high_level.py` L198–225), or it belongs to the paragraph of the previous character, that paragraph already has more than one character and its size is below 0.79 times the paragraph size, or F1/F2 fire, or its text matrix has zero diagonal (text rotated by 90°). The comment gives the reason for 0.79: scripts are set at 0.76 of the text size, small capitals at 0.799. The paragraph size is the largest size seen so far and is re-based on the second character, so a drop cap does not turn the rest of the paragraph into "scripts". There is no baseline test here.
- For us: we mark superscripts with a caret. New: the ratio and its rationale, the drop-cap guard, and the fact that a small size alone already sends the character into the formula token.

### F4 — One token per inline formula · Grade A · new

- Source: `pdf2zh/converter.py` L194, L255–287, L307–314, L356 (read).
- Excerpt (L257–262):

```python
if vstk and child.get_text() == "(":
    cur_v = True
    vbkt += 1
if vbkt and child.get_text() == ")":
    cur_v = True
    vbkt -= 1
```

- Algorithm: characters arrive in content-stream order. Consecutive formula characters form one group. An opening bracket that follows a formula character is pulled in, and a counter keeps the matching closing bracket inside. The group ends when a non-formula character arrives, when the layout region changes, or when the x jump from the previous character is larger than a quarter of the page width (a line wrap inside the formula). The paragraph string receives a placeholder `{vN}` at the position where the group began. The vertical offset against the neighbouring text character is stored only to typeset the group again. A paragraph that is a single placeholder is left alone.
- For us: order the pieces of a line by the x of each token's first glyph, where a token is a maximal run of formula spans together with its scripts and attached brackets. That keeps inline math from scrambling the word order and gives a natural unit to wrap or flag as raw-glyph math.

### F5 — Superscript by size ratio 0.8 and baseline direction · Grade A · partly there

- Source: `src/helpers/document_layout.py` L265–280; flag use in `src/helpers/pymupdf_rag.py` L764, L782–784 and `src/helpers/document_layout.py` L521, L536–538 (read).
- Excerpt (L271–272, L275–278):

```python
if span0["flags"] & 1:  # check for superscript flag
    return True
…
if (
    span0["origin"][1] < spans[1]["origin"][1]
    and span0["size"] <= spans[1]["size"] * 0.8
):
```

- Algorithm: a line begins with a superscript when its first span carries MuPDF's superscript flag (bit 0 of `flags`), or when the first span's baseline lies above the second span's baseline and its size is at most 0.8 times the second span's size. The result splits a footnote box into notes and re-routes a text box that starts with a marker to footnote output (L410, L679, L734). Everywhere else the flag alone produces `<sup>`. Subscripts are not handled.
- Measured (M2): spans not larger than 0.8 times the longest span of their line are common in both directions (for example 268 above and 436 below the baseline in one paper) and rarely level with it (0–21 per paper). The flag is unreliable alone: 485 of 767 flagged spans in one paper and 339 of 347 in another are not small. Many script glyphs are in MuPDF lines of their own (up to 464 single-span lines of at most 4 small characters per paper, an upper bound that includes tick labels), so lines have to be rebuilt first (X7).
- Not found: a threshold for the size of the baseline shift. pymupdf4llm tests the sign only; PDFMathTranslate has no baseline test; MinerU's test is unread (F6).
- For us: script = size ≤ 0.8 (or < 0.79) of the line's dominant size and baseline above or below it; above gives a superscript, below a subscript; do not trust `flags & 1` alone. A superscript that follows a prose word is a note or citation marker, not formula evidence (inferred).

### F6 — Where MinerU does not look for scripts · Grade A for the exclusion idea, C for the classifier · new

- Source: `mineru/backend/analysis/pdf/text/content.py` L547–555, L583–588; `mineru/backend/analysis/pdf/text/native.py` L1028–1041, L1056–1071, L1115–1137 (read).
- Excerpt (`mineru/backend/analysis/pdf/text/content.py` L583–588):

```python
evidence = prepare_text_evidence(
    pdf_page,
    snapshot=snapshot_entry.get_full_snapshot(pdf_page),
    excluded_script_regions=inline_math_regions,
    table_regions=table_regions,
)
```

- Algorithm: the classifier that labels every character as body, superscript or subscript is in docvortex and unread. Around it: rectangles of inline formulas and of tables are passed as exclusion zones; a letter composed with a spacing accent is protected from being called a script; neighbouring characters with the same role are wrapped once in `<sup>` or `<sub>`; a space between a body and a script character belongs to the body.
- For us: do not run caret marking inside a formula token or inside table cells; wrap runs, not single characters.

### F7 — Formula number joins its equation · Grade A · already there

- Source: `mineru/backend/analysis/pdf/formulas.py` L76–103 (read).
- Excerpt (L85–88):

```python
prev_block = blocks[index - 1] if index > 0 else None
if prev_block and _is_hybrid_equation_block(prev_block):
    _merge_hybrid_formula_number_block(prev_block, block)
    continue
```

- Algorithm: a number block is merged into the block before it when that is an equation; otherwise into the block after it when that is an equation not followed by another number; otherwise the number becomes plain text. The rectangles are united.
- For us: same as 1.1.0. Only the tie-break order (previous first, next only when it has no number of its own) may be new.

### F8 — Inline or display by containment · Grade A · new

- Source: `mineru/model/layout/pp_doclayout_v2_base.py` L602–623, applied at L770 and L797 (read).
- Excerpt (L616–621):

```python
target_label = "display_formula"
for parent_box in parent_candidates:
    if cls._calculate_cover_ratio(box["bbox"], parent_box["bbox"]) >= overlap_threshold:
        target_label = "inline_formula"
        break
cls._set_formula_label(box, target_label)
```

- Algorithm: every formula box starts as display. When at least 70% of its area lies inside a block that is neither a formula, a formula number nor a reference list, it becomes inline.
- For us: the prose-tail veto in geometric form: an equation candidate whose rectangle is covered to 70% by the rectangle of the paragraph around it is part of that paragraph.

### Answer for gap 1

- Font names are reliable as positive evidence when PyMuPDF supplies them, after narrowing (F1). They are not a complete test: 2 of the 13 papers here have Type3 or renamed fonts for part of the text, the two papers that look Word-made (Times New Roman with Cambria Math or Symbol) have an ordinary italic face that the narrowed list no longer counts, and an OCR layer has one fake font.
- Prose tails: fixed by requiring evidence (F1 or F2) and by the containment veto (F8).
- Symbol tables: not fixed by fonts, because their rows do contain math fonts. Test alignment first (T2): three or more rows whose pieces share two or more aligned x positions are a table. No tool has a rule for this case; the order of tests is my proposal (inferred, not measured).
- Scripts: size ratio 0.79–0.8 plus baseline direction, on rebuilt lines (F3, F5, X7).
- Not measured: precision and recall of any of this on labelled blocks. Thresholds for a block-level share have to be set on our regression set; the sources hold none.

---

## 2. Gap 2 — borderless tables

### T1 — pdfplumber defaults · Grade A · new

- Source: `pdfplumber/table.py` L9–12, L485–504, L538–540; `pdfplumber/utils/text.py` L27–30 (read).
- Excerpt (L9–12):

```python
DEFAULT_SNAP_TOLERANCE = 3
DEFAULT_JOIN_TOLERANCE = 3
DEFAULT_MIN_WORDS_VERTICAL = 3
DEFAULT_MIN_WORDS_HORIZONTAL = 1
```

| Setting | Default | Line |
| --- | --- | --- |
| `vertical_strategy`, `horizontal_strategy` | `"lines"` (others: `lines_strict`, `text`, `explicit`) | L460, L487–488 |
| `snap_tolerance` (x and y) | 3 | L491–493 |
| `join_tolerance` (x and y) | 3 | L494–496 |
| `edge_min_length` | 3 | L497 |
| `edge_min_length_prefilter` | 1 | L498 |
| `min_words_vertical` | 3 | L499 |
| `min_words_horizontal` | 1 | L500 |
| `intersection_tolerance` (x and y) | 3 | L501–503 |
| word `x_tolerance`, `y_tolerance` | 3 | L538–540 |
| alignment clustering in the text strategy | 1, not configurable | L108, L152–158 |

- Algorithm: these values steer the steps of T2–T5. Each axis has its own strategy: `lines` uses line objects, rectangle sides and curve segments; `lines_strict` only line objects (L641–651, `pdfplumber/container.py` L87–91); `text` derives edges from words; `explicit` takes given positions. All lengths are PDF points.
- For us: the numbers to hold ours against. The only one that cannot be changed from outside is the 1 pt alignment tolerance.

### T2 — Column separators from word alignment · Grade A · new

- Source: `pdfplumber/table.py` L144–204 (read).
- Excerpt (L152, L153, L158, L171–173):

```python
by_x0 = utils.cluster_objects(words, itemgetter("x0"), 1)
by_x1 = utils.cluster_objects(words, itemgetter("x1"), 1)
…
by_center = utils.cluster_objects(words, get_center, 1)
…
overlap = any(utils.get_bbox_overlap(bbox, c) for c in condensed_bboxes)
if not overlap:
    condensed_bboxes.append(bbox)
```

- Algorithm: words are clustered three times, by left edge, by right edge and by centre, each with a chain tolerance of 1 pt. Clusters of all three kinds are put in one list, largest first, and those with fewer than 3 words are dropped. Each remaining cluster is replaced by the rectangle around its words. Going from the largest cluster down, a rectangle is kept only when it overlaps none already kept. One vertical edge is placed at the left side of every kept rectangle and one more at the rightmost right side; all edges run from the top of the highest to the bottom of the lowest kept rectangle.
- For us: against clustering left positions only, this adds right-aligned and centred columns, a support threshold and overlap removal. Weak points (inferred from the code): 1 pt is strict; columns aligned on a decimal point match none of the three anchors; a column needs 3 aligned words, so two-row tables fail; a heading that spans columns is cut by the edges (T5).

### T3 — Row separators from text lines · Grade A · partly there

- Source: `pdfplumber/table.py` L101–141 (read).
- Excerpt (L108–109):

```python
by_top = utils.cluster_objects(words, itemgetter("top"), 1)
large_clusters = filter(lambda x: len(x) >= word_threshold, by_top)
```

- Algorithm: words are clustered by their top with tolerance 1. Every cluster with at least `min_words_horizontal` words (default 1) yields two horizontal edges, at its top and at its bottom, both spanning from the leftmost to the rightmost word of all clusters.
- For us: one row per text line. That is what we have; it is also why a two-line cell becomes two rows (M3). Nothing to adopt.

### T4 — From edges to cells and tables · Grade A · new as a whole, not needed as a whole

- Source: `pdfplumber/table.py` L21–98, L207–355; `pdfplumber/utils/geometry.py` L151–160 (read).
- Excerpt (L220–225):

```python
if (
    (v["top"] <= (h["top"] + y_tolerance))
    and (v["bottom"] >= (h["top"] - y_tolerance))
    and (v["x0"] >= (h["x0"] - x_tolerance))
    and (v["x0"] <= (h["x1"] + x_tolerance))
):
```

- Algorithm: snap: edges of one orientation are clustered by position (3 pt) and moved to the mean of their cluster. Join: segments on one line are fused when the next begins within 3 pt of the end of the previous. Edges shorter than 3 pt are dropped. A vertical and a horizontal edge intersect when each reaches the other within 3 pt. A cell is the smallest rectangle whose four corners are intersections that are pairwise connected by one edge. Cells that share a corner form a table; a table of one cell is dropped; tables are sorted from the top left.
- For us: the snapping and joining matter when ruling lines are available (PyMuPDF drawings, grade B). For text-only tables our grid from clustered positions is equivalent and simpler.

### T5 — Text into cells, and how words are formed · Grade A · partly there

- Source: `pdfplumber/table.py` L421–457; `pdfplumber/utils/text.py` L516–591, L610–632 (read).
- Excerpt (`pdfplumber/utils/text.py` L585–590):

```python
return bool(
    # Intraline test
    (cx < ax)
    or (cx > bx + x)
    # Interline test
    or abs(cy - ay) > y
```

- Algorithm: a character belongs to the cell that contains its centre point (left and top inclusive, right and bottom exclusive). Inside a cell, characters are grouped into lines by their top (3 pt) and into words: a new word starts when the character begins left of the previous one, or more than `x_tolerance` (3 pt, or a ratio times the font size) right of its end, or when the tops differ by more than `y_tolerance`.
- Measured (M3): with the default 3 pt, word spaces of 9–10 pt text are lost inside cells ("LayerType").
- For us: assign by centre point, as now; use a space threshold relative to font size (MinerU uses 0.25 of the median character width, X5).

### T6 — Columns from the row with the most cells · Grade A · new

- Source: `mineru/model/table/rec/unet_table/table_recover.py` L13–34, L36–63, L65–112, L136–215 (read).
- Excerpt (L68, L78–80, L165–166):

```python
longest_col = max(rows.values(), key=lambda x: len(x))
…
for i, v in enumerate(col_x_list):
    if cur_v - col_thresh <= v <= cur_v + col_thresh:
        break
…
elif abs(col_cum_sum - box_width) <= merge_thresh:
    one_col_result[one_col] = i + 1 - col_start
```

- Algorithm: cells are put into rows by a jump of more than 10 px between consecutive tops. The row with the most cells gives the first list of column starts. Every cell start and end of the other rows is inserted as a new column start unless one exists within 15 px. A cell's column span is the number of consecutive column widths whose sum matches the cell width within 10 px; the row span is found the same way from row heights.
- For us: a way to get spans from the grid we already cluster: start from the best-populated row, add starts seen elsewhere, and express wide pieces as spans rather than as extra columns. Thresholds are in image pixels and need rescaling to points.

### T7 — Splitting one text piece that covers several cells · Grade A · new

- Source: `mineru/model/table/rec/unet_table/utils_table_recover.py` L189–211, L235–308, L328–348, L382–419, L537–593 (read).
- Excerpt (L191–195):

```python
\d{4}[-/]\d{1,2}[-/]\d{1,2}
|[-+]?\d{1,3}(?:,\d{3})+(?:\.\d{2})?%?
|[-+]?\d+(?:\.\d+)?%?
|[A-Za-z]+
|[\u4e00-\u9fff]+
```

- Algorithm: a text box that lies with at least 0.6 of its height in more than one cell is first tried as a split, provided the cells are neighbours in one row (their vertical overlap at least 0.6, the gap between them at most the larger of 2 px and 0.3 of the narrower cell). The split is by tokens (dates, numbers with thousands separators or percent signs, letter runs, CJK runs) when their count equals the number of cells and they cover the whole text; else at the cell borders, converting a border position into a character index through visual weights (CJK 1.8, letters and digits 1.0, space 0.35, punctuation 0.45, other 0.8); a border split is rejected when a part is narrower than 0.6 of the width its characters need. When no split is valid the box goes whole to a cell that clearly wins (coverage ≥ 0.65 and 0.2 ahead of the second, or ≥ 0.55 and 0.15 ahead when the box centre is inside it alone); failing that a split among the matched cells is tried once more, and otherwise the box stays unassigned rather than being copied into several cells.
- For us: number columns that PyMuPDF returns as one span ("12.5 13.7 14.1") can be split by tokens when the token count equals the columns covered.

### T8 — Dropping noise rows and columns at the table edge · Grade A · new

- Source: `mineru/model/table/rec/unet_table/utils_table_recover.py` L716–763, L803–853 (read).
- Excerpt (L815–820):

```python
if _edge_axis_has_text(grid, cell_text_map, axis, axis_idx, row_start, row_end, col_start, col_end):
    return False
covered, total = _edge_axis_coverage(grid, axis, axis_idx, row_start, row_end, col_start, col_end)
if covered == 0 or covered < total:
    return True
return _axis_size_is_abnormal(axis_sizes, axis_idx)
```

- Algorithm: from each of the four sides, a row or column is removed while it has no visible text and either is not fully covered by cells or has a size below 0.35 or above 2.5 times the median size of the other rows or columns. A complete empty row or column of normal size stays.
- For us: cleans grids that picked up a stray piece beside the table.

### T9 — What pymupdf4llm does for tables · Grade B · not for us

- Source: `src/helpers/pymupdf_rag.py` L380, L1143–1178; `src/helpers/document_layout.py` L62–100, L443–471; `src/helpers/table_html/reconstruct.py` L81–113; `src/helpers/utils.py` L802–877 (read).
- Excerpt (`src/helpers/pymupdf_rag.py` L1160–1164):

```python
tabs = page.find_tables(clip=parms.clip, strategy=table_strategy)
for t in tabs.tables:
    # remove tables with too few rows or columns
    if t.row_count < 2 or t.col_count < 2:
        continue
```

- Algorithm: the legacy path calls PyMuPDF's table finder with strategy `lines_strict`, so only ruled tables are found; tables with fewer than 2 rows or columns are dropped; the table rectangle includes its header rectangle. The layout path takes table boxes and their grid lines from the layout network and fills cells with the characters that overlap a cell by at least half. The HTML option calls `find_tables(use_layout=True, union=True, refine=True)`. Defined without a caller in this clone: row lines from the top and bottom of filled, unstroked rectangles (height ≥ 5, width > 20) for banded tables; column borders from the left end of thin horizontal rules (height ≤ 3, width > 20), cut where they would cross a word; a fallback that takes the largest number of spans in a line as the column count.
- For us: no borderless-table logic to learn. The banded-row idea needs drawings (B).

### Answer for gap 2

- The text strategy is better than clustering left positions in three respects: three anchors, a support threshold of 3 words, largest-first overlap removal. It is worse in others: fixed 1 pt tolerance, one row per text line, hard cuts through spanning headings, and it needs a crop.
- Measured (M3, one table): on the cropped three-rule table the four columns were found; the two-line heading became two rows, a superscript became a row of its own, word spaces inside cells were lost; on the full page the result was one pseudo-table of 66 cells; mixing ruled horizontals with text verticals found nothing.
- Proposal (inferred): keep our grid; add right-edge and centre clustering and choose, per column, the anchor with the most support; require 3 supporting rows and fall back to whitespace gaps below that; remove overlapping candidates largest first; fold a row that holds only script-sized pieces into its neighbour; take spans from T6, splits from T7, edge cleaning from T8.

---

## 3. Gap 3 — three-column pages

### C1 — Preparing the blocks · Grade A (B for backgrounds) · partly there

- Source: `src/helpers/multi_column.py` L336–417 (read).
- Excerpt (L401–403, L417):

```python
if abs(1 - line0["dir"][0]) > 1e-3:  # only (almost) horizontal text
    vert_bboxes.append(bbox)  # a block with non-horizontal text
    continue
…
bboxes.sort(key=lambda k: (in_bbox(k, path_rects), k.y0, k.x0))
```

- Algorithm: the page rectangle is shortened by a footer and a header margin (50 pt each when called alone; `to_markdown` passes its own `margins`, default 0, `src/helpers/pymupdf_rag.py` L1241–1250, so there is no automatic header or footer removal on this path). Drawings smaller than the page become "background" rectangles; a line of zero width is thickened by half its stroke width on each side. Text blocks whose first line is not horizontal are set aside as obstacles. Each remaining block is shrunk to the union of its non-blank lines. Blocks are sorted by background, then top, then left.
- For us: the obstacle list for rotated text and the shrinking to non-blank lines are cheap; backgrounds need drawings.

### C2 — Growing column rectangles · Grade A · new

- Source: `src/helpers/multi_column.py` L128–147, L426–463 (read).
- Excerpt (L437–439, L447–448):

```python
# never join across columns
if bb is None or nbb.x1 < bb.x0 or bb.x1 < nbb.x0:
    continue
…
temp = bb | nbb  # temporary extension of new block
check = can_extend(temp, nbb, nblocks, vert_bboxes)
```

- Algorithm: the first block opens the first rectangle. Each further block looks through the rectangles built so far, skips those without horizontal overlap or with another background, and takes the first one whose union with the block touches neither a rotated-text obstacle nor any other rectangle. When none qualifies the block opens a new rectangle. Before the union is stored it is checked against all blocks not yet placed; if it would cut into one of them, the block stays separate.
- No column count is assumed: two, three or more columns come out of the same loop. A block wider than a column cannot be united with a column rectangle, because the union would touch the neighbouring column, and the blocks below it cannot be united with the rectangle above it, because the union would touch the wide block. So a wide block ends the columns above it and new ones start below (measured, M4).
- For us: column rectangles can be grown from our blocks without knowing how many columns there are; both tests are plain rectangle intersections.

### C3 — Cleaning and merging the rectangles · Grade A · new

- Source: `src/helpers/multi_column.py` L149–187, L213–282; phase 1 is switched off at L471–472 (read).
- Excerpt (L240–242, L275–276):

```python
abs(r.x0 - r0.x0) <= 3
and abs(r.x1 - r0.x1) <= 3
and abs(r0.y1 - r.y0) <= 10
…
if test == set((tuple(prect0), tuple(prect1))):
    prect0 |= prect1
```

- Algorithm: equal neighbours are removed; runs of rectangles whose bottoms differ by at most 3 pt are sorted left to right. Then left and right sides are aligned (each side moves to the extreme of all sides within 3 pt), rectangles are sorted by left then top, and neighbours with both sides within 3 pt and a vertical gap of at most 10 pt are united. Last, any two rectangles that overlap horizontally and share a background are united when their union touches no third rectangle; this repeats until nothing changes.
- For us: 3 pt for side alignment and 10 pt for the vertical gap are the tolerances to try where ragged blocks of one column do not unite.

### C4 — Reading order of the rectangles · Grade A · new, with a defect

- Source: `src/helpers/multi_column.py` L284–325 (read).
- Excerpt (L313–314, L319–322):

```python
if r.x1 < box.x0
and (box.y0 <= r.y0 <= box.y1 or box.y0 <= r.y1 <= box.y1)
…
if left_rects:  # if a "P" rectangle was found ...
    key = (left_rects[-1].y0, box.x0)  # use this key
else:
    key = (box.y0, box.x0)  # else use the original (Q.y, Q.x).
```

- Algorithm: each rectangle looks for rectangles entirely to its left whose top or bottom lies within its own vertical range, and takes the one with the largest right side. Its sort key is that neighbour's top and its own left side; without a neighbour, its own top and left side. Rectangles are sorted by key.
- Measured (M4): on one two-column page the right column broke into 10 pieces, and of three small rectangles at the foot of the left column two were ordered after the long lower rectangle of the right column and one before it. The key is fragile when small rectangles sit low in a left column: a right-hand rectangle inherits the top of whichever left neighbour has the largest right side.
- For us: take the grouping (C2, C3), not this ordering.

### C5 — Stripes, then columns (layout path) · Grade A · partly there

- Source: `src/helpers/utils.py` L474–562, L565–635, L663–771 (read).
- Excerpt (L497–499, L610–612):

```python
for box in sorted_boxes[1:]:
    prev_right = max([b[2] for b in current_column])
    if box[0] - prev_right > 3:  # box is located in new column
…
solitaries = [
    b for b in stripe if all(are_disjoint(r, expanded(b)) for r in stripe if r != b)
]
```

- Algorithm: boxes contained in another box are removed; page headers go first, page footers last. For the body: sort the boxes by left side and sweep, keeping the largest right side seen; a box that starts more than 3 pt right of it opens a new column. If that gives more than one column the whole page is one stripe. Otherwise the page is cut into horizontal stripes at empty full-width bands at least `12 × page height / 800` pt high; a band that lies inside the vertical range of two or more tall blocks is not used. Inside a stripe, a box with nothing beside it over the stripe's width is a "solitary"; solitaries cut the stripe into sub-stripes. In each sub-stripe the same sweep (gap larger than 1 pt) gives the columns, each sorted top to bottom; columns are read left to right, solitaries in between.
- For us: this is our band with one gutter, generalised: the sweep returns every gutter that nothing crosses, so a band has as many columns as it has gutters plus one, and full-width blocks delimit the bands. The input boxes come from a layout network there; the ordering itself needs only rectangles.

### C6 — MinerU: order from the model · Grade C · not for us

- Source: `mineru/model/layout/pp_doclayout_v2_onnx.py` L116–120, L157–159; `mineru/model/layout/pp_doclayoutv2.py` L93–104; `mineru/model/layout/pp_doclayout_v2_base.py` L799–805 (read).
- Excerpt (`mineru/model/layout/pp_doclayout_v2_onnx.py` L157–159):

```python
if sample.shape[1] >= 8:
    order_idx = np.lexsort((-sample[:, 7], sample[:, 6]))
    sample = sample[order_idx]
```

- Algorithm: the detector returns two order keys per box and the boxes are sorted by them; the torch variant turns pairwise order scores into votes and sorts by vote count. The rule-based clean-up keeps that order and only moves an image that absorbed smaller images to the median position of those. The higher tiers take the order of the vision-language model. A rule-based fallback is not in the clone (0.2).
- For us: nothing to take; it only shows that MinerU has no rule-based order to learn from in this checkout.

### Answer for gap 3

Group with the multi-gutter sweep inside bands delimited by full-width blocks (C5); use the union test of C2 where blocks of one column are ragged; do not copy the ordering key of C4. Not measured on a three-column page: none was identified among the local samples.

---

## 4. Gap 4 — header levels from font sizes

### H1 — Body size and up to six levels · Grade A · new, with two defects

- Source: `src/helpers/pymupdf_rag.py` L118–161, L163–173, L491–497, L712–718 (read).
- Excerpt (L147, L152–155, L161):

```python
self.body_limit = max(body_limit, temp[-1][0])
…
sizes = sorted(
    [f for f in fontsizes.keys() if f > self.body_limit],
    reverse=True,
)[:max_levels]
…
self.body_limit = min(self.header_id.keys()) - 1
```

- Algorithm: every non-blank span of the selected pages adds its stripped character count to the bucket of its size rounded to a whole point. The bucket with the most characters is the body size; ties go to the larger size. The body limit is the larger of that size and the parameter `body_limit`, default 12. All distinct sizes above the limit are sorted downward and the first `max_levels` (default 6, allowed 1–6) become level 1 to 6. The limit is then lowered to one below the smallest heading size, so every other size is body text. In a line, the highest level found on any span wins; consecutive lines of one level are joined into one heading.
- Measured (M5): the most frequent size is 9–12 pt in all 13 papers, so the limit is 12 in all of them. Lines that begin with a usual heading word are 12.0 pt bold in 8 papers, 10.9 bold in one, 10.0 regular in one, 10.6 bold in one: none exceeds 12, so none is a heading under the default. In 10 papers the largest size is 20 pt with 39–42 characters, the rotated arXiv stamp, which takes level 1 and pushes the title to level 2. The histogram does not skip rotated text although the output does.
- For us: body size = mode by character count (take it). Do not use an absolute floor; use "larger than the body by a margin, or equal and bold". Round more finely than a whole point (Python's `round` sends 10.5 to 10 and 11.5 to 12), so that a heading half a point above the body is not merged with it. Leave rotated text, headers and footers out of the histogram. Rank the distinct sizes of heading candidates, at most six. Where two candidates share a size, rank by weight and style (ours, inferred).

### H2 — Levels by rank among known headings · Grade A · new

- Source: `src/helpers/document_layout.py` L1347–1357, L1780–1789 (read).
- Excerpt (L1350–1355):

```python
header_fontsizes = sorted(header_fontsizes, reverse=True)[:6]
for page in pages:
    for box in page.boxes:
        if box.boxclass in ("title", "section-header"):
            if box.max_fontsize >= header_fontsizes[-1]:
                box.header_level = header_fontsizes.index(box.max_fontsize) + 1
```

- Algorithm: on the layout path the network says which boxes are titles or section headers. Each such box stores the largest rounded size of its spans. The distinct sizes of the document are sorted downward, the six largest are kept, and a box gets the rank of its size as level; smaller sizes get level 6.
- For us: once our classifier has heading blocks, levels are ranks of their sizes over the whole document. No body size is needed. The same rounding caveat applies.

### H3 — Levels from bookmarks · Grade A · already there

- Source: `src/helpers/pymupdf_rag.py` L176–222 (read).
- Excerpt (L216–221):

```python
for t in my_toc:
    title = t[1].strip()  # title of TOC entry
    lvl = t[0]  # level of TOC entry
    if text.startswith(title) or title.startswith(text):
        # found a match: return the header tag
        return "#" * lvl + " "
```

- Algorithm: a span is a heading of level n when a bookmark of level n points to its page and one text is a prefix of the other.
- For us: we use bookmarks. Note the weakness: a span "1" matches the bookmark "1 Introduction".

### H4 — MinerU: two levels by class, more by an LLM · Grade C · not for us

- Source: `mineru/backend/analysis/pdf/normalization.py` L44–64; `mineru/backend/postprocess/title_leveling.py` L19–35, L42–67, L104–116; `mineru/config.py` L474–478 (read).
- Excerpt (`mineru/backend/analysis/pdf/normalization.py` L59–64):

```python
if _has_doc_title_overlap(title_bbox, doc_title_bboxes, overlap_threshold):
    block["type"] = BlockType.DOC_TITLE
    block["level"] = 1
else:
    block["type"] = BlockType.PARAGRAPH_TITLE
    block["level"] = 2
```

- Algorithm: a title that overlaps a document-title box of the layout model (overlap over the smaller box ≥ 0.8) is level 1, every other title level 2. Optionally an external LLM receives the paragraph titles between two document titles and returns levels 2–6 as JSON; the answer is checked for completeness and range, applied as `max(2, level)`, and skipped for partial documents. The feature is off by default. There is no font-size logic in the clone.
- For us: nothing to take without a model. The prompt's constraints are sensible as rules of our own: the first section heading is level 2, a level deepens by one step at a time, and headings with the same numbering depth share a level.

### Answer for gap 4

Body = mode of sizes by characters; levels = rank of distinct sizes among heading candidates, at most six. The pymupdf4llm defaults must not be copied: the 12 pt floor and the whole-point rounding miss the section headings of ordinary papers (measured).

---

## 5. Gap 5 — text-layer checks that decide for OCR

### O1 — Page decision in pymupdf4llm · Grade A for the rules, C for the model · new

- Source: `src/ocr/analyze_page.py` L27–30, L205–223, L322–344, L349–364 (read).
- Excerpt (L324–329):

```python
if (
    chars_total
    and txt_area
    and chars_bad / chars_total > BAD_CHAR_THRESHOLD
    and bad_areas / txt_area > BAD_CHAR_THRESHOLD
):
```

- Algorithm, in order: (1) a page whose text is only an old OCR layer is kept or redone according to the mode (O2). (2) When more than 10% of the visible characters are U+FFFD and the spans that contain one cover more than 10% of the text area, the page is sent to OCR. (3) A page without images and without non-rectangular vector blocks never needs OCR. (4) Otherwise 22 page features (span count, text density, image area, vector density, Sobel edge statistics of a 128×128 rendering, Fourier and black/white ratios of the main image) go into a bundled ONNX classifier; OCR when the probability is at least 0.93 (environment variable `PYMUPDF_OCR_MODEL_THRESHOLD`).
- For us: the double condition of step 2 (share of characters and share of area) is new and avoids sending a page to OCR for one broken caption. Step 3 is a cheap negative test but needs block types from PyMuPDF (B). Step 4 is out.

### O2 — Recognising an existing OCR layer, and OCR of the unreadable part only · Grade A for the font test, B for the rest · new

- Source: `src/ocr/analyze_page.py` L101–110, L268–278; `src/helpers/document_layout.py` L1360–1389; `src/ocr/exec_ocr_interface.py` L102–123, L146–156 (read).
- Excerpt (`src/ocr/analyze_page.py` L103–108):

```python
return (
    span["font"] == TESSERACT_FONT_NAME
    or span["alpha"] == 0
    or (
        span["char_flags"] & TEXT_STROKED == 0
        and span["char_flags"] & TEXT_FILLED == 0
```

- Algorithm: a span is OCR text when its font is `GlyphLessFont` (Tesseract), or it is fully transparent, or it is neither stroked nor filled (text render mode 3). A page counts as "already OCRed" only when all its text is of that kind. Modes: never; OCR when needed and keep or drop the old layer; force OCR and keep or drop. When OCR runs, the page is rendered with the legible text removed, spans that contain U+FFFD and old OCR spans are deleted, and the recognised text is written back, so good native text survives.
- For us: tag a page whose text is all `GlyphLessFont` or invisible as "OCR-derived": lower trust, and switch off font-based rules there. pymupdf4llm has a page flag `full_ocred` for this purpose, honoured at `src/helpers/document_layout.py` L1109 and L1151 to switch off code detection, but in this clone it is only ever set to False (L1530). Partial OCR needs rendering and is B.

### O3 — Private-use characters per span · Grade A · partly there

- Source: `mineru/backend/analysis/pdf/text/native.py` L26–30, L906–945, L808–833, L901–903 (read).
- Excerpt (L941–945):

```python
pua_count = signal["pua_count"]
if pua_count < PRIVATE_USE_TEXT_COUNT_THRESHOLD:
    return False

return signal["max_pua_run"] >= PRIVATE_USE_TEXT_RUN_THRESHOLD or signal["pua_ratio"] >= PRIVATE_USE_TEXT_RATIO_THRESHOLD
```

- Algorithm: for each text span, count the non-space characters in U+E000–F8FF, U+F0000–FFFFD and U+100000–10FFFD, their share and the longest run. The span goes to OCR when it has at least 2 such characters and either a run of at least 2 or a share of at least 0.05. The native text is kept as a fallback and restored when OCR fails or scores at most 0.5; private-use characters that remain are replaced by a space at the very end.
- For us: 1.1.0 counts these characters per page. New: the decision per line or span with these three numbers, so a damaged formula or one symbol font does not condemn the page, and a single stray symbol (count 1) is ignored.

### O4 — Other gates in MinerU · Grade A / B / C as noted · new

- Source: `mineru/backend/analysis/pdf/text/native.py` L95–98, L316–355, L371–378, L831; `mineru/backend/analysis/pdf/ocr.py` L189–234; `mineru/backend/analysis/pdf/pipeline.py` L58–63 (read).
- Excerpt (`mineru/backend/analysis/pdf/text/native.py` L95, L373, L831):

```python
if page_char_count is not None and page_char_count > MAX_NATIVE_TEXT_CHARS_PER_PAGE:
…
if calculate_contrast(span_img, img_mode="bgr") < 0.17:
…
elif len(span.content) * span.metadata["height"] < span.metadata["width"] * 0.5:
```

- Algorithm: a page with more than 65535 characters gives up native text for all its spans (A). A detected text box that received fewer characters than half its width divided by its height is treated as empty and sent to OCR (C for us: it needs detector boxes). A crop with contrast below 0.17 is not recognised at all, which drops invisible text (B: needs rendering). Characters rotated away from 0, 90, 180 or 270 degrees are left out as watermarks, except those within 30 degrees inside an upright line (A). OCR results equal to one of 21 known noise strings such as `(cid:)` are dropped when the score is below 0.8 and the box is taller than wide. The document-level choice between native text and OCR is `PDFDocument.classify()` in docvortex: unread. No CID-font handling and no language detection exist in the clone; `mineru/model/ocr/language.py` only maps language codes to OCR model families.
- For us: the character cap and the rotation filter are usable as they are; the empty-box and contrast gates need a detector or a renderer.

### O5 — PDFMathTranslate: image-only pages and undecoded glyphs · Grade A · already there in substance

- Source: `pdf2zh/high_level.py` L315–371; `pdf2zh/converter.py` L204–205 (read).
- Excerpt (`pdf2zh/high_level.py` L339–341):

```python
# ponytail: image-only pages; partial scans need region-level OCR later.
if page.get_text().strip() or not page.get_image_info():
    continue
```

- Algorithm: a page is recognised only when it has no text at all and at least one image. A character that pdfminer renders as `(cid:N)` is kept as a formula glyph instead of being treated as text.
- For us: the page rule is what we do. On the pdfminer path, count `(cid:N)` as undecodable.

### Answer for gap 5

Per page: U+FFFD share over 10% of characters and of text area (O1); all text invisible or in `GlyphLessFont` (O2); no text and an image (O5); more than 65535 characters (O4). Per span: private-use count ≥ 2 with run ≥ 2 or share ≥ 5% (O3); `(cid:N)` (O5). Not available without a model or a renderer: text inside images, invisible text by contrast.

---

## 6. Other lessons

### X1 — Header and footer by anchors · Grade A · new

- Source: `mineru/model/layout/pp_doclayout_v2_base.py` L409–442, L650–756 (read).
- Excerpt (L682–684, L687–688):

```python
if header_anchor is not None:
    header_boundary = header_anchor["bbox"][3]
    for box in ordered_boxes:
…
        if box["bbox"][3] <= header_boundary:
            cls._set_box_label(box, "header")
```

- Algorithm: a footer in the upper half of the page becomes a header and the reverse. The header with the lowest bottom is the anchor: every block that ends at or above it becomes a header, except formulas, side notes, footnotes and page numbers. The footer with the highest top is the anchor below: blocks that start at or below it become footers when the anchor is at least 0.7 of the page wide or overlaps them horizontally by 0.3. A page number in the top or bottom 30% of the page works the same way.
- For us: our repeated lines can serve as anchors, which also removes the non-repeating furniture next to them (DOI lines, download stamps).

### X2 — Everything under a footnote is footnote · Grade A · new

- Source: `mineru/model/layout/pp_doclayout_v2_base.py` L266–279, L690–698 (read).
- Excerpt (L277–279):

```python
if candidate_bbox[1] < footnote_bbox[1]:
    return False
return cls._calculate_x_cover_ratio(footnote_bbox, candidate_bbox) >= x_cover_threshold
```

- Algorithm: a block that starts at or below the top of a footnote and whose width is covered to 0.7 by the footnote's width becomes a footnote too. Page furniture, formulas and formula numbers are exempt.
- For us: one recognised footnote is enough to claim the rest of its column down to the footer, which catches a second note and the later lines of a long one.

### X3 — A caption inside the figure is a sub-label · Grade A · new

- Source: `mineru/model/layout/pp_doclayout_v2_base.py` L363–406 (read).
- Excerpt (L399–401):

```python
if cls._calculate_cover_ratio(caption_bbox, visual_bbox) >= cover_threshold:
    is_internal_caption = True
    break
```

- Algorithm: a caption or figure note whose centre lies inside an image, chart, table or seal and which is covered by it to 0.8 is dropped as a label such as "(a)".
- For us: a caption-like piece inside a figure rectangle stays figure text and does not start a caption block.

### X4 — Cross-page tables: what is readable · Grade A for the row rule, C for the rest · partly there

- Source: `mineru/backend/postprocess/table_merge/llm_cell_merge.py` L54–72, L147–209, L221–241; `mineru/backend/postprocess/table_merge/__init__.py` L4–12 (read).
- Excerpt (L162–165):

```python
header_count, _, _ = detect_table_headers(previous_state, current_state)
header_count = _expand_header_count_by_rowspan(current_state.rows, header_count)
previous_metrics = previous_state.last_data_row_metrics
current_metrics = current_state.front_first_data_row_metrics.get(header_count)
```

- Algorithm: which tables continue is decided in docvortex and arrives as the flag `continues_prev`: unread, including any test of column counts, repeated headers or "continued" captions. Readable: the pair is the first flagged table of a page and the last table of the page before. The number of header rows that the second part repeats is computed from both parts and widened by row spans; the rows compared are the last data row before the break and the first data row after the repeated header. An optional LLM says, cell by cell, whether the lower cell continues the upper one. Rules then complete the answer: once one cell is confirmed, every pair "text above, empty below" is a continuation too, and pairs empty on both sides follow when nothing else is left open.
- For us: 1.1.0 joins by equal column count. New: drop header rows that the second part repeats, and treat a first row with empty cells under filled ones as the rest of the row before the break. Without the LLM the second rule is a guess; keep it conservative (inferred).

### X5 — Line and span assembly thresholds in MinerU · Grade A · partly there

- Source: `mineru/backend/analysis/pdf/text/lines.py` L10–31, L45–66; `mineru/model/ocr/geometry.py` L32–42; `mineru/backend/analysis/pdf/text/native.py` L968–1005, L1196–1211; `mineru/backend/analysis/pdf/text/content.py` L264–354 (read).
- Excerpt (`mineru/model/ocr/geometry.py` L40–42):

```python
overlap = max(0, min(y1_1, y1_2) - max(y0_1, y0_2))
min_height = min(y1_1 - y0_1, y1_2 - y0_2)
return (overlap / min_height) > overlap_ratio_threshold if min_height > 0 else False
```

- Algorithm: two spans are on one line when their vertical overlap exceeds 0.6 of the lower of the two heights. A block is vertical text when more than 0.8 of its spans are over twice as high as wide. A character belongs to a span when its centre is inside and within 0.33 of the span height from the span's centre line; closing punctuation is also accepted when its left edge lies in the last span-height of the span, opening punctuation when its right edge lies in the first. A space is inserted when the gap to the next character exceeds 0.25 of the median character width. A drop cap is put back in front of a paragraph when it is at least 1.8 times as high as the next character, their tops differ by at most 0.25 of that height and the gap is at most 0.5 of it.
- For us: the overlap-over-smaller-height test keeps scripts on their line; the drop-cap rule is new.

### X6 — Native table first, and table rotation by vote · Grade C / A · new

- Source: `mineru/backend/analysis/pdf/tables.py` L49–71, L96–128, L203–359, L428–481 (read).
- Excerpt (L472–473, L479–480):

```python
if valid_line_count < TABLE_TEXT_ORIENTATION_MIN_VALID_LINES:
    return None
…
if max_count / valid_line_count < TABLE_TEXT_ORIENTATION_MIN_DOMINANCE_RATIO:
    return None
```

- Algorithm: for text PDFs a table is first rebuilt from PDF text and vector primitives (docvortex, unread) and only handed to the models when that fails or when the table holds an image, chart or code block or overlaps another table by 0.8. Text blocks covered to 0.9 by an accepted table are removed as duplicates. The rotation of a table is the angle shared by its text lines: at least 3 lines that lie more than half inside, one angle strictly ahead, and at least 0.6 of the votes.
- For us: the rotation vote is usable for sideways tables (A).

### X7 — Rebuilding lines from spans in pymupdf4llm · Grade A · partly there

- Source: `src/helpers/get_text_lines.py` L70–112, L149–178 (read).
- Excerpt (L152–153, L175–177):

```python
sbbox.y0 = line["bbox"][1]
sbbox.y1 = line["bbox"][3]
…
if abs(sbbox.y1 - sbbox0.y1) <= y_delta or abs(sbbox.y0 - sbbox0.y0) <= y_delta:
    line.append(s)  # append to this line
    lrect |= sbbox  # extend line rectangle
```

- Algorithm: every span first takes the vertical extent of the MuPDF line it came from. Spans are sorted by bottom and chained into a line while the bottom or the top is within 3 pt of the previous span. Inside a line, spans are sorted by x and neighbours with equal style are joined when the gap is at most 0.1 of the font size; exact duplicates are dropped.
- For us: "top or bottom within tolerance" is what brings raised and lowered glyphs back to their line (needed before F5).

### X8 — Lists, footnote lines and hyphens in pymupdf4llm · Grade A · mostly already there

- Source: `src/helpers/document_layout.py` L188–242, L283–303, L606–660; `src/helpers/utils.py` L33–58, L232–240 (read).
- Excerpt (L234–236):

```python
# x0 coordinate increased by more than 10 points: increase level
if bbox.x0 > prev_bbox.x0 + 10:
    curr_lvl = prev_lvl + 1
```

- Algorithm: a list item starts with one of about 115 bullet characters followed by a space (asterisk, hyphen, `>`, `o`, dashes, daggers, bullets, the block U+25A0–25FF, two private-use codes, U+FFFD), or with digits and a period. Inside a run of list boxes the level rises by one each time the left side moves right by more than 10 pt. Within a box, a line that starts more than 2 pt left of the line before begins a new item. A bullet from the private-use area is removed. A hyphen at a line end is dropped when the word before it is longer than 2 characters; the legacy path deletes every hyphen followed by a line break (`src/helpers/pymupdf_rag.py` L1273).
- For us: the 10 pt step for nesting and the "starts further left" test for a new item are the only new parts.

### X9 — Images and vector graphics in pymupdf4llm · Grade B · new

- Source: `src/helpers/pymupdf_rag.py` L231–309, L1081–1126, L1185–1239; `src/helpers/utils.py` L388–461 (read).
- Excerpt (`src/helpers/pymupdf_rag.py` L282–283):

```python
if len(widths) == 1 or len(heights) == 1:
    return False  # all paths are horizontal or vertical lines / rectangles
```

- Algorithm: images smaller than 0.05 of the page width or height are ignored; an image over 0.9 of the page area makes the whole page one picture; the 30 largest are kept and those inside a larger one dropped. Drawings are kept when inside the page, larger than 3 pt, not a fill in the background colour (taken from four 10×10 pt corner patches) and outside tables; PyMuPDF clusters them; a cluster counts as a figure only when its paths are not all of one width or one height (rules and frames) and one of them reaches the inner 95%. Figure rectangles that overlap are united. Text inside is printed between markers. When `graphics_limit` is set and exceeded, a page with fewer than 20 characters per block is treated as one text block.
- For us: the "all paths share one width or height" test separates table rules and boxes from drawings; it needs drawings from PyMuPDF.

### X10 — Page chunk metadata in pymupdf4llm · Grade A · already there in substance

- Source: `src/helpers/pymupdf_rag.py` L1004–1009, L1353–1370; `src/helpers/document_layout.py` L135–171 (read).
- Excerpt (`src/helpers/document_layout.py` L163–166):

```python
"index": i,
"class": b.boxclass,
"bbox": tuple(pymupdf.IRect(b.x0, b.y0, b.x1, b.y1)),
"pos": (start, stop),
```

- Algorithm: legacy chunk per page: `metadata` (document metadata plus `file_path`, `page_count`, `page`), `toc_items` (bookmarks pointing to the page), `tables` (rectangle, rows, columns), `images`, `graphics`, `text`, `words`. Layout chunk: `metadata` with `page_number`, `toc_items`, `text` and `page_boxes`, each with index, class, integer rectangle and the character range of its text in the page text.
- For us: the character range per box is the one field our index may lack.

### X11 — Repeated headers and footers in the chunker · Grade A · already there

- Source: `src/helpers/chunking/sentence_builder.py` L403–428 (read).
- Excerpt (L418–421):

```python
y_bucket = round(box.y0 / 10) * 10  # bucket by ~10pt
hf_texts[(box.boxclass, y_bucket, text)].append((page.page_number, box_idx))

threshold = max(2, len(doc.pages) * 0.5)
```

- Algorithm: for documents of at least 3 pages, header and footer boxes with the same class, the same 10 pt height bucket and the same normalised text on at least half the pages (minimum 2) are excluded.
- For us: the same idea as ours. Their text must match exactly after lower-casing and whitespace folding, so a running page number defeats it; the boxes are already classed as header or footer by the layout network.

### X12 — Paragraphs from characters in PDFMathTranslate · Grade A · already there in substance

- Source: `pdf2zh/converter.py` L288–321; `pdf2zh/ultrafast.py` L55–101; `pdf2zh/ocr.py` L47–93 (read).
- Excerpt (`pdf2zh/ultrafast.py` L72–77):

```python
if 0.75 < size / previous_size < 1.35 and (
    (same_line and horizontal_gap < size * 1.5)
    or (
        abs(rect[0] - region[0]) < size * 2
        and horizontal_gap == 0
        and vertical_gap < size * 0.7
```

- Algorithm: normal mode: a character belongs to the paragraph of the previous character when both lie in the same region of the layout model; a gap of more than 1 pt adds a space; a character that lies left of the previous one adds a space and marks a line break. Fast mode without a model: a text item joins a region when the size ratio is between 0.75 and 1.35 and it is on the same baseline within 0.5 of the size and 1.5 sizes away, or it starts within 2 sizes of the region's left side, overlaps it horizontally and is less than 0.7 of the size below. OCR mode: a new paragraph begins after a vertical gap over 0.8 of the line height or an indent over 0.8 of it; a hyphen is removed when the next line starts in lower case.
- For us: nothing new. The fast-mode numbers are a compact block-grouping rule to hold ours against.

### X13 — Words, lines and layout text in pdfplumber · Grade A · already there in substance

- Source: `pdfplumber/utils/text.py` L27–30, L241–420, L641–662, L794–819; `pdfplumber/utils/clustering.py` L9–26 (read).
- Excerpt (`pdfplumber/utils/clustering.py` L18–23):

```python
for x in xs[1:]:
    if x <= (last + tolerance):
        current_group.append(x)
    else:
        groups.append(current_group)
        current_group = [x]
```

- Algorithm: clustering is a chain: sorted values stay in one group while each is within the tolerance of the one before, so a group can be wider than the tolerance. Lines: characters clustered by top, 3 pt. Layout text: a line is placed at `round(top / 13)` newlines and a word at `round(x0 / 7.25)` spaces, at least one. Duplicate characters (same text, font and size within 1 pt) are removed, which undoes bold made by printing twice.
- For us: the duplicate removal is worth checking against our extractors.

### X14 — MinerU output format · Grade A · already there in substance

- Source: `mineru/render/_internal/content_list/common.py` L81–122, L269–274; `mineru/render/_internal/content_list/v1.py` L81–158; `mineru/render/_internal/content_list/v2.py` L96–153, L156–164; `mineru/backend/postprocess/legacy_middle_json.py` L16, L105–127; `mineru/backend/postprocess/legacy_schema_adapter.py` L98–123 (read).
- Excerpt (`mineru/render/_internal/content_list/common.py` L118–122):

```python
def normalize_bbox(bbox: BBox | None) -> list[int] | None:
    """把 MiddleJson 的 0-1 bbox 转换为 Content List 的 0-1000 整数框。"""
    if bbox is None:
        return None
    return [int(value * 1000) for value in bbox]
```

- Content list v1: one flat list. Every item has `type`, `bbox` (four integers 0–1000, relative to the page) and `page_idx`. `text` items carry `text` and, for titles, `text_level` (1 = document title); `equation`: `img_path`, `text`, `text_format: "latex"`; `image`: `img_path`, `image_caption[]`, `image_footnote[]`; `table`: `img_path`, `table_caption[]`, `table_footnote[]`, `table_body` (HTML); `list`: `sub_type`, `list_items[]`; `code`: `sub_type`, `code_body`, captions and notes; page furniture keeps its own type (`header`, `footer`, `page_number`, `aside_text`, `page_footnote`). Consecutive reference entries of a page are emitted as one list with `sub_type: "ref_text"`.
- Content list v2: one list per page; items are `type` plus a `content` object (`paragraph_content`, `title_content` with `level`, `math_content`, `list_items` with `attribute` ordered or unordered, `html` with `table_type` simple or complex by the presence of row or column spans); inline spans are `text`, `equation_inline`, `code_inline`, `hyperlink` with a `style` list.
- Middle JSON, as far as the clone shows: `pages[]` with `page_idx` and `blocks[]`; block and line rectangles are fractions 0–1 of the page; `is_full_document`, `metadata`, `extensions`. The full schema is in docvortex (unread). The older format (3.4.5) had `pdf_info[]` with `page_size`, `preproc_blocks`, `para_blocks`, `discarded_blocks`, and `lines` → `spans` in page points; list lines carried `is_list_start_line` and `is_list_end_line`.
- For us: our index already keeps rectangles per block. The page-relative integers 0–1000 and these type names matter only if our output is to be compared with MinerU's.

### X15 — Caption patterns in the pymupdf4llm chunker · Grade A · already there

- Source: `src/helpers/chunking/sentence_builder.py` L68–95 (read).
- Excerpt (L68–73):

```python
_CAPTION_PATTERNS = [
    re.compile(r'^(?:figure|fig\.?\s*)\s*\d+(?:[.\-]\d+)*', re.IGNORECASE),
    re.compile(r'^(?:table|tbl\.?\s*)\s*\d+(?:[.\-]\d+)*', re.IGNORECASE),
    re.compile(r'^\(\s*[a-z0-9]\s*\)', re.IGNORECASE),
    re.compile(r'^(?:source|notes?)\s*:', re.IGNORECASE),
]
```

- Algorithm: a text box that begins with one of these is a caption; the first word decides whether it belongs to a figure or a table.
- For us: we have caption words. The sub-label `(a)` and the starts `Source:` and `Note:` may be additions to our list.

---

## 7. Measurements

All commands were read-only one-liners piped to Python; no file was written. Inputs: 13 PDFs under `.tmp/review/` (8 in `dpn/`, 5 in `judge/*/input/materials/`): nine English machine-learning papers made with LaTeX and four papers with Chinese text, one of them LaTeX (judged from the fonts). Tools: PyMuPDF 1.27.2.3, pdfplumber 0.11.9, pymupdf4llm 1.27.2.3 as installed. The installed `pdfplumber/table.py` is identical to the clone; the installed copy of `src/helpers/multi_column.py` differs from the clone in one commented-out assignment (L308). No ground truth was used: the numbers describe, they do not score.

### M1, M2 — font names, the default regex, script spans

Shares are percentages of all non-blank characters. "small" = span not larger than 0.8 times the longest span of its PyMuPDF line; above, below, level compare baselines with a 0.5 pt margin. "flag" = spans with `flags & 1`. "alone" = single-span lines of at most 4 characters not larger than 0.8 times the body size.

| Paper | Chars | Regex match | of which italic text | CM text, mono | rest | small above / below / level | flag | flag and small and above | flag, not small | alone |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| arxiv-transformer | 37172 | 5.2 | 3.7 | 0.0 | 1.4 | 62 / 78 / 2 | 111 | 56 | 50 | 35 |
| arxiv-resnet | 53934 | 5.6 | 5.0 | 0.1 | 0.5 | 20 / 11 / 0 | 16 | 15 | 1 | 196 |
| aaai-informer | 63362 | 5.9 | 2.5 | 0.6 | 2.9 | 268 / 436 / 1 | 767 | 236 | 485 | 235 |
| acm-3dgs | 74857 | 1.1 | 0.0 | 0.0 | 1.1 | 18 / 61 / 8 | 126 | 15 | 111 | 69 |
| icml-sd3 | 86472 | 5.3 | 3.0 | 0.2 | 2.0 | 164 / 388 / 21 | 565 | 161 | 374 | 189 |
| neurips-var | 60326 | 9.9 | 7.8 | 0.0 | 2.2 | 159 / 203 / 13 | 231 | 153 | 73 | 120 |
| cvpr-dust3r | 91705 | 7.0 | 5.5 | 0.0 | 1.4 | 315 / 80 / 6 | 493 | 307 | 180 | 332 |
| sigir-lightgcn | 54954 | 0.7 | 0.0 | 0.0 | 0.7 | 20 / 56 / 2 | 347 | 8 | 339 | 151 |
| mace | 56943 | 4.6 | 1.9 | 0.0 | 2.7 | 283 / 363 / 14 | 613 | 281 | 308 | 464 |
| optics | 19180 | 5.3 | 2.6 | 0.0 | 2.6 | 33 / 23 / 2 | 31 | 27 | 4 | 212 |
| zhcv | 18083 | 9.3 | 9.1 | 0.0 | 0.2 | 1 / 3 / 0 | 3 | 1 | 2 | 0 |
| zhreview | 51122 | 6.0 | 4.0 | 0.0 | 2.0 | 205 / 204 / 8 | 204 | 190 | 10 | 1 |
| novelty | 13550 | 1.0 | 0.0 | 0.0 | 1.0 | 25 / 28 / 0 | 27 | 24 | 3 | 1 |

Further observations: no font name contained `+`. Largest unmatched fonts are the text faces; unmatched math fonts were `CMR*`, `rtxmi`, `LinLibertineI7`, `LinLibertineI`, `dsrom10`. A plausible cause of "flag, not small" is that MuPDF compares a character's baseline with the first character of its line without a size test; MuPDF's source is not in the clones, so this is not checked.

### M3 — pdfplumber text strategy on one table

`arxiv-transformer.pdf`, page 6, Table 1. Three horizontal rules longer than 150 pt were found (y 113, 138, 187) and used for the crop; vertical rules were not looked for.

| Run | Result |
| --- | --- |
| Whole page, text / text | 1 table of 66 cells: body text is taken for a table |
| Crop between top and bottom rule, text / text | 1 table, 7 rows × 4 columns; columns correct; heading "Sequential / Operations" split over two rows; one row holds only the superscript "2"; word spaces inside cells missing |
| Same crop, text verticals with ruled horizontals | no table |

### M4 — `column_boxes` on four pages (margins 50 / 50, no `avoid` rectangles)

The pages were not viewed; "likely" marks what the rectangles suggest.

| Page | Text blocks | Rectangles | Observation |
| --- | --- | --- | --- |
| arxiv-resnet p. 2 | 14 | 8 | two column rectangles in order (x 50–286 and x 309–545); five small ones above the left column (likely text inside a figure); a small one at the bottom centre last (likely the page number) |
| arxiv-resnet p. 4 | 116 | 32 | many small rectangles (likely the text of a table and a figure) |
| acm-3dgs p. 3 | 24 | 14 | left column: one rectangle (y 82–625) and three small ones at its foot (y 664–695); right column: 10 pieces, 8 of them small ones between y 109 and y 250 (the page was not viewed; display equations are the likely cause); of the three at the foot of the left column, one is ordered before and two after the long lower rectangle of the right column |
| olmocr sample `multi_column_miss.pdf` p. 1 | 21 | 7 | two columns to y = 225, one full-width rectangle (y 278–391), new columns below it |

### M5 — body size and heading sizes under `IdentifyHeaders` defaults

| Paper | Most frequent rounded size | Sizes ranked as headings (size: characters) | Lines starting with a usual heading word (size, B = bold) |
| --- | --- | --- | --- |
| arxiv-transformer | 10 | 20: 39, 17: 25 | 12.0 B ×6 |
| arxiv-resnet | 10 | 20: 40, 14: 44 | 12.0 B ×5 |
| aaai-informer | 10 | 20: 40, 17: 10, 14: 78 | 12.0 B ×5, 10.9 B ×1 |
| acm-3dgs | 9 | 20: 39, 18: 2, 17: 60 | 10.0 ×6 |
| icml-sd3 | 10 | 20: 39, 14: 71 | 12.0 B ×5 |
| neurips-var | 10 | 20: 40, 17: 81, 16: 40, 15: 17 | 12.0 B ×6 |
| cvpr-dust3r | 10 | 20: 39, 14: 37 | 12.0 B ×7 |
| sigir-lightgcn | 9 | 20: 39, 17: 78 | 10.9 B ×7 |
| mace | 10 | 20: 42, 17: 96 | 12.0 B ×8 |
| optics | 11 | 18: 20, 16: 33, 15: 14, 14: 130, 13: 64 | 10.6 B ×1 |
| zhcv | 10 | 20: 40, 17: 40, 14: 23 | none matched |
| zhreview | 12 | 14: 148 | 12.0 B ×1 |
| novelty | 9 | 22: 25, 16: 108, 14: 13, 13: 28 | none matched |

The 20 pt entry with 39–42 characters is the rotated arXiv stamp in the left margin (checked on three of the ten files: text direction (0, −1), text beginning `arXiv:`). The heading-word search is English only, so the Chinese papers show few or no matches.

---

## 8. Answers to the eight questions of the first brief

1. **MinerU paragraph logic, lists, title levels.** Merge and split conditions (line-end punctuation, indentation, full-width lines, CJK against Latin) and list detection are in docvortex: unread. Readable: index and code blocks keep their line breaks, every other block is passed to one merge function (`mineru/backend/analysis/pdf/text/content.py` L427–437); the older format marked list lines with start and end flags (X14). Title levels: 1 and 2 by layout class, 2–6 by an optional LLM; no font-size clustering (H4).
2. **MinerU reading order.** From the layout model or the vision-language model (C6). No XY-cut and no column detection in the clone; the rule-based "flash" parser is unread.
3. **MinerU cross-page tables.** The conditions are unread. Readable: pairing, repeated-header count, boundary rows, LLM cell decision and its rule completion (X4).
4. **MinerU garbled text.** Per-span private-use rule, 65535-character cap, empty-box rule, contrast gate, rotated-character filter, OCR noise list including `(cid:)`; no CID-font handling; document-level decision unread (O3, O4).
5. **pymupdf4llm.** Columns: C1–C4 (and C5 on the layout path). Margins: fixed strips, default 0 from `to_markdown`. Wide blocks end columns through the union test. Headers: H1 (body = most frequent rounded size with a floor of 12, up to six levels), H2, H3. Tables: T9. Graphics: X9. Chunk metadata: X10. OCR: O1, O2.
6. **PDFMathTranslate.** F1–F4. Sub/superscript: size below 0.79 of the paragraph size; no baseline rule; the baseline offset is stored only for typesetting. A font-name rule can make our equation test more reliable when narrowed; measured is what the pattern matches (F1), not the gain on labelled blocks.
7. **pdfplumber.** T1–T5; answer at the end of section 2.
8. **Grades and gaps.** Section 9.

## 9. Lesson index

| ID | Lesson | Source file | Grade | Gap | Against 1.1.0 |
| --- | --- | --- | --- | --- | --- |
| F1 | Font-name pattern (narrowed) | `pdf2zh/converter.py` | A | 1 | new |
| F2 | Unicode categories and Greek block | `pdf2zh/converter.py` | A | 1 | partly there |
| F3 | Script by size ratio 0.79 | `pdf2zh/converter.py` | A | 1 | partly there |
| F4 | One token per inline formula | `pdf2zh/converter.py` | A | 1 | new |
| F5 | Superscript by ratio 0.8 and baseline direction | `src/helpers/document_layout.py` | A | 1 | partly there |
| F6 | No script search inside formulas and tables | `mineru/backend/analysis/pdf/text/content.py` | A / C | 1 | new |
| F7 | Formula number joins equation | `mineru/backend/analysis/pdf/formulas.py` | A | 1 | already there |
| F8 | Inline or display by 70% containment | `mineru/model/layout/pp_doclayout_v2_base.py` | A | 1 | new |
| T1 | pdfplumber defaults | `pdfplumber/table.py` | A | 2 | new |
| T2 | Column edges from three alignments | `pdfplumber/table.py` | A | 2 | new |
| T3 | Row edges from text lines | `pdfplumber/table.py` | A | 2 | partly there |
| T4 | Snap, join, intersect, cells | `pdfplumber/table.py` | A (B with rules) | 2 | not needed |
| T5 | Characters into cells, word breaks | `pdfplumber/utils/text.py` | A | 2 | partly there |
| T6 | Columns from the fullest row, spans by width | `mineru/model/table/rec/unet_table/table_recover.py` | A | 2 | new |
| T7 | Split text across cells | `mineru/model/table/rec/unet_table/utils_table_recover.py` | A | 2 | new |
| T8 | Trim noise rows and columns | `mineru/model/table/rec/unet_table/utils_table_recover.py` | A | 2 | new |
| T9 | pymupdf4llm table handling | `src/helpers/pymupdf_rag.py` | B | 2 | not for us |
| C1 | Block preparation | `src/helpers/multi_column.py` | A / B | 3 | partly there |
| C2 | Growing column rectangles | `src/helpers/multi_column.py` | A | 3 | new |
| C3 | Cleaning and merging rectangles | `src/helpers/multi_column.py` | A | 3 | new |
| C4 | Ordering key (defective) | `src/helpers/multi_column.py` | A | 3 | do not copy |
| C5 | Stripes, solitaries, multi-gutter sweep | `src/helpers/utils.py` | A | 3 | partly there |
| C6 | Order from the layout model | `mineru/model/layout/pp_doclayout_v2_onnx.py` | C | 3 | not for us |
| H1 | Body size and six levels | `src/helpers/pymupdf_rag.py` | A | 4 | new, defects measured |
| H2 | Levels by rank among headings | `src/helpers/document_layout.py` | A | 4 | new |
| H3 | Levels from bookmarks | `src/helpers/pymupdf_rag.py` | A | 4 | already there |
| H4 | Two levels by class, LLM beyond | `mineru/backend/postprocess/title_leveling.py` | C | 4 | not for us |
| O1 | U+FFFD double condition, early exits | `src/ocr/analyze_page.py` | A / C | 5 | new |
| O2 | Existing OCR layer; OCR of the unreadable part | `src/ocr/analyze_page.py` | A / B | 5 | new |
| O3 | Private-use rule per span | `mineru/backend/analysis/pdf/text/native.py` | A | 5 | partly there |
| O4 | Character cap, empty box, contrast, rotation | `mineru/backend/analysis/pdf/text/native.py` | A / B / C | 5 | new |
| O5 | Image-only page; `(cid:N)` | `pdf2zh/high_level.py` | A | 5 | already there |
| X1 | Header and footer anchors | `mineru/model/layout/pp_doclayout_v2_base.py` | A | — | new |
| X2 | Blocks under a footnote | `mineru/model/layout/pp_doclayout_v2_base.py` | A | — | new |
| X3 | Caption inside a figure | `mineru/model/layout/pp_doclayout_v2_base.py` | A | — | new |
| X4 | Cross-page table details | `mineru/backend/postprocess/table_merge/llm_cell_merge.py` | A / C | — | partly there |
| X5 | Line, space and drop-cap thresholds | `mineru/backend/analysis/pdf/text/lines.py` | A | — | partly there |
| X6 | Table rotation by vote | `mineru/backend/analysis/pdf/tables.py` | A / C | — | new |
| X7 | Line rebuilding with top-or-bottom tolerance | `src/helpers/get_text_lines.py` | A | 1 | partly there |
| X8 | List levels, item starts, hyphens | `src/helpers/document_layout.py` | A | — | mostly there |
| X9 | Figure clusters from drawings | `src/helpers/pymupdf_rag.py` | B | — | new |
| X10 | Page chunk metadata | `src/helpers/document_layout.py` | A | — | already there |
| X11 | Repeated headers and footers | `src/helpers/chunking/sentence_builder.py` | A | — | already there |
| X12 | Paragraphs from characters | `pdf2zh/converter.py` | A | — | already there |
| X13 | Chain clustering, layout text, duplicates | `pdfplumber/utils/text.py` | A | — | already there |
| X14 | MinerU output format | `mineru/render/_internal/content_list/common.py` | A | — | already there |
| X15 | Caption patterns | `src/helpers/chunking/sentence_builder.py` | A | — | already there |

## 10. Open points

- No labelled evaluation was done. The proposals of sections 1–4 need thresholds set on our regression set.
- docvortex was not read; everything in 0.2 stays unknown, including MinerU's paragraph, list and cross-page table rules.
- The licences of PDFMathTranslate and pdfplumber are not confirmed from the clones.
- No three-column page was identified among the local samples, so C2 and C5 are unmeasured for that case.
- The sample is 13 papers, ten of them made with LaTeX (nine machine-learning papers in English, one paper in Chinese); publisher-typeset journals with renamed fonts are under-represented.
- The pages behind M3 and M4 were not viewed as images; the observations are read from extracted rows and rectangles.
