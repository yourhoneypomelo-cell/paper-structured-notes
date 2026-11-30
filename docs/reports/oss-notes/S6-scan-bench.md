# S6 — Scan classification, OCR positions, parsing benchmarks, GROBID zones

Worker report (read-only study of local clones, no network, nothing executed).
Sources: `.tmp/oss/src/{pdf-inspector, liteparse, olmocr, OmniDocBench, grobid}`.
Judged against product version 1.1.0 (block rectangles saved and drawn; OCR through
`tesseract` stdin, plain text back; fuzzy running headers on OCR pages; OCR heading only when
the title part reads like words; review found text similarity 0.83 to 0.96 but no table
typing, missed captions/headings and an empty title on OCR pages).

## 0. How to read this report

- Paths are repo-relative, prefixed with the clone name. Line numbers are those of the local
  clone as read on 2026-11-30; every number quoted for a threshold was re-checked with a search.
- How each statement is known: **[read]** read in source, **[grep]** measured by a search over
  the clone, **[inferred]** my inference (gap named), **[external]** general knowledge that is
  not in any clone and must be verified in the sandbox before it is relied on.
- Grades: **A** = implementable in stdlib Python within our constraints, **B** = needs an
  optional tool (PyMuPDF, pdfplumber, `tesseract`, ...), **C** = not feasible for us.
  "Already there" = the lesson only repeats what version 1.1.0 does.
- Sparse clones: olmocr has only `olmocr/bench`, OmniDocBench only `README.md` and the CDM
  README, grobid only `doc/`. Limits that follow from this are listed in section 9.

Contents: 1 pdf-inspector decision procedure · 2 positions from OCR and the TSV
recommendation · 3 liteparse (OCR gate, garbled text, spatial text, agent outputs, defaults)
· 4 OCR/rendering tools probed · 5 olmOCR-bench · 6 OmniDocBench · 7 GROBID guidelines
· 8 checklist of 32 page-level visual checks · 9 grades, priorities, gaps.

---

## 1. pdf-inspector: text / scanned / image-based / mixed

Detection does **not** read extracted characters. It scans content-stream bytes per page for
text-showing operators (`Tj`, `TJ`, `'`, `"`), `Do`/inline images, path operators, `Tf`, `Tr`,
and looks at the fonts actually used (`pdf-inspector/README.md` L240–245, [read]).
Default: 8 pages sampled evenly including first and last (`src/detector.rs` L585–614).

### PI-01 · Defaults of the detector
- Source: `pdf-inspector/src/detector.rs` L112–122
```rust
            strategy: ScanStrategy::Sample(8),
            min_text_ops_per_page: 3,
            text_page_ratio_threshold: 0.6,
```
- Does: 8 sampled pages; a page needs at least 3 text operators; a document is text-based
  when at least 60 % of the sampled pages are text pages. The comment at L115–116 says early
  exit on the first non-text page was dropped because of image-only covers.
- For us: we classify every page anyway (we extract all pages), so sampling is not needed;
  adopt the 0.6 ratio for a document-level class next to the per-page classes. **A**

### PI-02 · When a page counts as a text page
- Source: `pdf-inspector/src/detector.rs` L279–294 (excerpt L286–293)
```rust
            if analysis.text_operator_count >= effective_min_ops
                && !is_image_dominated
                && analysis.unique_text_chars >= 5
                && !analysis.has_vector_text
                && !analysis.has_only_type3_fonts
                && !analysis.has_invisible_text_layer
            {
                pages_with_text += 1;
```
- Does: `effective_min_ops` is `min_text_ops_per_page.max(10)` when the page has images, else
  3 (L281–285). `is_image_dominated` = `image_count > 10 && image_count > text_operator_count * 3`
  (L279–280). At least 5 distinct non-space characters. Vector-outlined pages, Type3-only
  pages and pages whose whole text layer is invisible never count as text pages.
- For us: our "usable text layer" test is character statistics only. Add the two negative
  conditions we lack: hidden layer over a scan (PI-06/07) and outlined text (PI-08); raise the
  minimum amount of text when the page carries a large image. **A** for the character rules,
  **B** for image/hidden-layer signals (see PI-07).

