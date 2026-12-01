# Review of the deliverables against page images

Review of 2026-11-30 (requirement R10, task T16): check what the Skill delivers against the pages themselves,
not only text against text, cover what the evaluation exercises as far as that can be done on one machine,
and state plainly what could not be checked. Owner of these facts: this file. The changes the review led to
are task T17, version 1.1.0 of the Skill.
A second review on 2026-12-01 (task T18, version 1.2.0) added two independent page judges and a corpus of
mainland Chinese journal papers. Its results are in the three sections that begin with "Second review"; the
sections before them describe the first review and its numbers are those of version 1.1.0.
A third review on 2026-12-01 (task T19, version 1.3.0) had three independent judges read pages of those
Chinese journal papers against the index. Its results are in the last section.
Codes such as R10, T17 and D25 name requirements, tasks and decisions in the working records of the project;
those records and the scratch folder `.tmp/` are not part of the public repository.

## Verdict

Third review, 2026-12-01:

- The second review had measured version 1.2.0 on the Chinese journal papers by program, against facts of
  the publishers. Nobody had read those pages. Three judges who saw only page images and block texts then
  read 61 pages of the 15 papers: 334 findings, 59 of them serious, on 61 of 61 pages. Not one page was
  clean. What the program counts (labels, headings of the bookmarks, captions, reference sections) was
  largely right; what it does not count was not: formulas, Greek letters, raised runs, row groups of tables,
  the entries of the reference list one by one.
- Version 1.3.0 repairs what rules can repair. A second pass of the same judges on the same pages: 65
  findings gone, 246 still there, 20 changed, 3 worse, 11 new (3 made by the changes, 8 missed in
  the first pass). Left: 280, of them 43 serious; 2 clean pages of 61.
- The 3 findings that got worse and the 3 that the changes made were repaired afterwards and are held
  by tests that fail on the state the judges saw. No third pass of the judges has measured that repair.
- Of the 43 serious findings left, 27 are display formulas: fractions, roots and sums arrive as one row
  of symbols, and of 106 display formulas on these pages 14 can be read from their blocks. The rest:
  a table set sideways whose cells wrap, a table across the page cut at the gutter, formulas and sub-captions
  set across both columns, symbols of inline formulas out of place, labels of figures in a font that
  cannot be decoded. None of these is repaired; they are stated as limits in `submission/README.md`.
- As before, no run on DeepSeek Harness exists, and the judges read the index, not notes.

Second review, 2026-12-01:

- The first review looked in the wrong place. The contest statement lists papers that are not in Chinese as
  a special case, so Chinese papers are the normal one, and the corpus of the first review was 21 English
  arXiv papers. On 15 open-access papers of five mainland journals, version 1.1.0 read columns into each
  other on pages with a figure across the page, took body lines for headings (21 with PyMuPDF, 220 with
  `pdftotext`), gave every figure two caption blocks, found the reference list in 9 papers of 15 and sent a
  table turned on its side to OCR. Version 1.2.0 was written against these papers; the table is in the
  section on Chinese journals.
- Two judges who saw only page images and block texts found 113 problems on 33 pages of the first
  review's papers, 21 of them serious. After the changes they found 92, 10 of them serious.
- A check was added for an anchor that exists but points at the wrong block. It raised no false alarm on
  345 anchors a model had written and catches 44% to 80% of anchors moved to a random other block.
- Still open: the cells of a table header can stand in the wrong column, a paragraph full of inline formulas
  arrives in pieces, and the extractors after the first two read Chinese captions badly (21 to 42 of 100).
- As before, no run on DeepSeek Harness exists, so nothing here measures the notes a model writes.

First review, 2026-11-30:

- The review found 19 things that no earlier test had shown. 11 are fixed in version 1.1.0. 8 are not
  fixed and are now stated as limits, the first of them serious: a formula can read wrong in the text layer
  while its "verbatim" quote passes every check.
- What is measured is the part of the Skill that needs no model: reading, ordering and typing the page.
  On an independent corpus of 21 arXiv papers the index finds 338 of 338 figure and table labels and all
  42 pinned captions whole (335 and 37 before). Which extractor the evaluation image holds is not known:
  with `pdftotext` alone it is 337 and 40, with pypdf alone 336 and 21.
