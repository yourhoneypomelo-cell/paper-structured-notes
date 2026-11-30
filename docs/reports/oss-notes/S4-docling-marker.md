# S4 — docling and marker: the rule-based (non-ML) parts, read at source level

Worker report for task S4. Role: worker (read-only, no network, no `ws`, this is the only file written).
Written 2026-11-30. "How it applies to us" is judged against product version 1.1.0 as described in the task.

## Condensed version (this text is also the worker's final message)

<!-- condensed:start -->
**S4, condensed.** Full report: `.tmp/oss/notes/S4-docling-marker.md`: 82 lessons, each with path, lines, a
verbatim excerpt (99 excerpts, all compared by program with the clones; Appendix B), what it does, how it
applies to 1.1.0, and a grade. Measurements: Appendix A. Clones: docling 01f7db40, docling-core 3638cd78,
marker 9db186d6. Worker note: no `ws` state was written; the report is the only file written.

**Gap 1, three columns or a full-width float between column parts — grade A, new.** Docling
(`docling/models/postprocessing/reading_order_rb.py`) has no column model. Block B hangs under block A when
A is strictly above B, they share some x, and no third block lies between (L855-871, L946-952). Narrow blocks
are first widened to their only vertical neighbour, by at most 0.15 of the page width per side and only if
they then touch nothing (L984-999). The order is a depth-first walk that, before it emits a block, climbs to
any unvisited block above it (L1210-1247). Page headers come first, footers last (L531-535). A spanning float
is therefore read after all column parts above it. A standard-library port gave `T L1 L2 R1 R2 F C L3 L4 R3
R4` for a float between two-column parts, and correct orders for three columns, a float over two of three
columns, and a sidebar. 61 blocks took 0.03 s and 301 boxes 3.5 s, so it has to run on blocks. Two weaknesses
were measured: a block that reaches 2 pt across the gutter flips the order (an overlap tolerance repairs it),
and tight line boxes need a 20 % vertical shrink. Marker's order is a model (OrderNet) and cannot be reused.

**Gap 2, formula pieces — grade A, new.** Marker `marker/processors/line_merge.py` L41-119 rejoins the
fragments of one row: boxes widened by 5 %, vertical overlap above 0.8 of the piece's height, intersection of
at least 1.5 % of its area; the row is tagged as math. Docling's row test is top and bottom within 0.5 of the
row height and a gap of at most one height (`docling/backend/pypdfium2_backend.py` L483-525). Formula or
table (`marker/ocr/indra.py` L331, L387-483): a "table" of fewer than 2 lines or lower than 1.4 median line
heights is text; a lone block of 1 to 6 lines, under 260 characters, with fewer than 4 prose words and at
least 0.45 math characters is an equation. `marker/processors/table_recon.py` L187-212 scores a grid; accept
at 0.5 with at least 3 rows of 2 cells.

**Gap 3, reference entries — grade A, our own combination.** Neither tool segments a bibliography by rule;
marker prints its model's Bibliography block as one paragraph (`marker/schema/blocks/bibliography.py`
L21-25). Reusable parts: an item starts only at a marker line (`marker/builders/structure.py` L57-64); the
marker list includes `[n]` (`docling/models/postprocessing/list_marker_processor.py` L55-64); a number is a
marker only when it continues 1, 2, 3 (`docling/models/stages/heading_hierarchy/heading_hierarchy_model.py`
L196-205). Applied to reference labels, years and page numbers stop cutting entries, and an entry cut by a
column break joins again.

**Gap 4, chart labels — grade A for the text rules, B with drawings.** Marker builds a Figure region from the
short blocks above a "Figure N" caption: at most 12 words, horizontal overlap of at least 0.4, within 0.25 of
the page height, one of them within 0.05 (`marker/ocr/indra.py` L613-651). A tall block of mostly numbers is
not text (`marker/processors/line_numbers.py` L69-74). Docling makes a block that lies 0.8 inside a picture
or table its child (`docling/utils/layout_postprocessor.py` L186-196, L333-340). A vector shape with an
aspect below 12, thicker than 2 text lines and with text on less than 0.1 of its area is a drawing
(`docling/models/base_ocr_model.py` L357-392).

**Gap 5, heading levels without numbering — grade A, new.** Docling's `heading_hierarchy_model.py` takes
bookmarks, then numbering, then style, capped at 6 (L607-626). The style key is (size cluster, weight,
italic, capitals); sizes are chained at 5 % relative difference; only keys that occur become levels
(L326-365). Marker's k-means on line pitch needs scikit-learn and its merge test is inverted: do not copy.

**Other questions.** Furniture: marker's repetition rule is in 1.1.0; new is its positional rule (top 0.08,
bottom 0.13, height at most 0.035, 150 characters; `marker/processors/marginalia.py` L96-105). Docling only
tags a furniture layer. Continuation: docling's rule is a Latin-only regular expression, weaker than ours;
new are its hyphen exceptions (`docling/models/stages/reading_order/readingorder_model.py` L1076-1085) and
marker's removal of spaces between Chinese characters (`marker/ocr/indra.py` L773-778). Text quality:
standard-library tests in `docling/utils/text_quality.py` (junk 3 %, vowels under 25 %) and
`marker/builders/line.py` L44-82. Provenance: docling stores page, box with its origin, and a character span
per part; its Markdown page breaks lose the page number. Debug: marker draws line boxes, block types and
reading-order numbers; its text-only layout page can be written as SVG.

**Delegated to models, not reusable:** every block label (heading, caption, footnote, list, formula, header,
footer), marker's reading order, table structure, and the text of formulas.
<!-- condensed:end -->

## 0. Sources and conventions

Clones read (commit and date from `git log -1`, measured):

| clone | commit | commit date | licence (as stated in the task) |
| --- | --- | --- | --- |
| docling | 01f7db4097b6050e691898d6656b537cbf627540 | 2026-11-28 | MIT |
| docling-core | 3638cd78043fb0f55c9f899de57695bc23add283 | 2026-11-27 | MIT |
| docling-ibm-models | 6655c1ef1ac242eb97cd7e1145ea569e1f7ba473 | 2026-11-26 | MIT |
| marker | 9db186d67326f537b9ac900d72e904dc28b4af0c | 2026-11-28 | Apache-2.0 |

- The `docling-ibm-models` checkout holds only `tableformer*` (an ML table model). The rule-based reading order
  and the list-marker processor are in the docling repository:
  `docling/models/postprocessing/reading_order_rb.py` and `list_marker_processor.py`.
- A source is written `clone:repo-relative/path` followed by `L<first>-<last>`. Line numbers are those of the
  files at the commits above.
- How a statement is known: **[code]** = read in the cited lines; **[measured]** = output of a command run for
  this report (Appendix A and B); **[inferred]** = my conclusion for our product, with the missing evidence named.
- Every excerpt is verbatim and at most 10 lines per lesson. All excerpts were compared by program with the
  stated lines of the clones (Appendix B).
- Grade: **A** = implementable in standard-library Python from line boxes (with font size and bold flag) within
  our limits; **B** = needs an optional library or richer input; **C** = not feasible for us.
- Status against 1.1.0: **NEW**, **PARTLY** (we have a weaker or different form), **ALREADY THERE**,
  **REFERENCE** (ML-delegated or a warning, nothing to build).
- When code is ported closely, keep the licence notice of its source (MIT for docling, Apache-2.0 for marker).
  The thresholds and ideas below can be used freely.

Sections 1 to 5 follow the five known gaps in the order given. Section 6 answers the remaining questions
(furniture, continuation, labels, text-layer quality, provenance, debug tooling). Section 7 is the table of all
lessons, section 8 lists what is delegated to ML models, section 9 lists what not to copy.

---

## 1. Gap 1 — three columns, or a full-width float in the middle of two columns

### 1.1 What docling's rule-based reading order does

File: `docling:docling/models/postprocessing/reading_order_rb.py` (1363 lines, read completely). **[code]**

It has no column model and no gutter. It works on page blocks (`PageElement`: a box, a label, the text, the
page size and `cid`). `cid` is the position in the assembled list, and that list is sorted by the smallest
source text-cell index, then top, then left (`docling:docling/utils/layout_postprocessor.py` L735-751), so
`cid` follows the order in which the PDF parser delivered the text (called "stream order" below). The blocks
themselves and their labels come from the ML layout model; everything below is plain geometry.

Steps for one page (line numbers in this list are those of `reading_order_rb.py`):

1. Split the blocks into page headers, page footers and the rest; order each group alone (G1-01).
2. Convert every box to bottom-left origin (L673-683).
3. Find same-row pairs, the "l2r map" (G1-04).
4. Build the "up" and "down" maps: who is directly above whom (G1-05, G1-06, G1-07).
5. Widen narrow blocks ("horizontal dilation"), then rebuild the up and down maps with the widened boxes (G1-08).
6. Find the heads (blocks with nothing above) and sort them (G1-09).
7. Sort every up and down list with `__lt__`: upper first when two boxes overlap horizontally, else left first
   (L48-55, L1171-1180).
8. Walk the graph depth-first from the heads; before a block is emitted, climb to any unvisited block above
   it (G1-10).
9. Optional: visible rules of the PDF act as separators (G1-11).
10. After ordering: captions and footnotes are attached to their figure or table (G1-12, G1-13), and text
    blocks that continue over a column or page break are merged (Q4-02, section 6.2).

#### G1-01 Page headers first, body, page footers last

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L531-535

```python
        sorted_elements = []
        for page_no in sorted(page_nos):
            sorted_elements.extend(page_to_headers[page_no])
            sorted_elements.extend(page_to_elems[page_no])
            sorted_elements.extend(page_to_footers[page_no])
```

- Does **[code]**: blocks labelled `PAGE_HEADER` and `PAGE_FOOTER` are taken out before ordering (L490-496),
  ordered on their own (L503-504, L528-529) and put at the start and end of the page. They never take part in
  the column logic. Which blocks are headers or footers is decided by the ML layout model.
- For us: the same effect as removing furniture before ordering. Grade A. Status ALREADY THERE.

#### G1-02 The three geometry tests, with no tolerance

**Source** `docling-core:docling_core/types/doc/base.py` L280-282

```python
    def overlaps_horizontally(self, other: "BoundingBox") -> bool:
        """Check if two bounding boxes overlap horizontally."""
        return not (self.r <= other.l or other.r <= self.l)
```

**Source** `docling-core:docling_core/types/doc/base.py` L331-333

```python
    def is_strictly_left_of(self, other: "BoundingBox", eps: float = 0.001) -> bool:
        """is_strictly_left_of."""
        return (self.r + eps) < other.l
```

**Source** `docling-core:docling_core/types/doc/base.py` L348-351

```python
    def is_strictly_above(self, other: "BoundingBox", eps: float = 1.0e-3) -> bool:
        """is_strictly_above."""
        if self.coord_origin == CoordOrigin.BOTTOMLEFT and other.coord_origin == CoordOrigin.BOTTOMLEFT:
            return (self.b + eps) > other.t
```

- Does **[code]**: "overlaps horizontally" is true for any shared x, even 0.01 pt. "Strictly above" means the
  upper box ends above the top of the lower box (tolerance 0.001 pt). The fourth test, vertical IoU of the two
  y-ranges, is at L295-306.
- For us: these four tests are all the geometry the port needs. The zero tolerance is a weak spot: in the port
  a block that reaches 2 pt into the other column changed the order to `T L1 R1 L2 L3 R2` **[measured]**
  (Appendix A, case H). An overlap that must exceed `min(1 % of page width, half the narrower box)` repaired
  case H and left the other cases unchanged **[measured]**. That tolerance is my addition, not docling's.
  Grade A. Status NEW.

#### G1-03 The thresholds of the predictor

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L455-460

```python
    _HORIZONTAL_DILATION_THRESHOLD_NORM: ClassVar[float] = 0.15
    _VERTICAL_OVERLAP_IOU_THRESHOLD: ClassVar[float] = 0.8
    _RTREE_QUERY_PADDING: ClassVar[float] = 0.1
    _NEAR_VERTICAL_OVERLAP_THRESHOLD_NORM: ClassVar[float] = 0.0025
    _LEFT_EDGE_ALIGNMENT_THRESHOLD_NORM: ClassVar[float] = 0.01
    _INTERRUPTION_QUERY_PADDING: ClassVar[float] = 1.0
```

- Does **[code]**: 0.15 of the page width is the largest widening per side (G1-08). 0.8 is the vertical IoU for
  a same-row pair (G1-04). 0.0025 of the page height and 0.01 of the page width belong to the rule for slightly
  overlapping consecutive boxes (G1-07). The two paddings (0.1 pt and 1.0 pt) only widen the R-tree queries;
  the exact tests that follow make them irrelevant in a brute-force port.
- For us: copy 0.15, 0.8, 0.0025, 0.01 as they are. Grade A. Status NEW.

#### G1-04 Same-row pairs (the "l2r map")

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L769-775

```python
                if (
                    pelem_i.follows_maintext_order(pelem_j)
                    and pelem_i.is_strictly_left_of(pelem_j)
                    and pelem_i.overlaps_vertically_with_iou(
                        pelem_j, self._VERTICAL_OVERLAP_IOU_THRESHOLD
                    )
                    and not self._has_vertical_separator_between(
```

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L57-58

```python
    def follows_maintext_order(self, rhs) -> bool:
        return self.cid + 1 == rhs.cid
```

- Does **[code]**: block j is the right partner of block i when j comes directly after i in stream order
  (`cid + 1`), i lies strictly left of j, their y-ranges have IoU above 0.8, no vertical separator lies
  between them, and no other block lies between them in the shared band (L780-782, test at L788-807). Blocks
  below either member are then hung under the rightmost member (L866-871), so the whole row is read left to
  right before anything below it.
- For us: 1.1.0 reads a side-by-side band block by block (left block, then right block). This rule is the
  row-wise counterpart: two author names with their affiliations below, a formula with its number. In the port,
  a pair with consecutive stream positions gave `A1 A2 F1 F2`; the same boxes with other stream positions gave
  `A1 F1 A2 F2` **[measured]**. It needs the extractor's stream order; PyMuPDF gives it, `pdftotext -layout`
  does not **[inferred: not tested on our extractors]**. Grade A (B without stream order). Status PARTLY.

#### G1-05 "Directly above": the edges of the graph

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L855-860

```python
                # Check spatial relationship
                if not (
                    pelem_i.is_strictly_above(pelem_j)
                    and pelem_i.overlaps_horizontally(pelem_j)
                ):
                    continue
```

- Does **[code]**: for every block j, all blocks i that are strictly above j and share some x with j are
  candidates for "i comes before j". The candidates come from an R-tree query of the strip above j
  (L841-847); the two exact tests decide.
- For us: this replaces "which column is this block in" by "which blocks are above this block". A full-width
  block is above both columns, a column block is above only its own column. Grade A. Status NEW.

#### G1-06 Nothing may lie between; a row hands its children to its right end

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L946-952

```python
            # Check if w interrupts the i->j sequence
            if (
                overlaps_sequence
                and pelem_i.is_strictly_above(pelem_w)
                and pelem_w.is_strictly_above(pelem_j)
            ):
                return True
```

- Does **[code]**: the pair (i above j) is dropped when a third block w lies strictly between them and shares
  x with i or with j (L942-944). Only then is the edge stored: `dn_map[i].append(j)`, `up_map[j].append(i)`,
  after i has been replaced by the right end of its same-row chain (L866-871). The result is a graph of
  nearest vertical neighbours.
- For us: with at most about 60 blocks per page the three nested loops are cheap; see the timing in 1.3.
  Grade A. Status NEW.

#### G1-07 Consecutive boxes that overlap a little

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L892-901

```python
            if (
                abs(upper.l - lower.l)
                < upper.page_size.width * self._LEFT_EDGE_ALIGNMENT_THRESHOLD_NORM
                and upper.b < lower.t <= upper.b + tolerance
                and upper.t > lower.t
                and upper.b > lower.b
                and j not in state.dn_map[i]
            ):
                state.dn_map[i].append(j)
                state.up_map[j].append(i)
```

- Does **[code]**: two text boxes that follow each other in the stream (`cid + 1`, L883), whose left edges
  differ by less than 1 % of the page width and which overlap vertically by at most 0.25 % of the page height
  (`tolerance`, L889-891), are linked although the strict test of G1-05 fails. Tables, pictures and code are
  excluded (L881, L887).
- For us: this matters when the graph is fed with lines instead of blocks, because line boxes of tight text
  overlap. In the port, 2 columns of 30 lines with 1 pt overlap were ordered correctly when the stream order
  was column by column, 38 of 61 positions were wrong when the stream order was shuffled, and all were right
  again after shrinking every box by 20 % of its height at top and bottom **[measured]**. The shrink is my
  addition. Grade A. Status NEW.

#### G1-08 Horizontal dilation: a narrow block takes the width of its only vertical neighbour

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L984-989

```python
                if not _is_horizontal_separator(
                    pelem_up
                ) and self._is_one_to_one_vertical_edge(state, up_index, i):
                    # Apply threshold for horizontal dilation
                    x0_dil = min(x0, pelem_up.l)
                    x1_dil = max(x1, pelem_up.r)
```

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L996-999