### PI-03 · "Template image" page: a scan that carries a little real text
- Source: `pdf-inspector/src/detector.rs` L307–317 and L2119–2122, L2191–2196
```rust
            let alphanum_ok = analysis.unique_alphanum_chars < 10
                && !(analysis.has_decodable_text_fonts && analysis.text_operator_count >= 10);
```
```rust
            if (analysis.has_template_image
                && (analysis.image_count <= 1 && analysis.text_operator_count < 50 && alphanum_ok))
                || analysis.has_invisible_text_layer
            {
                pages_with_template_images += 1;
```
- Does: `has_template_image` = one image XObject of at least `500_000` pixels
  (`TEMPLATE_IMAGE_THRESHOLD`, L2122) or tiles summing to 4 times that (L2194, "Tiled scans:
  many small image tiles (e.g., JBIG2 strips)"). Such a page is a scan when it has at most one
  image, fewer than 50 text operators and fewer than 10 distinct ASCII alphanumerics in the raw
  strings (unless decodable CID fonts explain the low count). Per-page routing adds
  `sparse_text_over_scan`: template image and fewer than `min_text_ops_per_page.max(10)` text
  operators (L460–461) — a masthead, stamp or date line over a scan (L2219–2230).
- For us: this is the case "page image plus a stamp/header in real text". Today such a page
  passes as text (the stamp is clean text) and the body is lost. Rule to add: large image
  (PI-07 signal) and little text means OCR the page and keep the native stamp as a separate
  block. **B** (needs image size or coverage from PyMuPDF/pdfplumber/pdfminer; `pdfimages -list`
  would also do).

### PI-04 · Document class and confidence (the ladder)
- Source: `pdf-inspector/src/detector.rs` L360–384 (excerpt L367–374)
```rust
    } else if pages_with_text == 0 && (pages_with_images > 0 || pages_with_vector_text > 0) {
        // No extractable text but has images or vector-outlined text
        ocr_recommended = true;
        if total_text_ops == 0 && pages_with_vector_text == 0 {
            (PdfType::Scanned, 0.95)
        } else {
            (PdfType::ImageBased, 0.8)
        }
```
- Does: evaluated in this order ([read], L360–384; `text_ratio` = text pages / sampled pages,
  `template_ratio` = template pages / sampled pages):

| # | Condition | Class | Confidence | OCR recommended |
|---|---|---|---|---|
| 1 | template-image pages exist and `pages_with_text > 0` | Mixed | `0.5 + (0.3 * (1.0 - template_ratio))` | yes |
| 2 | `text_ratio >= 0.6` | TextBased | `text_ratio` | no |
| 3 | no text page, images or vector text present, and `total_text_ops == 0 && pages_with_vector_text == 0` | Scanned | `0.95` | yes |
| 3b | same, but some text operators or vector text | ImageBased | `0.8` | yes |
| 4 | some text pages and images or vector text | Mixed | `0.7` | yes |
| 5 | `total_text_ops == 0` | Scanned | `0.9` | yes |
| 6 | otherwise | TextBased | `text_ratio.max(0.5)` | no |

  Extra rule for dense newspapers (L400–427): a TextBased document with at least 3 sampled
  pages gets `ocr_recommended` when at least half of them have `text_operator_count >= 1500`,
  `font_change_count >= 50` and font changes per text operator `< 0.15`.
- For us: report a document class with these six branches and a confidence; keep our run
  status separate (class = what the file is, status = what we achieved). **A**

### PI-05 · Per-page OCR list
- Source: `pdf-inspector/src/detector.rs` L430–507 (excerpt L462–469)
```rust
                if (analysis.has_template_image && looks_like_scan)
                    || analysis.has_vector_text
                    || analysis.has_invisible_text_layer
                    || sparse_text_over_scan
                    || (analysis.text_operator_count < config.min_text_ops_per_page
                        && analysis.has_images)
                {
                    ocr_pages.push(page_num);
```
- Does: TextBased → empty list; Scanned/ImageBased → all pages (L431–432); Mixed → every page
  is analysed and listed by the rule above. Then "Phase 3" (L478–504) adds pages whose used
  fonts are undecodable (PI-09) in any class, including pages that were not sampled.
- For us: our OCR decision is already per page (already there). New: the five conditions give
  named reasons we can copy (PI-10). **A**

### PI-06 · Invisible text: how hidden text operators are counted
- Source: `pdf-inspector/src/detector/content_scan.rs` L544–581 (excerpt L553–558)
```rust
    fn text_shown(&mut self, bytes: usize) {
        self.executed_text_ops += 1;
        match self.render_mode {
            3 => self.executed_hidden_text_ops += 1,
            7 => {
                self.executed_hidden_text_ops += 1;
```
- Does: follows `Tr` (modes 0..=7 only, L1124–1131), `q`/`Q`, `cm`, form XObjects run in place
  (limits: 1 000 form invocations, 32 MiB of form content, 256 saved states; past a limit the
  page is "incomplete" and is never called hidden). Mode 3 is invisible; mode 7 (clip only)
  counts as hidden until something is painted through the clip.
- For us: the missing signal. See PI-07 for the page rule and how we can obtain it. **B**

### PI-07 · Invisible OCR layer over a scan: the page rule and what is done about it
- Source: `pdf-inspector/src/detector/content_scan.rs` L32, L970–993 (excerpt L988–993)
```rust
    fn shows_only_a_hidden_text_layer(&self) -> bool {
        !self.incomplete
            && self.executed_text_ops > 0
            && self.executed_hidden_text_ops == self.executed_text_ops
            && self.covers_page()
    }
```
- Does: **all** executed text operators are hidden **and** the images actually drawn cover at
  least half of the visible page box (`COVERING_IMAGE_MIN_PAGE_FRACTION: f64 = 0.5`, L32;
  coverage tallied on a 64 × 64 grid, L243, clipped to the page, never more than the images'
  own area, L972–976). Consequences ([read]): the page is not a text page (`src/detector.rs`
  L291), counts as a template-image page (L314), is an OCR page (L464), gets the reason
  `invisible_text_layer` first (L689–693; definition `src/lib.rs` L135–140: "What that layer
  says is not what the page shows, so the page is read from its raster"). In per-page
  extraction `needs_ocr` is true and the public API returns empty markdown for the page
  (`src/lib.rs` L837–843, L855–859); the OCR orchestrator keeps the hidden layer as a candidate
  and compares it with the fresh OCR (`src/vision/fusion.rs` L437–518: native kept when OCR is
  weak or adds no material coverage, replaced or fused otherwise).
- liteparse does the same with different thresholds (LP-02): at least 90 % of the characters
  in render mode 3, or at least 90 % of the text objects painted *before* the full-page raster,
  and then the new OCR **replaces** the layer.
- For us: today a scan with a hidden layer looks like a normal text page; we inherit the
  scanner's OCR mistakes without saying so, although that layer does give us word positions.
  Recommendation [inferred]: (1) detect it; (2) class the page `ocr_layer` with reason
  `invisible_text_layer`; (3) keep the layer's text and rectangles (they are the only positions
  we get for free) but mark the blocks as OCR-derived and run the same OCR quality checks as for
  our own OCR; (4) when `tesseract` exists, compare the two texts and report the similarity; do
  not emit both. How to detect within our constraints: with PyMuPDF the text trace reports a
  render type per span, with pypdf an operator visitor sees `Tr` [external, verify on the
  installed versions]; stdlib fallback in the spirit of pdf-inspector: inflate the page's
  content streams with `zlib` and compare the count of `3 Tr` with the count of text-showing
  operators, plus one image of at least 500 000 pixels on the page. **B** (precise) /
  **A** (byte-scan heuristic for plainly Flate-coded streams).

### PI-08 · Vector-outlined text (glyphs drawn as paths)
- Source: `pdf-inspector/src/detector.rs` L969–991, constants L1038 and L1045 (excerpt L985–991)
```rust
    let mut has_vector_text = path_ops >= 1000
        && path_ops > text_ops.saturating_mul(200)
        && (unique_alphanum_chars as usize) < VECTOR_TEXT_MIN_ALPHANUMERICS;
    if has_vector_text {
        let decoded = decoded_text_counts(doc, page_id);
        has_vector_text = !(decoded.through_cid_cmap && decoded.is_page_text(path_ops));
    }
```
- Does: at least 1000 path operators, more than 200 per text operator, and fewer than
  `VECTOR_TEXT_MIN_ALPHANUMERICS` (30) distinct alphanumerics. Because CID strings hide their
  letters in the raw bytes, such a page is re-judged on decoded text: it stays a text page when
  it shows at least 30 distinct alphanumerics and at most
  `VECTOR_TEXT_MAX_PATH_OPS_PER_CHARACTER` (100) path operators per character (L1073–1077).
  Consequences: not a text page (L289), pushes the document to ImageBased/Mixed (L367–377),
  always an OCR page in a Mixed document (L463), reason `vector_text` (L697–699), `needs_ocr`
  in per-page extraction (`src/lib.rs` L832–834, L842). liteparse: reason `vector-text` when
  dark filled path area not covered by text is at least 400 pt² (LP-03).
- For us: a fully outlined page has no characters, so we already OCR it (already there). The
  gap is the hybrid page (live running title, outlined body) which we accept as text. Add:
  few characters for the page size (LP-01 numbers) and many path operators → OCR the page,
  reason `vector_text`. Path counts: PyMuPDF drawings, or the same byte scan as PI-07. **B/A**

### PI-09 · Undecodable fonts decided from the font dictionaries
- Source: `pdf-inspector/src/detector.rs` L1472–1546, L1672–1775 (excerpt L1500–1504)
```rust
    // Fallback 1: W array CIDs look like Unicode codepoints → passthrough works.
    // Many PDF generators (Chromium, wkhtmltopdf) use Identity-H where CID = Unicode.
    if crate::tounicode::cid_values_look_like_unicode(cid_font_dict) {
        return true;
    }
```
- Does: a page is flagged when a **used** Type0 font has `Identity-H`/`Identity-V` encoding,
  no `/ToUnicode` and no fallback, **and** no other decodable font is used on the page
  (L1714: `has_undecodable_identity_h && !has_other_decodable_font`). Fallbacks: the `/W` CIDs
  look like Unicode (median CID at least 0x41, `src/tounicode.rs` L3104–3109), the embedded
  font has a Unicode cmap (L1506–1529), or the standard Mac glyph order (L1530–1543). A page
  using only Type3 fonts without `/ToUnicode` is flagged too (L1721–1743). Only fonts selected
  by `Tf` count, not fonts merely listed in the resources (L1666–1671). Pages whose fonts name
  glyphs only by index (`gid53`-style names) are collected as "gid pages"
  (`src/extractor/mod.rs` L790–792; the name parsing at `src/extractor/fonts.rs` L1860–1889 was
  seen by search only); when all pages are gid pages the markdown is suppressed
  (`src/lib.rs` L4916–4918, L4967–4975).
- For us: explains *why* text is garbled before any character is decoded; useful as a reason
  detail (`garbled_text: identity_h_no_tounicode`). Needs font dictionaries: pypdf or PyMuPDF
  expose them. Our character statistics stay the decisive test. **B**

### PI-10 · Garbled text judged on the extracted characters
- Source: `pdf-inspector/src/text_quality.rs` L353–371 (excerpt L361–368)
```rust
    if evidence.chars <= 80 && evidence.longest_replacement_run >= 2 {
        return true;
    }

    let replacement_density_bps = evidence.replacement_chars * 10_000 / evidence.chars;
    let enough_bad_text = evidence.replacement_chars >= 12 && replacement_density_bps >= 500;
    let repeated_bad_spans = evidence.replacement_spans >= 3 && replacement_density_bps >= 250;
    let long_bad_run = evidence.longest_replacement_run >= 8 && replacement_density_bps >= 250;
```
- Does (all thresholds [read] in the same file):

| Signal | Rule | Lines |
|---|---|---|
| U+FFFD on a page | page of at most 80 chars with a run of 2; else 12 chars and 5 % density, or 3 spans and 2.5 %, or a run of 8 and 2.5 % ("so math formulas do not force full-page OCR") | L353–371 |
| U+FFFD in one span | run of 2 or 3 in total | L373–376 |
| Private use (U+E000–F8FF and planes 15/16) | run of 3, or at least 5 chars with 2 private-use making up half | L378–404, L424–429 |
| C1 controls U+0080–009F | token of at least 5 chars with 2 controls and at least 5 % | L410–422 |
| Symbol soup | at least 50 counted chars and fewer than half alphanumeric (dot leaders and markdown marks ignored) | L436–471 |
| CID read as Latin-1 | at least 20 chars, at least 40 % in U+00A0–00FF, ASCII letters under a third | L513–519 |
| `Word$Word$Word` | more than 10 `$` and (more than 20 letter-$-letter or more than half of all `$`) | L57–76 |
| Substitution cipher | at least 200 ASCII letters, vowel ratio at most 0.30, and (mid-word lower→upper flips in at least 10 % of at least 100 bigrams, or letter-frequency cosine to English `< 0.60` with sorted-shape cosine `>= 0.90`) | L82–85, L190–225 |

- For us: character statistics exist (already there in principle). Worth adding: the density
  rules that keep math pages from being condemned, the private-use and C1 runs, and the cipher
  test (text that is 100 % printable ASCII but shifted; statistics on "printable share" miss
  it). All pure string code. **A**

### PI-11 · Overrides after extraction: sparse text and garbage
- Source: `pdf-inspector/src/lib.rs` L4894–4965 (excerpt L4950–4957)
```rust
    if pdf_type == PdfType::TextBased
        && page_count > 0
        && pages_needing_ocr.is_empty()
        && markdown.is_some()
    {
        let md_len = markdown.as_ref().map_or(0, |m| m.len());
        let chars_per_page = md_len as f32 / page_count as f32;
        if chars_per_page < 50.0 && md_len < 500 {
```
- Does: a "text-based" file that yields fewer than 50 characters per page and fewer than 500
  in total gets all pages flagged for OCR. A Mixed document whose text is symbol soup becomes
  `Scanned` with confidence 0.95 and its text is dropped (L4897–4902); a TextBased one gets
  `has_encoding_issues` and all pages flagged (L4907–4914).
- For us: add the document-level sanity check (characters per page) to catch files where
  every page "has text" but only a few characters. **A**

### PI-12 · What the caller gets
- Source: `pdf-inspector/src/detector.rs` L49–99 (excerpt L92–98)
```rust
    /// 1-indexed page numbers that need OCR (image-only or insufficient text).
    /// Empty for TextBased. All pages for Scanned/ImageBased. Specific pages for Mixed.
    pub pages_needing_ocr: Vec<u32>,
    /// Per-page explanation for `pages_needing_ocr`: 1-indexed page → reason
    /// codes (`scanned`, `no_text`, `vector_text`, `invisible_text_layer`,
    /// `suspected_garbled_text`). Only contains pages that need OCR.
    pub ocr_reasons_by_page: std::collections::BTreeMap<u32, Vec<String>>,
```
- Does: document level: `pdf_type`, `page_count`, `pages_sampled`, `pages_with_text`,
  `confidence` (0.0–1.0, L59–60), `ocr_recommended`. Page level: no class and **no per-page
  confidence**, only membership in `pages_needing_ocr` plus reason codes; reason order is
  invisible layer, garbled, vector text, else `scanned` (image-backed) or `no_text` (nothing
  behind it) (L689–710). Processing adds `has_encoding_issues` and per-font `cmap_gaps`
  (codes shown / interpolated / unmapped, `src/lib.rs` L155–181, L227–236); per-page extraction
  returns `needs_ocr` and `ocr_reason` (`src/lib.rs` L523–535).
- For us: we have statuses with reasons (already there). Adopt the five reason codes verbatim
  as page classes so that our index says for every page which of them applied. **A**

### PI-13 · Encryption
- Source: `pdf-inspector/src/lib.rs` L4396–4425 (excerpt L4418–4424)
```rust
    match Document::load_mem_with_options(buf, with_password(pw)) {
        Ok(doc) => Ok(doc),
        Err(inner) if !pw.is_empty() => {
            Document::load_mem_with_options(buf, with_password("")).map_err(|_| inner)
        }
        Err(inner) => Err(inner),
    }
```
- Does: given password, then the empty password (owner-only protection); otherwise
  `PdfError::Encrypted` ("PDF is encrypted", L6865–6866). Note L4398–4402: "Some encrypted PDFs
  load structurally but leave their streams encrypted (`is_encrypted()` stays true); reading
  them yields garbage until we re-load with a password."
- For us: empty password then `encrypted` is already there. New check: ask the backend whether
  the file is encrypted even when opening succeeded, before the garbled test runs, so that a
  still-encrypted file is reported as `encrypted` and not as `garbled_text`. **A**

### PI-14 · Loading must fail loudly
- Source: `pdf-inspector/src/lib.rs` L4259–4267, L4332–4346, L4427–4431 (excerpt L4341–4346)
```rust
    let page_count = doc.get_pages().len() as u32;
    if page_count == 0 {
        return Err(PdfError::Parse(
            "document has no readable pages".to_string(),
        ));
    }
```
- Does: bytes before `%PDF-` are dropped, a missing end-of-file marker and a broken
  `startxref` are repaired, and a document that loads with zero pages is an error "rather
  than letting a pageless document masquerade as a successful parse" (L4332–4336).
- For us: zero pages must be `failed` with a reason, never `success` with empty output. **A**

### PI-15 · Columns
- Source: `pdf-inspector/src/extractor/layout.rs` L16–336 (excerpt L26–30)
```rust
    const BIN_WIDTH: f32 = 2.0;
    const MIN_GUTTER_WIDTH: f32 = 8.0;
    const MIN_VERTICAL_SPAN_RATIO: f32 = 0.30;
    const MIN_ITEMS_PER_COLUMN: usize = 10;
    const NOISE_FRACTION: f32 = 0.15;
```
- Does: horizontal occupancy histogram in 2 pt bins; a gutter is a run of bins at or below
  15 % of the fullest bin, at least 8 pt wide, centre not within 5 % of the content edges
  (L210–222); items wider than 60 % of the content width are left out so that titles and
  full-width abstracts do not fill the gutter (L162–167); no split when the content is under
  200 pt wide or has fewer than 20 items (L147–153); each column needs 10 items and 30 %
  vertical span. Fallbacks: relative valleys from 30 items on, accepted only when both sides
  read like prose (L240–279), then a single XY cut, not on table pages (L325–333).
- For us: reference values for our column rule and for the reviewer (a gutter under 8 pt or a
  spanning block is where interleaving starts). Applies unchanged to OCR line boxes once we
  have them (section 2). **A**

### PI-16 · Lines, paragraphs, headings by size
- Source: `pdf-inspector/src/markdown/analysis.rs` L692–750 (excerpt L715–720); also L32–58,
  L494–523, L766–815; `src/extractor/layout.rs` L2922–2955, L2990
```rust
    // Cluster sizes within 0.5pt into same tier (use first value as representative)
    let mut tiers: Vec<f32> = Vec::new();
    for size in heading_sizes {
        let already_in_tier = tiers.iter().any(|&t| (t - size).abs() < 0.5);
        if !already_in_tier {
            tiers.push(size);
```
- Does: body size = most frequent size among items of at least 9 pt (ties → smaller);
  heading tiers = sizes at least 1.2 × body, clustered within 0.5 pt, at most 4, digit-only
  lines excluded; when nothing clears 1.2, bold lines at least 1.05 × body form the tiers;
  without tiers: ratio `>= 2.0` H1, `>= 1.5` H2, `>= 1.25` H3, else H4; bold same-size headings
  go one level below the last tier (clamped 2..6, L98–103); body size is corrected when a third
  of the lines would be "headings" (L617–690). Same line: baseline within 3.0 pt (L2990); stream
  order is replaced by y-sorting when more than 40 % of the jumps over 50 pt go upward. New
  paragraph when the gap exceeds `(median * 1.3).max(base_size * 1.5)`, fallback 1.8 × body.
- For us: numbers to compare our heading and paragraph rules against; the 0.5 pt clustering
  and "digit-only lines never define a heading tier" are cheap additions. **A**

### PI-17 · Running headers/footers and page numbers
- Source: `pdf-inspector/src/markdown/furniture.rs` L301–320 (excerpt L303–310); also L21–43,
  L220–228, L353, L464, L478; `src/extractor/layout.rs` L1123–1155
```rust
/// A line is considered a repeated header/footer if:
/// 1. Its normalized text appears on `>= max(3, page_count * 30%)` distinct pages
/// 2. It is at least 10 characters long
/// 3. It doesn't look like a structural element (heading, list item)
/// 4. It consistently appears in the top or bottom N distinct Y positions
/// 5. Its Y positions across pages have low variance (consistent placement),
///    distinguishing true headers/footers from table content that happens to
///    land near page margins
```
- Does: N = 5 edge lines; leading/trailing digits are stripped before comparison; y standard
  deviation under 5 % of the page span; the first occurrence is kept; a row holding a
  heading or list item is protected. Documents under 3 pages use position instead: a block of
  at most 2 edge lines, isolated by 1.8 × the median leading, at most 90 characters, set
  smaller than body, never a footnote (a block starting with a digit, `(a)`, `† ‡ § ¶ *` or a
  single lowercase letter stays, L176–192). Page numbers: at most 4 ASCII digits with
  y above 720 or below 100 pt (bottom-left origin), judged with document-wide context.
- For us: repeated-header removal is already there. Take over the two protections: keep the
  first occurrence (the title page often carries the journal line as metadata) and never strip
  marker-led edge blocks (footnotes). **A**

### PI-18 · Captions and tables
- Source: `pdf-inspector/src/markdown/classify.rs` L4–65 (excerpt L34–41);
  `src/tables/detect_heuristic.rs` L34–38, L75, L82, L126; `src/lib.rs` L5103–5112
```rust
    // "Figure" and "Table" need a digit/reference after them to distinguish
    // captions ("Table 1", "Figure 3.2") from headings ("Table of Contents")
    for prefix in ["Figure ", "Table "] {
        if let Some(rest) = trimmed.strip_prefix(prefix) {
            if rest
                .trim_start()
                .starts_with(|c: char| c.is_ascii_digit() || c == '(' || c == '#')
            {
```
- Does: caption = line starting with `Fig. `, `Fig `, `Source:`, `Note:` ..., or `Figure `/
  `Table ` followed by a digit, `(` or `#`. Tables: rows = items within 5.0 pt in y; items
  merge into one cell while the x gap is at most `font_size * 0.5` and sizes differ by at most
  20 %; a space is inserted when the gap exceeds `font_size * 0.08`. A table that captured less
  than a quarter of the text of its region (regions over 200 characters) is rejected.
- For us: the digit-after-prefix rule separates captions from in-text mentions; the cell-gap
  rule (0.5 × font size) is what we need for table typing on OCR pages once word boxes exist
  (section 2). **A**

---

## 2. Positions from OCR (word boxes), confidence, and what we should do

Finding [read + grep]: **neither tool uses Tesseract's TSV or hOCR**. liteparse calls the
Tesseract library in-process and walks the result iterator word by word; pdf-inspector does
not use Tesseract at all (PP-OCRv6 on ONNX Runtime, line polygons). A search for
`tsv|hocr|image_to_data|tessedit` finds only spreadsheet file extensions in liteparse and
nothing in pdf-inspector's OCR code. Both tools turn every OCR result into the **same
positioned item type as native text** and run the **same layout rules** on it. That is the
step version 1.1.0 lacks, and it explains the review result (no tables, missed captions and
headings, empty title on OCR pages).

### OCR-01 · liteparse: Tesseract through library calls, one result per word
- Source: `liteparse/crates/liteparse/src/ocr/tesseract.rs` L121–148 (excerpt L125–132)
```rust
                if let Ok((text, left, top, right, bottom, confidence)) =
                    iter.get_word_with_bounds()
                {
                    // tesseract-rs returns confidence 0-100, normalize to 0-1
                    let conf = confidence / 100.0;

                    // Filter low confidence (below 30%, matching TS behavior)
                    if conf > 0.3 && !text.trim().is_empty() {
```
- Does: `tesseract_rs::TesseractAPI` (L5), iterator level `RIL_WORD` (L145); each word gives
  text, pixel box `[left, top, right, bottom]` and confidence 0–100, divided by 100. A word is
  kept only when its confidence is **above 0.3** and its text is not blank. `polygon: None`
  (L137): Tesseract words are axis-aligned boxes.
- For us: the same data is available from the command line as TSV word rows (recommendation
  below). The stated cut-off is 30 on Tesseract's 0–100 scale. **B** (needs `tesseract`)

### OCR-02 · liteparse: engine settings that matter for boxes
- Source: `liteparse/crates/liteparse/src/ocr/tesseract.rs` L56–60, L80–96, L113–117 (excerpt L92–96)
```rust
            // Match the tesseract CLI's default page segmentation mode (PSM_AUTO,
            // i.e. 3). The C++ library's own default when SetPageSegMode is never
            // called is PSM_SINGLE_BLOCK (6), which assumes the image is a single
            // uniform block of text and performs poorly on full-page layouts.
            api.set_page_seg_mode(TessPageSegMode::PSM_AUTO)?;
```
- Does: page segmentation mode 3; grayscale input ("Tesseract binarizes internally", L56–57);
  the render resolution is passed explicitly because "Tesseract can't infer DPI from a raw
  RGB buffer ... so it falls back to a guess and warns" (L113–117); traineddata from config,
  then `TESSDATA_PREFIX`, then a default folder (L80–86); language codes are mapped
  (`zh` → `chi_sim`, `zh-tw` → `chi_tra`, L17–37).
- For us: keep mode 3 (the CLI default) and pass `--dpi` with the resolution we rendered at
  (`--dpi` is a CLI flag [external]). **B**

### OCR-03 · liteparse: the result every OCR engine must return
- Source: `liteparse/crates/liteparse/src/ocr/mod.rs` L17–45 (excerpt L19–24)
```rust
pub struct OcrResult {
    pub text: String,
    /// Bounding box in pixel coordinates: [x1, y1, x2, y2] (left, top, right, bottom).
    pub bbox: [f32; 4],
    /// Confidence score in 0.0–1.0 range.
    pub confidence: f32,
```
- Does: text + pixel box + confidence are mandatory; polygon, per-word boxes and rotation are
  optional. The docs state the design rule: "The LiteParse OCR API is designed specifically
  for approaches that return text with bounding boxes." and "If you are trying to integrate a
  method that doesn't return bounding boxes, you will have to generate dummy bounding boxes."
  (`liteparse/docs/src/content/docs/liteparse/guides/ocr.md` L231, L233).
- For us: OCR text without boxes cannot enter a layout pipeline; this is exactly our gap. **B**

### OCR-04 · liteparse: pixels to page units, box height as font size
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L1597–1599, L1854–1861, L1886–1899 (excerpt L1888–1895)
```rust
                x: ocr_x,
                y: ocr_y,
                width: ocr_w,
                height: ocr_h,
                rotation,
                font_name: Some("OCR".to_string()),
                font_size: Some(font_size_hint),
                confidence: Some((r.confidence * 1000.0).round() / 1000.0),
```
- Does: `let scale_factor = 72.0 / page_dpi;` (L1599) converts pixel boxes to points with a
  top-left origin; the item is an ordinary `TextItem` whose font name is `"OCR"`, whose font
  size is the box height (for 90°/270° text the box width; for a tilted line the polygon side,
  L1851–1861) and which keeps its confidence rounded to three decimals.
- For us: same conversion gives our rectangle format (page, x0, y0, x1, y1; origin top left).
  Compute the scale as page width in units / image width in pixels so that it is right for
  any renderer. Height in page units becomes the "font size" of an OCR line. **B**

### OCR-05 · pdf-inspector: OCR lines go through the unchanged layout pipeline
- Source: `pdf-inspector/src/vision/fusion.rs` L180–192, L583–646 (excerpt L185–191)
```rust
    let (items, _) = ocr_text_items(page);
    let markdown = to_markdown_from_items_with_rects_and_page_count(
        items,
        options.clone(),
        &[],
        document_page_count,
    );
```
- Does: each recognised line polygon is clamped to the image, converted with
  `pixel_rect_to_pdf_rect` (L600–605) and stored as a text item with `font: "OCR"` (L612) and
  `font_size: rect.height.max(1.0)` (L615). Engine order is not trusted: "OCR engines do not
  share an ordering contract. Geometry gives the deterministic top-to-bottom seed expected by
  the existing layout pipeline, which can still replace it with column-aware reading order."
  (L635–637). Columns, headings, tables and furniture rules then run as for native text.
- For us: do not write a second, OCR-only segmenter. Produce line records with rectangles and
  a height-based size and feed our existing rules; do not trust Tesseract's block order. **B**

### OCR-06 · What is done with confidence values
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L1749–1786 (excerpt L1769–1776);
  `pdf-inspector/src/vision/pipeline.rs` L77–92; `pdf-inspector/src/vision/fusion.rs` L370–375, L444–454
```rust
            // Pictures on a born-digital page (logos, toolbar icons, bullets) read as junk:
            // "eEE", "L BB A00", "중5도을::동" come back under 0.6 while real picture text reads
            // above 0.8, and a lone CJK glyph on a page with no CJK text is an icon ("零" for a
            // bullet star, read at 0.97). Likewise a short reading in a script the page's text
            // doesn't use: icons and textures read as Devanagari, Thai or Telugu fragments.
            if (has_native_text
                && !partial
                && (r.confidence < 0.6 || (!native_cjk && is_lone_cjk(&r.text))))
```
- Does, in order: (1) Tesseract words at or below 0.3 are dropped at the engine
  (OCR-01); (2) any result with `r.confidence <= 0.1` is dropped in the merge (L1750–1752);
  (3) on pages that **have** native text (OCR only enriches figures there) results under 0.6
  are dropped as picture junk; (4) the surviving confidence is stored on the item and returned
  to the caller (`liteparse/crates/liteparse/src/types.rs` L120); (5) pdf-inspector judges the page: mean
  confidence under `hosted_recommendation_confidence: 0.5` (pipeline.rs L92) means weak OCR:
  the page is recommended for a stronger pipeline and a trustworthy native candidate is kept
  instead (fusion.rs L444–454).
- For us: the stated word cut-off is 30 on the 0–100 scale (adopt only after measuring, see
  the recommendation); keep the mean confidence per block and per page in the evidence table;
  page mean under 50 → status `partial` with a reason such as `ocr_low_confidence`, never
  `success`. **A** once the TSV is parsed

### OCR-07 · Artefacts of OCR boxes: rules, borders, duplicates
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L2961–2964, L3018–3051, L3108–3147, L1631–1634 (excerpt L2961–2964)
```rust
/// Maximum width/height ratio for a single-glyph OCR result to count as a
/// misread rule: real narrow glyphs ("1", "l", "I") in a tight OCR box sit
/// around 0.3–0.5 of their height; a table border is a hairline.
const RULE_ARTIFACT_MAX_ASPECT: f32 = 0.35;
```
- Does: a result with no letter or digit, or a single one of `| I l 1 ! i j [ ] ( ) { } / \`
  in a box narrower than 0.35 × its height, is a misread rule ("Tesseract reads vertical rules
  as `|`/`I`", L1765) and is dropped on pages with native text; border characters
  `| [ ] ( ) { }` around numeric cell content are stripped, keeping accounting parentheses
  `(78,939)` (L3108–3147). OCR results are compared only against native text, never against
  each other: comparing them with accepted OCR results made touching lines suppress each
  other, "dropping every second line on scanned pages" (L1631–1634).
- For us: apply the hairline rule and the border stripping to TSV words before table typing
  (ruled tables are where these appear). **A**

### OCR-08 · Skewed and rotated scans
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L1683–1692, L1920–1963, L1970–2003 (excerpt L1920–1923)
```rust
/// Tilt range a page is deskewed over: below it rows already group correctly, above it the
/// "tilt" is more likely rotated or curved text than a skewed scan.
const DESKEW_MIN_DEG: f32 = 0.3;
const DESKEW_MAX_DEG: f32 = 10.0;
```
- Does: when all text of a page is OCR, the tilt is the length-weighted median angle of long
  lines (length at least 4 × height, at least 3 such lines); between 0.3° and 10° the boxes are
  rotated upright for layout and rotated back afterwards, because "Axis-aligned boxes of tilted
  lines overlap the lines above and below, and the projection then merges and reorders them".
  A page whose text is at least 70 % in one quarter-turn is turned upright as a whole
  (`ROTATED_SCAN_MIN_SHARE`, L1927). The tilt needs polygons (`let p = r.polygon?;`, L1979), so
  it is **not** applied to Tesseract word boxes.
- For us: with TSV boxes only, estimate the tilt from the first and last word of long lines
  (difference of their vertical centres over their distance) [inferred]; outside 0.3°–10°
  leave the page alone and report it. Low priority until measured on our scans. **A**

### OCR-09 · A size estimated from box height needs a wider heading margin
- Source: `liteparse/crates/liteparse/src/markdown_layout/headings.rs` L8–61, L620–646 (excerpt L12–19)
```rust
/// counts as a heading size. When PDFium bakes the font size into the text
/// matrix, `dominant_font_size` falls back to bbox height, which jitters ±1pt
/// line-to-line (descenders, parens, capitals). The small `HEADING_SIZE_EPSILON`
/// then admits jittered body lines as a bogus heading level (e.g. 10pt over a
/// 9pt body), promoting every tall-glyph body line to a heading. Real headings
/// in these docs are ≥2pt over body, so a wider margin filters the jitter while
/// keeping genuine headings.
pub(super) const ESTIMATED_HEADING_SIZE_MARGIN: f32 = 1.5;
```
- Does: 0.5 pt tolerance for true font sizes, 1.5 pt for height estimates. Further guards for
  a size to become a heading level: at least 10 characters in total, on average at least 8
  and at most 200 characters per line, at least half alphabetic (L620–646); a line longer than
  140 characters is not a size heading and a bold body-size heading has at most 80 characters
  (L55, L61); a text repeated 3 times at a large size is figure-label spam, not a heading (L24–34).
- For us: "reads like words" is already there (it is the alphabetic-share guard). Add the
  1.5 pt margin over the body height and the length limits when sizes come from OCR boxes. **A**

### OCR-10 · Words to lines when geometry must decide
- Source: `liteparse/crates/liteparse/src/projection.rs` L491–500, L714–716 (excerpt L499–500)
```rust
    // Y-tolerance for sorting: items within this threshold are considered same line
    let y_sort_tolerance: f32 = (median_height * 0.5).max(5.0);
```
- Does: items are sorted by y snapped to a grid of half the median height (at least 5 pt),
  then by x; touching fragments (gap under 0.1 pt, same height) are glued; a line is the run
  of items sharing a snapped y. pdf-inspector uses a fixed 3.0 pt for lines and 5.0 pt for
  table rows (PI-16, PI-18).
- For us: TSV gives `line_num`, so words of one line need no clustering. The tolerance is
  needed one level up: Tesseract often puts each table column or page column in its own
  block, and rows must be re-joined across blocks by y before cell and table rules can
  work [inferred]. **A**

### OCR-11 · A broken OCR setup must surface as an error
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L1508–1549 (excerpt L1524–1530)
```rust
        if total_tasks > 0 && failed_tasks == total_tasks && failed_sparse_text_page {
            let detail = first_error.unwrap_or_else(|| "unknown error".to_string());
            if ocr_failure_fatal {
                return Err(LiteParseError::Ocr(format!(
                    "OCR failed for all {} page(s): {}",
                    total_tasks, detail
                )));
```
- Does: if every OCR call failed and at least one of those pages depended on OCR (fewer than
  20 bytes of text or under 15 % text coverage), the parse fails with the first error instead
  of returning blank pages; failures on pages that already had good text never abort.
- For us: we report `garbled_text` when no OCR exists (already there). Check the mirror case:
  `tesseract` present but failing on all pages (missing language data) must give `failed` or
  `cannot_determine` with the stderr text, not `success` with empty pages. **A**

### OCR-12 · OCR only what the text layer does not cover
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L1261–1268, L2054–2083 (excerpt L1261–1268)
```rust
            // A page whose native text the merge keeps as is: blank that text out of the raster.
            // The merge drops every OCR line overlapping kept native text, so reading those
            // lines was wasted; OCR now only sees what the text layer doesn't cover (figures,
            // scanned inserts, outlined text). Pages where OCR replaces native text (garbled
            // fonts, an invisible OCR layer) keep the whole raster.
            let mask_native = has_native_text
                && !replace_native
                && matches!(garbled_scope(page), GarbledScope::None);
```
- Does: native text boxes are painted white (1 pt margin) before OCR, so OCR adds only text
  inside figures and scanned inserts; overlapping OCR results are discarded anyway.
- For us: optional enrichment for figure text on text pages; needs pixel editing of the
  rendered page (PyMuPDF). Not needed for the scanned-page problem. **B**, low priority

### Recommendation: `tesseract stdin stdout tsv` → line records with rectangles

Status of the facts: the cut-offs, the scale and the "same pipeline" design are [read] above.
The TSV format itself is **[external]** (no clone uses it): confirm it with one run in the
sandbox and let the parser read the header row instead of assuming positions.

1. **Call** (same stdin picture as today, config name `tsv` appended):
   `tesseract stdin stdout -l <langs> --dpi <render dpi> --psm 3 tsv`
2. **Columns** [external], tab separated, first row is the header:
   `level  page_num  block_num  par_num  line_num  word_num  left  top  width  height  conf  text`
   `level` 1 page, 2 block, 3 paragraph, 4 line, 5 word; boxes in pixels from the top left of
   the image; `conf` is -1 on levels 1–4 and 0–100 (a decimal number in Tesseract 5) on words.
3. **Parse** with `csv.reader(io.StringIO(out), delimiter="\t", quoting=csv.QUOTE_NONE)`
   (words may contain quote characters); build `ix = {name: i}` from the header; if `conf` or
   `text` is missing, fall back to today's plain-text path and say so in the reasons.
4. **Words**: rows with `level == "5"`, non-blank text, `conf >= 0`. liteparse drops words
   with `conf <= 30` (OCR-01). For us this cut-off is unmeasured: on the pages of the 1.1.0
   review compare the text similarity with and without it; until then keep such words in the
   text, mark them low-confidence and count them per line (`low_conf_words`). Drop hairline
   glyphs (OCR-07). Never drop a whole line silently.
5. **Lines**: group by `(block_num, par_num, line_num)`, order by `left`, text = words joined
   by one space, rectangle = union of the word boxes, `conf` = mean of the kept words.
6. **Units**: `s = page_width_units / image_width_px` (equals `72 / dpi` for point units,
   OCR-04); `x0 = left*s`, `y0 = top*s`, `x1 = (left+width)*s`, `y1 = (top+height)*s`.
7. **Size**: line size = largest word height on the line × `s`; body size = most frequent
   line size in 0.5-unit steps weighted by characters; heading candidate only when the size
   exceeds body by more than 1.5 units (OCR-09) or by the ratio 1.2 (PI-16), and the text
   passes the existing "reads like words" test.
8. **Order and structure**: ignore block order; run our column detection (PI-15), running
   header matching, caption prefixes (PI-18), footnote and title rules on these line
   rectangles. Title = the largest-size line group in the upper half of the first page. Rows
   for tables: join lines of different blocks whose vertical centres differ by at most
   `max(5, 0.5 × median line height)` (OCR-10); split a row into cells where the gap between
   words exceeds `0.5 × size` (PI-18) or twice the median character width (LP-06); at least
   3 consecutive rows with at least 2 shared cell edges → block type table.
9. **Evidence**: store per block `source = ocr`, mean confidence, number of low-confidence
   words and the rectangles; page mean confidence under 50 → `partial` (OCR-06).
10. **Check** with the review tool: draw the OCR line rectangles on the same page picture that
    went to Tesseract; a visible offset means a wrong scale or a rotated page.

Expected effect on the 1.1.0 review [inferred, to be measured]: title, captions, headings and
tables on OCR pages become decidable by the rules that already work on text pages; text
similarity should stay as it is while all words are kept (same engine, same picture), and
may move either way once a confidence cut-off or our own line order is applied. Grade of
the whole change: **B** (parsing and layout are stdlib; `tesseract` is the optional tool we
already call).

---

## 3. liteparse: OCR gate, garbled text, spatial text, outputs, defaults

### LP-01 · When a page is sent to OCR
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L518–666 (excerpt L591–598); constants L14–46, L2038
```rust
    let sparse_text = text_length < 2000 && text_coverage < 0.15;
    let is_garbled = page_is_garbled(page);

    let mut reasons = Vec::new();
    if text_length < MIN_NATIVE_TEXT_LEN {
        // Too little text to be the page's content. A full-page raster behind
        // it means a scan; otherwise it's effectively blank.
        reasons.push(if full_page_image {
```
- Does: usable text = bytes of items that are neither unmappable nor garbled. Under
  `MIN_NATIVE_TEXT_LEN` (20) → `scanned` if one raster covers more than 90 % of page width and
  height (`MAX_IMAGE_PAGE_COVERAGE: f32 = 0.9`), else `no-text`, plus `annotation-text` when an
  annotation paints text. `sparse-text` = fewer than 2000 bytes **and** text boxes cover less
  than 15 % of the page **and** (a top-level full-page raster or fewer than
  `SPARSE_TEXT_TRUSTED_LEN` = 500 bytes) (L610). `embedded-images` = any raster with sides of at
  least 25 pt that is not full-page. `garbled` (LP-05). Any reason sets `needs_ocr`.
- Granularity: the page is rendered as a whole (150 dpi by default, long edge capped at
  4096 px, L979) but native text is masked first (OCR-12), so in effect OCR reads regions.
  1-bit scans rendered at 200 dpi or more are despeckled (L985–993).
- For us: page-level OCR on pages without usable text is already there. New: the coverage
  measure (sum of text box areas / page area, available since we keep rectangles) and the
  20 / 500 / 2000 character steps. **A**

### LP-02 · Invisible OCR layer: thresholds and replacement
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L454–516, L623–629, L1245–1247, L1611–1621 (excerpt L623–629)
```rust
    if top_level_scan
        && text_length >= MIN_NATIVE_TEXT_LEN
        && (invisible_text_share(page_obj) >= INVISIBLE_LAYER_MIN_SHARE
            || hidden_under_scan_share(page_obj) >= INVISIBLE_LAYER_MIN_SHARE)
    {
        reasons.push(ComplexityReason::InvisibleTextLayer);
    }
```
- Does: `INVISIBLE_LAYER_MIN_SHARE: f32 = 0.9`. Two ways to be hidden: characters in render
  mode 3 (`ch.text_render_mode() == Some(3)`, L507), or text objects painted before the first
  full-page raster ("Archive scans often carry their OCR text in render mode 0 but hidden
  beneath the page image", L458–461). The page is OCR'd again and, if OCR returned anything,
  all native items are cleared (`GarbledScope::WholePage => page.text_items.clear()`, L1621).
- For us: second detection route that needs no `Tr` tracking: text drawn *under* a page-size
  image (paint order; PyMuPDF reports a sequence number per span and per image [external]).
  See PI-07 for the handling. **B**

### LP-03 · Vector-drawn text
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L14–22, L632–648, L2102–2131 (excerpt L638–644)
```rust
    let uncovered_vector_area = if !needs_ocr {
        let path_bounds = page_obj.filled_path_bounds(3.0, 0.9);
        let uncovered = uncovered_path_area(&path_bounds, &page.text_items);
        if uncovered >= UNCOVERED_VECTOR_AREA_THRESHOLD {
            needs_ocr = true;
            reasons.push(ComplexityReason::VectorText);
        }
```
- Does: sums dark filled path area not overlapped by text items; 400 pt² ("roughly one word
  at a 10–12pt size") triggers OCR. Checked only when no cheaper reason fired.
- For us: area-based alternative to PI-08; needs path geometry (PyMuPDF drawings). **B**

### LP-04 · Garbled text: per page **and per font**
- Source: `liteparse/crates/liteparse/src/ocr_merge.rs` L2133–2454 (excerpt L2370–2377)
```rust
    if (ratio_is_garbled(total_letters, total_vowels) && total_other <= total_letters)
        || intrusions_are_garbled(total_script, total_intrusions)
        || symbols_are_garbled(total_sym_letters, total_sym)
        || controls_are_garbled(total_ctrl, total_chars)
        || tokens_are_garbled(total_judged, total_malformed)
        || unmapped_are_garbled(total_unmapped, total_visible)
        || total_slips.garbled()
    {
```
- Does (thresholds [read]):

| Signal | Rule | Lines |
|---|---|---|
| Vowel ratio, one item | at least 10 letters and `vowels * 10 < letters` | L2138–2144 |
| Vowel ratio, page or font | at least 30 letters and `vowels * 5 < letters`; a font needs 15 % of the page's letters | L2215–2232, L2381–2390 |
| Unmapped glyphs (U+FFFD, U+E000–F8FF) | at least 10 and at least 15 % of visible characters | L2664–2688 |
| Control characters | at least 5 and at least 2 % | L2649–2695 |
| Malformed tokens (case flips `hZeY`, `;`/`=` between letters, mixed scripts) | at least 10 and at least 20 % of judged tokens | L2735–2811 |
| Symbols inside words (`$ ¥ © « @ § ¶ ®` ...) | at least 20 and at least 3 % of letters | L2607–2629, L2813–2815 |
| Latin-1 mojibake (letters U+00C0–00FF) | at least 30 and at least half of all letters | L2485–2516, L2595 |
| ASCII marks `; < = > ? @` between capitals/digits | at least 30 and at least 6 % of visible characters | L2499–2525 |
| Misread glyph (`maGor`, `va!í`) | the same wrong character in at least 3 distinct words (2 distinct tails) | L2817–2903 |
| Failed Unicode mapping reported by the engine | at least 30 characters and at least 15 % of the page | L2915–2923 |

  Not counted: code-like tokens (digits, `_`, `[`, `/`, `@`, `www.`, short all-caps, L2167–2177),
  symbol and TeX math fonts by name (`wingding`, `symbol`, `cmex`, `cmsy`, `cmmi`, `msam`,
  `msbm` ..., L2633–2647), and math items. The verdict is a scope: nothing, whole page, or the
  named fonts only ("Corruption is a property of a *font's* ToUnicode map, not of the page",
  L2234–2236); only the bad fonts' items are dropped and OCR fills those lines (L1626–1628).
- For us: our statistic is per page (already there). The per-font scope is the important
  addition: one broken italic or symbol font averages out on a healthy page. Needs the font
  name per span (PyMuPDF, pdfplumber, pdfminer give it; pdftotext does not). Excluding
  math and symbol fonts by name avoids false alarms on formula-heavy pages. **A** for the
  page-level rules, **B** for the per-font scope

### LP-05 · Spatial text: how table columns stay aligned
- Source: `liteparse/crates/liteparse/src/projection.rs` L1260–1262, L1305–1343, L1479–1697, L2100–2250 (excerpt L2115–2118)
```rust
        // Isolation filtering: remove vertically isolated anchor members
        delta_min_filter(&mut anchor_left, &lines, page.page_height, 0.25);
        delta_min_filter(&mut anchor_right, &lines, page.page_height, 0.17);
        delta_min_filter(&mut anchor_center, &lines, page.page_height, 0.05);
```
- Does: every item contributes a left, right and centre anchor rounded to a quarter point
  (`(x * 4.0).round()`); anchors within 2 pt merge (`MERGE_TOLERANCE: i32 = 8`); members with no
  neighbour within 25 % / 17 % / 5 % of the page height are removed; an anchor crossed by other
  text between all its members is removed (L1565–1622); unanchored items join an anchor of the
  line above or below within 4.0 pt; anchors with fewer than 2 members are dropped (L2168–2171);
  each item snaps to its strongest anchor, left preferred when `left >= 0.8 × right`
  (L2237–2248). Snapped items are printed at one text column per anchor, 4 spaces between
  table columns and 2 for floating items (L4–5); blocks that are over 80 % whitespace are
  compressed (L1420). A block is flowing prose, printed without the grid, when it has at most
  4 anchors, at least 3 lines, over 60 % of lines wider than half the page and fewer than 2
  lines with a column gap (L1735–1783).
- For us: we type tables rather than print a grid, but the anchor test is a ready rule for
  "is this run of lines a table": at least 2 lines sharing left/right/centre edges within
  2 units, not crossed by other text. Works on OCR line boxes too. **A**

### LP-06 · Column gaps and XY cut
- Source: `liteparse/crates/liteparse/src/projection.rs` L1712–1732, L3584–3662 (excerpt L3609–3616)
```rust
/// Density threshold for a "valley", expressed as a fraction of the local
/// median non-zero bucket density.
const XY_T_DENS: f32 = 0.10;
/// Minimum vertical-cut (column gutter) valley width.
const XY_MIN_V_VALLEY_PT: f32 = 8.0;
/// Minimum horizontal-cut (row gap) valley width, expressed as a multiple of
/// the median line height.
const XY_MIN_H_VALLEY_FACTOR: f32 = 1.4;
```
- Does: recursive cuts at valleys under 10 % of the median density; gutter at least 8 pt (the
  same value as pdf-inspector), row gap at least 1.4 line heights; horizontal cuts preferred
  ("pages are sliced into bands before columns"); fallback by line starts: 2 peaks with at
  least 10 lines each, at least 25 % of the width apart, 55 % of items at a peak, smaller /
  larger peak at least 0.4; each column of a 3+ split at least 55 % filled, else it is a table.
  One line has a column gap when a gap exceeds twice the median character width and the two
  sides lie on either side of the page middle (L1727).
- For us: the band-before-columns order is the rule for pages mixing a full-width title or
  figure with two-column text. **A**

### LP-07 · Gutter line numbers
- Source: `liteparse/crates/liteparse/src/projection.rs` L396–427, L531–579 (excerpt L400–406)
```rust
/// Candidate numbers use the existing two-column gutter tolerances: their center
/// is strictly between 5 pt left and 20 pt right of the page midpoint, and their
/// width is below 15 pt. These are layout heuristics, not PDF format limits.
///
/// Keep one or two ASCII digits, optionally followed by an OCR `O` for zero.
/// The three-character limit allows that suffix after two digits. Footer
/// detection below uses the same horizontal band but requires actual digits.
```
- Does: such numbers are removed when they recur on at least 3 baselines or stand between
  text on both sides; an isolated centred footer number is exempt.
- For us: line numbers of review manuscripts are one of the margin cases in section 7; the
  recurrence test (same x, many baselines, short digit tokens) carries over to left-margin
  numbering. **A**

### LP-08 · Running headers and footers
- Source: `liteparse/crates/liteparse/src/markdown_layout/repetition.rs` L5–34 (excerpt L13–20)
```rust
/// Fraction of pages on which a normalized line must appear (in the same
/// band) to be classified as a running header/footer.
const HEADER_FOOTER_MIN_FRACTION: f32 = 0.5;

/// Absolute floor on header/footer matches — single-page docs can't have a
/// "running" header by definition, and a single match on a 2-page doc is too
/// weak to act on.
const HEADER_FOOTER_MIN_PAGES: usize = 2;
```
- Does: bands are the top and bottom 12 % of the page; digits are replaced by `#` before
  comparison; at most 3 repeated lines per band, otherwise the band is a letterhead with
  content and is kept.
- For us: already there (including the fuzzy variant for OCR). The cap of 3 lines per band is
  a useful guard against deleting repeated content. **A**

### LP-09 · What an agent gets to verify a parse
- Source: `liteparse/docs/src/content/docs/liteparse/guides/visual-citations.mdx` L10–42, L197–200;
  `liteparse/crates/liteparse/src/config.rs` L84–87, L152–161, L215–221;
  `liteparse/docs/src/content/docs/liteparse/guides/complexity.mdx` L18–30, L62–102
```text
Coordinates are in **PDF points** (1 point = 1/72 inch). Origin is the top-left corner of the page, with X increasing right and Y increasing down.
```
- Does: JSON with one box per text item (`x, y, width, height`), optional word boxes, optional
  layout blocks with one box each and per-cell boxes for tables, page screenshots as PNG at
  the same dpi, a phrase search that returns merged boxes
  (`liteparse/crates/liteparse/src/search.rs` L9–14), per-item OCR confidence, and a per-page complexity
  record (`needs_ocr`, reasons `scanned`, `no-text`, `sparse-text`, `embedded-images`,
  `garbled`, `vector-text`, `annotation-text`, plus text length, text coverage, image
  coverage). `lit is-complex` exits non-zero when any page needs OCR.
- For us: rectangles and the drawing review tool are already there. Missing pieces: the
  per-page record of *signals* (text length, coverage, largest image share, reasons) and
  boxes on OCR pages (section 2). **A**

### LP-10 · Config defaults
- Source: `liteparse/crates/liteparse/src/config.rs` L400–461, L485–489 (excerpt L485–489)
```rust
/// Default render resolution for OCR rasters and screenshots
/// (`LiteParseConfig::dpi`).
pub const DEFAULT_DPI: f32 = 150.0;
/// Rendering resolution with the ocria-nano OCR backend.
pub const OCRIA_NANO_DPI: f32 = 250.0;
```
- Does: `ocr_language: "eng"`; OCR on only when an engine is compiled in; `max_pages: 1000`;
  `dpi: None` → 150 for Tesseract; JSON output; workers = cores − 1; headers/footers stripped
  (`keep_headers_footers: false`); `ocr_failure_fatal: true`; `ocr_despeckle_scans: true`;
  screenshots, blocks, word boxes and complexity off by default.
  pdf-inspector also renders at 150 dpi (`pdf-inspector/src/vision/render.rs` L8).
- For us: 150 dpi is their default for Tesseract; whether 150 or 300 gives better boxes on
  small print is not stated in the sources and should be measured on our pages. **A**

---

## 4. Which OCR or rendering tools do they probe for?

All [read] or [grep]; none of the two tools looks for `ocrmypdf`, `rapidocr`, `pdftoppm`,
`pdftotext` or Ghostscript. Paths in the table are relative to the repo named in the column
header.

| Tool | pdf-inspector | liteparse |
|---|---|---|
| `tesseract` command | not used | not used as a command: linked library `tesseract_rs` (`crates/liteparse/src/ocr/tesseract.rs` L5); traineddata from config → `TESSDATA_PREFIX` → default folder, downloaded from `tessdata_best` when missing (L7, L185–230) |
| Tesseract.js | no | named only as the former built-in engine (`ocr/README.md` L5) |
| PaddleOCR family | built in: PP-OCRv6 Small via `oar-ocr` on ONNX Runtime (`docs/ocr-runtime.md` L3–6, L88–92); needs `ORT_DYLIB_PATH` (`src/vision/oar.rs` L21) | separate HTTP server example, port 8829 (`ocr/README.md` L34–38) |
| EasyOCR | no | HTTP server example, port 8828 (`ocr/README.md` L28–32) |
| Other OCR | no | own models "ocria-nano" (`crates/liteparse/src/config.rs` L12–14, L370–379); HTTP examples Surya 8830, Indra 8831, MiniCPM-OCR 8832 (`ocr/README.md` L40–58) |
| Renderer | PDFium shared library via `PDFIUM_LIB_PATH` (`docs/ocr-runtime.md` L45–51) | PDFium, in-process |
| `mutool` | development script only: `shutil.which("mutool")`, then `mutool draw -q -F stext.json -o -` (`scripts/probe_backend_evidence.py` L249, L297) | no |
| LibreOffice | no | `which libreoffice` / `which soffice`, PowerShell `Get-Command`, fixed install paths (`crates/liteparse/src/conversion.rs` L290–300, L327–356); for office files only |
| ImageMagick | no | "no longer required" since v2.8.0 (`README.md` L727) |

```rust
/// Check if a command is available on Unix-like platforms (via `which`).
pub async fn is_command_available(command: &str) -> bool {
    execute_command("which", vec![command], 5000).await.is_ok()
}
```
(`liteparse/crates/liteparse/src/conversion.rs` L290–293)

- Other clones: the olmOCR bench runners render with `pdftoppm`
  (`olmocr/olmocr/bench/runners/run_nanonetsocr_2.py` L13–31); OmniDocBench needs Ghostscript,
  TeX Live and ImageMagick only for its formula metric (`OmniDocBench/README.md` L426–475).
- For us: the sources give no hint about what the evaluation image contains; both tools ship
  or link their engine instead of probing. Keep our own probe order explicit and report it:
  `shutil.which("tesseract")` and `tesseract --list-langs` for OCR; PyMuPDF, else
  `shutil.which("pdftoppm")`, for rendering; record tool, version and language list in the
  run evidence; when nothing is found, say `cannot_determine` for scanned pages. **A**

---

## 5. olmOCR-bench: test types, exact rules, how to write tests

Principle (`olmocr/olmocr/bench/README.md` L7–10): "each "fact" is very simple, unambiguous,
and machine-checkable, similar to a unit test"; soft metrics such as edit distance are
avoided. Tests are JSON lines; each names a `pdf`, a `page`, a unique `id` and a `type`.
A test passes when it passes on more than half of the repeated outputs
(`olmocr/bench/benchmark.py` L125–126); the score is the mean pass rate per test file.

### OB-01 · Common fields and normalisation
- Source: `olmocr/olmocr/bench/tests.py` L23–33, L47–80, L96–112, L860–864 (excerpt L68–74, line 74 shortened with `...`)
```python
    md_content = re.sub(r"\s+", " ", md_content)

    # Convert down to a consistent unicode form, so é == e + accent, unicode forms
    md_content = unicodedata.normalize("NFC", md_content)

    # Dictionary of characters to replace: keys are fancy characters, values are ASCII equivalents, unicode micro with greek mu comes up often enough too
    replacements = {"‘": "'", "’": "'", "‚": "'", "“": '"', "”": '"', "„": '"', ... "\u00b5": "\u03bc"}
```
- Does: types `baseline, present, absent, order, table, math, format, footnote`. Fields of
  every test: `pdf`, `page`, `id`, `type`, `max_diffs` (integer, default 0), optional `checked`
  (`verified`/`rejected`) and `url`. Before comparison, on both sides: `<br>` → space, bold and
  italic marks (`**`, `__`, `*`, `_`, `<b>`, `<i>`) removed, whitespace runs → one space, NFC,
  typographic quotes → `'` `"`, all dashes and the minus sign → `-`, micro sign → Greek mu.
  Duplicate ids are an error.
- For us: adopt the format and the normalisation as is for our own review tests. **A**

### OB-02 · `present` / `absent`
- Source: `olmocr/olmocr/bench/tests.py` L128–182 (excerpt L167–173)
```python
        # Threshold for fuzzy matching derived from max_diffs
        threshold = 1.0 - (self.max_diffs / (len(reference_query) if len(reference_query) > 0 else 1))
        best_ratio = fuzz.partial_ratio(reference_query, md_content) / 100.0

        if self.type == TestType.PRESENT.value:
            if best_ratio >= threshold:
                return True, ""
```
- Does: fields `text`, `case_sensitive` (default true), `first_n`, `last_n`. The page text may
  be cut to its first and/or last N characters first (L160–165). Present passes when the best
  partial match ratio is at least `1 - max_diffs/len(text)`; with `max_diffs` 0 this is an
  exact substring. Absent passes when the ratio is below the same threshold (L177–179).
- For us: stdlib has no `partial_ratio`; an approximate substring search with at most
  `max_diffs` edits (dynamic programming) gives the same decisions for small `max_diffs`.
  Use absent tests for running headers, page numbers and the arXiv stamp. **A**

### OB-03 · `order`
- Source: `olmocr/olmocr/bench/tests.py` L185–226 (excerpts L214–215 and L222–225)
```python
        before_matches = find_near_matches(self.before, md_content, max_l_dist=self.max_diffs)
        after_matches = find_near_matches(self.after, md_content, max_l_dist=self.max_diffs)
```
```python
        for before_match in before_matches:
            for after_match in after_matches:
                if before_match.start < after_match.start:
                    return True, ""
```
- Does: fields `before`, `after`. Both must be found within Levenshtein distance `max_diffs`;
  the test passes when **any** match of `before` starts before **any** match of `after`.
  `max_diffs` may not exceed half the length of either string (L208–209).
- For us: the test for two-column order. Because any pair of matches suffices, a phrase that
  occurs twice on the page makes the test meaningless: pick phrases that occur once
  [inferred from L222–225; the clone states no uniqueness rule]. **A**

### OB-04 · `table`: finding the cell
- Source: `olmocr/olmocr/bench/tests.py` L341–480 (excerpt L394–396)
```python
        # Threshold for fuzzy matching derived from max_diffs
        threshold = 1.0 - (self.max_diffs / (len(self.cell) if len(self.cell) > 0 else 1))
        threshold = max(0.5, threshold)
```
- Does: fields `cell` (required), `up`, `down`, `left`, `right`, `top_heading`, `left_heading`,
  `ignore_markdown_tables`. All markdown tables (at least 2 lines containing `|`) and HTML
  tables are parsed; a cell matches when the full-string ratio to `cell` reaches the threshold
  (never below 0.5); each stated relation must hold for at least one neighbour with the same
  kind of threshold (L442); the test passes when one matching cell in one table satisfies all
  stated relations; no table at all → fail ("No tables found in the content").
- For us: our tables must be exportable as markdown or HTML tables to be testable this way;
  merged cells need HTML (`README.md` L266). **A**

### OB-05 · `table`: how "left of / above / heading" are decided
- Source: `olmocr/olmocr/bench/table_parsing.py` L36–67, L194–250, L297–308, L434 (excerpt L208–215)
```python
        # Right relations
        for row in range(row_start, row_end + 1):
            for col in range(col_end + 1, table_width):
                neighbor = occupancy[row][col]
                if neighbor is None or neighbor == cell_id:
                    continue
                right_rel[cell_id].add(neighbor)
                break
```
- Does: cells are laid on an occupancy grid honouring `rowspan`/`colspan`. For each row the
  cell spans, its right neighbour is the first other cell to the right; left, up and down are
  symmetric, so a spanning cell can have several neighbours and any of them may satisfy the
  test. `top_heading`/`left_heading` walk the up/left relations to the end and return the
  heading cells met on the way, or the outermost cells when none is marked. Headings: `<th>`
  or a cell inside `<thead>` in HTML; in markdown the first row **and** the first column
  (`"is_heading": row_idx == 0 or col_idx == 0`).
- For us: a table review needs no ground-truth table, only a few cell facts read off the page
  picture. **A**

### OB-06 · `math`
- Source: `olmocr/olmocr/bench/tests.py` L548–613; `olmocr/olmocr/bench/katex/render.py` L414–549 (excerpt L487–491)
```python
                if ocy < cy and abs(ocx - cx) <= tol:
                    dist = cy - ocy
                    if up is None or dist < up_dist:
                        up = j
                        up_dist = dist
```
- Does: field `math` (must render with KaTeX), `ignore_dollar_delimited`. Equations are taken
  from `\( \)`, `\[ \]`, `$$ $$`, `$ $`. Pass if one is string-identical to the reference
  (L594–595); else both are rendered and compared: pass if the reference MathML is contained
  in the candidate's, or if every reference symbol can be assigned to an equal symbol of the
  candidate such that its nearest neighbours up, down, left and right (centres within 5 px in
  the other axis) are the same symbols. Position on the page is ignored; the reference may be
  part of a longer output equation (`README.md` L246–247).
- For us: rendering needs a headless browser → **C**. Stdlib substitute: exact match after
  removing spaces, else compare the multiset of symbols and the order of operators; weaker,
  and must be labelled as such. **A** (weaker form)

### OB-07 · `baseline`, `format`, `footnote`
- Source: `olmocr/olmocr/bench/tests.py` L229–338, L483–545, L616–763; `olmocr/bench/benchmark.py` L242–243 (excerpt L520–526)
```python
        d = RepeatDetector(max_ngram_size=5)
        d.add_letters(content)
        repeats = d.ngram_repeats()

        for index, count in enumerate(repeats):
            if count > self.max_repeats:
                return False, f"Text ends with {count} repeating {index+1}-grams, invalid"
```
- Does: **baseline** (added automatically for every PDF without one): some alphanumeric
  output; the text must not end in more than `max_repeats` (30) repeats of an n-gram up to 5;
  no CJK or emoji characters unless `check_disallowed_characters` is false; with `max_length`
  it is a blank-page test (`{"type": "baseline", "max_length": 10}`,
  `sample_data/blanks.jsonl` L1). **format**: `text` must lie inside a heading (`#`…`######` or
  `<h1>`…`<h6>`), bold or italic span (`format` ∈ heading, bold, italic). **footnote**: `marker`
  (no spaces) must occur as `[^marker]` (not the definition), `<sup>marker</sup>` or Unicode
  superscript digits; optional `appears_before_marker` / `appears_after_marker` are searched in
  the 200 characters before/after, compared on letters and digits only.
- For us: baseline maps to our status rules (empty or looping output is never success; turn
  the character-set check off for Chinese papers); format = "is this text typed heading";
  footnote = "is the marker attached to the right word". **A**

### OB-08 · Guidance for writing tests
- Source: `olmocr/olmocr/bench/README.md` L226–234, L240–250, L255–269;
  `olmocr/bench/miners/mine_multi_column.py` L152–176; `miners/mine_old_scans.py` L28–33, L50–82, L101;
  `miners/mine_headers_footers.py` L218, L241; `miners/mine_math.py` L256–273;
  `miners/mine_tables_gemini.py` L205, L228–244, L274–277; `miners/mine_diffs.py` L39 (excerpt mine_multi_column L156–162)
```python
        if len(first_sentence) < 10 or len(second_sentence) < 10:
            continue
        first_sentence = first_sentence.split("\n")[0].strip()
        second_sentence = second_sentence.split("\n")[0].strip()
        max_diffs = round(max(len(first_sentence), len(second_sentence)) * 0.05)
        if max_diffs > len(first_sentence) // 2 or max_diffs > len(second_sentence) // 2:
            continue
```
- What the sources state:
  - Presence text is small: "ex. 1-3 sentence level" (README L256); order segments in the
    scans miner are 7 to 15 words; order sentences have at least 10 characters.
  - `max_diffs` = 5 % of the longer string for mined order tests, 1–3 for scans, 0 for
    headers and footers; never more than half of a string.
  - At most 5 order tests per page, 3 tests per table (tables of at least 2 × 2), 10 formulas
    per page; formulas longer than 20 characters, duplicates removed.
  - Order tests: "We purposely select simple text blocks from coherent regions of the
    document, and avoid including any math formulas, superscripts, or subscripts" (README L232).
  - Header/footer snippets longer than 3 characters become absent tests; manual review "to
    remove mistakenly filtered text and to set conditions such as limiting the search area to
    the first N or last N characters" (README L230); page numbers use `last_n`
    (`sample_data/dataset.jsonl` L101: `"type": "absent", "text": "1", "last_n": 20`).
  - The reference text must be exact "down to the individual character", hyphenated words
    merged, no line breaks (`mine_diffs.py` L39).
  - Mined tests are reviewed by a person ("We manually reviewed those tests for accuracy",
    README L226; a "second pass of human review", L228); facts are pass/fail and it must be
    clear "what output would make it pass" (README L250).
- Not stated in the clone [grep for unique / once / ambiguous over `bench/miners`]: a rule
  that the phrase be unique on the page. It follows from the evaluation rules (OB-02, OB-03).
- For us: we can mine tests without a model: on born-digital pages our text layer is the
  transcription. Take sentences inside one column for present/order tests, detected running
  headers for absent tests, typed table cells for table tests, then run the same tests on the
  OCR path of the same pages rendered as pictures. This turns "similarity 0.83 to 0.96" into
  named failures. **A**

### Five example tests (imaginary two-column paper, page 3) in their JSON-lines format

```json
{"pdf": "twocol_paper.pdf", "page": 3, "id": "twocol_p3_present_01", "type": "present", "text": "We evaluate the segmenter on 412 two-column articles drawn from three publishers.", "max_diffs": 2}
{"pdf": "twocol_paper.pdf", "page": 3, "id": "twocol_p3_absent_01", "type": "absent", "text": "Journal of Imaginary Results 12 (2026) 101-118"}
{"pdf": "twocol_paper.pdf", "page": 3, "id": "twocol_p3_order_01", "type": "order", "before": "which is why the left column ends with the description of the corpus.", "after": "The right column opens with the ablation study on gutter width.", "max_diffs": 3}
{"pdf": "twocol_paper.pdf", "page": 3, "id": "twocol_p3_table_01", "type": "table", "cell": "0.871", "left": "0.846", "top_heading": "F1", "left_heading": "Rules + OCR boxes"}
{"pdf": "twocol_paper.pdf", "page": 3, "id": "twocol_p3_math_01", "type": "math", "math": "\\mathcal{L}=-\\sum_{i=1}^{N} y_{i} \\log \\hat{y}_{i}"}
```

Further types in the same style (optional):

```json
{"pdf": "twocol_paper.pdf", "page": 3, "id": "twocol_p3_absent_02", "type": "absent", "text": "103", "last_n": 20}
{"pdf": "twocol_paper.pdf", "page": 3, "id": "twocol_p3_format_01", "type": "format", "text": "3.2 Column detection", "format": "heading"}
{"pdf": "twocol_paper.pdf", "page": 3, "id": "twocol_p3_footnote_01", "type": "footnote", "marker": "2", "appears_before_marker": "publicly available", "appears_after_marker": "and contains"}
```

Notes: the order test spans the column break (end of left column before start of right
column); the table test states three relations of one cell; the absent tests cover the
running header and the page number; the output for page 3 is looked up as
`twocol_paper_pg3_repeat1.md` (`olmocr/bench/benchmark.py` L60–98).

---

## 6. OmniDocBench

### OD-01 · Metrics
- Source: `OmniDocBench/README.md` L26–31, L93, L527, L536–541, L1020–1038 (excerpt L1023–1030)
```yaml
    text_block:        # Configuration for text paragraphs
      metric:
        - Edit_dist    # Normalized Edit Distance
        - BLEU         
        - METEOR
    display_formula:   # Configuration for display formulas
      metric:
        - Edit_dist
```
- Does: text paragraphs: normalised edit distance (lower is better), BLEU, METEOR; display
  formulas: edit distance and CDM (L1031); tables: TEDS and edit distance (L1032–1035), the
  leaderboard also shows TEDS-S; reading order: edit distance (L1036–1038); layout
  detection: COCO mAP/mAR. Overall = `((1 - text Edit distance) * 100 + table TEDS + formula
  CDM) / 3` (L93, L527). CDM renders both formulas and matches characters by position
  (`OmniDocBench/metrics/cdm/README.md` L15). LaTeX tables are converted to HTML first (L1653).
- For us: normalised edit distance per block and for the block order is stdlib work (**A**);
  TEDS needs a tree edit distance (**A**, with effort); CDM needs TeX and image tools (**C**).

### OD-02 · Matching before scoring
- Source: `OmniDocBench/README.md` L1055–1057, L80, L91, L175–180 (excerpt L1055–1056)
```text
- `no_split`: Does not split or match text blocks, but rather combines them into a single markdown for calculation. This method will not output attribute-level results or reading order results.
- `simple_match`: Performs only paragraph segmentation using double line breaks, then directly matches one-to-one with GT without any truncation or merging.
```
- Does: the recommended `quick_match` also truncates and merges predicted paragraphs
  ("Adjacency Search Match"); since v1.5 formulas and text may match each other; since v1.6
  the segmentation granularity is searched "only on the prediction side". Paragraphs split by
  layout carry a `truncated` relation and are "concatenated and evaluated as one paragraph".
- For us: our text-similarity review compares whole pages; a per-block comparison must merge
  our blocks before judging, or paragraph splits at column breaks are punished twice. **A**

### OD-03 · Annotated element types
- Source: `OmniDocBench/README.md` L196–222 (excerpt L205–212)
```text
'table_footnote',     # Table notes
'equation_isolated',  # Display formula
'equation_caption',   # Formula number
'header'              # Header
'footer'              # Footer
'page_number'         # Page number
'page_footnote'       # Page notes
'abandon',            # Other discarded content (e.g. irrelevant information in middle of page)
```
- Does: block level: `title, text_block, figure, figure_caption, figure_footnote, table,
  table_caption, table_footnote, equation_isolated, equation_caption, header, footer,
  page_number, page_footnote, abandon, code_txt, code_txt_caption, reference`; span level:
  `text_span, equation_ignore, equation_inline, footnote_mark`. Relations: `parent_son` links a
  figure or table to its caption and footnote (L175).
- For us: three types we do not have as such: the formula number as its own element, table
  and figure notes distinct from page footnotes, and `abandon` (discarded content in the
  middle of a page, e.g. a watermark or stamp). Caption-to-figure links are worth keeping in
  the index. **A**

### OD-04 · Page, text and table attributes (the "special cases")
- Source: `OmniDocBench/README.md` L229–334 (excerpt L248–253 and L255, L259)
```text
'layout': #Page layout type
    single_column # Single column
    double_column # Double column
    three_column # Three column
    1andmore_column # One mixed with multiple columns, common in literature
    other_layout # Other layouts
```
```text
'watermark': # Whether contains watermark
'fuzzy_scan': # Whether blurry scanned
```
- Does: page: `data_source` (10 kinds), `language`, `layout`, `watermark`, `fuzzy_scan`,
  `colorful_backgroud`; text: `text_language`, `text_background`, `text_rotate` (normal, 90,
  180, 270, horizontal text in vertical layout); table: `table_layout`, `with_span`, `line`
  (full, partial, three-line, none), `language`, `include_equation`, `include_backgroud`,
  `table_vertical` (rotated 90/270); formula: print or handwriting. Results are reported per
  attribute (L341; table breakdown L1533–1549: frame type, merged cells, formulas, colour,
  rotation; text breakdown L1299–1313: background, rotation).
- For us: a ready tag set for our review pages; tag every reviewed page with layout, scan
  quality, watermark and, per table, frame type, merged cells and rotation, so that failures
  can be counted per attribute. **A**

### OD-05 · What the README says about academic papers
- Source: `OmniDocBench/README.md` L13, L233, L252, L999, L1764–1773, L1787, L2501–2502 (excerpt L2501–2502)
```text
- Some models occasionally produce non-standard output formats (e.g., recognizing multi-column text as tables, or formulas as Unicode text), leading to matching failures. This can be optimized through post-processing of model output formats
- Due to varying symbol recognition capabilities across different models, some symbols are recognized inconsistently (e.g., list identifiers). Currently, only Chinese and English text are included in text evaluation. A Unicode mapping table will be added later for optimization
```
- Does [read]: academic papers are one of ten sources (`academic_literature`); the mixed
  layout `1andmore_column` is described as "common in literature"; the layout-detection table
  has an "Academic Literature" column where older detectors score highest of all sources
  (DiT-L 66.13 against an average of 26.90, L1780–1790). The README singles out **no failure
  categories specific to academic papers**; attribute-level results are "shown in the paper"
  (L999), which is not in the clone. The only failure types named are the general known
  issues above: multi-column text recognised as tables, formulas emitted as Unicode text,
  inconsistent list markers.
- For us: the three named failures apply directly to our rules: false tables in two-column
  text, formulas flattened to characters, list markers. **A**

---

## 7. GROBID: zones, rules, corner cases, coordinates

Zones of the segmentation model (`grobid/doc/training/segmentation.md` L9–22): `<titlePage>`
cover page, `<front>` header, `<note place="headnote">` page header, `<note place="footnote">`
"for the page footer and numbered footnotes", `<body>`, `<listBibl>`, `<page>` page numbers,
`<div type="toc">`, and annex types `acknowledgment`, `availability`, `conflict`,
`contribution`, `funding`, `annex`. Body objects of the fulltext model
(`grobid/doc/training/fulltext.md` L10–18): paragraphs, section titles, figures, tables,
formulas, list items, markers. Granularity: "segmentation works at block level, fulltext at
line level" (`grobid/doc/Frequently-asked-questions.md` L365).

Each rule below: source, excerpt, what a rule-based segmenter gets wrong, the grade, and the
visual check on a page picture with our block rectangles drawn. All grade **A**: each is a
rule over text and rectangles we already hold.

### GR-01 · Page header band is a headnote, except on the first page
- Source: `grobid/doc/training/segmentation.md` L125–129
```text
The contents of the grey band in the screenshot above should be surrounded by a `<note place="headnote">` except on the first page where this type of information would be inside the `<front>` element.
```
- Typical error: removing the journal/volume line on page 1 as a "running header" although it
  is bibliographic metadata, or keeping it in the body on later pages.
- Grade **A**. Visual check: on page 1 the top band is boxed and typed as front matter; from page 2 on no
  rectangle of body type reaches into the top band.

### GR-02 · Text in the vertical margin is a headnote (arXiv stamp, "Downloaded from")
- Source: `grobid/doc/training/segmentation.md` L133
```text
The content in the vertical margin on the left or right of the page, should be also annotated as `<note place="headnote">`. 
```
- Typical error: rotated margin text read as one-letter lines between body lines, or used as
  title or date. The docs do not name the arXiv stamp; together with GR-01 and "arXiv
  identifiers" being header identifiers (`doc/training/header.md` L432) the stamp on page 1 is
  front metadata (identifier), and margin text elsewhere is page furniture [inferred].
- Grade **A**. Visual check: look along the left and right page edge; the rotated text has its own
  rectangle, is typed furniture/metadata, and none of its characters appear in a paragraph.

### GR-03 · Footer and footnotes share one zone; the page number stands apart
- Source: `grobid/doc/training/segmentation.md` L12, L135–146
```text
The `<page>` element which contains the page number should be outside any of the above `<note>` elements.
```
- Typical error: the page number glued to the footer text or to the last body line; footnote
  text continuing the paragraph above it.
- Grade **A**. Visual check: at the bottom of each column, footnote lines (smaller type, marker, often
  under a short rule) are boxed separately from the paragraph above; the page number has its
  own small rectangle or is listed as removed.

### GR-04 · Footnotes called from the header are front; footnotes called from the body are not
- Source: `grobid/doc/training/segmentation.md` L47, L51–56
```text
However, any footnotes referenced from within the `<body>` should remain outside the header element, even if they are on the first page or surrunded by `<front>` fragments.
```
- Also L47: affiliation footnotes and "the footer including the first page number" belong to
  the header; "Received / Revised / Accepted" lines at the foot of page 1 are front.
- Typical error: everything at the bottom of page 1 becomes "footnote", so affiliations,
  correspondence address and dates are lost as metadata; or a real body footnote on page 1 is
  swallowed into front matter.
- Grade **A**. Visual check: on page 1 match each bottom block to its marker: `*`, `†`, letters on the
  author line → front matter; a number that also appears as superscript in the body → footnote.

### GR-05 · Front material also sits at the end of the article
- Source: `grobid/doc/training/segmentation.md` L58–65
```text
These item elements are relatively frequently at the very end of an article or just after the document body. However, for consistency, they should be annotated under `<front>` because they are bibliographical information covered by the header model. 
```
- Applies to copyright/licence, correspondence, detailed affiliations, submission dates.
- Typical error: these blocks after the conclusion or after the references are typed as
  body paragraphs or as the last reference.
- Grade **A**. Visual check: on the last pages, small blocks starting with "©", "Correspondence", "Received"
  are not inside a reference rectangle and not typed paragraph of the last section.

### GR-06 · Statements: front when in the header area, annex when after the body
- Source: `grobid/doc/training/segmentation.md` L67–76, L110–119
```text
However, they may appear as annexes, after the document body. 
In this case, they should be annotated either as "annex" or other statements including "contribution" or "conflict", and not under `<front>`. 
```
- Applies to author contributions, competing interests, funding, data/code availability,
  acknowledgments ("including funding/grant acknowledgment when inside an acknowledgment
  section", L112). "Different section of annex type should be segmented in separated" blocks
  (L119).
- Typical error: acknowledgments merged into the conclusion, or all statements merged into
  one block, or funding text counted as a reference.
- Grade **A**. Visual check: after the conclusion each statement heading starts a new rectangle with its
  own type; the conclusion rectangle ends before "Acknowledg(e)ments".

### GR-07 · Annexes after the body; appendices and supplementary material
- Source: `grobid/doc/training/segmentation.md` L110, L121
```text
Supplementary texts, supplementary figures and tables, and any similar appendix should be all encoded under `<div type="annex">`. 
```
- Typical error: an appendix that follows the reference list is counted as references (the
  reference zone runs to the end of the file) or its headings ("A", "A.1") become list items.
- Grade **A**. Visual check: on the page where the reference list ends, the first block after the last
  reference entry is an appendix heading with its own rectangle; reference numbering does not
  continue into it.

### GR-08 · Figures and tables are body, wherever they are printed
- Source: `grobid/doc/training/segmentation.md` L24, L155–157
```text
Figures and table, including captions, appearing after the references but related to the body (e.g. list of figures in preprints), should be under `<body>`. If a figure or table appears inside an annex of an article, it should remain inside the `<div type="annex">` element. If a figure or table appears in an abstract (which is rare but might happen), this item should remain within the `<front>` element.
```
- Typical error: figure pages at the end of a preprint typed as references or appendix; a
  graphical abstract treated as body.
- Grade **A**. Visual check: on pages after the references that show only figures or tables with captions,
  every block is typed figure/table/caption, none reference.

### GR-09 · A title can interrupt the body in the text flow
- Source: `grobid/doc/training/segmentation.md` L78–97
```xml
intrinsic <lb/></body>

<front>A N T I V I R A L I M U N I T Y <lb/>LGP2 rigs CD8 + T cells for
survival <lb/></front>

<body> or extrinsic? T cell receptor-and <lb/>IFNβ-mediated signalling in CD8 + T
```
- Typical error: assuming front matter is one prefix of the text stream; a kicker or title
  drawn late in the stream lands inside a body paragraph (note the letter-spaced kicker).
- Grade **A**. Visual check: compare extraction order with the picture: the title rectangle is first in
  the block order although its text came late; no body paragraph contains title words.

### GR-10 · The end of the preceding article on the first page is not part of the document
- Source: `grobid/doc/training/segmentation.md` L103
```text
The following screenshot shows an example where an article starts mid-page, the end of the preceding one occupying the upper first third of the page. As this content does not belong to the article in question, don't add any elements and remove any `<front>` or `<body>` elements that could appear in the preceding article.
```
- Typical error: the tail of another article becomes the introduction, or its last heading
  becomes the title.
- Grade **A**. Visual check: on page 1, text above the title block (other than the header band) is typed
  as not belonging to the paper, not as body.

### GR-11 · Publisher cover page
- Source: `grobid/doc/training/segmentation.md` L39
```text
An optional cover page - usually added by the publisher to summarize the bibligraphical and copyright information - might be present, and need to be entirely identified by the `<titlePage>` element. The cover page is considered as an addition to a standalone well-formed article. The content of a cover page is usually redundant with the bibliographical information found in the article header. A cover page correspond usually to the content of the first entire page. 
```
- Typical error: title and abstract taken twice (cover and real first page), or the citation
  box of a repository cover becoming section 1.
- Grade **A**. Visual check: if page 1 is a cover sheet (logo, citation, licence, no body text), all its
  blocks are typed cover/metadata and the title comes from the following page.

### GR-12 · Hidden characters are ignored
- Source: `grobid/doc/training/segmentation.md` L159–169
```xml
visible in lane 10 (longer exposure), where anti-rabbit secondary antibodies<lb/> were used. <lb/></body>

print ncb1110 17/3/04 2:58 PM Page 309 <lb/>

<note place="footnote">© 2004 Nature Publishing Group <lb/></note>
```
- "such content should not be surrounded by any element as to indicate to Grobid to ignore
  it" (L161). Typical error: printer slugs, hidden layers or white-on-white text in the output.
- Grade **A**. Visual check: every output block must be findable on the picture inside its rectangle; a
  block whose rectangle covers blank paper is hidden text (compare PI-07).

### GR-13 · Notes beside the body
- Source: `grobid/doc/training/segmentation.md` L148
```text
Any notes to the left of the main body text are to be encoded as `<note>` if they are related to an element of the `<body>`; if they concern header elements they go into a `<front>` element.  See this screenshot as an example:
```
- Typical error: a narrow side column (author notes, key points, marginal comments) is
  taken as the left text column and interleaved with the body.
- Grade **A**. Visual check: a column much narrower than the main one has its own rectangles and is not
  part of the reading order of the main text.

### GR-14 · Section titles are blocks of their own, numbered or not
- Source: `grobid/doc/training/fulltext.md` L24–58
```xml
<head>4 RESULTS<lb/></head>
<head>4.1 Image quality<lb/></head>
```
- Forms listed: all caps without number, `1. Introduction`, `2 Background`, `B. Focusing an
  IACT`, `II. PROBLEM AND SOLUTION PROCEDURE`, `Results` / `Patient characteristics`. "These
  titles should appear on the same level as the paragraphs" (L26). GROBID itself "does not
  reliably distinguish hierarchy levels" (`doc/Frequently-asked-questions.md` L302).
- Typical error: only numbered headings are found; unnumbered sub-headings merge into the
  next paragraph; a numbered list item or a table row "1 ..." becomes a heading.
- Grade **A**. Visual check: every line set in heading style on the page (bold, caps, larger, extra space
  above) has its own heading rectangle whose text includes its number or letter.

### GR-15 · Display formulas are siblings of paragraphs; the number is inside, bare
- Source: `grobid/doc/training/fulltext.md` L73–97, L192–217
```text
Note that `<label>` is tagged inside the formula. `<label>` tags the identifier only and excludes the possible parenthesis and brackets markers surrounding the identifier.
```
- The paragraph is closed before the formula and a continuation such as `<p>where:<lb/></p>`
  (L83) is a new paragraph; "Shorter inline formulas are not specifically annotated" (L195).
- Typical error: formula lines glued into the sentence; each formula line a separate block;
  "(10)" at the right margin typed as page number, list marker or body text.
- Grade **A**. Visual check: a displayed formula has one rectangle covering all its lines and its number;
  the paragraph before ends at the colon; the number is recorded once.

### GR-16 · Lists
- Source: `grobid/doc/training/fulltext.md` L100, L219–223
```text
List item markers such as hyphens, bullet points (for unordered lists) or numbers and letters (for ordered lists) should be contained within the `<item>` element.
```
- "must not occur within `<p>` elements" (L221); no distinction of ordered and unordered.
- Typical error: items merged into one paragraph; wrapped item lines split into items; the
  marker lost; "1)" taken as a heading number.
- Grade **A**. Visual check: each bullet or number at the left edge starts one rectangle that includes
  its wrapped lines; the intro sentence ending in ":" is a separate paragraph.

### GR-17 · A figure or table zone includes title, content, caption and notes
- Source: `grobid/doc/training/fulltext.md` L126–173
```text
A photo, picture or other graphical representation (this could be a chart or another figure) and boxes, are to be marked up using the `<figure>` element. This element contains the title, the figure/table/boxed content/photo itself, captions, any legend or notes it may have.
```
- A table is a figure of type "table"; table notes (the `a`, `b` lines under a table, L165–169)
  stay inside it; boxed content "outside the flow of the general content" is its own figure
  of type "box" (L173).
- Typical error: table notes become page footnotes or body; axis labels and legend become
  paragraphs; a sidebar box is merged into the column.
- Grade **A**. Visual check: caption, body and notes of one table or figure are adjacent rectangles of the
  types caption / table or figure text / table note, linked to the same number; nothing
  inside the picture area is typed paragraph or heading.

### GR-18 · Callouts
- Source: `grobid/doc/training/fulltext.md` L253–288, L380–402
```text
It is important to note that whenever there is an enumeration of several references, they should not be marked up as several references, using specific `ref` elements for each one, but just one element surrounding the whole group. 
```
- Bibliographic callouts keep their brackets (L275); figure, table and formula callouts keep
  only the key ("Fig. `5b`", L380).
- Typical error: superscript citation numbers fused with the word or the following digit;
  "[12, 13]" split at a line break; superscripts are not serialised at all by GROBID
  (`doc/Frequently-asked-questions.md` L308).
- Grade **A**. Visual check: pick three callouts on the page and find them unchanged in the block text.

### GR-19 · Header fields: prefixes, running titles, line numbers, dates, page number
- Source: `grobid/doc/training/header.md` L61, L117–142, L410, L477
```text
Running titles are not labelled at all.
```
- Also: field names such as `Abstract`, `Keywords:` stay outside the field (L61); "The line
  numbers of a manuscript with numbered lines (frequent in preprints) are not part of any
  field" and a field is closed before the number and reopened after it (L121, example
  L140–142); a "Running title: ..." line is left unlabelled (L134); `(Dated: ...)` of a
  preprint is submission information, not the publication date (L410); a page number in the
  header "must stand in isolation" (L477).
- Typical error: abstract text starting with "Abstract"; line numbers 1, 2, 3 ... inside
  title, abstract and every paragraph; the running title used as the title.
- Grade **A**. Visual check: on a line-numbered manuscript no block text contains the margin numbers; the
  title rectangle is the large centred block, not the short line in the header band.

### GR-20 · Never change the text stream; coordinates
- Source: `grobid/doc/training/General-principles.md` L44; `grobid/doc/Coordinates-in-PDF.md` L7–19, L61–69, L121–163, L185
```text
"1,53.80,194.57,58.71,9.29" indicates one bounding box with attributes page=1, x=53.80, y=194.57, w=58.71, h=9.29.
```
- Does: annotation moves tags only ("keep the stream of text untouched"). Coordinates: an
  attribute `coords` on `ref`, `biblStruct`, `persName`, `figure` (figures and tables),
  `formula`, `head`, `s`, `p`, `note`, `title`, `affiliation`; a list of boxes separated by `;`,
  each `page,x,y,w,h`; origin upper left, y downward, first page is 1; page sizes in
  `<facsimile>/<surface>`; several boxes per element (one per line for a reference, L159–162);
  the CropBox is used, falling back to the MediaBox (L185). Page numbers do not appear in the
  logical output because "Pagination is a presentational concept" (FAQ L290). `NO_BLOCKS`
  means "the PDF does not contain any text, and should be processed with OCR first" (FAQ L12).
- For us: rectangles per block with the same origin are **already there**. Two checks to
  keep: several rectangles for a block that wraps across lines, columns or pages (one big
  union box hides errors), and CropBox against MediaBox when rectangles look shifted. **A**

---

## 8. Checklist: 32 page-level visual checks

Reviewer looks at the rendered page with our block rectangles drawn and the block list
(type, text, order). Order: most frequent failures first. The order is a judgment
[inferred], built from: constructs present on every page of a paper rank first; the pass
rates per category in the olmOCR-bench table (`olmocr/olmocr/bench/README.md` L23–210: the best
systems still fail about 12–20 % of multi-column and table tests and about half of the
old-scan tests); the failures named by OmniDocBench (OD-05); and our own 1.1.0 review. It
is not measured on our corpus. "Test" names the olmOCR-style test that automates the check.

| # | Look at | Failure when | Basis | Test |
|---|---|---|---|---|
| 1 | Top and bottom band of every page from page 2 on | running title, journal line, "Downloaded from" inside a body block, or splitting a paragraph that continues on the next page | GR-01, PI-17, LP-08 | absent |
| 2 | Page numbers (also "3 / 13", roman) | number in body text or at the end of the last sentence; or a body number at the page edge (table cell) removed | GR-03, PI-17 | absent with `last_n` |
| 3 | Gutter of two-column pages, block order | a sentence continues in the other column mid-way (interleaved lines); right column read first | PI-15, LP-06 | order |
| 4 | Column bottom → next column top, page end → next page | one paragraph split into two blocks mid-sentence, or merged with the next heading; hyphenated word not rejoined ("experi- ment") | OD-02 | present |
| 5 | Inside figure areas | axis labels, legends, panel letters typed paragraph or heading; label text repeated as headings | GR-17, OCR-09 | absent / format |
| 6 | Every visible text region | text not covered by any rectangle (dropped paragraph beside a figure, sidebar, box) | GR-20 | present |
| 7 | Lines under or above each figure | caption merged into the body paragraph, split in two, typed paragraph; or an in-text "Figure 3 shows" typed caption | PI-18, GR-17, OD-03 | present |
| 8 | Each table area | rows flattened into paragraphs; no block typed table; "Table N" title detached; header row missing | PI-18, LP-05, OD-04 | table |
| 9 | Three cells of each table | wrong left/right/up neighbour or wrong column or row heading; columns merged or shifted | OB-04, OB-05 | table |
| 10 | Every heading-styled line | heading missing (merged into paragraph); false heading (bold sentence, table header, figure label, list item, formula fragment); number detached | GR-14, PI-16, OCR-09 | format |
| 11 | Bottom of columns: small type with markers | footnote text spliced into the paragraph that continues; marker digit fused with a word ("method3") | GR-03, PI-17 | footnote |
| 12 | Displayed formulas | formula glued into the sentence; one block per formula line; symbols garbled; number "(12)" typed page number, list marker or body | GR-15, OD-03 | math |
| 13 | Superscripts, subscripts, Greek, ligatures | "10−3" read as "103"; lost Greek letters; "ﬁ" dropped or left as a private-use glyph | PI-10, LP-04 | present |
| 14 | Word spacing in three random lines | words run together or split inside ("re sults"); two columns' lines joined into one line | LP-06, PI-16 | present |
| 15 | First page: title, authors, affiliations, abstract | title empty or taken from header band or stamp; title merged with authors; abstract missing a line or containing keywords or introduction; "Abstract" inside the field | GR-09, GR-19 | format / present |
| 16 | First page bottom | affiliation, correspondence, received/accepted dates typed body footnote; or a body footnote typed front matter | GR-04 | present |
| 17 | Start and items of the reference list | start not found; last body paragraph swallowed; entries merged or cut at line breaks; two-column references interleaved | OB-08 (long tiny text), GR-07 | order |
| 18 | Full-width blocks on two-column pages (title block, wide figure or table, abstract) | column split runs through the wide block, or the wide block is read in the middle of a column | LP-06, OD-04 (`1andmore_column`) | order |
| 19 | Lists | items merged into a paragraph; wrapped lines split into items; marker lost; "1)" typed heading | GR-16, OD-05 | present |
| 20 | Citation and figure callouts | "[12, 13]" broken or dropped; superscript number fused; "Fig. 5b" altered | GR-18 | present |
| 21 | After the conclusion | acknowledgments merged into the conclusion; funding, contributions, conflicts, data availability merged together or typed reference | GR-06 | format |
| 22 | After the last reference | appendix typed as references or dropped; figure pages at the end typed reference | GR-07, GR-08 | present |
| 23 | Left and right page edges | arXiv stamp or other rotated margin text interleaved as short lines or used as title or date; watermark text ("PREPRINT") inside paragraphs | GR-02, OD-04 | absent |
| 24 | Line-numbered manuscripts | margin numbers at the start of lines or inside title and abstract | GR-19, LP-07 | absent |
| 25 | Rectangle fit | a rectangle spans both columns, overlaps a neighbour, covers blank paper, or is shifted (CropBox); a block wrapping columns has one union box | GR-20 | — |
| 26 | Repeated content | the same line or paragraph emitted twice (two text layers, bold drawn twice, header kept and repeated) | OCR-07, PI-17 | baseline |
| 27 | Garbled spans | mojibake, "(cid:12)", replacement characters, private-use glyphs; all words of one font garbled while the rest is clean | PI-10, LP-04 | present |
| 28 | Scanned pages (picture, no selectable text) | page empty in the output; OCR text without rectangles or types; low-confidence OCR reported as success | PI-04, OCR-04, OCR-06 | baseline / present |
| 29 | Scan with selectable hidden text | hidden layer used without a flag although it disagrees with the picture; both layers emitted | PI-07, LP-02, GR-12 | present |
| 30 | Pages where text is drawn as curves (not selectable, no image) | page counted as text page with only a header; body missing | PI-08, LP-03 | present |
| 31 | Rotated pages, sideways tables | characters one per line, reversed order, table shredded | OD-04, OCR-08 | table / order |
| 32 | First page of a file with cover sheet or tail of another article; blank pages | title or abstract duplicated from a cover; foreign text as introduction; output invented for a blank page | GR-10, GR-11, OB-07 | baseline with `max_length` |

Use: check 1–12 on every reviewed page; 13–24 once per document on the pages where the
construct occurs; 25–32 when the page class or a first look suggests them. Record each
failure with page number, block id and check number, so that counts per check replace the
single similarity figure.

---

## 9. Grades, priorities, and what is not verified

### Lessons by grade

| Grade | Lessons |
|---|---|
| A (stdlib) | PI-01, PI-04, PI-05, PI-10, PI-11, PI-12, PI-13, PI-14, PI-15, PI-16, PI-17, PI-18; OCR-06, OCR-07, OCR-08, OCR-09, OCR-10, OCR-11 (after TSV); LP-01, LP-04 (page level), LP-05, LP-06, LP-07, LP-08, LP-09, LP-10; section 4; OB-01 to OB-05, OB-07, OB-08, OB-06 in weaker form; OD-01 (edit distance, TEDS), OD-02 to OD-05; GR-01 to GR-20; checklist |
| B (optional tool) | PI-02, PI-03, PI-06, PI-07, PI-08, PI-09 (image, render-mode, path or font signals); OCR-01 to OCR-05, OCR-12 and the TSV recommendation (`tesseract`); LP-02, LP-03, LP-04 (per font) |
| C (not feasible) | OB-06 as defined (KaTeX rendering in a headless browser); OD-01 CDM (TeX, ImageMagick, Ghostscript) |

### Already there in 1.1.0 (lessons that only confirm it)

- Per-page decision to OCR pages without a usable text layer (PI-05, LP-01).
- Empty user password, then `encrypted` (PI-13, first half).
- Garbled text by character statistics and the report `garbled_text` (PI-10, LP-04 at page level).
- Removal of repeated headers and footers, fuzzy on OCR pages (PI-17, LP-08).
- Block rectangles with top-left origin and a tool that draws them (LP-09, GR-20).
- "Reads like words" guard for OCR headings (part of OCR-09).

### Suggested order of work [inferred]

1. TSV word boxes → line records → existing layout rules on OCR pages (section 2). Fixes the
   title, heading, caption and table findings of the review.
2. Page classes with the five reason codes, the document class ladder and the hidden-layer
   and scan-with-stamp cases (PI-03, PI-04, PI-07, PI-12).
3. Confidence in the evidence table and `partial` on weak OCR (OCR-06); hard failure when
   OCR fails everywhere (OCR-11).
4. Review tests in olmOCR format, mined from text pages and replayed on their rendered
   pictures (OB-08), plus the 32-point checklist with counts per check.
5. Garbled-text refinements: per font, cipher test, math-safe densities (PI-10, LP-04).

### Not verified, and other limits

- Nothing was executed; all thresholds are quoted from source text.
- The Tesseract TSV column list, the `tsv` config name and the `--dpi`/`--psm` flags are
  general knowledge [external]; no clone uses TSV. One sandbox run settles it.
- Hints about PyMuPDF, pypdf, pdfminer and `pdfimages` capabilities are [external] and
  version dependent.
- pdf-inspector's OCR engine internals (`src/vision/oar.rs`, `pipeline.rs`) were only searched
  for constants, not read in full; its table detectors (`src/tables/*`, about 15 000 lines)
  were read only at the entry points quoted.
- liteparse `projection.rs` (about 7 000 lines) and `markdown_layout/tables.rs` were read at
  the functions quoted, not in full.
- olmocr: `olmocr/repeatdetect.py` is outside the sparse clone, so the exact n-gram repeat
  count of the baseline test is known only from its use (OB-07).
- OmniDocBench: only the README and the CDM README are present; metric code and the
  per-attribute results "shown in the paper" were not available (OD-05).
- GROBID: only `doc/`; the guidelines do not mention the arXiv stamp by name (GR-02 is an
  inference from three rules).
- The checklist order is a judgment, not a measurement on our documents.