- What is not measured is the part that decides most of the score: the notes that DeepSeek writes inside
  DeepSeek Harness under 64 requests and 900 seconds. No such run exists yet (task T6), and no independent
  judge could be started in this session.
- No score follows from this review. What the Skill scores depends on the notes a model writes with it,
  and that was not run.

## What was reviewed, and what each check cannot show

| Layer | Check | Result | Cannot show |
| --- | --- | --- | --- |
| Page to blocks, by eye | Blocks of the index drawn on rendered pages (`tools/page_overlay.py`); nine pages of five papers looked at | 10 of the findings below were seen this way (1, 3, 5, 6, 7, 8, 12, 13, 14, 17); facts read from the pages became 14 tests (`tests/test_page_truth.py`) | The pages not looked at: 9 looked at, of 723 in the 29 papers |
| Page to blocks, independent truth | Expectation files of DeepPaperNote for 21 arXiv papers, same files by SHA-256 (`tools/corpus_check.py`) | Table below | Only titles, labels and caption ends are pinned there; all papers are machine learning |
| Paragraphs | Two counts that need no truth, over 31 files (29 papers, two of them twice): paragraphs that start in lower case, paragraphs that end without a sentence end | 334 to 255 and 519 to 400 | A proxy: text after a display formula starts in lower case by right. Three papers got slightly worse on it |
| Other extractors | The same corpus with each extractor alone | Table below | Which extractor the evaluation image has |
| Scans | Real pages turned into pictures and read back by OCR, compared with their own text layer | Table below | OCR tools other than tesseract; scan quality worse than a clean rendering |
| Protected files | A user password, an owner password only, a password given | Refused with the reason and what to supply; read; read | Other encryption schemes |
| Notes against pages | The 14 claims of an earlier trial run that cite pages 3 and 5 of the Chinese journal paper, read against those two page images | Every part that cites these two pages says what the page says and points to the right place: 12 claims wholly, 2 in the parts that cite these pages (their other parts cite pages not looked at). 1 quote, the formula, is not what the page shows | 14 claims of one run on two pages; the run is of version 1.0.0 and its writer was a stronger model than DeepSeek |
| Whole run | DeepSeek Harness with the evaluation model | Not done | Everything that depends on the model |

Page images looked at:

- the Chinese journal paper (arXiv:2512.18979), pages 1 to 3 and 5
- arXiv:2212.10560, page 6
- arXiv:2404.02905, page 2, before and after the change
- MACE (arXiv:2206.07697), pages 4 and 8
- the Traditional Chinese review (arXiv:2512.24678), page 7

The pictures are scratch files and are not kept.
`python tools/page_overlay.py --pdf paper.pdf --out DIR` draws them again.

## Independent corpus: 21 arXiv papers, 10 to 102 pages

Expected: 21 titles, 338 figure and table labels, 42 captions with their first and last words.
"Before" is version 1.0.0 of the Skill (commit c016083 of the public repository), "after" is version 1.1.0.
To repeat: `python tools/corpus_check.py --expectations DeepPaperNote/evals/expectations --papers DIR --fetch`,
with `--backend` for one extractor alone.

| Extractor | Titles | Labels found | Captions, start | Captions, end | Seconds per paper, median and longest |
| --- | --- | --- | --- | --- | --- |
| PyMuPDF, before | 19 | 335 | 40 | 37 | |
| PyMuPDF, after | 19 | 338 | 42 | 42 | 2.1 and 4.3 |
| pdfminer, after | 19 | 337 | 42 | 42 | 6.6 and 24.9 |
| pdftotext, before | 15 | 335 | 39 | 36 | |
| pdftotext, after | 18 | 337 | 40 | 40 | 2.2 and 5.9 |
| pdfplumber, before | 17 | 333 | 35 | 32 | |
| pdfplumber, after | 17 | 335 | 36 | 39 | 8.3 and 32.4 |
| pypdf, before | 13 | 337 | 32 | 21 | |
| pypdf, after | 15 | 336 | 33 | 21 | 3.2 and 9.1 |