```python
                    if (x0 - x0_dil) > th or (x1_dil - x1) > th:
                        continue
                    x0 = x0_dil
                    x1 = x1_dil
```

- Does **[code]**: `th` is 0.15 of the page width (L965-968). A block whose first upper neighbour is its only
  one, and which is that neighbour's only lower neighbour (L1043-1049), is widened to the union of both
  x-ranges. The same is tried with the first lower neighbour (L1001-1020). If a widening would exceed `th` on
  one side the block is left as it is. The widened box is kept only if it overlaps no other block of the page
  (L1026-1039). Then the up and down maps are built again from the widened boxes (L706-707).
- Purpose, shown in the port: a short heading (x 50-130) above a centred formula (x 135-215) share no x, so
  the formula has nothing above it. Without dilation the order was `T H R Q P` (the right column is read
  before the formula and the paragraph below it); with dilation `T H Q P R` **[measured]** (case E).
- For us: short last lines, centred formulas and short headings are exactly the pieces that break a
  column-free ordering. The cap of 0.15 keeps a column block from growing to a full-width neighbour.
  Grade A. Status NEW.

#### G1-09 Order of the starting blocks; a spanning block splits the page into bands

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L1115-1123

```python
        def compare(lhs: ReadingOrderNode, rhs: ReadingOrderNode) -> int:
            if self._is_separated_above(spatial_idx, page_elems, lhs, rhs):
                return -1
            if self._is_separated_above(spatial_idx, page_elems, rhs, lhs):
                return 1
            # this will invoke __lt__ from PageElements
            return -1 if lhs < rhs else 1

        head_page_elems = sorted(head_page_elems, key=cmp_to_key(compare))
```

- Does **[code]**: heads are the blocks with an empty up list (L1099-1101). Two heads that do not share x are
  ordered upper first when some block lies between them vertically and shares x with both
  (`_is_separated_above`, L1147-1167): they sit in successive bands, not in side-by-side columns. Otherwise
  `__lt__` decides: upper first if they share x, else left first (L48-55).
- For us: this is the rule that makes a full-width float a band border. Grade A. Status NEW.

#### G1-10 Depth-first walk that first climbs to unvisited blocks above

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L1238-1247

```python
                for new_offset, i in enumerate(inds[offset:]):
                    k: int = self._depth_first_search_upwards(i, visited, state)

                    if not visited[k]:
                        order.append(k)
                        visited[k] = True
                        stack[-1] = (inds, new_offset + 1)
                        stack.append((state.dn_map[k], 0))
                        found_non_visited = True
                        break
```

- Does **[code]**: from each head the walk goes down the first unvisited child. Before a child i is emitted,
  `_depth_first_search_upwards` (L1200-1219) follows unvisited blocks above i as far as it can and returns the
  topmost one; that one is emitted instead and the walk continues below it. So a block is never read before
  all blocks above it have been read. The walk is iterative (explicit stack), with a guard against cycles
  (L1205-1206, L1211).
- Effect on a full-width float F between two column parts: F is a child of the last block of the left part.
  When the walk reaches F it climbs into the unvisited right part, reads it from its top, then F, then the
  parts below. In the port: `T L1 L2 R1 R2 F C L3 L4 R3 R4` **[measured]** (case A).
- For us: this is the whole answer to gap 1 in about 40 lines of standard-library code. Grade A. Status NEW.

#### G1-11 Visible rules of the PDF as separators

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L87-91

```python
_MIN_HORIZONTAL_SEPARATOR_LENGTH_NORM = 0.08
_MIN_VERTICAL_SEPARATOR_LENGTH_NORM = 0.05
_MAX_FILLED_RULE_THICKNESS = 3.5
_SEPARATOR_MERGE_TOLERANCE = 1.0
_AXIS_ALIGNMENT_TOLERANCE = 1.0e-3
```

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L399-402

```python
        if _separator_is_long_enough(separator)
        and not _separator_crosses_content(separator, bottom_left_elements)
        and not _separator_is_inside_graphic(separator, bottom_left_elements)
        and _separator_has_content_on_both_sides(separator, bottom_left_elements)
```

- Does **[code]**: stroked lines and filled rectangles up to 3.5 pt thick are candidates (L104-152). Collinear
  pieces within 1 pt are merged (L227-242). A rule is kept when it is at least 8 % of the page width
  (horizontal) or 5 % of the page height (vertical), does not cross a text block or graphic, is not inside a
  table, picture or code block, and has content on both sides. More than 5000 candidates on a page switch the
  feature off for that page (L97, L384-394). A horizontal rule joins the graph as a node: everything above it
  is read before anything below it (L934-940). A vertical rule forbids a same-row pair across it (L1052-1073)
  and stops dilation at its x (L1076-1093). The pipeline option `use_reading_order_separators` is on by
  default (`docling:docling/datamodel/pipeline_options.py` L2512-2521).
- For us: real rules need the vector drawings of the page (PyMuPDF `get_drawings`): grade B. The mechanism is
  also usable without drawings: feed the gutter that 1.1.0 already detects as a virtual vertical separator,
  so that widening never crosses it **[inferred: not tested]**. Status NEW.

#### G1-12 A caption is matched to the nearest figure or table, with a fair matching

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L1274-1283

```python
            preceding = _graphic_run(islice(backwards, size - ind, None))
            following = _graphic_run(islice(page_elements, ind + 1, None))
            # The candidates, in run order, tagged 0 preceding / 1 following so
            # that equal gaps go to the graphic above.
            ranked = {
                graphic.cid: (_shortest_box_gap(caption, graphic), side)
                for side, run in ((0, preceding), (1, following))
                for graphic in run
            }
            preferred[caption.cid] = sorted(ranked, key=lambda cid: ranked[cid])
```

- Does **[code]**: on the page in reading order, a caption may only reach the unbroken run of graphics
  (table, picture, code; L425) directly before it and directly after it. They are ranked by the shortest gap
  between the boxes (L437-447); equal gaps go to the graphic before the caption. The matching then uses
  augmenting paths: a caption with a second choice gives way to a caption that has none (L1287-1324,
  L1334-1340). Each graphic gets at most one caption. The caption label itself comes from the ML model.
- For us: useful on pages with several figures and captions (two stacked tables, sub-figures), where "nearest
  caption wins" leaves one float without a caption. It needs the float regions; for tables and figure-text
  regions we have them. Grade A. Status PARTLY (1.1.0 links a figure and its caption inside a band).

#### G1-13 Footnotes directly after a table or picture belong to it

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L1349-1355

```python
        for ind, page_element in enumerate(page_elements):
            if page_element.label in [DocItemLabel.TABLE, DocItemLabel.PICTURE]:
                ind_p1 = ind + 1
                while (
                    ind_p1 < len(page_elements)
                    and page_elements[ind_p1].label == DocItemLabel.FOOTNOTE
                ):
```

- Does **[code]**: every footnote block that follows a table or picture without another block in between is
  attached to that table or picture (L1356-1361) and leaves the body flow
  (`docling:docling/models/stages/reading_order/readingorder_model.py` L259-264, L664-673).
- For us: table notes ("Note.", "a p < 0.05") right under a table are part of the table, not body text and
  not a page footnote. Grade A. Status PARTLY **[inferred: the task text does not say how 1.1.0 treats table
  notes]**.

#### G1-14 Marker: the reading order is a model; the only rule is "trust the PDF stream"

**Source** `marker:marker/builders/line.py` L168-173

```python
    use_pdftext_reading_order: Annotated[
        bool,
        "Order layout blocks on pdftext pages by the PDF's character reading",
        "order. Off by default since OrderNet (order.onnx) already orders blocks",
        "accurately across multi-column and out-of-order PDF streams.",
    ] = False
```

- Does **[code]**: marker orders blocks with an ONNX model (`self.engine.reading_order(...)`,
  `marker:marker/ocr/indra.py` L287) or takes the `position` of the layout model
  (`marker:marker/builders/layout.py` L267). The optional rule sorts blocks by the first character index of
  their spans in the PDF text stream; blocks without text keep their place after the preceding text block
  (`marker:marker/builders/line.py` L266-280). An XY-cut helper is imported from the external package
  `indra_ocr` (`marker:marker/ocr/indra.py` L191); it is not in the clone and could not be read.
- For us: the model is grade C. The stream order is a cheap second opinion: where the geometric order and the
  stream order disagree on a page, mark the page for review. Grade A with PyMuPDF. Status REFERENCE.

### 1.2 What the graph does on the layouts in question

Measured with a standard-library port of the steps above (Appendix A). The port replaces the R-tree by loops
and leaves out separators. It is my re-implementation, not docling itself.

| layout | order produced by the port **[measured]** | a single gutter split **[inferred]** |
| --- | --- | --- |
| A: two columns, full-width float F with caption C in the middle | `T L1 L2 R1 R2 F C L3 L4 R3 R4` | reads each column from top to bottom of the page; F has no place |
| B: three columns, full-width note below | `T A1 A2 B1 B2 C1 C2 N` | one gutter cannot describe three columns |
| C: three columns, float over columns 1 and 2 | `T F2 A1 B1 C1 C2` | needs bands inside bands |
| D: one column, sidebar at the right, full-width block below | `T M1 M2 S M3` | same result once the gutter is found |
| E: short heading, centred formula, paragraph, right column | `T H Q P R` (without dilation `T H R Q P`) | correct, the gutter does not depend on narrow blocks |
| H: a left block reaches 2 pt into the right column | `T L1 R1 L2 L3 R2` (wrong) | correct, a global gutter tolerates one wide block |

- Float in the middle of the columns: the graph always gives the band order (text above the float in both
  columns, the float, text below). **[code + measured]** Some journals instead let each column run past the
  float. Neither tool has a rule for that choice. A test that fits our product: build both orders and keep
  the one in which more column ends pass the continuation rule of 1.1.0 **[inferred: not in either tool,
  not tested]**.
- Landscape (rotated) tables: the ordering does not deal with them. In docling the table is one block from
  the ML model and its lines never enter the graph; rotation is only handled for whole pages (`/Rotate`,
  `docling:docling/backend/pypdfium2_backend.py` L168-207). Marker only skips lines that are much taller than
  wide when merging (`marker:marker/processors/line_merge.py` L42-44). For us: group lines whose box is taller
  than five times its width into one "rotated region" and give the graph that one box **[inferred]**. Grade A.
- Where the graph is better than a gutter split: any number of columns, column counts that change down the
  page, floats over some of the columns, sidebars. Where it is worse: it trusts every box edge (case H), it
  needs paragraph-sized boxes or shrunken line boxes (G1-07), and it is quadratic to cubic in the number of
  boxes.
- Relation to 1.1.0: the band rule of 1.1.0 (rows with one gutter that no text piece crosses, read side by
  side) is a special case. In the graph a band is whatever lies between two blocks that span it, on any page
  and with any number of columns **[inferred from the description of 1.1.0]**.

### 1.3 Can it be done in standard-library Python from line boxes?

Yes. Grade A. **[measured]** on the port, pure Python 3.11, this machine:

| boxes on the page | time for one page | order |
| --- | --- | --- |
| 61 (three columns of 20 blocks and a title) | 0.031 s | correct |
| 151 (three columns of 50) | 0.378 s | correct |
| 301 (two columns of 150) | 3.549 s | correct |

So it must run on blocks, not on single lines, or the candidate search must be limited with a sorted list and
`bisect`. Proposed way into 1.1.0 **[inferred]**:

1. Group lines into blocks before ordering (same x-range, small vertical gap, same size), never across a
   gutter that the present detector reports.
2. Use the overlap tolerance of G1-02 and, for line-sized boxes, the vertical shrink of G1-07.
3. Build the maps, widen (0.15), walk. Font size and bold are not needed for ordering.
4. Keep the present gutter splitter as a cross-check. Use the graph when a page has a block that crosses the
   gutter between column blocks, or more than two column clusters; report pages where both orders differ in
   the debug overlay.

---

## 2. Gap 2 — pieces of inline formulas as loose short lines; display formulas mixed with table cells

Turning a formula into LaTeX is a model in both tools (section 8). The rule-based parts are: joining the
fragments of one visual row again (G2-01 to G2-03), recognising raised and lowered pieces (G2-04), flagging
math text (G2-05), deciding between "table" and "display formula" (G2-06 to G2-08), and keeping formula text
out of the body (G2-09).

#### G2-01 Marker: fragments on one row are merged back into one line and tagged as math

**Source** `marker:marker/processors/line_merge.py` L80-89

```python
            if all(
                [
                    # Overlaps enough
                    intersection_pct >= self.min_merge_pct,
                    # Within same line
                    vertical_overlap_pct > self.vertical_overlap_pct_threshold,
                    # doesn't overlap with anything else
                    merge_intersection / total_intersection
                    > self.intersection_pct_threshold,
                ]
```

- Does **[code]**: the class is "A processor for merging inline math lines" (L11-14). It works inside blocks
  of type Text, TextInlineMath, Caption, Footnote and SectionHeader (L16-22) with at least 2 lines (L131-132).
  Lines much taller than wide are skipped (kept when `width * 5 > height`, L42-44). Every line box is widened
  by 5 % of its own width on each side (`block_expand_threshold = 0.05`, L26-28, L45-47). Line i joins the
  current group when all three hold: the intersection with the group is at least 1.5 % of the area of line i
  (`min_merge_pct = 0.015`, L23-25); the vertical overlap with the first line of the group is more than 0.8 of
  the height of line i (L33-35, L72-78); more than 0.5 of all intersection of line i lies with the group
  (L29-32). The merged line gets the union box, all spans, and the format "math": "It is probably math if we
  are merging provider lines like this" (L115-119). The processor only runs when `use_llm` is set (L122-124),
  but nothing in it needs a model.
- For us: this is the direct answer to the loose pieces. Before any paragraph rule runs: a short line that
  lies on the row of another line (more than 0.8 of its own height inside that row) and touches it after the
  5 % widening is a piece of that row. Merge it in x order, keep its rectangle, mark the row as math, and it
  can no longer end a paragraph. Grade A. Status NEW.

#### G2-02 Docling: what counts as "the same row" and "the same run"

**Source** `docling:docling/backend/pypdfium2_backend.py` L483-488

```python
                    vertical_threshold = row_height * vertical_threshold_factor
                    bbox = cell.rect.to_bounding_box()
                    if (
                        abs(bbox.t - row_top) <= vertical_threshold
                        and abs(bbox.b - row_bottom) <= vertical_threshold
                    ) or (
```

**Source** `docling:docling/backend/pypdfium2_backend.py` L524-525

```python
                    gap = max(bbox.l - prev_bbox.r, prev_bbox.l - bbox.r)
                    if gap <= avg_height * horizontal_threshold_factor:
```

- Does **[code]**: PDFium returns fragments below word level; this backend merges them
  (`horizontal_threshold_factor = 1.0`, `vertical_threshold_factor = 0.5`, L467-471). A fragment joins the
  current row when its top and its bottom each differ from the row's by at most half the row height, or when
  it lies inside the row's vertical span and contains no letter or digit (L485-496). In a row, neighbours are
  joined when the gap is at most 1.0 times the mean of the two heights (L521-525). The text of the joined
  cell is read again from the characters inside the union box (L547-553).
- For us: a second, simpler row test with a tolerance that still accepts sub- and superscripts (shifted by
  less than half a row). Use it together with G2-01: G2-02 to build rows, G2-01 to attach stragglers.
  Grade A. Status NEW.

#### G2-03 Marker: how far apart two pieces of one row may be

**Source** `marker:marker/ocr/indra.py` L245-249

```python
                            gap_thr = (
                                max(6.0, lh * 0.8)
                                if li in grid_lines_set
                                else max(18.0, lh * 2.5)
                            )
```

**Source** `marker:marker/processors/table_recon.py` L360-363

```python
            # Split threshold: ~0.65x the char height. 0.25x-0.5x mis-split words
            # across font/style switches (e.g. "75.86 ± 11.42" or italic "n=");
            # real cell and column gaps sit above 0.65x.
            gap = 0.65 * max(cy1 - cy0, 1.0)
```

- Does **[code]**: a text line of the PDF is cut into separate boxes only where two spans are further apart
  than `max(18.0, 2.5 × line height)` points; inside lines that were classified as table, contents list or
  form the limit is `max(6.0, 0.8 × line height)` (L234-249; `lh` is the median span height of the line).
  When table cells are cut out of characters, a gap must exceed 0.65 of the character height.
- For us: two pieces on one row that are closer than 2.5 line heights (and 18 pt) are one text line unless a
  table has been proven. A gap below 0.65 of the line height is never a cell border, it is a font switch
  inside a formula or a number. Grade A. Status NEW.

#### G2-04 Docling: superscripts and subscripts from size and baseline

**Source** `docling:docling/utils/script_position.py` L23-26

```python
MAX_SCRIPT_SIZE = 0.85
# ...and shifted by at least this share of it. Word lowers a subscript by under a tenth.
MIN_SHIFT = 0.05
MIN_SHIFT_POINTS = 0.4
```

**Source** `docling:docling/utils/script_position.py` L256-260

