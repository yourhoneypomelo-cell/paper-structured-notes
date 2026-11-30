# Review of the deliverables against page images

Review of 2026-11-30 (requirement R10, task T16): check what the Skill delivers against the pages themselves,
not only text against text, cover what the evaluation exercises as far as that can be done on one machine,
and state plainly what could not be checked. Owner of these facts: this file. The changes the review led to
are task T17, version 1.1.0 of the Skill.
Codes such as R10, T17 and D25 name requirements, tasks and decisions in the working records of the project;
those records and the scratch folder `.tmp/` are not part of the public repository.

## Verdict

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