No label was reported that the expectation files do not hold. The two titles that differ under PyMuPDF are
not errors of the index: one paper prints its title in the singular while its record has the plural, and one
has a subtitle on a second line. Under `pdftotext` no title is wrong any more; one is left empty.
Every `prepare` finished far inside the 60 seconds the harness gives one shell command. The machine was
busy with other jobs, so the seconds are a rough guide.

## Scans and protected files

A clean rendering at 150 dpi, read with tesseract 5 (Simplified Chinese and English), against the text layer
of the same pages.

| Paper | Pages | Seconds | Characters like the text layer | Headings found | Other |
| --- | --- | --- | --- | --- | --- |
| Chinese journal paper, first 4 pages | 4 | 23 | 0.89 | 3 of 5 | |
| The same, whole | 12 | 45, then 16 after the prompt to run prepare again | 0.83 | 11 of 15, none invented after the change | 0 of 5 tables typed as tables, 6 of 12 captions, no title |
| MACE, first 4 pages | 4 | 19 | 0.96 | 7 of 7 | |

On this Windows machine every page failed at first: tesseract cannot open a path with Chinese characters.
The evaluation runs on Linux under `/app/work`, where this does not arise; it is fixed all the same.

## Findings

| # | Finding | Seen on | State |
| --- | --- | --- | --- |
| 1 | A caption was cut after a row that ends in small capitals; its other rows were joined to a paragraph of the left column | arXiv:2212.10560 p.6, page image | Fixed |
| 2 | A caption lost its last line, a formula and a word | arXiv:1506.02640 Figure 2, corpus | Fixed |
| 3 | A caption was cut after its bold first sentence, before "(a) ..." | arXiv:2404.02905 p.2, page image | Fixed |
| 4 | A sentence "Fig. 13 (left) plots ..." was taken for the caption and hid the real one | arXiv:2304.02643, corpus | Fixed |
| 5 | Text that wraps around a figure was read row by row together with the caption beside it; two algorithms side by side likewise. Figure 3, Table 2 and Algorithm 2 were lost | arXiv:2404.02905 p.2 and p.6, page image | Fixed |
| 6 | The English abstract was cut at the page break; the dates and funding at the foot of page 1 were typed as text | arXiv:2512.18979 p.1-2, page image | Fixed |
| 7 | A table that runs over a page break was two blocks, the second without its header | arXiv:2512.18979 p.5-6, page image | Fixed |
| 8 | Equation (8) was typed as a table; equations (9) and (11) had no number; the paragraph after equation (10) was three blocks, one a list item | MACE p.4, page image | Fixed |
| 9 | With pdftotext alone the title was a label inside a figure, in three papers | Corpus | Fixed: right or empty, never wrong |
| 10 | Scanned pages: OCR failed under a path with Chinese characters; running headers stayed and one became a heading; OCR noise became headings | Scan of arXiv:2512.18979 | Fixed; what remains is gap 16 |
| 11 | The frontmatter name was not the name of the folder the contest installs the Skill in | Agent Skills specification | Fixed (D25) |
| 12 | A formula reads wrong: the page shows 1 minus the cube root of 2L over N(N-1); the text layer gives "KEv = 1 − 3 N ∗(N −1) 2L". The quote is verbatim, every check passes, and it is not what the page shows | arXiv:2512.18979 p.3, page image | Not fixed. prepare warns, check warns when an anchor is on a formula block |
| 13 | The text layer of one file differs from its page in punctuation: commas that the page does not show, full stops that are missing | arXiv:2512.24678 p.7, page image against the raw text layer | Cannot be found by the program. Stated as a limit |
| 14 | Pieces of formulas stand as short loose paragraphs; a formula inside a paragraph is not marked | arXiv:2512.24678 p.7, page image | Not fixed |
| 15 | A table of symbols without a caption is typed as an equation | MACE p.17 | Not fixed |
| 16 | On scanned pages tables are not typed as tables and a quarter of the headings are missed | Scan of arXiv:2512.18979 | Not fixed: needs OCR output with positions |
| 17 | Labels inside a chart arrive as short paragraphs instead of figure text | arXiv:2404.02905 p.2 after the change, page image | Not fixed, minor |
| 18 | Entries of a reference list are cut in the wrong places | arXiv:2512.18979 p.9 | Not fixed; reference entries are not evidence |
| 19 | With pypdf alone half of the captions are not whole | Corpus | Not fixed; the extractor gives no line widths |