```python
        if (
            char.size <= MAX_SCRIPT_SIZE * body_size
            and min_shift <= abs(shift) <= char.size
        ):
            shifted[index] = Script.SUPER if shift > 0 else Script.SUB
```

- Does **[code]**: per visual line the characters are grouped by baseline (tolerance `max(0.25 pt, 0.04 ×
  largest size)`, L208-224). The body is the group with the most letters among the groups set in at least
  0.9 of the largest letter size (L237-245). A character is a script when it is at most 0.85 of the body size
  and its baseline is shifted by at least `max(0.4 pt, 0.05 × body size)` and at most its own size
  (L246-260). A run is kept only if it touches the text it marks (gap at most 0.6 of the body size) or is
  stacked with the opposite script (L292-300), holds a letter or digit or only the footnote marks `*†‡§¶‖#`
  (L302-305, L45), and is not letters in the middle of a word (L307-317). A new line starts where the
  baseline moves by more than 0.85 of the size or the pen returns to the line start (L175-205). It needs the
  baseline and drawn size of every character, read with PDFium
  (`docling:docling/utils/pdf_char_geometry.py` L35-48), and is applied to text, footnotes and list items
  only (`docling:docling/models/stages/script_position/script_position_model.py` L53-56). The stage is off
  by default (`docling:docling/datamodel/pipeline_options.py` L2327-2336).
- For us: with characters, grade B. The thresholds carry over to line boxes with a font size: a short line
  whose size is at most 0.85 of the neighbouring row's size, whose centre is displaced by less than its own
  height, and whose gap to the row is at most 0.6 of the body size is a script piece of that row
  **[inferred: translation to line boxes, not tested]**. Grade A in that form. Status NEW.

#### G2-05 Marker: flagging text that contains math

**Source** `marker:marker/processors/equation.py` L237-246

```python
        for s in spans:
            fname = (s.font or "").lower()
            if any(h in fname for h in self._MATH_FONT_HINTS):
                return True  # math font is a high-precision signal
            if getattr(s, "math", False):
                return True
            text += s.text or ""
        if not text.strip():
            return False
        math_chars = sum(1 for c in text if self._is_math_char(c))
```

- Does **[code]**: a block is flagged when a span's font name contains `cmmi`, `cmsy`, `cmex`, `msam`,
  `msbm`, `stix`, `mathjax`, `math` or `symbol` (L208-218), or when more than 0.02 of its characters lie in
  six Unicode ranges: Greek U+0370-03FF, U+2070-209F, U+2100-214F, U+2190-21FF, U+2200-22FF, U+2A00-2AFF
  (L68-71, L223-230, L247). When more than 0.3 of the text blocks of a page are flagged, all text blocks of
  that page count as math-heavy (L72-76, L264-268). Marker then sends the flagged blocks to an OCR model;
  only the flag is rule-based.
- For us: a page or paragraph flag "math-heavy" that relaxes "a short line ends the paragraph" and switches
  on G2-01. The Unicode part is grade A; font names are grade B (PyMuPDF has them, the other extractors may
  not). Status NEW.

#### G2-06 Marker: a small block of formula pieces is an equation, not text and not a table

**Source** `marker:marker/ocr/indra.py` L457-466

```python
                                            not hp
                                            and (
                                                (math_chars / total_chars) >= 0.45
                                                or (math_font_chars / total_chars) >= 0.25
                                            )
                                        )
                                        or (
                                            (math_font_chars / total_chars) >= 0.35
                                            and (math_chars / total_chars) >= 0.50
                                        )
```

- Does **[code]**: the test is applied to a block labelled Text or Table with 1 to 6 lines and fewer than
  260 characters (L387-391) that shares no horizontal band with another block: a neighbour with y-overlap
  above 0.35 of the smaller height and no x-overlap blocks the rule (L392-403). Characters in math fonts
  count fully; other characters count when they are Greek, in U+2100-22FF or one of
  `=+-*/^_<>` and the listed operators (L416-430). Prose words are alphabetic words of at least 4 letters
  (L431-438). Only when there are fewer than 4 prose words, or the text starts with a LaTeX command
  (L439-454), the block becomes an Equation if (`hp` is false and (math share at least 0.45 or math-font
  share at least 0.25)), or (math-font share at least 0.35 and math share at least 0.50), or it starts with a
  LaTeX command (L455-483). `hp` ("table heads plausible") comes from the ML table head (L326-330); without
  a model, the grid test of G2-08 can stand in **[inferred]**.
- For us: this is the second half of gap 2. Pieces of a display formula (numerator, denominator, limits)
  look like a small grid, but they have almost no prose words and a high share of math characters. Test this
  before a block is accepted as a table. Grade A. Status NEW.

#### G2-07 Marker: a "table" that is too small, or that yields no cells, is text

**Source** `marker:marker/ocr/indra.py` L331-332

```python
                            if len(blk) < 2 or (by1 - by0) < median_h * 1.4:
                                lbl = "Text"
```

**Source** `marker:marker/processors/table.py` L134-141

```python
        for page in document.pages:
            for block in tables_by_page.get(page.page_id, []):
                if (
                    block.block_type == BlockTypes.Table
                    and not block.html
                    and not block.contained_blocks(document, (BlockTypes.TableCell,))
                ):
                    block.block_type = BlockTypes.Text
```

- Does **[code]**: a Table block with fewer than 2 boxes, or lower than 1.4 times the median line height of
  the page, is relabelled Text. At the end of table processing, a Table without table HTML and without cells
  is relabelled Text.
- For us: a table candidate has to earn its label; when it fails, fall back to text and then run G2-06.
  Grade A. Status PARTLY **[inferred: the task does not say whether 1.1.0 demotes failed tables]**.

#### G2-08 Marker: a deterministic score for "is this really a grid"

**Source** `marker:marker/processors/table_recon.py` L20-23

```python
MIN_CELLS_PER_ROW = 2  # a "data row" has >= this many tokens (2 supports two-column tables; the judge filters degenerate grids)
MIN_TABLE_ROWS = 3  # need at least this many data rows to treat it as a table
GAP_MIN_PT = 2.5  # projection: gaps narrower than this don't separate columns
PROJ_FRACS = (0.01, 0.03, 0.10)  # projection row-frequency thresholds to sweep
```

**Source** `marker:marker/processors/table_recon.py` L209-212

```python
    hdr = 0.5 if n_header_cells is None else max(0.0, 1 - abs(n_header_cells - k) / k)
    occ = [c for row in counts for c in row if c > 0]
    one_span = sum(1 for c in occ if c == 1) / max(len(occ), 1)
    return (purity + no_compound + fill + hdr + 2 * one_span) / 6
```

- Does **[code]**: from the word boxes inside a table region it builds several grids: by the most frequent
  number of tokens per row with cuts halfway between column medians (L73-97), and by projection, where an x
  position belongs to a column if it is covered in more than 1 %, 3 % or 10 % of the rows and gaps under
  2.5 pt are closed (L100-155). Each grid is scored in 0..1: purity of the cell type per column (empty, year,
  number, range, text; L174-184), share of cells that are not several numbers glued together, fill, agreement
  with the number of header cells, and twice the share of cells that hold exactly one token (L187-212). A
  table needs at least 3 data rows of at least 2 tokens (L20-21, L470-471). The grid is accepted at a score
  of at least 0.5 (fast mode) or 0.75 (balanced mode) (`marker:marker/processors/table.py` L190-195). Text
  with more than 2 % private-use or replacement characters is refused (`table_recon.py` L27, L40-46). The
  table region itself comes from the layout model.
- For us: run the score on our own table candidates. Formula pieces fail on fill and on "one token per
  cell"; so do chart labels. Grade A. Status NEW (as a guard on the existing table detector).

#### G2-09 Docling: the text of a display formula stays out of the body

**Source** `docling:docling/models/stages/reading_order/readingorder_model.py` L1028-1037

```python
        elif label == DocItemLabel.FORMULA:
            current_list = None

            new_item = out_doc.add_text(
                label=DocItemLabel.FORMULA,
                text="",
                orig=cap_text,
                prov=prov,
                parent=parent,
            )
```

- Does **[code]**: a block labelled FORMULA becomes an item with empty `text`; the raw text of the PDF goes
  to `orig`. Markdown then prints `<!-- formula-not-decoded -->`
  (`docling-core:docling_core/transforms/serializer/markdown.py` L471-477) unless the optional enrichment
  model has filled `text` with LaTeX (`docling:docling/models/stages/code_formula/code_formula_model.py`
  L48-75, L348, an ML model). A formula region is kept even when no text cell falls into it
  (`docling:docling/utils/layout_postprocessor.py` L238-245).
- For us: keep the raw glyph text and the rectangles of a display formula in their own field, put a
  placeholder into the paragraph flow, and keep it away from sentence splitting and evidence quotes.
  Grade A. Status PARTLY (1.1.0 has an equation class; whether its text is held apart is not stated).

#### G2-10 Marker: overlapping line boxes are normal where there is math

**Source** `marker:marker/builders/line.py` L468-476

```python
        # A line overlapping >2 others (itself + 2) by more than the overlap
        # fraction threshold is suspect. Inline math (stacked radical/fraction
        # spans) and dense figure labels legitimately overlap a few neighbors,
        # so a single bad line does not condemn the page - only a large
        # fraction does (a duplicate/broken text layer).
        intersect_counts = (
            intersection_pct > self.provider_line_provider_line_min_overlap_pct
        ).sum(axis=1)
        over_intersecting = int((intersect_counts > 2).sum())
```

- Does **[code]**: a line that overlaps more than 2 lines (itself included) by more than 0.1 of its own area
  is suspect; only when more than 0.5 of the lines of a page are suspect is the text layer rejected (L131-142,
  L478-479).
- For us: two uses. A line that overlaps a neighbour is a candidate fragment for G2-01, not an error. A page
  where most lines overlap has a doubled text layer (section 6.4). Grade A. Status NEW.

**Proposed order of work for gap 2 [inferred]:** (1) build rows with G2-02; (2) attach stragglers with G2-01
and G2-04 and mark the row as math; (3) apply G2-03 before any table logic; (4) accept a table only after
G2-07 and G2-08; (5) test rejected and small blocks with G2-06; (6) store formula text as in G2-09.

---

## 3. Gap 3 — reference-list entries cut in the wrong places

Neither tool has a rule that segments a bibliography (G3-07). What can be reused are the list rules, and one
rule that docling uses for headings (G3-05).

#### G3-01 Marker: a new item starts only at a marker line; every other line continues the item

**Source** `marker:marker/builders/structure.py` L57-64

```python
            for line in lines:
                if LIST_ITEM_START_PATTERN.match(line.raw_text(document)):
                    found_bullets += 1
                    if current_item:
                        item_line_groups.append(current_item)
                    current_item = [line]
                else:
                    current_item.append(line)
```

- Does **[code]**: inside a list region (a label of the layout model) the lines are walked in order. A line
  that matches the start pattern opens an item, all other lines are appended to the open item (L54-66). A
  region without any match is turned into plain text (L68-76).
- For us: the default has to be "continue"; a cut needs positive evidence. Grade A. Status PARTLY (1.1.0
  detects lists; for reference lists the gap shows that cuts are made too easily).

#### G3-02 Marker's start pattern, and why it must not be used for references as it is

**Source** `marker:marker/builders/structure.py` L12-14

```python
LIST_ITEM_START_PATTERN = re.compile(
    r"^\s*(?:[•●○ഠ ം◦■▪▫–—-]|\(?\d{1,3}[.)]|\(?[a-zA-Z][.)]|\(?[ivxlcIVXLC]{1,5}[.)])\s"
)
```

- Does **[code]**: a bullet or dash; or 1 to 3 digits, one letter, or 1 to 5 roman-numeral letters, each
  followed by `.` or `)` and optionally preceded by `(`; then a whitespace. `[12]` is not covered. A single
  capital with a dot at the start of a line, as in "A. Smith", matches, and so does "12. " inside an entry
  (a page range or issue).
- For us: a warning. A pattern alone cuts inside author lists and at numbers in the middle of an entry.
  Grade A. Status REFERENCE.

#### G3-03 Docling: the list of markers, including `[n]`

**Source** `docling:docling/models/postprocessing/list_marker_processor.py` L55-64

```python
        self._numbered_patterns = [
            r"\d+(?:\.\d+)+\.?",  # 1.1  1.2.3  1.1. (dotted decimal outline)
            r"\d+\.?[a-zA-Z]\.",  # 9a. 3.a.
            r"\d+\.?[a-zA-Z]\)",  # 9a) 3.a)
            r"\(\d+\.?[a-zA-Z]\)",  # (9a) (3.a)
            r"\d+\.",  # 1. 2. 3.
            r"\d+\)",  # 1) 2) 3)
            r"\(\d+\)",  # (1) (2) (3)
            r"\[\d+\]",  # [1] [2] [3]
            r"[ivxlcdm]+\.",  # i. ii. iii. (Roman numerals lowercase)
```

- Does **[code]**: the patterns are tried in this order and the first match wins (L53-54). An item is
  `^(marker)\s(.+)` with `re.DOTALL`, so the content covers all lines of the item (L80-90). Bullets include
  the private-use code points that Symbol and Wingdings leave in a PDF (L48-50). The processor splits marker
  and text of items that the layout model already labelled as list items
  (`docling:docling/models/stages/reading_order/readingorder_model.py` L134, L1017); it does not find items.
- For us: the label styles to support in a reference list: `[n]`, `n.`, `n)`, `(n)`; store the marker apart
  from the entry text. Grade A. Status PARTLY.

#### G3-04 Docling: a line that is only a marker is joined with the text that follows

**Source** `docling:docling/models/postprocessing/list_marker_processor.py` L306-315

```python
        for ind, (self_ref, is_marker, is_enumerated) in self._matched_items.items():
            if is_marker:
                marker_item = self_ref.resolve(doc=doc)

                if ind + 1 in self._other:
                    next_item = self._other[ind + 1].resolve(doc=doc)

                    if (isinstance(next_item, TextItem)) and (
                        next_item.label in [DocItemLabel.TEXT, DocItemLabel.LIST_ITEM]
                    ):
```

- Does **[code]**: a text item that consists of a marker only, followed directly by a text or list item, is
  merged with it into one list item that carries both provenance entries (L316-344). The function exists but
  is not called in this checkout: only `process_list_item` is used (search over `docling/`, two call sites in
  `readingorder_model.py`).
- For us: reference lists often have the labels as a separate narrow column ("[12]" in its own box left of
  the entry). Join the label with the entry whose first row it shares. Grade A. Status NEW.

#### G3-05 Docling: a number counts as a marker only when it continues the sequence

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L196-205

```python
        if number == 1:
            sequence = [i]
        elif sequence and number == len(sequence) + 1:
            sequence.append(i)
            # Confirm the first entry when 2 arrives, then only the newly extended pair.
            for index in sequence[-2:]:
                if markers[index] is None:
                    markers[index] = _Marker(family="arabic")
        else:
            sequence = []
```

- Does **[code]**: docling uses this for headings without a dot after the number. "A leading number alone
  may be a year or quantity" (docstring, L178-185). A run starts at 1 and grows only by +1; a number that
  breaks the run is not a marker.
- For us: the same test on reference labels removes most wrong cuts. A line opens a new entry only when its
  label is the last accepted label plus one (or 1 at the start of the list). "2019." or "123." at the start
  of a line then continue the entry. An entry cut by a column or page break heals as well: the lines at the
  top of the next column do not carry the next number, so they belong to the open entry. Grade A. Status NEW
  **[inferred: docling applies the rule to headings only]**.

#### G3-06 Marker: a list goes on in the next column or on the next page

**Source** `marker:marker/processors/list.py` L46-55

```python
                if next_block.page_id == block.page_id:  # block on the same page
                    # we check for a column break
                    column_break = next_block.polygon.y_start <= block.polygon.y_end
                else:
                    page_break = True
                    next_page = document.get_page(next_block.page_id)
                    next_block_in_first_quadrant = (next_block.polygon.x_start < next_page.polygon.width // 2) and \
                        (next_block.polygon.y_start < next_page.polygon.height // 2)

                block.has_continuation = column_break or (page_break and next_block_in_first_quadrant)
```

- Does **[code]**: a list followed by another list (page headers and footers skipped, L33) continues when
  the next list starts above the end of this one on the same page, or starts in the upper left quarter of the
  next page. The renderer then prints both as one list (`marker:marker/renderers/markdown.py` L101-102). The
  item that was cut is not joined. Nesting uses an indent of more than 1 % of the page width
  (`list.py` L18-21, L73-79).
- For us: 1.1.0 has the paragraph form of this rule. For reference lists use G3-05, which also joins the cut
  entry. Grade A. Status PARTLY.

#### G3-07 Both tools leave the bibliography to the layout model

**Source** `marker:marker/schema/blocks/bibliography.py` L21-25

```python
        template = super().assemble_html(
            document, child_blocks, parent_structure, block_config
        )
        template = template.replace("\n", " ")
        return f"<p block-type='{self.block_type}'>{template}</p>"
```

- Does **[code]**: in marker `Bibliography` is a label of the layout model (`marker:marker/schema/labels.py`
  L15). The block is printed as one paragraph with line breaks replaced by spaces. No rule splits entries; one
  entry per block depends on the model. In docling the label `REFERENCE` is declared for markup formats
  (`docling-core:docling_core/types/doc/labels.py` L33-35). Inside the docling package it is set only by
  adapters that translate the labels of external vision-language models, for example "Bibliography"
  (`docling:docling/utils/nemotron_parse_utils.py` L59) or "ref_text"
  (`docling:docling/utils/mineru_utils.py` L110), and by the LaTeX backend
  (`docling:docling/backend/latex/handlers/macros.py` L624-629). The text labels of the standard PDF
  pipeline do not contain it (`docling:docling/models/base_layout_model.py` L18-30), and a search for
  `REFERENCE` over the package finds no rule that creates or splits reference entries. The merge over column
  and page breaks takes only blocks labelled `TEXT`
  (`docling:docling/models/postprocessing/reading_order_rb.py` L611), so a list item cut by a break stays
  cut.
- For us: there is nothing to copy; the segmentation has to be ours. Grade C. Status REFERENCE.

**Proposed rule set for gap 3 [inferred, built from G3-01, G3-03, G3-04, G3-05]:**

1. In the references section find the label style from the first lines: `[n]`, `n.`, `n)`, `(n)` or none.
2. Numbered styles: a line opens an entry only if it matches the style, its number is the last accepted
   number plus one, and its left edge is the entry edge of its column (tolerance 1 % of the page width, the
   value docling and marker both use for left edges: G1-03, G3-06). Everything else continues the entry.
3. A line or box that is only a label is joined with the entry beside or below it.
4. Unnumbered styles: use the hanging indent (first row at the column edge, further rows indented by more
   than 1 % of the page width); where there is no hanging indent, fall back to the continuation rule of 1.1.0.
5. Report in the debug overlay when a section has jumps in the number sequence.

---

## 4. Gap 4 — labels inside charts typed as paragraphs

In both tools the figure region normally comes from a model. Three rules need no model: a region built from
the text around a figure caption (G4-01), the test for a tall block of numbers (G4-07) and the test for
vertical lines (G4-08). With vector drawings from PyMuPDF a fourth becomes possible (G4-06).

#### G4-01 Marker: a Figure region is built from the short text blocks above a "Figure N" caption

**Source** `marker:marker/ocr/indra.py` L619-628

```python
                        if (
                            min(cx1, bx1) - max(cx0, bx0) >= 0.4 * min(cw, bw)
                            and bw <= cw * 1.15
                            and by1 <= cy0 + 4.0
                            and 0 <= cy0 - by0 <= 0.25 * h
                        ):
                            rtxt = rb.get("text", "")
                            if (
                                rb.get("label") == "Table"
                                and "table" not in rtxt.lower()
```

- Does **[code]**: coordinates have their origin at the top left; `c*` is the caption, `b*` a block, `h` the
  page height. For every caption that starts with "Figure" or "Fig." (L583-590) and has no detected picture
  (L596-611), blocks labelled Table or Text (L615) are collected when they overlap the caption horizontally
  by at least 0.4 of the narrower width, are at most 1.15 times as wide as the caption, end at most 4 pt below
  the top of the caption, and start at most 0.25 of the page height above it. A Table block qualifies when its
  text does not contain "table", a Text block when it has at most 12 words (L626-633). If at least one of
  them ends within 0.05 of the page height above the caption (L634-636), all of them are replaced by one
  Figure block in front of the caption, with empty text (L637-651).
- For us: this is gap 4 for charts drawn as vectors, from text boxes alone. Differences to make: keep the
  swallowed lines as figure text with their rectangles instead of dropping them; allow captions above the
  figure and Chinese caption words **[inferred: marker handles only "Figure"/"Fig." captions below the
  figure]**. Grade A. Status NEW.

#### G4-02 Marker: a paragraph that starts like a caption is a caption

**Source** `marker:marker/ocr/indra.py` L375-384

```python
                        if (
                            lbl == "Text"
                            and len(uniq_lines) <= 12
                            and re.match(
                                r"^\s*(?:Figure|Fig\.?|Table|Tab\.?)\s+(?:\d+|[IVXLC]+)(?:\.\d+)?\s*[.:]\s+\S",
                                blk_text,
                                re.I,
                            )
                        ):
                            lbl = "Caption"
```

- Does **[code]**: a Text block of at most 12 lines whose text starts with Figure, Fig., Table or Tab., a
  number or roman numeral (optionally `.n`), then `.` or `:`, a whitespace and a non-space becomes a Caption.
  The punctuation after the number is required, so "Figure 3 shows ..." in running text is not a caption.
- For us: 1.1.0 classifies captions from words. The required `.` or `:` after the number and the limit of
  12 lines are worth checking against our rule. Grade A. Status ALREADY THERE.

#### G4-03 Marker: which picture belongs to a figure caption

**Source** `marker:marker/ocr/indra.py` L601-605

```python
                        if min(cx1, bx1) - max(cx0, bx0) >= 0.25 * cw and (
                            0 <= cy0 - by1 < 0.08 * h or 0 <= by0 - cy1 < 0.08 * h
                        ):
                            matched_pic = rb
                            break
```

- Does **[code]**: a picture belongs to a figure caption when they overlap horizontally by at least 0.25 of
  the caption width and the vertical gap is below 0.08 of the page height, with the caption below or above
  the picture. The picture is then moved directly in front of the caption in reading order (L606-611). The
  picture boxes come from a detector on the page image (L517).
- For us: the two thresholds are usable with image rectangles from PyMuPDF. Grade B (A for the thresholds
  once a region exists). Status PARTLY.

#### G4-04 Marker: caption and note are grouped with their float by distance

**Source** `marker:marker/builders/structure.py` L112-119

```python
            if (
                prev_block
                and prev_block.block_type in caption_types
                and prev_block.polygon.minimum_gap(block.polygon) < gap_threshold_px
                and prev_block.id not in remove_ids
            ):
                block_structure.insert(0, prev_block.id)
                selected_polygons.append(prev_block.polygon)
```

- Does **[code]**: for each Table, Figure or Picture, the block before it and the block after it in reading
  order are attached when they are a Caption or Footnote and the smallest gap between the boxes is below
  0.05 of the page height (L22-25, L89, L107-127). The result is one group with the union box (L129-141).
- For us: the limit of 5 % of the page height is a simple guard against attaching a caption to a distant
  float. Grade A. Status PARTLY.

#### G4-05 Docling: a block that lies inside a picture or table is its child and leaves the flow

**Source** `docling:docling/utils/layout_postprocessor.py` L333-340

```python
        nested_clusters = table_clusters + picture_clusters
        for cluster in nested_clusters:
            children = [
                regular
                for regular in self.regular_clusters
                if regular.bbox.intersection_over_self(cluster.bbox) > 0.8
            ]
            self._set_cluster_children(cluster, children)
```

- Does **[code]**: a regular block (text, heading, list item, caption, formula) with more than 0.8 of its
  area inside a table or picture region becomes a child of that region and is removed from the top-level list
  (L186-196). In the document the children hang under the picture
  (`docling:docling/models/stages/reading_order/readingorder_model.py` L115-150, L804-814) and are skipped
  by default when the document is walked (`traverse_pictures`,
  `docling-core:docling_core/types/doc/document.py` L3688-3701). Picture regions larger than 0.90 of the
  page are thrown away first (`layout_postprocessor.py` L288-297). The regions come from the layout model.
- For us: once a figure region is known (G4-01, G4-06), every line with more than 0.8 of its box inside it is
  figure text: kept with its rectangle, out of the paragraph flow, and not eligible as a heading. Grade A
  given the region. Status PARTLY (1.1.0 has a "figure text" class; the gap shows the region is often
  missing).

#### G4-06 Docling: a vector shape that is not a rule and not backed by text is a drawing

**Source** `docling:docling/models/base_ocr_model.py` L357-362

```python
        heights = sorted(box.height for box, _ in under)
        line_height = heights[len(heights) // 2]
        if min(probe.width, probe.height) <= cls.THIN_SHAPE_LINE_HEIGHTS * line_height:
            return True
        covered = sum(area for _, area in under)
        return covered / probe.area() >= cls.TEXT_BACKED_MIN_COVERAGE
```

**Source** `docling:docling/models/base_ocr_model.py` L389-392

```python
        thickness = min(bbox.width, bbox.height)
        if thickness <= 0:
            return True  # a degenerate segment is a line by construction
        return max(bbox.width, bbox.height) / thickness >= cls.RULE_LIKE_ASPECT_RATIO
```

- Does **[code]**: docling uses this to decide where OCR is needed. A shape is a rule when its long side is
  at least 12 times its short side (L171). A shape no thicker than 2 text-line heights is explained by any
  text on it: a highlight, a table stripe (L174). A thicker shape is explained only when text covers at least
  0.1 of its area (L176); "a chart box with one native caption in a corner is not" (L346-348). Shapes are
  connected groups of path boxes (`docling:docling/backend/pypdfium2_backend.py` L40-96, L757-770).
- For us: with the drawings of PyMuPDF, a connected drawing region that is not rule-like, is thicker than
  2 line heights and has text on less than 10 % of its area is a chart. The lines inside it are figure text
  (G4-05). Grade B (needs vector drawings). Status NEW.

#### G4-07 Marker: a tall block that is mostly numbers is not text

**Source** `marker:marker/processors/line_numbers.py` L69-74

```python
                tokens_are_numbers = [token.isdigit() for token in tokens]
                if all([
                    sum(tokens_are_numbers) / len(tokens) > self.strip_numbers_threshold,
                    block.polygon.height > block.polygon.width  # Ensure block is taller than it is wide, like vertical page numbers
                ]):
                    block.ignore_for_output = True
```

- Does **[code]**: a text block with at least 4 tokens (L66-67), more than 0.6 of them made of digits only
  (L13-16), and taller than wide is left out of the output. It was written for line numbers in the margin.
- For us: the tick labels of a y-axis form exactly such a block. Same test, different consequence: figure
  text, not a paragraph. Grade A. Status NEW.

#### G4-08 Marker: lines much taller than wide are vertical text

**Source** `marker:marker/processors/line_merge.py` L42-44

```python
        lines = [
            ln for ln in lines if ln.polygon.width * 5 > ln.polygon.height
        ]  # Skip vertical lines
```

- Does **[code]**: a line is treated as horizontal only when five times its width exceeds its height.
- For us: rotated axis titles and the lines of a rotated table fail this test. Treat them as figure text or
  as one rotated region (section 1.2). Grade A. Status NEW.

#### G4-09 Docling has the same failure when the model misses a figure

**Source** `docling:docling/utils/layout_postprocessor.py` L247-250

```python
            # Preserve orphan cells as ordinary text clusters. Their source-cell order is
            # only an assembly tie-break; the reading-order stage still orders them.
            unassigned = self._find_unassigned_cells(clusters)
            if unassigned and self.options.create_orphan_clusters:
```

- Does **[code]**: text cells that fall into no block of the layout model get one TEXT block each
  (L251-265; `create_orphan_clusters` is on by default, `docling:docling/datamodel/pipeline_options.py`
  L1746-1754). Labels of a figure that the model did not find therefore become paragraphs in docling too.
- For us: no rule to copy. It confirms that the cure is a figure region, not a better paragraph test.
  Grade C (nothing to build). Status REFERENCE.

#### G4-10 Marker: text blocks inside a table are removed from the flow

**Source** `marker:marker/processors/table.py` L307-314

```python
            for child_idx, child in enumerate(child_contained_blocks):
                for table_idx in range(len(page_tables)):
                    intersection_pct = intersections[child_idx, table_idx] / max(
                        child.polygon.area, 1
                    )
                    if intersection_pct > 0.95 and child.id in page.structure:
                        page.structure.remove(child.id)
                        break
```

- Does **[code]**: a Text block with more than 0.95 of its area inside a table region is taken out of the
  page structure (block types at L53-56).
- For us: same idea as G4-05 with a stricter share. Grade A. Status PARTLY.

**Proposed order of work for gap 4 [inferred]:** (1) find captions (present); (2) build the region next to
each figure caption with G4-01; with PyMuPDF add regions from drawings (G4-06) and images (G4-03); (3) assign
lines by containment (G4-05); (4) outside regions, catch numeric tall blocks (G4-07) and vertical lines
(G4-08); (5) run membership in a figure or table before any heading or paragraph test; (6) a cluster of
labels fails the grid score of G2-08, so it does not turn into a table either.

---

## 5. Gap 5 — heading levels when numbering is absent

Which block is a heading is decided by the layout model in both tools. The level is rule-based. Docling has a
separate stage for it (`HeadingHierarchyModel`, off by default:
`docling:docling/datamodel/pipeline_options.py` L2133-2142). Marker clusters heights with k-means.

#### G5-01 Docling: bookmarks, then numbering, then style; one level per heading, capped at 6

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L607-616

```python
        for i, heading in enumerate(headings):
            level = bookmark_levels.get(id(heading))
            if level is not None:
                levels[i] = level
        if self.options.use_numbering:
            numbering_levels = _infer_from_numbering(
                headings, self.options, self._lexicon
            )
            for i, level in numbering_levels.items():
                levels.setdefault(i, level)  # do not override a bookmark-derived level
```

- Does **[code]**: a level from a matched bookmark is final. Numbering fills the headings that are still
  empty, style fills the rest (L617-621). The result is clamped: `max(1, min(int(level), max_level))` with
  `max_level = 6` (L626; `docling:docling/datamodel/pipeline_options.py` L2242-2249). Each signal numbers its
  own levels from 1 on its own (`heading_hierarchy_model.py` L229-232, L364, L480-482). A document in which
  only some headings are numbered therefore gets two scales that are not aligned.
- For us: 1.1.0 already uses bookmarks, numbering, size and weight. New here is the strict order and the
  pitfall. For the unnumbered headings of a document that also has numbered ones, learn the mapping
  (size cluster, bold) to level from the headings that have a bookmark or a number, and apply it to the rest
  **[inferred: not in docling]**. Grade A. Status PARTLY.

#### G5-02 Docling: font sizes are clustered with a relative tolerance of 5 %

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L326-334

```python
    clusters: dict[float, int] = {}
    index = 0
    previous: float | None = None
    for size in sorted(sizes, reverse=True):
        if previous is not None and (previous - size) > tolerance * previous:
            index += 1
        clusters[size] = index
        previous = size
    return clusters
```

- Does **[code]**: the distinct sizes are sorted from large to small; a new cluster starts where a size is
  smaller than the one before it by more than `tolerance` times that size. `style_size_tolerance` is 0.05
  (`docling:docling/datamodel/pipeline_options.py` L2186-2199). The reason is given in the docstring
  (`heading_hierarchy_model.py` L319-324): the size is measured from the cells, and the same font measures
  taller on a heading with descenders. Sizes are chained,
  so a slow series of sizes stays in one cluster.
- For us: we have true font sizes, so the noise is smaller, but 11.96 and 12.0 still must be one size. This
  replaces k-means with ten lines. Grade A. Status NEW.

#### G5-03 Docling: the style key, and only differences that occur create levels

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L358-365

```python
    keys = {
        i: (clusters[style.size], -style.weight_cls, style.italic, not style.caps)
        for i, style in styles.items()
    }
    # Compress the distinct keys actually present into contiguous levels, so a signal that does
    # not vary across the document's headings (e.g. all of them bold) adds no levels.
    ranked = {key: lvl for lvl, key in enumerate(sorted(set(keys.values())), start=1)}
    return {i: ranked[key] for i, key in keys.items()}
```

- Does **[code]**: a heading is ranked by size cluster first, then heavier before lighter, upright before
  italic, all capitals before mixed case. The keys that occur in the document are sorted and numbered from 1.
- For us: with font size and bold flag the key is (size cluster, not bold, not all-caps). This is the answer
  to gap 5 for documents without any numbering. Grade A. Status NEW.

#### G5-04 Docling: how the style of one heading is measured

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L307-313

```python
    return _HeadingStyle(
        size=size,
        # On a tie, the heavier class wins: emphasis is what makes a heading stand out.
        weight_cls=max(weights, key=lambda cls: (weights[cls], cls), default=0),
        italic=bool(styled_chars) and italic_chars / styled_chars >= _ITALIC_RATIO,
        caps=_is_all_caps(item.text),
    )
```

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L254-255

```python
    letters = [char for char in text if char.isalpha()]
    return len(letters) >= 4 and all(char.isupper() for char in letters)
```

- Does **[code]**: size is the median height of the text lines under the heading box (L283-289, L304). The
  weight class is a vote over those lines, weighted by characters, because a heading can mix fonts, for
  example a regular number in front of a bold title (L265-266, L291-298). Italic needs at least 0.6 of the
  styled characters (L246). Capitals need at least 4 letters, all upper case. Only lines under blocks labelled heading or list
  item are read (L249, L536-548).
- For us: per heading take the median font size of its lines, bold when most characters are bold, capitals
  from the text. For Chinese text the capitals test never fires and the key falls back to size and weight.
  Grade A. Status NEW.

#### G5-05 Docling: weight read from the font name, carefully

**Source** `docling:docling/utils/font_style.py` L114-118

```python
    if weight >= 700:
        return 2
    if weight >= 500:
        return 1
    return 0
```