Not looked at, so unknown: pages with three columns, landscape tables, footnotes inside columns, pages with
line numbers or watermarks.

## Changes

All in version 1.1.0, each with a test in `tests/test_review_fixes.py`; decisions D25 to D28.
On version 1.0.0 (commit c016083), 27 of those 31 tests fail, and the 4 that pass are the ones that hold
behaviour that must not move; 7 of the 14 tests of `tests/test_page_truth.py` fail there. On 1.1.0 all 358
tests of the suite pass.

| Change | From finding |
| --- | --- |
| A row speaks with its widest piece for its type size and for "formula or text", and can only veto a break | 1, 8 |
| A word cut by a hyphen goes on in lower case only | 1 |
| A caption keeps its bold first sentence, its lettered parts and a last line that is a formula and a word | 2, 3 |
| A panel mark such as "(left)" or "（a）" is passed over before the verb that shows a sentence | 4 |
| On a one-column page, a band of rows with one gutter that nothing crosses is read side by side | 5 |
| A paragraph in any script goes on when its last row is full and the next block has no indent; "full" is measured against the block as well as the column | 6 |
| Dates, funding and author details at the foot of the first page are a footnote | 6 |
| A line "Key words: ..." after a finished line starts its own block | 6 |
| A table on the next page without a caption and with the same number of columns joins the table before it | 7 |
| A numbered formula is an equation although its indices are digits; its number may be a piece of its own | 8 |
| A block right under an unfinished full row, starting in lower case or with a bracket, is the same paragraph | 8 |
| Title candidates stop at the abstract; with pdftotext the title in `pdfinfo` is used when page 1 shows it | 9 |
| The picture goes to tesseract through stdin; running headers of OCR pages are compared letters only; an OCR line is a heading only when its title reads like words | 10 |
| Frontmatter name `weekly-skill` | 11 |
| prepare says when a paper has formula blocks; check warns for an anchor on a formula block or on a heading | 12 |
| Every block keeps its rectangles on the page; evidence rows carry them as `bbox` | Needed for the overlay |
| A paper that looks like a review (title, abstract, or a long reference list without methods, results or a claimed result) gets the meaning of the card fields for a review, worded as a guess the model may overrule | Survey, `docs/reports/oss-survey.md` |

## Second review: two judges who saw pages and block texts only

Two helper agents, each given rendered pages and the text of the blocks on them, and no code. They wrote
what differs between page and blocks and graded it. The pages: 15 of English papers (judge V1) and 18 of
the Chinese bench papers and MACE (judge V2). Their reports: `docs/reports/page-judges/`.

| Pass | Judge V1, 15 pages | Judge V2, 18 pages | Both |
| --- | --- | --- | --- |
| First, on the scripts of version 1.1.0 | 69 problems: 6 high, 39 medium, 24 low | 44: 15 high, 15 medium, 14 low | 113: 21 high |
| Second, after the changes they led to | 55 left: 3 high, 32 medium, 20 low | 37 left: 7 high, 15 medium, 15 low | 92: 10 high |
| Of the second pass: new or worse | 1 new, 1 worse | 1 new, 2 worse | 5 |

- Two of the five were traced and fixed after the second pass: a paragraph joined to the wrong block across
  a page break, and the last sentence of a caption cut off. The other three were not traced.
- No third pass was run, so the numbers of the second pass are the last measurement by a judge.
- High findings that remain: header cells of a table in the wrong column (Informer, page 8); a paragraph with
  inline formulas in five blocks (3D Gaussian Splatting, page 13); the text layer of the Traditional Chinese
  review lacks most of its punctuation, which no rule can restore and `prepare` now reports; a dagger and a
  subscript in the wrong place (the optics paper, page 3); merged cells (the novelty paper, page 10).

## Second review: mainland Chinese journals