- Does **[code]**: the subset prefix `ABCDEF+` is removed (L32, L130). Style words are matched as whole
  tokens after splitting at separators and camel case (L33-35, L147-162): thin 100 up to black 900 (L38-62),
  with modifiers such as semi and extra (L70-76). Abbreviations such as `-Bd` or `-BI` count only as a whole
  part between separators (L80-96, L137-145). The module is conservative on purpose: a wrongly detected bold
  silently changes a heading level, while a missed one only falls back to size (L12-13). Three classes
  result.
- For us: PyMuPDF gives a bold flag. Where an extractor gives only font names (pdfminer, pypdf) this parser
  is the safe way to get the flag. Standard library only. Grade A. Status PARTLY.

#### G5-06 Docling: matching a bookmark title to a heading

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L397-405

```python
    variants_a = {_norm(cand_text), _norm(_strip_marker(cand_text, lexicon))} - {""}
    variants_b = {_norm(bm_title), _norm(_strip_marker(bm_title, lexicon))} - {""}
    best = 0.0
    for a in variants_a:
        for b in variants_b:
            best = max(best, SequenceMatcher(None, a, b).ratio())
            if len(a) >= 4 and len(b) >= 4 and (a in b or b in a):
                best = max(best, 0.92)
    return best
```

- Does **[code]**: both strings are normalised (NFC, lower case, single spaces, outer punctuation removed,
  L371-379) and compared with and without their numbering marker. The score is the best `difflib` ratio; if
  one string contains the other and both have at least 4 characters the score is at least 0.92, because
  bookmarks are often shortened.
- For us: 1.1.0 uses bookmarks; compare these details with our matching. Grade A. Status PARTLY.

#### G5-07 Docling: choosing the heading for a bookmark

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L459-468

```python
            if bm.page_no is not None and page_no is not None and page_no != bm.page_no:
                continue
            score = _match_score(item.text, title, lexicon)
            if score < threshold:
                continue
            dist = (
                abs(top - bm.y_top)
                if (top is not None and bm.y_top is not None)
                else float("inf")
            )
```

- Does **[code]**: the threshold is 0.8 (`docling:docling/datamodel/pipeline_options.py` L2250-2261), raised
  by 0.1 when the bookmark has no page (`heading_hierarchy_model.py` L449-451; the line numbers that follow
  are of that file). Blocks on another page are skipped. Equal scores (within
  1e-6) go to the block nearest to the y position of the bookmark target (L469-472). A block is used once
  (L457-458, L474). Candidates are headings and list items; a list item that matches is turned into a heading
  (L487-501). The outline depths that were used are renumbered from 1 (L480-482). An outline entry holds
  title, depth, page and y (`docling:docling/utils/pdf_outline.py` L38-53).
- For us: three details may be new: the y distance as tie-break, promoting a block of another type that
  matches a bookmark, and renumbering the depths. Grade A. Status PARTLY.

#### G5-08 Docling: the numbering patterns (for completeness)

**Source** `docling:docling/models/stages/heading_hierarchy/heading_hierarchy_model.py` L66-75

```python
_SECTION_SYMBOL = re.compile(r"^§+\s*\d")  # § 1 / §§ 1.2
_SEP = r"(?:[)\]]|[:\-\u2013\u2014](?=\s|$))"
# Dotted decimal outline (1.1, 1.1.1, ...), terminated by punctuation/space/end.
_DOTTED = re.compile(r"^\(?\s*(\d+(?:\.\d+)+)(?:[.)\]\s]|[:\-\u2013\u2014](?=\s|$)|$)")
# Single Arabic index (1. / 1) / (1) / 1: / 1 -).
_ARABIC = re.compile(r"^\(?\s*(\d+)\s*(?:\.(?!\d)|" + _SEP + r")")
# A bare index is only accepted with document-wide sequence evidence.
_BARE_ARABIC = re.compile(r"^(\d+)\s+\S")
# Single/multi letter marker, optionally parenthesized: (a) / A. / (iv) / IV. / A: / A -
_LETTER = re.compile(r"^\(?\s*([A-Za-z]+)\s*(?:\.|" + _SEP + r")")
```

- Does **[code]**: the depth of a dotted number is its number of parts (L119-121). A single letter that is
  also a roman numeral is resolved by what else occurs in the document (L131-164). Keyword markers (part,
  chapter, article, appendix ...) are data, with extra words per language
  (`docling:docling/models/stages/heading_hierarchy/numbering_lexicon.py` L15-28, L82-125; option
  `numbering_keywords`, `docling:docling/datamodel/pipeline_options.py` L2212-2229). The order of the
  families is at L2090-2108 of the same file. One limit follows from the patterns: "A.1 Proofs" is read by
  `_LETTER` as the letter marker "A", because `_DOTTED` needs digits; sub-sections of an appendix get the
  level of the appendix.
- For us: 1.1.0 has numbering sequences. Worth taking: keyword markers as data (for Chinese: 第…章, 第…节,
  附录) and dotted numbers with a letter root for long appendices **[inferred]**. Grade A. Status ALREADY
  THERE in substance.

#### G5-09 Marker: k-means on line pitch (do not copy)

**Source** `marker:marker/processors/sectionheader.py` L107-113

```python
            if prev_cluster is not None and label != prev_cluster:
                prev_cluster_mean = cluster_means[prev_cluster]
                cluster_mean = cluster_means[label]
                if cluster_mean * self.merge_threshold < prev_cluster_mean:
                    heading_ranges.append((label_min, label_max))
                    label_min = None
                    label_max = None
```

**Source** `marker:marker/processors/sectionheader.py` L77-78

```python
                        if block_height >= min_height * self.height_tolerance:
                            block.heading_level = idx + 1
```

- Does **[code]**: the "height" of a heading is its block height divided by its number of lines
  (`marker:marker/schema/blocks/base.py` L366-370), which is line pitch, not font size. The line numbers that
  follow are of `sectionheader.py`. With 4 or fewer headings no ranges are built and all get the default
  level 2 (L33-36, L81-86). Otherwise scikit-learn
  KMeans makes 4 clusters (`level_count = 4`, L25-28, L89-91). Walking the sorted values, a range is closed
  at a cluster change when `cluster_mean * 0.25 < prev_cluster_mean` (`merge_threshold = 0.25`, L29-32).
  The values ascend, so the test is true unless the next cluster mean is at least 4 times the previous one:
  in practice every cluster becomes a level. The option text says the opposite ("to consider them part of
  the same group"). The level is the index of the first range, largest first, with
  `height >= min_height * 0.99` (L37-40, L75-79). Headings from OCR keep the `<hN>` of the model, capped at
  6 (L49-55).
- For us: needs scikit-learn (grade B), always yields up to 4 levels, measures pitch instead of size, and the
  merge test looks inverted. G5-02 and G5-03 are simpler and sounder. Status REFERENCE.

#### G5-10 Marker: a large block near the top of a page is a heading

**Source** `marker:marker/ocr/indra.py` L364-373

```python
                            lbl == "Text"
                            and not any(
                                rb["label"] == "SectionHeader" for rb in raw_blocks
                            )
                            and 1 <= len(uniq_lines) <= 4
                            and by0 < 0.35 * h
                            and float(np.mean(b[:, 3] - b[:, 1])) > median_h * 1.18
                            and any(c.isalpha() for c in blk_text)
                        ):
                            lbl = "SectionHeader"
```

- Does **[code]**: when no heading has been found on the page so far, a Text block of 1 to 4 lines that
  starts in the upper 0.35 of the page, whose mean line height is more than 1.18 times the median line height
  of the page, and that contains a letter becomes a heading.
- For us: a title test without a model: font size above 1.18 times the body size, at most 4 lines, upper
  third of the page. Grade A. Status PARTLY (1.1.0 has a title class).

#### G5-11 Marker: what looks like a heading on the first page but is an author block

**Source** `marker:marker/ocr/indra.py` L352-360

```python
                            if "@" in blk_text or (
                                getattr(page, "page_id", 0) == 0
                                and by0 < 0.25 * h
                                and len(uniq_lines) >= 2
                                and not re.match(
                                    r"^\s*(?:abstract|\d+[.\s])", blk_text, re.I
                                )
                            ):
                                lbl = "Text"
```

- Does **[code]**: a second heading on a page (L348-351) is turned back into text when it contains `@`, or
  when it is on the first page, starts in the upper quarter, has at least 2 lines and does not start with
  "abstract" or a number.
- For us: keeps author and affiliation lines under the title out of the section tree. Grade A. Status NEW.

#### G5-12 Heading path bookkeeping (both tools)

**Source** `marker:marker/schema/blocks/base.py` L280-288

```python
    def assign_section_hierarchy(self, section_hierarchy):
        if self.block_type == BlockTypes.SectionHeader and self.heading_level:
            levels = list(section_hierarchy.keys())
            for level in levels:
                if level >= self.heading_level:
                    del section_hierarchy[level]
            section_hierarchy[self.heading_level] = self.id

        return section_hierarchy
```

- Does **[code]**: a dictionary from level to heading; a new heading of level L removes all entries of level
  L and deeper and enters itself; every block gets a copy (L44, L343-353). Docling-core's chunker does the
  same (`docling-core:docling_core/transforms/chunker/hierarchical_chunker.py` L250-279), with the title at
  level 0. Marker's table of contents is only the list of detected headings with level, page and polygon
  (`marker:marker/processors/document_toc.py` L12-22). Marker does not read the outline of the PDF: a search
  for `get_toc`, `outline` and `bookmark` over `marker/` finds no such code.
- For us: our section tree does this. Grade A. Status ALREADY THERE.

**How both tools keep figure labels and table cells from becoming headings [code]:** (1) "heading" is a label
of the layout model (docling accepts it at a confidence of 0.45 or more,
`docling:docling/utils/layout_postprocessor.py` L137; marker: `marker:marker/schema/labels.py` L9); (2) docling makes blocks inside a picture or table children of it (G4-05); (3) the
level stage reads only blocks already labelled heading or list item (G5-04); (4) marker: G4-01, G4-10 and
G5-11. For us **[inferred]**: decide membership in a figure or table first, and let only the remaining blocks
be tested as headings.

---

## 6. The remaining questions

### 6.1 Headers and footers ("furniture") — question 2

#### Q2-01 Marker: repetition of the first and last block of every page

**Source** `marker:marker/processors/ignoretext.py` L84-88

```python
        common = [
            k for k, v in counter.items()
            if (v >= len(blocks) * self.common_element_threshold or streaks[k] >= self.max_streak)
            and v >= self.common_element_min_blocks
        ]
```

- Does **[code]**: candidates are, per page, the first and the last block of type Text, SectionHeader or
  TextInlineMath in reading order (L19-22, L45-60). The two lists are treated separately (L62-63) and need at
  least 3 entries (L74-75). The text is cleaned: line breaks removed, digits at the start and at the end
  removed (L66-70), so "12 Journal of X" and "Journal of X 13" are the same string. A string is common when
  it occurs at least 3 times and either on at least 0.2 of the pages or on 3 pages in a row (L27, L32, L37,
  L79-88). Every candidate whose cleaned text has a fuzzy ratio above 90 with a common string is dropped from
  the output (L42, L92-95; library rapidfuzz, `difflib` gives a comparable ratio).
- For us: 1.1.0 has this. One limit of marker's form: only the first and the last block of a page are
  candidates, so a header of two blocks is half missed. Grade A. Status ALREADY THERE.

#### Q2-02 Marker: a positional rule for furniture that does not repeat

**Source** `marker:marker/processors/marginalia.py` L96-105

```python
                is_header = (
                    y1 <= self.header_zone
                    and y1 <= body_top
                    and not self.keep_pageheader_in_output
                )
                is_footer = (
                    y0 >= 1 - self.footer_zone
                    and y0 >= body_bottom
                    and not self.keep_pagefooter_in_output
                )
```

- Does **[code]**: on pages with embedded text (L50-51) and at least 2 text blocks (L59-60), the body is
  every text block that is not completely inside the top 0.08 or the bottom 0.13 of the page (L27-32,
  L73-80). A block of type Text, SectionHeader or Caption (footnotes are left out on purpose, L7-10) is a
  header when it ends inside the top zone and above all body text, a footer when it starts inside the bottom
  zone and below all body text. It must be at most 0.035 of the page height tall and at most 150 characters
  long (L33-38, L89-94). Pages whose text lies only in the zones are left alone (L81-82).
- For us: complements repetition. It catches the first-page footer (DOI, copyright, received dates) and
  running titles that change on every page. Grade A. Status NEW.

#### Q2-03 Marker: line numbers in the margin

**Source** `marker:marker/processors/line_numbers.py` L54-59

```python
                if leftmost_span is not None and leftmost_span.text.strip().isnumeric():
                    line_number_spans.append(leftmost_span)

            if line_count > 0 and len(line_number_spans) / line_count > self.min_line_number_span_ratio:
                for span in line_number_spans:
                    span.ignore_for_output = True
```

- Does **[code]**: three passes. Per page: when the leftmost span is a number in more than 0.6 of the lines,
  those spans are dropped (L27-30, L40-59). Per block of at least 4 lines: when more than 0.6 of the lines
  start (or end) with a digits-only span followed by more than 10 other characters, those spans are dropped
  (L13-26, L76-119). The third pass is G4-07.
- For us: manuscripts and preprints with numbered lines. Grade A. Status NEW **[inferred: line numbers are
  not mentioned in the description of 1.1.0]**.

#### Q2-04 Docling: furniture is a layer, not a deletion

**Source** `docling-core:docling_core/types/doc/common/content_layer.py` L9-13

```python
    BODY = "body"  # main content of the document
    FURNITURE = "furniture"  # eg page-headers/footers
    BACKGROUND = "background"  # eg watermarks
    INVISIBLE = "invisible"  # hidden or invisible text
    NOTES = "notes"  # author/speaker notes, corrections, etc
```

**Source** `docling:docling/models/stages/reading_order/readingorder_model.py` L1041-1043

```python
            content_layer = ContentLayer.BODY
            if element.label in [DocItemLabel.PAGE_HEADER, DocItemLabel.PAGE_FOOTER]:
                content_layer = ContentLayer.FURNITURE
```

- Does **[code]**: every node has a `content_layer`, body by default
  (`docling-core:docling_core/types/doc/items/node.py` L29). Blocks labelled page header or page footer get
  the furniture layer. Walking the document, the Markdown export and the chunkers take only the body layer
  unless asked otherwise (`content_layer.py` L16; `docling-core:docling_core/types/doc/document.py` L3667;
  `docling-core:docling_core/transforms/serializer/markdown.py` L257). Which block is a header or footer is
  the label of the layout model (accepted at a confidence of 0.5, `layout_postprocessor.py` L134-135).
  Docling has no test for repetition across pages: a search for the header and footer labels over the
  package finds only label lists, the reading-order stage, page assembly, form-field code and the backends of
  other formats.
- For us: keep furniture in the index with its rectangles and a layer tag, and filter at export. The overlay
  can then show what was removed, and "invisible" is a ready place for a hidden OCR text layer. Grade A.
  Status PARTLY (1.1.0 removes).

### 6.2 Paragraph continuation — question 4

#### Q4-01 Marker: `has_continuation`

**Source** `marker:marker/processors/text.py` L97-102

```python
                if (
                    (last_line_is_full_width or last_line_is_hyphentated)
                    and not next_block_starts_indented
                    and ((next_block_in_first_quadrant and page_break) or column_break)
                ):
                    block.has_continuation = True
```

- Does **[code]**: the block needs at least 2 lines (L35-36) and the next block, with only page headers and
  footers skipped (L20, L38), must be text. Column break: the next block starts at or above the top of this
  block and its left edge lies right of this block's right edge plus 0.02 of the block width (L21-24, L48,
  L58-62). Page break: the next block starts in the upper left quarter of the next page (L64-68). "Not
  indented": the first line of the next block does not start right of the smallest left edge of its lines
  (L75-82). "Last row full": the last line ends at the largest right edge of the block's lines (L84-91).
  Hyphen: a lower-case letter or digit followed by `-`, `—` or `¬` at the end (L11, L93-95). The renderer
  joins with a space or removes the hyphen (`marker:marker/renderers/markdown.py` L93-103). Lists use the
  rule of G3-06.
- For us: this is the rule 1.1.0 has, and ours is wider (any script, a float in between, lower-case start
  after a hyphen). Grade A. Status ALREADY THERE.

#### Q4-02 Docling: merge by the last and first character, Latin script only

**Source** `docling:docling/models/postprocessing/reading_order_rb.py` L634-640

```python
                        m1 = re.fullmatch(
                            r".+([a-z,\-\u00AD])(\s*)", sorted_elements[check_ind].text
                        )
                        m2 = re.fullmatch(
                            r"(\s*[a-zA-Z\u00C0-\u024F])(.+)",
                            sorted_elements[ind_p1].text,
                        )
```

- Does **[code]**: only blocks labelled TEXT (L611). The next TEXT block is looked for past page headers,
  page footers, tables, pictures, captions and footnotes (L597-604, L616-621). It must be on another page,
  or this block must lie strictly left of it (L623-632). Then the text decides: this block ends in a
  lower-case Latin letter, a comma, a hyphen or a soft hyphen, and the next block starts with a Latin letter
  of either case. Merges chain (L642-645). No geometry of lines is used.
- For us: unusable for Chinese text and weaker than the rule of 1.1.0. Grade A. Status ALREADY THERE (ours
  is better); do not copy.

#### Q4-03 Docling: when a hyphen at a break belongs to the word

**Source** `docling:docling/models/stages/reading_order/readingorder_model.py` L1076-1085

```python
        hyphen_belongs_to_word = token_before_hyphen is not None and (
            len(token) == 1
            or continuation_text[:1].isdigit()
            or (token[-1].isupper() and continuation_text[:1].islower())
        )
        if new_item.text.endswith("\u00ad") or (
            new_item.text.endswith("-")
            and not hyphen_belongs_to_word
            and continuation_text
            and continuation_text[0].islower()
```

- Does **[code]**: a soft hyphen is always removed. A hard hyphen is removed only when the continuation
  starts in lower case and the hyphen does not belong to the word. It belongs to the word when the token
  before it has one character ("n-" + "octanal"), when the continuation starts with a digit, or when the
  token ends in upper case and the continuation starts in lower case ("DNA-" + "binding"); then both parts
  are joined without a space and the hyphen stays (L1070-1097). The same three cases are used for line breaks
  inside a block (`docling:docling/models/stages/page_assemble/page_assemble_model.py` L121-150), where a
  hyphen after a space is a dash and the lines are joined with a space.
- For us: 1.1.0 removes a hyphen when the next block starts in lower case. The three exceptions are new and
  matter in chemistry and biology papers. Grade A. Status PARTLY.

#### Q4-04 Marker: no space between Chinese characters when lines are joined

**Source** `marker:marker/ocr/indra.py` L773-778

```python
        _cjk_space_re = re.compile(
            r"(?<=[\u3000-\u9fff\uff00-\uffef])\s+(?=[\u3000-\u9fff\uff00-\uffef])"
        )

        def join_lines(lines_seq):
            return _cjk_space_re.sub("", _raw_join_lines(lines_seq))
```

- Does **[code]**: after lines are joined, whitespace between two characters of U+3000-9FFF or U+FF00-FFEF
  is removed. Marker applies it to OCR output.
- For us: the same rule when lines and continued paragraphs are joined in Chinese text. Grade A. Status
  PARTLY **[inferred: 1.1.0 continues paragraphs in any script; whether the join inserts a space is not
  stated]**.

#### Q4-05 Docling: a merged paragraph keeps one provenance entry per part, with its character span

**Source** `docling:docling/models/stages/reading_order/readingorder_model.py` L1062-1069

```python
        prov = ProvenanceItem(
            page_no=merged_elem.page_no,
            charspan=(
                len(new_item.text) + 1,
                len(new_item.text) + 1 + len(merged_elem.text),
            ),
            bbox=merged_elem.cluster.bbox.to_bottom_left_origin(page_height),
        )
```

- Does **[code]**: the part that is merged in adds an entry with its page, its box and the span of its
  characters inside the joined text (appended at L1098).
- For us: 1.1.0 keeps the rectangles of a block. The character span per rectangle is new: a sentence that
  crosses a column or page break can then be shown on both rectangles. Grade A. Status PARTLY.

### 6.3 Footnotes, captions, lists, equations, code — question 5

Captions are covered by G1-12, G4-01 to G4-04; table notes by G1-13; lists by section 3; equations by
section 2. In both tools the label of a block (footnote, caption, list, formula, code) comes from the layout
model; the rules below work on blocks that already have the label.

#### Q5-01 Marker: footnotes go to the end of the page; their leading mark is a superscript

**Source** `marker:marker/processors/footnote.py` L36-40

```python
        for block in footnote_blocks:
            for span in block.contained_blocks(document, (BlockTypes.Span,)):
                if re.match(r"^[0-9\W]+", span.text):
                    span.has_superscript = True
                break
```

- Does **[code]**: footnote and page-footer blocks are moved to the end of the page's reading order
  (L20-31). In each footnote the first span is marked as superscript when it starts with digits or non-word
  characters.
- For us: the leading mark of a footnote ("1", "*", "†") can be stored apart from the text, as for list
  markers. Grade A. Status PARTLY. Low priority.

#### Q5-02 Marker: indentation of code from the average character width

**Source** `marker:marker/processors/code.py` L41-42

```python
                total_spaces = int((line.polygon.bbox[0] - min_left) / avg_char_width)
                prefix = " " * max(0, total_spaces)
```

- Does **[code]**: the average character width of a code block is the summed line width divided by the
  summed number of characters (L28-33). Each line gets as many leading spaces as its left edge is away from
  the leftmost line, in character widths.
- For us: useful for algorithm listings, where indentation carries the structure. Grade A. Status NEW. Low
  priority.

#### Q5-03 Marker: an indented block below a paragraph is a quote

**Source** `marker:marker/processors/blockquote.py` L54-57

```python
                matching_x_end = abs(next_block.polygon.x_end - block.polygon.x_end) < self.x_end_tolerance * block.polygon.width
                matching_x_start = abs(next_block.polygon.x_start - block.polygon.x_start) < self.x_start_tolerance * block.polygon.width
                x_indent = next_block.polygon.x_start > block.polygon.x_start + (self.min_x_indent * block.polygon.width)
                y_indent = next_block.polygon.y_start > block.polygon.y_end
```

- Does **[code]**: both blocks need at least 2 lines (L41-42, L64). The next text block starts a quote when
  it lies below this block and its left edge is indented by more than 0.1 of this block's width (L16-20,
  L64-66). Inside a quote, the next block stays in it when both edges match within 0.01 of the width, and
  goes one level deeper when it is indented again (L21-30, L59-63).
- For us: the same test finds indented display blocks such as quoted statements or conditions set apart from
  the paragraph. Grade A. Status NEW. Low priority for scientific papers.

### 6.4 Text-layer quality — question 6

#### Q6-01 Marker: four ratios that reject the text of a page

**Source** `marker:marker/providers/pdf.py` L406-414

```python
        spaces = len(re.findall(r"\s+", text))
        alpha_chars = len(re.sub(r"\s+", "", text))
        if spaces / (alpha_chars + spaces) > self.ocr_space_threshold:
            return True

        newlines = len(re.findall(r"\n+", text))
        non_newlines = len(re.sub(r"\n+", "", text))
        if newlines / (newlines + non_newlines) > self.ocr_newline_threshold:
            return True
```

- Does **[code]**: the text of a page is its spans, each on its own line (L331). Runs of three or more
  leader characters (`. · • … _ -`) are collapsed first, so a contents page is not rejected (L400-404). The
  text is bad when whitespace runs make up more than 0.7 of (non-space characters + whitespace runs), when
  newline runs exceed 0.6, when fewer than 0.3 of the characters are letters or digits
  (`marker:marker/providers/utils.py` L8-13), or when U+FFFD occurs more than `max(6, 3 %)` times
  (`pdf.py` L51-66, L416-421).
- For us: four cheap page tests that need only the text. Grade A. Status NEW.

#### Q6-02 Marker: a deterministic "garble" score

**Source** `marker:marker/builders/line.py` L55-64

```python
    if _C0_CONTROL_RE.search(text):
        return 1.0
    pua_count = len(_PUA_REPLACEMENT_RE.findall(text))
    if pua_count / n >= 0.025:
        return 1.0
    if len(_SHIFTED_GLYPH_RE.findall(text)) >= 2:
        return 1.0
    if len(_GLUED_LIGATURE_RE.findall(text)) >= 2:
        return 1.0
    if len(_FLATTENED_BULLET_RE.findall(text)) >= 2:
```

- Does **[code]**: the score is 1.0 (bad) for any C0 control character, for 2.5 % or more private-use or
  replacement characters, for two tokens like "4HE" (digit plus capitals), two like "diFFerent" (glued
  ligature) or two lines "Z Capital" (a bullet mapped to Z) (L25-32). With at least 6 alphabetic tokens, the
  share of tokens with punctuation inside a word, 5 consonants in a row or mojibake pairs is taken; at 0.10
  or more the score is `min(1, 5 × share)` (L35-41, L67-80). Otherwise it stays below 0.5 (L82). 0.5 and more
  means bad (L44-45, L423). It is applied per page and again per block of at least 50 characters (L198-202,
  L642-653). The token tests are tuned to English.
- For us: standard library only; use the first five tests for every script and the token test for Latin
  text. Grade A. Status NEW.

#### Q6-03 Marker: signs of a scanned page with a hidden text layer

**Source** `marker:marker/providers/pdf.py` L363-367

```python
                if pdfium_c.FPDFTextObj_GetTextRenderMode(text_obj) in [
                    pdfium_c.FPDF_TEXTRENDERMODE_INVISIBLE,
                    pdfium_c.FPDF_TEXTRENDERMODE_UNKNOWN,
                ]:
                    return False
```

- Does **[code]**: a page without text objects has no text layer (L351-356). With the option
  `strip_existing_ocr` (off by default, L71-74) the text of a page is discarded when a text object is drawn
  invisibly, when all fonts are not embedded or all are "glyphless" (L369-383), or when one image covers
  0.65 or more of the page (L67-70, L385-391). One more gate needs the layout model: the text is trusted
  only when at least 0.25 of the layout blocks contain a text line
  (`marker:marker/builders/line.py` L126-130, L481-527).
- For us: these need the render mode, the fonts and the image boxes: PyMuPDF only. Grade B. Status NEW.

#### Q6-04 Docling: is the text layer of this page broken?

**Source** `docling:docling/utils/text_quality.py` L15-18

```python
_MIN_CHARS = 20  # Less text than this is left alone.
_JUNK_SHARE = 0.03  # Control, U+FFFD or private-use characters on the page.
_JUNK_LINE_SHARE = 0.10  # Lines with U+FFFD or a control character...
_MIN_JUNK_LINES = 3  # ...and at least this many.
```

**Source** `docling:docling/utils/text_quality.py` L21-24

```python
_MIN_LATIN_LETTERS = 50
_ACCENTED_LATIN_SHARE = 0.5  # Real text in Latin script stays far below.
_MIN_WORD_LETTERS = 200
_MIN_VOWEL_SHARE = 0.25  # Real text in Latin script stays above about 0.3.
```

- Does **[code]**: on the visible text of a page (L96-122): fewer than 20 characters, no verdict. A lone
  junk character at the start of a line is an unmapped bullet and is ignored (L51-62). Broken when control,
  surrogate, private-use or U+FFFD characters are 3 % or more of the non-space characters, or when
  `max(3, 10 %)` of the lines have U+FFFD or a control character after their first character. Latin text
  only, with at least 50 Latin letters: broken when half of them are accented letters of U+00C0-024F (a
  non-Latin 8-bit font read as Latin-1), or when, among at least 200 letters of words 3 to 20 letters long,
  fewer than 0.25 are vowels (L69-93). When unsure it answers "not broken". Docling uses the verdict only
  with the option `replace_broken_text_layer` (off by default,
  `docling:docling/datamodel/pipeline_options.py` L274-289), to OCR that page.
- For us: a page verdict from text alone, safe for Chinese pages because the Latin tests need 50 Latin
  letters. We cannot OCR, but we can mark the page as unreliable in the index and in the overlay. Grade A.
  Status NEW.

#### Q6-05 Docling: a score per text cell, and the page takes the 10th percentile

**Source** `docling:docling/models/stages/page_preprocessing/page_preprocessing_model.py` L121-125

```python
            parse_score = float(
                np.nanquantile(
                    text_scores, q=0.10
                )  # To emphasise problems in the parse_score, we take the 10% percentile score of all text cells.
            )
```

- Does **[code]**: a cell scores 0 when it contains U+FFFD, `GLYPH<hex>`, two or more `/Gnn` in a row, or
  starts with two or more `/token` sequences (L56-61, L196-205); three or more fragmented-word patterns cost
  0.1 each (L209-212). The page score is the 10th percentile of the cell scores. Scores map to grades: below
  0.5 poor, below 0.8 fair, below 0.9 good, else excellent
  (`docling:docling/datamodel/base_models.py` L741-749).
- For us: a quality figure per page that is not hidden by many good lines; store it per page and show it in
  the overlay. Grade A. Status NEW.

#### Q6-06 Docling: the hyphen at a line end can arrive as U+0002 or U+FFFE

**Source** `docling:docling/backend/pypdfium2_backend.py` L251-254

```python
# PDFium has no character for a hyphen that ends a line: FPDFText_GetUnicode
# returns STX (U+0002) and FPDFText_GetText returns U+FFFE. The glyph on the page
# is the hyphen, so the text shows it, as the docling-parse backend does.
_LINE_FINAL_HYPHEN_TEXT = {0x02: "-", 0xFFFE: "-"}
```

- Does **[code]**: both code points are turned into "-" (also in
  `docling:docling/utils/text_normalization.py` L54-63). The other backend turns U+0000, which stands for a
  glyph without mapping, into U+FFFD so that the loss is counted
  (`docling:docling/backend/docling_parse_backend.py` L175-179).
- For us: normalise U+0002 and U+FFFE at a line end to "-" before the hyphen rule runs, and count U+0000 as
  a missing glyph. Which of our extractors emit them is not checked here. Grade A. Status NEW.

#### Q6-07 Docling: text drawn without ink is kept apart

**Source** `docling:docling/models/base_ocr_model.py` L111-114

```python
# PDF 32000 text rendering modes that paint no ink
_INVISIBLE_RENDERING_MODES = frozenset(
    {PdfCellRenderingMode.INVISIBLE, PdfCellRenderingMode.ONLY_CLIPPING}
)
```

- Does **[code]**: cells in rendering mode 3 or 7 are split from the visible cells (L121-144); the quality
  test of Q6-04 looks at visible text only
  (`docling:docling/models/stages/page_preprocessing/page_preprocessing_model.py` L131-135).
- For us: such text is the OCR layer of a scan. With an extractor that reports the render mode, tag it as
  layer "invisible" (Q2-04) and trust it less. Grade B. Status NEW.

#### Q6-08 Marker: is this page in a non-Latin script?

**Source** `marker:marker/builders/line.py` L99-105

```python
            if cp > 0x024F and not (0x0370 <= cp <= 0x03FF):
                non_latin += 1
                if (0x3040 <= cp <= 0x9FFF) or (0xAC00 <= cp <= 0xD7AF):
                    cjk += 1
    if cjk >= 8:
        return True
    return alpha >= 10 and (non_latin / alpha) >= min_ratio
```

- Does **[code]**: letters above U+024F count as non-Latin, Greek excepted. Eight or more Chinese, Japanese
  or Korean letters, or 10 % non-Latin among at least 10 letters, make the page non-Latin (L85-105).
- For us: a page switch for the rules that depend on the script: joining without spaces (Q4-04), Chinese
  heading words (G5-08), skipping the English token tests (Q6-02). Grade A. Status NEW.

#### Q6-09 Docling: normalise characters selectively, never with NFKC over the whole text

**Source** `docling:docling/utils/text_normalization.py` L66-75

```python
def normalize_arabic_presentation_forms(text: str) -> str:
    """Fold Arabic presentation forms back to canonical Arabic letters.

    NFKC is applied per matched run rather than to the whole string, so it can
    never rewrite other scripts: a global NFKC would also fold superscripts,
    subscripts and full-width forms (e.g. "x²" -> "x2").
    """
    return _ARABIC_PRESENTATION_RE.sub(
        lambda m: unicodedata.normalize("NFKC", m.group(0)), text
    )
```

- Does **[code]**: the normalisation of extracted text replaces a few typographic characters, expands the
  ligatures U+FB00-FB06 and closes the space a parser leaves after them ("ﬁ eld" becomes "field"), and folds
  Arabic presentation forms run by run (L12-51, L78-99).
- For us: expand ligatures and close their gap; do not run NFKC over whole lines, it turns "x²" into "x2"
  and changes full-width forms that Chinese text uses. Grade A. Status PARTLY **[inferred: our normalisation
  is not described in the task]**.

### 6.5 Provenance — question 7

#### Q7-01 Docling-core: what is stored per item

**Source** `docling-core:docling_core/types/doc/common/reference.py` L332-334

```python
    page_no: Annotated[int, Field(description="Page number")]
    bbox: Annotated[BoundingBox, Field(description="Bounding box")]
    charspan: CharSpan
```

**Source** `docling-core:docling_core/types/doc/base.py` L71-76

```python
    l: float  # left
    t: float  # top
    r: float  # right
    b: float  # bottom

    coord_origin: CoordOrigin = CoordOrigin.TOPLEFT
```

- Does **[code]**: an item has `prov`, a list of such entries (`docling-core:docling_core/types/doc/items/node.py`
  L123). `charspan` is a pair of character positions, counted from 0
  (`docling-core:docling_core/types/doc/common/scalars.py` L10). A box names its origin: top-left or
  bottom-left (`base.py` L31-35); the PDF pipeline stores bottom-left boxes
  (`docling:docling/models/stages/reading_order/readingorder_model.py` L951-955). The size of every page is
  in `pages[page_no].size` (`reference.py` L337-344; `docling-core:docling_core/types/doc/document.py` L245),
  so a box can be converted (`to_top_left_origin(page_height)`, `base.py` L259-274). Each node also has
  `self_ref` (a JSON pointer such as `#/texts/12`), `parent`, `children` and `content_layer` (`node.py`
  L25-29). Tables and pictures refer to their `captions`, `references` and `footnotes` (`node.py` L209-211).
  The document names its source:
  mimetype, binary hash, file name, uri (`docling-core:docling_core/types/doc/common/origin.py` L12-25). The
  JSON export can round coordinates (`coord_precision`, `document.py` L4061-4077).