Fifteen open-access papers: CIESC Journal (化工学报) 6, Journal of Beijing University of Chemical Technology
4, Chinese Journal of Engineering 2, Acta Physica Sinica 2, Journal of Computer Research and Development 1.
Ten are typeset with Founder FX, four with SoWise, one is a manuscript made with WPS. `tools/zh_corpus.json`
lists them with what is known about each from a source other than the Skill: the publisher's article page
(title, the Chinese caption of every figure and table, the number of references; the six CIESC papers), the
bookmarks of the PDF (section headings; four papers) and the title in the PDF metadata. Where no such source
exists the tool counts what needs none. `python tools/zh_corpus_check.py --fetch --papers DIR` downloads the
papers and measures; the PDFs are not stored in the repository.

"Before" is the state of the scripts before this review (after the first judge pass), "now" is version 1.2.0.

| Measure | PyMuPDF before | PyMuPDF now | pdftotext before | pdftotext now | pdfplumber now | pdfminer now | pypdf now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Title is the paper's title (8 papers with a source) | 7 | 8 | 0 | 8 | 7 | 8 | 6 |
| Headings of the bookmarks found (69 in 4 papers) | 63 | 68 | 64 | 63 | 68 | 68 | 61 |
| Headings in those papers that the bookmarks do not have | 12 | 1 | 11 | 1 | 1 | 1 | 5 |
| Numbers missing from the heading sequences, all papers | 5 | 0 | 15 | 9 | 28 | 14 | 19 |
| Unnumbered "headings" in numbered papers | 21 | 2 | 220 | 10 | 19 | 10 | 5 |
| Figures found (80 in the 6 CIESC papers) | 79 | 79 | 79 | 79 | 79 | 79 | 64 |
| Tables found (20) | 19 | 20 | 20 | 20 | 19 | 19 | 15 |
| Labels carried by more than one caption block, all papers | 202 | 10 | 201 | 16 | 11 | 11 | 28 |
| Caption reads as the publisher gives it (100) | 99 | 100 | 75 | 98 | 21 | 24 | 42 |
| Reference entries as blocks (243 in the 6 CIESC papers) | 137 | 228 | 41 | 243 | 243 | 243 | 243 |
| Reference section found (15 papers) | 9 | 15 | 6 | 15 | 15 | 15 | 15 |
| Abstract typed as abstract (15) | 11 | 15 | 11 | 15 | 13 | 13 | 4 |
| Paragraphs that end without a sentence end, of all body paragraphs | 201 of 1204 | 130 of 911 | 477 of 1992 | 235 of 1179 | 214 of 1121 | 130 of 897 | 344 of 3099 |
| Pages sent to OCR | 1 | 0 | 0 | 0 | 0 | 0 | 0 |

What these numbers do not show:

- The one figure not found (Figure 9 of 10.11949/0438-1157.20251392) has no caption in the text layer that
  any extractor returns; the publisher counts 10 figures and the pages number them to 11.
- A table printed as running cells of text (page 5 of the review in the Beijing journal) is still read as
  paragraphs.
- "Paragraphs that end without a sentence end" counts by right the paragraphs that end before a display
  formula ("... 其表达式为"); it is a proxy.
- The heading missing with PyMuPDF is a declaration line that the bookmarks list ("作者贡献声明：...").
- Five pages of three of these papers were looked at as pictures (pages 1, 6 and 14 of one, page 1 of
  another, page 9 of a third). No judge has read these papers against their pages.
- The same corpus of English papers was measured again after every change: 338 of 338 labels and 42 of 42
  captions with PyMuPDF, 337, 40 and 41 with `pdftotext`, unchanged.

## Changes of version 1.2.0

Each with a test that fails on the scripts as they were before the change: `tests/test_zh_journals.py` (41
tests, 39 fail before; the other two guard a new rule against a false positive), `tests/test_caption_labels.py`
(86 tests, 52 fail before), `tests/test_anchor_support.py` (7 tests, all fail before). The whole suite: 537 tests.