- For us: rectangles per block are in 1.1.0. Compare three details: the origin of the coordinates and the
  page size written into the index, the character span per rectangle (Q4-05), and a hash of the source file.
  Grade A. Status ALREADY THERE for rectangles, PARTLY for the details.

#### Q7-02 Docling-core: what is stored per chunk

**Source** `docling-core:docling_core/transforms/chunker/doc_chunk.py` L38-46

```python
    doc_items: list[DocItem] = Field(
        alias=_KEY_DOC_ITEMS,
        min_length=1,
    )
    headings: list[str] | None = Field(
        default=None,
        alias=_KEY_HEADINGS,
        min_length=1,
    )
```

- Does **[code]**: a chunk is `text` plus `meta` with `schema_name`, `version`, `doc_items` (the complete
  items with their provenance, at least one), `headings` (the heading path from the top), `captions`
  (deprecated) and `origin` (L27-56). For embedding, the headings are put in front of the text and
  `doc_items` and `origin` are left out (L58-69;
  `docling-core:docling_core/transforms/chunker/base.py` L82-106).
- For us: per chunk the heading path and the ids of its blocks; pages and rectangles follow from the blocks.
  Grade A. Status PARTLY.

#### Q7-03 Docling-core: how chunks are built

**Source** `docling-core:docling_core/transforms/chunker/hybrid_chunker.py` L717-720

```python
        res = [x for c in res for x in self._split_by_doc_items(c, doc_serializer=my_doc_ser)]
        res = [x for c in res for x in self._split_using_plain_text(c, doc_serializer=my_doc_ser)]
        if self.merge_peers:
            res = self._merge_chunks_with_matching_metadata(res)
```

- Does **[code]**: the hierarchical chunker makes one chunk per item under the current heading path; a
  heading of level L removes the stored headings of level L and deeper
  (`docling-core:docling_core/transforms/chunker/hierarchical_chunker.py` L250-319). Tables become
  "row, column = value" sentences (L146-156). The hybrid chunker then splits a chunk at item borders to fit
  a token limit (`hybrid_chunker.py` L187-273), splits a single item that is still too long by text, or a
  table by rows with the header repeated (L368-423), and merges neighbours with the same heading path while
  they fit (L426-503).
- For us: counting tokens needs a tokenizer library (grade B); the scheme works with a word or character
  budget (grade A). Status PARTLY.

#### Q7-04 Docling-core: page breaks in Markdown carry no page number

**Source** `docling-core:docling_core/transforms/serializer/common.py` L983-984

```python
    def _create_page_break(self, node: _PageBreakNode) -> str:
        return f"#_#_DOCLING_DOC_PAGE_BREAK_{node.prev_page}_{node.next_page}_#_#"
```

**Source** `docling-core:docling_core/transforms/serializer/markdown.py` L1466-1469

```python
        if self.requires_page_break():
            page_sep = self.params.page_break_placeholder or ""
            for full_match, _, _ in self._get_page_breaks(text=text_res):
                text_res = text_res.replace(full_match, page_sep)
```

- Does **[code]**: while the document is serialised, a marker with the previous and next page number is put
  where the first page of an item is higher than before (`common.py` L215-228). At the end every marker is
  replaced by one fixed string, `page_break_placeholder` (unset by default, `markdown.py` L263). The page
  numbers are dropped. From Markdown alone a reader cannot get back to a page; the JSON and the chunks can.
  Neither the Markdown nor the HTML serializer writes an anchor or id per item (a search for `anchor` and
  `id=` in `serializer/markdown.py` and `serializer/html.py` finds none).
- For us: if Markdown is exported, write the page number into the marker. Grade A. Status NEW.

#### Q7-05 Marker: page markers and block ids in the outputs

**Source** `marker:marker/renderers/markdown.py` L84-89

```python
        if self.paginate_output and is_page:
            page_id = el["data-page-id"]
            pagination_item = (
                "\n\n" + "{" + str(page_id) + "}" + self.page_separator + "\n\n"
            )
            return pagination_item + text
```

- Does **[code]**: with `paginate_output` every page starts with `{page}` and 48 dashes (L280-282;
  `marker:marker/renderers/html.py` L39-42, L116-120). The JSON and chunk outputs give per block an id
  `/page/N/Type/M` (`marker:marker/schema/blocks/base.py` L47-55), type, HTML, polygon, box, page and the
  heading path, plus the box of every page (`marker:marker/renderers/chunk.py` L11-19, L103-106;
  `marker:marker/renderers/json.py` L12-20). HTML can carry `data-block-id` (`html.py` L51-80). A span keeps
  its first and last character position in the PDF text stream (`marker:marker/schema/text/span.py` L36-37).
- For us: page markers with numbers and block ids as anchors in exported Markdown or HTML are cheap and make
  every sentence traceable without the index. Grade A. Status PARTLY.

### 6.6 Debug and visual tooling — question 8

#### Q8-01 Marker: three debug outputs

**Source** `marker:marker/processors/debug.py` L138-146

```python
        self.render_on_image(
            layout_bboxes,
            png_image,
            labels=layout_labels,
            color="red",
            label_font_size=24,
        )

        order_labels = [str(i) for i in range(len(layout_bboxes))]
```

- Does **[code]**: three switches, all off by default (L28-39); the folder is `debug_data/<file name>`
  (L24-27, L43-44). (a) `pdf_page_N.png`: the rendered page; every text line gets a blue box of 1 pixel and
  its id as a label (L62-90); every block gets a red box with its type as a label and, in green, its index
  in the reading order (L126-156). (b) `layout_page_N.png`: a white canvas of the same size; the text of
  every line is drawn in black at the position of the line, without boxes, then the same red and green marks
  (L92-124). (c) `blocks.json`: all pages with all blocks, without images (L158-174). Labels get a white
  background (L203-221). It uses PIL and a font that is downloaded (`marker:marker/settings.py` L45-49;
  `marker:marker/util.py` L154-181).
- For us: output (b) needs no page image. It can be written as SVG with the standard library (rectangles and
  text elements), one file per page. Suggested layers: lines; blocks coloured by class with the class name;
  the reading-order index; arrows (Q8-02); furniture and figure text in grey; gutters and bands; the
  rectangles of merged paragraphs in one colour; the page quality score (Q6-05). Grade A as SVG, B on top of
  a page image. Status NEW.

#### Q8-02 Docling-core: arrows along the reading order

**Source** `docling-core:docling_core/transforms/visualizer/reading_order_visualizer.py` L181-190

```python
                    # Continue existing reading order path
                    x0, y0, _ = state
                    # Use different color for picture-internal paths
                    arrow_color = "blue" if picture_ref is not None else "red"
                    draw = self._draw_arrow(
                        draw=draw,
                        arrow_coords=(x0, y0, x1, y1),
                        line_width=2,
                        color=arrow_color,
                    )
```

- Does **[code]**: on each page a red arrow goes from the centre of every item to the centre of the next
  item in document order, blue inside pictures; the path starts again on each page; numbered circles at the
  path starts are optional (L140-143, L193-221). The layout view fills every box with the colour of its
  label and writes the label on a white patch
  (`docling-core:docling_core/transforms/visualizer/layout_visualizer.py` L92-139; colours in
  `docling-core:docling_core/types/doc/labels.py` L51-87).
- For us: arrows show a wrong column jump at a glance; easy in SVG. Grade A. Status NEW.

#### Q8-03 Docling: one overlay per stage

**Source** `docling:docling/models/base_ocr_model.py` L778-782

```python
        r"""
        - OCR input rects: Yellow panes
        - OCR detected text: Magenta bboxes
        - PDF text: Gray bboxes
        """
```

- Does **[code]**: debug switches per stage (`docling:docling/datamodel/settings.py` L56-66). Cells: text in
  red, vector shapes in blue, bitmaps in green, file `cells_page_NNNNN.png`
  (`docling:docling/models/stages/page_preprocessing/page_preprocessing_model.py` L138-190). Layout: two
  views side by side, ordinary blocks left, forms and pictures right
  (`docling:docling/utils/visualization.py` L94-141).
- For us: one overlay per stage (extraction, furniture, order, classes) shows which stage went wrong.
  Grade A as SVG. Status NEW.

---

## 7. All lessons at a glance (question 9)

"Useful for": 2COL = two-column papers with a full-width abstract and floats; CN = Chinese journal templates;
APP = long appendices; ALL = any paper.

| id | lesson | grade | status vs 1.1.0 | useful for |
| --- | --- | --- | --- | --- |
| G1-01 | page headers first, footers last | A | ALREADY THERE | ALL |
| G1-02 | geometry tests; an overlap tolerance is needed | A | NEW | 2COL |
| G1-03 | thresholds 0.15 / 0.8 / 0.0025 / 0.01 | A | NEW | 2COL |
| G1-04 | same-row pairs read left to right | A (B without stream order) | PARTLY | 2COL |
| G1-05 | "directly above" edges | A | NEW | 2COL |
| G1-06 | nothing may lie between | A | NEW | 2COL |
| G1-07 | consecutive boxes that overlap a little | A | NEW | 2COL |
| G1-08 | horizontal dilation, cap 0.15 page width | A | NEW | 2COL |
| G1-09 | order of start blocks, bands | A | NEW | 2COL |
| G1-10 | walk that climbs to unvisited blocks above | A | NEW | 2COL |
| G1-11 | PDF rules as separators | B (A with our own gutter) | NEW | 2COL |
| G1-12 | caption matched to nearest float, fair matching | A | PARTLY | 2COL |
| G1-13 | notes after a table belong to it | A | PARTLY | ALL |
| G1-14 | marker's order is a model; stream order as second opinion | C / A | REFERENCE | ALL |
| G2-01 | fragments of a row merged and tagged math | A | NEW | ALL |
| G2-02 | same row (0.5 height) and same run (gap 1 height) | A | NEW | ALL |
| G2-03 | gap limits 2.5 and 0.65 line heights | A | NEW | ALL |
| G2-04 | super- and subscripts by size 0.85 and shift | B (A on line boxes) | NEW | ALL |
| G2-05 | math flag by Unicode ranges and font names | A / B | NEW | ALL |
| G2-06 | small block of formula pieces is an equation | A | NEW | ALL |
| G2-07 | too small or empty "table" is text | A | PARTLY | ALL |
| G2-08 | grid score for table candidates | A | NEW | ALL |
| G2-09 | formula text kept apart, placeholder in the flow | A | PARTLY | ALL |
| G2-10 | overlapping line boxes are normal for math | A | NEW | ALL |
| G3-01 | new list item only at a marker line | A | PARTLY | ALL |
| G3-02 | marker's start pattern cuts inside entries | A | REFERENCE | ALL |
| G3-03 | marker inventory including `[n]` | A | PARTLY | ALL |
| G3-04 | marker-only line joined with its text | A | NEW | ALL |
| G3-05 | a number is a marker only in sequence | A | NEW | ALL, APP |
| G3-06 | list continues in next column or page | A | PARTLY | 2COL |
| G3-07 | bibliography is left to the model | C | REFERENCE | ALL |
| G4-01 | figure region from text blocks above a caption | A | NEW | ALL |
| G4-02 | caption pattern with required punctuation | A | ALREADY THERE | ALL |
| G4-03 | caption to picture: overlap 0.25, gap 0.08 | B | PARTLY | ALL |
| G4-04 | caption and note grouped within 0.05 page height | A | PARTLY | ALL |
| G4-05 | blocks 0.8 inside a float are its children | A (given the region) | PARTLY | ALL |
| G4-06 | drawing that is no rule and not text-backed is a chart | B | NEW | ALL |
| G4-07 | tall block of numbers is not text | A | NEW | ALL |
| G4-08 | lines taller than 5 times their width are vertical | A | NEW | ALL |
| G4-09 | docling's orphan text becomes paragraphs too | C (nothing to build) | REFERENCE | ALL |
| G4-10 | text 0.95 inside a table leaves the flow | A | PARTLY | ALL |
| G5-01 | bookmarks, then numbering, then style; cap 6 | A | PARTLY | APP |
| G5-02 | size clusters with 5 % tolerance | A | NEW | ALL, CN |
| G5-03 | style key; only occurring differences make levels | A | NEW | ALL, CN |
| G5-04 | style of a heading: median size, weight vote, caps | A | NEW | ALL |
| G5-05 | weight from the font name | A | PARTLY | ALL |
| G5-06 | bookmark title matching, 0.92 on containment | A | PARTLY | APP |
| G5-07 | bookmark choice: page, 0.8, y distance | A | PARTLY | APP |
| G5-08 | numbering patterns; keywords as data | A | ALREADY THERE | CN, APP |
| G5-09 | marker's k-means levels | B | REFERENCE | - |
| G5-10 | large block near the page top is a heading | A | PARTLY | ALL |
| G5-11 | author block is not a heading | A | NEW | ALL |
| G5-12 | heading path bookkeeping | A | ALREADY THERE | ALL |
| Q2-01 | repeated first and last blocks | A | ALREADY THERE | ALL |
| Q2-02 | positional furniture rule (0.08 / 0.13 / 0.035 / 150) | A | NEW | ALL |
| Q2-03 | line numbers in the margin | A | NEW | ALL |
| Q2-04 | furniture as a layer | A | PARTLY | ALL |
| Q4-01 | marker `has_continuation` | A | ALREADY THERE | 2COL |
| Q4-02 | docling merge by characters, Latin only | A | ALREADY THERE (ours is better) | - |
| Q4-03 | hyphen that belongs to the word | A | PARTLY | ALL |
| Q4-04 | no space between Chinese characters | A | PARTLY | CN |
| Q4-05 | character span per rectangle | A | PARTLY | ALL |
| Q5-01 | footnote mark as superscript | A | PARTLY | ALL |
| Q5-02 | code indentation from character width | A | NEW | ALL |
| Q5-03 | indented block below a paragraph is a quote | A | NEW | ALL |
| Q6-01 | four ratios on page text | A | NEW | ALL |
| Q6-02 | garble score | A | NEW | ALL |
| Q6-03 | hidden text layer of a scan | B | NEW | ALL |
| Q6-04 | broken text layer verdict | A | NEW | ALL, CN |
| Q6-05 | cell score, 10th percentile, grades | A | NEW | ALL |
| Q6-06 | line-end hyphen as U+0002 / U+FFFE | A | NEW | ALL |
| Q6-07 | text without ink | B | NEW | ALL |
| Q6-08 | script of the page | A | NEW | CN |
| Q6-09 | selective normalisation, no global NFKC | A | PARTLY | CN |
| Q7-01 | item provenance | A | ALREADY THERE / PARTLY | ALL |
| Q7-02 | chunk metadata | A | PARTLY | ALL |
| Q7-03 | chunk building | A / B | PARTLY | APP |
| Q7-04 | page breaks without numbers | A | NEW | ALL |
| Q7-05 | page markers and block ids | A | PARTLY | ALL |
| Q8-01 | marker debug outputs | A (SVG) | NEW | ALL |
| Q8-02 | reading-order arrows | A | NEW | ALL |
| Q8-03 | overlay per stage | A | NEW | ALL |

Counts over this table **[measured by script]**: status NEW 43, PARTLY 26, ALREADY THERE 8, REFERENCE 5;
first grade letter A 72, B 7, C 3.

What matters most, by kind of document **[inferred from the lessons above]**:

- Two-column papers with a full-width abstract and floats: G1-05 to G1-10 with the tolerance of G1-02, then
  G1-12 and G1-13 for captions and notes, G4-01 and G4-05 for chart text, G2-06 and G2-08 for formulas next
  to tables.
- Chinese journal templates: G5-02 and G5-03 (levels from size and weight, since capitals do not exist),
  G5-08 (heading words as data), Q4-04 (joining without spaces), Q6-08 (script switch), Q6-09 (no global
  NFKC), G3-04 (label column of the reference list). Avoid Q4-02 and the English token tests of Q6-02.
  Float in the middle of the columns: section 1.2.
- Long appendices: G5-01 (one aligned scale), G5-07 (bookmarks decide), G5-08 (letter-rooted numbers such as
  A.1), G3-05 (sequences that restart at 1), Q7-03 (chunks that keep the heading path).

---

## 8. What is delegated to ML models and cannot be reused

- docling, block detection and labels (text, section header, title, caption, footnote, formula, list item,
  page header, page footer, picture, table, code, form): layout object-detection model. The rule-based code
  only filters by confidence and resolves overlaps (`docling:docling/utils/layout_postprocessor.py`
  L129-147, L482-516).
- docling, table structure: TableFormer (`docling-ibm-models`, only ML code in the clone).
- docling, formula and code to LaTeX or code text: `CodeFormulaV2`
  (`docling:docling/models/stages/code_formula/code_formula_model.py` L48-75).