| Change | Seen on |
| --- | --- |
| The body size is the size that takes the most room on the pages, in the text before the reference list | Acta Physica Sinica: body 8.0 instead of 10.5, so unfinished body rows were "larger than the body" |
| One gutter for the document; a page is two-column when four rows in a run have text on both sides of it | CIESC Journal: seven rows in two columns under a figure read as one column; reference numbers read into the left column |
| Pieces of one line across the gutter are one line | A caption cut where the typeface changes went to three places |
| Founder's heading face counts as bold; in a line with Chinese characters only they decide | Numbered headings glued to their paragraphs or dropped |
| The edges of a column are where most rows start and end | One formula that runs past the column made every row "short" |
| Spaces the extractor reads into decimals and section numbers are closed up; spaces beside Chinese punctuation go | "48. 8 kg", "1. 1 引力场" |
| A reference heading with a colon is a heading; a reference entry starts at a number that hangs beside it | References in the conclusion section; 137 blocks for 243 entries |
| A full stop "." after a Chinese character ends a sentence and counts as punctuation | A false warning on every paper of two journals; whole paragraphs as one sentence |
| A caption in two languages is one block | 202 caption blocks too many |
| A page whose text runs up the page is read in the frame of that text; a figure page is not filled with OCR noise | A table of 30 rows lost and replaced by noise |
| A cover sheet of the publisher's site is left out | Titles of other papers in the index |
| Pieces without a character map are left out; such characters in a few lines do not make the layer "garbled" | One paper fell back to an extractor without fonts |
| The rules that tell a caption from a sentence: whole words in lower case, Chinese words by what follows them; labels by chapter, appendix letter and Roman numeral; continued tables; no space before a Chinese title | "图5 中间体的结构" and "Fig. 4 Influence of ..." were no captions; 4 sentences of 521 caption blocks were captions |
| Text after a row that was not read as text is not joined to the text before it | A sentence the paper does not have |
| With `pdftotext`: Chinese words give a mixed line its size; a line too tall for its letters takes its size from its width; the title the file declares decides between candidates; short cells of a turned page are turned with it | 220 body lines as headings, no title right |
| The warning `anchor_unsupported` and the line `support:` in `check` | A statement without numbers could cite any block |

## Third review: three judges on pages of the Chinese journal papers

What was done. For each of the 15 papers of `tools/zh_corpus.json` four or five pages were taken by a fixed
rule: the first page with text, the page where the reference list starts, two pages between them drawn with a
generator seeded by the paper's name, and the page set sideways where there is one. That gave 61 pages of
199. For each page a judge got the rendered page with the blocks of the index drawn on it and a listing of
those blocks with type, label, section and full text (PyMuPDF text). A judge is a model run as a helper
without access to the code, the tests, the reports or the other judges; it was told that the picture is the
truth and the text layer is not. Each judge wrote a table of findings with page, block, category, what the
page shows, what the program has, severity and a cause name. Reports: `docs/reports/page-judges/Z1.md`,
`Z2.md`, `Z3.md` (first pass, version 1.2.0) and `Z1-round2.md`, `Z2-round2.md`, `Z3-round2.md` (second pass,
after the changes; the same judges, who also looked for anything new).

First pass, version 1.2.0:

| Judge and papers | Pages | Findings | High | Medium | Low | Clean pages |
| --- | --- | --- | --- | --- | --- | --- |
| Z1: five papers of 化工学报 | 21 | 89 | 10 | 44 | 35 | 0 |
| Z2: one paper of 化工学报, four of 北京化工大学学报 | 20 | 139 | 28 | 48 | 63 | 0 |
| Z3: two papers each of 工程科学学报 and 物理学报, one of 计算机研究与发展 | 20 | 106 | 21 | 31 | 54 | 0 |
| All | 61 | 334 | 59 | 123 | 152 | 0 |

Second pass, after the changes:

| Judge | Gone | Still there | Changed | Worse | New (made by the changes, missed before) | Left | High | Medium | Low | Clean pages |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Z1 | 19 | 65 | 5 | 0 | 2 (1, 1) | 72 | 8 | 28 | 36 | 1 |
| Z2 | 25 | 98 | 14 | 2 | 4 (0, 4) | 118 | 21 | 37 | 60 | 0 |
| Z3 | 21 | 83 | 1 | 1 | 5 (2, 3) | 90 | 14 | 25 | 51 | 1 |
| All | 65 | 246 | 20 | 3 | 11 (3, 8) | 280 | 43 | 90 | 147 | 2 |

By category, first pass and what is left after the second (high, medium, low, all):