- docling, OCR engines; picture classification and description.
- marker, block labels including Bibliography, ListGroup, PageHeader, PageFooter, Equation, Caption, Footnote
  (`marker:marker/schema/labels.py` L7-26).
- marker, reading order and the split of lines into blocks: OrderNet
  (`marker:marker/ocr/indra.py` L287, L304) or the layout model's `position`.
- marker, text of equations and inline math: recognition model
  (`marker:marker/processors/equation.py` L169-186); tables that the grid rules reject: OCR of the crop
  (`marker:marker/processors/table.py` L202-265).
- marker, picture boxes: detector on the page image (`marker:marker/ocr/indra.py` L517).
- marker, `BlockRelabelProcessor`: changes a label when the model's confidence is at or below a configured
  value (`marker:marker/processors/block_relabel.py` L62-97); it needs the model's scores.
- marker, optional LLM passes for headings, tables, equations, forms (`marker/processors/llm/`). Joining a
  table that continues on the next page is one of them (`LLMTableMergeProcessor`,
  `marker:marker/converters/pdf.py` L99; the processor file was not read in detail). Neither tool has a rule
  for it; 1.1.0 already has one.
- docling-core, token counting in the hybrid chunker: HuggingFace or OpenAI tokenizers
  (`docling-core:docling_core/transforms/chunker/hybrid_chunker.py` L46-53).

---

## 9. What not to copy as it is

- Marker's heading levels by k-means (G5-09): needs scikit-learn, uses line pitch, and its merge test is
  inverted against its own description. **[code]**
- Docling's merge of paragraphs by regular expression (Q4-02): Latin script only. **[code]**
- Marker's list start pattern for reference lists (G3-02). **[code]**
- Docling's zero-tolerance horizontal overlap (G1-02): one block 2 pt too wide changed the order
  **[measured on the port]**.
- Docling's per-signal renumbering of heading levels (G5-01): bookmark, numbering and style levels are not
  on one scale. **[code]**
- Docling's page-break placeholder (Q7-04): the page number is thrown away. **[code]**
- Marker's page-bounds check before the overlap test: `document_page.polygon.expand(5, 5)`
  (`marker:marker/builders/line.py` L449-460) is meant as "a small margin", but `expand` multiplies by the
  box size (`marker:marker/schema/polygon.py` L97-99), so the margin is five page sizes and the check cannot
  fail on normal coordinates. **[code]**
- Docling's resume offset in the walk: `stack[-1] = (inds, new_offset + 1)` stores an offset relative to the
  slice `inds[offset:]` (`reading_order_rb.py` L1238, L1244). After the first resume earlier children are
  looked at again. The result is the same because visited blocks are skipped; a port should store the
  absolute offset. **[code; effect inferred]**

---

## Appendix A. The port used for the measurements

Run from `.tmp/oss` with `python -` (script on standard input; no file is written). Python 3.11.2.
The script follows `docling:docling/models/postprocessing/reading_order_rb.py`; it is my code, not docling's.

```python
# Standard-library port of docling's rule-based page ordering (reading_order_rb.py, steps of section 1.1).
# Differences: loops instead of an R-tree; no separators; boxes are (l, b, r, t) with bottom-left origin.
import functools, random, time

EPS, PW, PH = 1e-3, 595.0, 842.0
TOL = False  # my addition: horizontal overlap must exceed min(1 % page width, half the narrower box)

class El:
    def __init__(self, cid, name, l, b, r, t):
        self.cid, self.name, self.l, self.b, self.r, self.t = cid, name, l, b, r, t
    def ov_h(self, o):
        if TOL:
            return min(self.r, o.r) - max(self.l, o.l) > min(0.01 * PW, 0.5 * min(self.r - self.l, o.r - o.l))
        return not (self.r <= o.l or o.r <= self.l)
    def ov_v(self, o): return not (self.t <= o.b or o.t <= self.b)
    def above(self, o): return (self.b + EPS) > o.t
    def left_of(self, o): return (self.r + EPS) < o.l
    def v_iou(self, o):
        if not self.ov_v(o): return 0.0
        return (min(self.t, o.t) - max(self.b, o.b)) / (max(self.t, o.t) - min(self.b, o.b))
    def __lt__(self, o): return (self.b > o.b) if self.ov_h(o) else (self.l < o.l)

def l2r_map(E):
    l2r, r2l = {}, {}
    for i, a in enumerate(E):
        for j, c in enumerate(E):
            if a.cid + 1 == c.cid and a.left_of(c) and a.v_iou(c) > 0.8:
                lo, hi = max(a.b, c.b), min(a.t, c.t)
                if not any(k not in (i, j) and a.r < w.r and w.l < c.l and lo < w.t and w.b < hi
                           for k, w in enumerate(E)):
                    l2r[i] = j; r2l[j] = i
    return l2r, r2l

def interrupted(E, i, j):
    a, c = E[i], E[j]
    return any(k not in (i, j) and (a.ov_h(w) or c.ov_h(w)) and a.above(w) and w.above(c)
               for k, w in enumerate(E))

def ud_maps(E, l2r, r2l):
    up = {i: [] for i in range(len(E))}; dn = {i: [] for i in range(len(E))}
    for j, c in enumerate(E):
        if j in r2l:
            p = r2l[j]
            if j not in dn[p]: dn[p].append(j)
            if p not in up[j]: up[j].append(p)
        for i, a in enumerate(E):
            if i == j or not (a.above(c) and a.ov_h(c)) or interrupted(E, i, j): continue
            k = i
            while k in l2r: k = l2r[k]
            dn[k].append(j); up[j].append(k)
    idx = {e.cid: i for i, e in enumerate(E)}
    for i, u in enumerate(E):  # consecutive boxes that overlap a little (G1-07)
        j = idx.get(u.cid + 1)
        if j is None: continue
        lo = E[j]
        if (abs(u.l - lo.l) < PW * 0.01 and u.b < lo.t <= u.b + PH * 0.0025
                and u.t > lo.t and u.b > lo.b and j not in dn[i]):
            dn[i].append(j); up[j].append(i)
    return up, dn

def dilate(E, up, dn):  # G1-08
    th, D = 0.15 * PW, [El(e.cid, e.name, e.l, e.b, e.r, e.t) for e in E]
    for i, e in enumerate(E):
        x0, x1, skip, cands = e.l, e.r, False, []
        if up[i]: cands.append((up[i][0], dn.get(up[i][0]) == [i] and up.get(i) == [up[i][0]]))
        if dn[i]: cands.append((dn[i][0], dn.get(i) == [dn[i][0]] and up.get(dn[i][0]) == [i]))
        for nb, one2one in cands:
            if not one2one: continue
            a0, a1 = min(x0, E[nb].l), max(x1, E[nb].r)
            if (x0 - a0) > th or (a1 - x1) > th:
                skip = True; break
            x0, x1 = a0, a1
        if skip: continue
        box = El(-1, "", x0, e.b, x1, e.t)
        if not any(k != i and w.ov_h(box) and w.ov_v(box) for k, w in enumerate(E)):
            D[i].l, D[i].r = x0, x1
    return D

def separated_above(E, u, lo):
    if u.ov_h(lo) or not u.above(lo): return False
    return any(w is not u and w is not lo and u.above(w) and w.above(lo) and w.ov_h(u) and w.ov_h(lo) for w in E)

def order_page(E, dilation=True):
    n = len(E)
    l2r, r2l = l2r_map(E)
    up, dn = ud_maps(E, l2r, r2l)
    if dilation:
        up, dn = ud_maps(dilate(E, up, dn), l2r, r2l)
    def cmp(a, c):
        if separated_above(E, a, c): return -1
        if separated_above(E, c, a): return 1
        return -1 if a < c else 1
    pos = {id(e): i for i, e in enumerate(E)}
    heads = [pos[id(e)] for e in sorted((E[i] for i in range(n) if not up[i]), key=functools.cmp_to_key(cmp))]
    for m in (up, dn):
        for k in m: m[k] = [pos[id(e)] for e in sorted(E[i] for i in m[k])]
    order, seen = [], [False] * n
    def climb(j):  # G1-10: topmost unvisited block above j
        k, walked = j, {j}
        while True:
            for i in up[k]:
                if not seen[i] and i not in walked:
                    k = i; walked.add(i); break
            else:
                return k
    for h in heads:
        if seen[h]: continue
        order.append(h); seen[h] = True
        stack = [(dn[h], 0)]
        while stack:
            inds, off = stack[-1]
            found = False
            for new_off, i in enumerate(inds[off:]):
                k = climb(i)
                if not seen[k]:
                    order.append(k); seen[k] = True
                    stack[-1] = (inds, new_off + 1)
                    stack.append((dn[k], 0))
                    found = True
                    break
            if not found: stack.pop()
    return [E[i].name for i in order]

def mk(spec): return [El(cid, *s) for cid, s in enumerate(spec)]

T = ("T", 50, 760, 545, 790)
cases = {
 "A two columns, full-width float F + caption C in the middle":
   [T, ("L1",50,640,287,750), ("L2",50,520,287,630), ("L3",50,220,287,345), ("L4",50,100,287,210),
    ("R1",308,640,545,750), ("R2",308,520,545,630), ("R3",308,220,545,345), ("R4",308,100,545,210),
    ("F",50,380,545,510), ("C",50,355,545,372)],
 "B three columns, full-width note below":
   [T, ("A1",50,430,205,750), ("A2",50,100,205,420), ("B1",220,430,375,750), ("B2",220,100,375,420),
    ("C1",390,430,545,750), ("C2",390,100,545,420), ("N",50,60,545,90)],
 "C three columns, float over columns 1-2":
   [T, ("F2",50,600,375,750), ("A1",50,100,205,590), ("B1",220,100,375,590),
    ("C1",390,430,545,750), ("C2",390,100,545,420)],
 "D one column, right sidebar, full-width block below":
   [T, ("M1",50,500,400,750), ("M2",50,300,400,490), ("S",420,300,545,750), ("M3",50,100,545,290)],
 "E short heading H, centred formula Q, paragraph P, right column R":
   [T, ("H",50,700,130,715), ("Q",135,660,215,690), ("P",50,500,287,650), ("R",308,500,545,715)],
 "G same-row pair, consecutive in the stream":
   [("A1",50,600,287,640), ("A2",308,600,545,640), ("F1",50,540,287,590), ("F2",308,540,545,590)],
 "G' same-row pair, not consecutive in the stream":
   [("A1",50,600,287,640), ("F1",50,540,287,590), ("A2",308,600,545,640), ("F2",308,540,545,590)],
 "H left block L2 reaches 2 pt into the right column":
   [T, ("L1",50,640,287,750), ("L2",50,520,310,630), ("L3",50,400,287,510),
    ("R1",308,640,545,750), ("R2",308,400,545,630)],
}
for name, spec in cases.items():
    out = []
    for dil in (True, False):
        for tol in (False, True):
            TOL = tol
            out.append(" ".join(order_page(mk(spec), dil)))
    print(name)
    print("  docling rules        :", out[0])
    if out[1] != out[0]: print("  + overlap tolerance  :", out[1])
    if out[2] != out[0]: print("  without dilation     :", out[2])
TOL = False

def line_page(shuffle, shrink):  # 2 columns x 30 lines, box height 12, pitch 11: boxes overlap by 1 pt
    spec = [T]
    for c, x0 in enumerate((50, 308)):
        for k in range(30):
            t = 750 - k * 11; b = t - 12
            if shrink: b, t = b + 2.4, t - 2.4
            spec.append(("%s%02d" % ("LR"[c], k), x0, b, x0 + 237, t))
    want = [s[0] for s in spec]
    if shuffle:
        rest = spec[1:]; random.Random(1).shuffle(rest); spec = spec[:1] + rest
    return spec, want
for shuffle, shrink in ((False, False), (True, False), (True, True)):
    spec, want = line_page(shuffle, shrink)
    got = order_page(mk(spec))
    print("lines 2x30, 1 pt overlap, stream %s, shrink %s: %d of %d positions wrong"
          % ("shuffled" if shuffle else "column by column", "20 %" if shrink else "none",
             sum(a != b for a, b in zip(got, want)), len(want)))

def synth(cols, per_col):
    spec, w, h = [T], (495 - 15 * (cols - 1)) / cols, 650.0 / per_col
    for c in range(cols):
        for k in range(per_col):
            top = 750 - k * h
            spec.append(("c%d_%d" % (c, k), 50 + c * (w + 15), top - h + 2, 50 + c * (w + 15) + w, top))
    return spec
for cols, per_col in ((3, 20), (3, 50), (2, 150)):
    E = mk(synth(cols, per_col))
    t0 = time.perf_counter(); out = order_page(E); dt = time.perf_counter() - t0
    print("timing: %d boxes, %.3f s, order correct: %s"
          % (len(E), dt, out == ["T"] + ["c%d_%d" % (c, k) for c in range(cols) for k in range(per_col)]))
```

Output of that run **[measured]**:

```text
A two columns, full-width float F + caption C in the middle
  docling rules        : T L1 L2 R1 R2 F C L3 L4 R3 R4
B three columns, full-width note below
  docling rules        : T A1 A2 B1 B2 C1 C2 N
C three columns, float over columns 1-2
  docling rules        : T F2 A1 B1 C1 C2
D one column, right sidebar, full-width block below
  docling rules        : T M1 M2 S M3
E short heading H, centred formula Q, paragraph P, right column R
  docling rules        : T H Q P R
  without dilation     : T H R Q P
G same-row pair, consecutive in the stream
  docling rules        : A1 A2 F1 F2
G' same-row pair, not consecutive in the stream
  docling rules        : A1 F1 A2 F2
H left block L2 reaches 2 pt into the right column
  docling rules        : T L1 R1 L2 L3 R2
  + overlap tolerance  : T L1 L2 L3 R1 R2
lines 2x30, 1 pt overlap, stream column by column, shrink none: 0 of 61 positions wrong
lines 2x30, 1 pt overlap, stream shuffled, shrink none: 38 of 61 positions wrong
lines 2x30, 1 pt overlap, stream shuffled, shrink 20 %: 0 of 61 positions wrong
timing: 61 boxes, 0.031 s, order correct: True
timing: 151 boxes, 0.378 s, order correct: True
timing: 301 boxes, 3.549 s, order correct: True
```

Limits of this evidence: the pages are synthetic; the port was not compared with docling's own output
(docling was not installed or run); separators (G1-11) are not in the port.

## Appendix B. Check of the excerpts

The script below (run from `.tmp/oss` with `python -`, no file written) reads this report, takes every
`**Source** ... L<a>-<b>` line with the code block after it, and compares the block with lines a to b of the
file in the clone, ignoring only trailing spaces. It also sums the excerpt lines per lesson and counts the
words of the condensed version.

```python
import io, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
text = io.open("notes/S4-docling-marker.md", encoding="utf-8").read()
rep = text.split("\n")
pat = re.compile(r"^\*\*Source\*\* `([\w.-]+):([^`]+)` L(\d+)-(\d+)\s*$")
lesson, per_lesson, n, ok, bad, cache, i = None, {}, 0, 0, 0, {}, 0
while i < len(rep):
    line = rep[i]
    if line.startswith("#### "):
        lesson = line[5:].split(" ")[0]
        per_lesson.setdefault(lesson, 0)
    m = pat.match(line)
    if not m:
        i += 1
        continue
    clone, path, a, b = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
    j = i + 1
    while not rep[j].startswith("```"): j += 1
    k = j + 1
    while not rep[k].startswith("```"): k += 1
    block = [s.rstrip() for s in rep[j + 1:k]]
    key = "src/%s/%s" % (clone, path)
    if key not in cache:
        cache[key] = io.open(key, encoding="utf-8").read().split("\n")
    want = [s.rstrip() for s in cache[key][a - 1:b]]
    n += 1
    per_lesson[lesson] = per_lesson.get(lesson, 0) + len(block)
    if block == want:
        ok += 1
    else:
        bad += 1
        print("MISMATCH %s %s:%s L%d-%d" % (lesson, clone, path, a, b))
    i = k + 1
over = sorted(k for k, v in per_lesson.items() if v > 10)
none = sorted(k for k, v in per_lesson.items() if v == 0)
print("lessons: %d, excerpts: %d, verbatim: %d, mismatching: %d" % (len(per_lesson), n, ok, bad))
print("source files quoted: %d" % len(cache))
print("lessons with more than 10 excerpt lines:", over if over else "none")
print("lessons without an excerpt:", none if none else "none")
print("longest excerpt total in one lesson: %d lines" % max(per_lesson.values()))
cond = re.search(r"(?s)<!-- condensed:start -->(.*?)<!-- condensed:end -->", text).group(1)
print("condensed version: %d words" % len(cond.split()))
```

Result **[measured]**:

```text
lessons: 82, excerpts: 99, verbatim: 99, mismatching: 0
source files quoted: 41
lessons with more than 10 excerpt lines: none
lessons without an excerpt: none
longest excerpt total in one lesson: 10 lines
condensed version: 792 words
```

What this check does not cover: the line numbers that are cited in the running text without an excerpt.
Those were checked by a second script that printed the first and last source line of every such citation,
and by reading that listing.