| Category | High | Medium | Low | All | Left: high | Medium | Low | All |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| a reading order | 4 | 3 | 0 | 7 | 1 | 3 | 0 | 4 |
| b lost or wrongly kept text | 1 | 0 | 16 | 17 | 1 | 0 | 13 | 14 |
| c headings and sections | 3 | 2 | 8 | 13 | 0 | 2 | 8 | 10 |
| d paragraph integrity | 2 | 28 | 0 | 30 | 2 | 24 | 0 | 26 |
| e captions | 0 | 2 | 3 | 5 | 0 | 2 | 3 | 5 |
| f tables | 8 | 5 | 4 | 17 | 5 | 2 | 3 | 10 |
| g formulas | 30 | 29 | 1 | 60 | 27 | 29 | 0 | 56 |
| h text inside figures | 2 | 11 | 7 | 20 | 2 | 10 | 8 | 20 |
| i footnotes and references | 0 | 22 | 10 | 32 | 0 | 6 | 10 | 16 |
| j text fidelity | 9 | 13 | 94 | 116 | 5 | 4 | 93 | 102 |
| k front matter of the first page | 0 | 8 | 9 | 17 | 0 | 8 | 9 | 17 |
| All | 59 | 123 | 152 | 334 | 43 | 90 | 147 | 280 |

What the judges found right on these pages in the first pass, by their counts: the order of the columns on
all two-column pages, 68 of 70 headings with their level, all 52 captions with the right label, and every
value of the 396 table cells that two of the judges compared one by one. What was wrong is around that:
the rows a value belongs to, the entries of a list, the symbols.

Changes of version 1.3.0, each with the finding it came from and a test that fails on version 1.2.0
(`tests/test_zh_page_truth.py`, 42 tests: 40 fail on 1.2.0, 2 hold behaviour that must not change):

| Finding of the judges | Rule now |
| --- | --- |
| 111 of 266 reference entries were one block; the others shared a block or were cut ('Lett. 109 180801 [9] Safronova ...'); one entry held lines of the next page; two short entries were a table | After the heading of the list, a row that starts with '[n]' starts entry n when n takes part in the longest run of such numbers that never falls. The rows between two numbers are one entry, across columns and pages. Second pass: 266 of 266 |
| After the last entry the English title, authors, abstract and keywords were typed as references (北京化工大学学报, 物理学报) | The abstract is known by its label; the title above it, in larger type than the entries, heads a section of its own |
| dσ/dΩ read 'ds/dW', α read 'a', with nothing to show it (font EuclidSymbol) | Letters of Symbol-family fonts are read by the Symbol encoding. The two forms of phi are written as the page shows them (checked on four crops) |
| 'cm -1', 'OH -', 'm/s 2': units and charges without their raised part (化工学报, 10 pages of one judge) | A small run 0.33 of the type size or more above the baseline is marked '^', also where the file does not flag it and where it opens the next piece of its row |
| Braces and brackets over several rows read 'ì ï í ï î'; the bars of a norm read as nothing | The top piece is written as the bracket; the other pieces stay on their rows while the page is laid out and leave the finished text |
| Labels of charts in a font named after a character map read "'&&%" and became formula blocks | Such a font is known by its name and by a tenth of its characters being unreadable; all fonts named this way are then left out for the whole paper and counted |
| Text writes '31. 6%', tables write '31.6': nothing was closed up, and a line starting '10. 3%' became item 10 of a list (8 of 8 such lines) | Lines that hold Chinese are counted on their own; a number at the start of a line inside a sentence is no list item |
| Bold heading '2.3 硫化锌(ZnS)' was a list item; 2.1 and 2.2 had run into their paragraphs | A bold numbered row that ends with a bracket is a heading; the number of a bold sub-section row may run ahead of the last one seen |
| '1.3.1 物质传输模型' and the sentence after it were one heading; 1.3.2 and 1.3.3 stood inside paragraphs | The reader keeps where a gap of one character stands in a row; the row is cut there when what stands before it is the number and title of a sub-section |
| A sub-section heading on the last row of a page ran into the paragraph before it; a body line beside a large sign, and a row of a formula, were headings | The last row of a column is a heading when it reads as the number and title of a sub-section; larger type counts when the widest piece of the row is set in it; a numbered row whose title has no word is no heading |
| 'A组分' beside four rows stood alone between its second and third row, 'B组分' on its middle row: rows read under the wrong group (7 of 10 tables of one judge) | A label centred over its row group goes to the first row of the group, when the table is known to be laid out this way (seen again on crops of two pages) |
| The running header of one journal and its page numbers stood as paragraphs on every inner page | A header below the margin band is removed when it stands at one height on three tenths of the pages; a page number is removed beside such a header, or when half of the pages have one at one height |
| 'CSTR: ...' stood in the middle of a sentence that runs from the left column into the right one | A row with a piece on each side of the gutter, right under the full-width text and well above both columns, is the last row of that text |

Measured by program, version 1.2.0 to 1.3.0 (PyMuPDF): entries that are one whole block in the 20 numbered
reference lists of the review papers, 493 of 801 to 801 of 801; on the six papers whose publisher states the
number of references, 228 of 243 to 243 of 243; headings of the bookmarks 68 of 69 both; headings the
bookmarks do not have 1 to 0; headings without a number in numbered papers 2 to 0; six English titles now
head the section of the English abstract; paragraphs that end open 130 of 911 to 127 of 909. The corpus of
21 English papers gives the same numbers as before with all five extractors, and the paragraph counts of the
31 review files moved by one (`docs/reports/zh-corpus-pymupdf.json`, `zh-corpus-pdftotext.json`).

What the second pass showed the changes had made worse, and what was done:

| Second pass | Repair |
| --- | --- |
| Cell bars inside Eq. (20) of one paper: with the bracket pieces gone, the rows of the formula looked like a table | The text of a formula that was first laid out as a table is its running text; bracket pieces stay on their rows during layout |
| 'Δ^2' where the page has Δ to the power 1/2: the lower half of the small fraction was marked as raised | Raised means 0.33 of the type size above the baseline or more; the lower half of such a fraction stands 0.25 to 0.3 above it (measured over the 15 papers) |
| Three paragraphs '9' on a page whose chart has three labels in an undecodable font | Fonts of one drawing are judged over the whole paper |
| Formulas (6) and (7) and the sentence between them became a table, formula (8) three blocks | As for Eq. (20): the pieces of tall brackets keep the rows of a formula recognisable |
| Keywords and the DOI line became one paragraph | 'DOI:', 'CSTR:', '中图分类号:' and the editor's line start a line of their own |

These five repairs, and the row of one more first page where the keywords end before the gutter, are held
by seven tests that fail on the state the judges saw in the second pass. They were checked on the pages
by program and by reading the blocks; the judges did not read a third time.

Still open after the third review, by what it costs a writer of notes:

- Display formulas. Fractions, roots, sums, limits and tall brackets arrive as a row of symbols in the
  order of the printed rows; a formula with a fraction cannot be restated from its block. On pages with
  many formulas the sentences between them can end up inside formula blocks or in blocks typed as table.
  27 of the 43 serious findings left. No rule here repairs this; a model that reads formulas from page
  images would.
- Symbols inside sentences. Indices and symbols of inline formulas can stand a few characters from their
  place, so that a definition reads as that of the neighbouring symbol.
- Tables. A table set sideways whose cells wrap over several lines: the wrapped lines are rows of their
  own. A table set across both columns of a two-column page can be cut at the gutter, the right half
  without its row names. A group label on the middle row of a table whose groups all have an odd number
  of rows and whose cells are not numbers stays where it is.
- Items set across both columns (a formula, a row of sub-captions) are cut at the gutter.
- Text inside figures: labels in fonts without a character map are lost; ticks and legends of vector
  charts can be typed as table or paragraph.
- First pages: several footnotes are one block; an affiliation can be cut from its post code; the name of
  the journal from the page header stays as a first paragraph.
- Subscripts are plain characters; a word broken at a line end can keep a blank or lose its hyphen.

Limits of this review:

- The judges are models. Each saw 20 or 21 pages; both passes of a set were read by the same judge, so the
  second pass is not an independent check of the first.
- 61 of 199 pages were read, with PyMuPDF text only. The other extractors were measured by program only.
- The changes were written against these 61 pages. How version 1.3.0 does on the other pages of these
  papers and on other journals was not read by anybody.
- The judges read the index. Whether notes written from it are right was not judged, and no run on
  DeepSeek Harness exists.
