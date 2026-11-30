# Open-source projects for this kind of work: what was read and what was taken

Survey of 2026-11-30 (requirement R9, task T15): which mature, actively maintained
open-source projects turn papers into notes, ground statements in sources or parse scientific PDFs; what
their source shows; and whether the Skill needed another iteration. Owner of these facts: this file and its
data file `docs/reports/oss-survey.json`. Check: `python tools/check_survey.py`.
Codes such as R9, T17 and D25 name requirements, tasks and decisions in the working records of the project;
those records and the scratch folder `.tmp/` are not part of the public repository.

## Verdict

- Another iteration was needed, and it is done (task T17). The survey gave 27 lessons with a place in the
  source: 10 adopted, 8 already in the Skill, 4 not adopted, 5 left for later.
- The most useful find was not an algorithm but a ground truth: DeepPaperNote keeps expectation files for a
  corpus of real papers. On its 21 arXiv papers the index found 335 of 338 figure and table labels before this
  iteration and 338 of 338 after it; complete captions went from 37 to 42 of 42. Detail:
  `docs/reports/multimodal-review.md`.
- One finding concerns loading, not quality: the Agent Skills specification asks the frontmatter name to be
  the folder name, and the contest installs the Skill in `/skills/weekly-skill`. The name is now `weekly-skill`
  (decision D25).
- In the two paper-to-notes projects read at source level I found no program that copies the quote or
  compares the numbers of a note with the source. DeepPaperNote checks that the section or page a plan
  cites exists, and that a results section holds numbers at all (`lint_note.py`, `has_number_token`).
  dailypaper-skills leaves grounding to the prompt. The two skimmed collections were not searched for this.
- The parsers that read layout best (docling, marker, MinerU) do it with layout models. A Skill is at most
  50 text files and 2 MB, so they cannot be bundled, and whether the evaluation sandbox could fetch them
  inside a 900-second run is not known. Their rule-based parts were read for ideas instead.
- No code was copied (decision D28). Of the projects read, PDFMathTranslate is AGPL and MinerU adds terms
  to Apache 2.0; pymupdf4llm and Zotero AI Butler, which were only measured, are AGPL too.

## How it was done, and its limits

| Step | What | Known by |
| --- | --- | --- |
| Search | 20 keyword searches on GitHub limited to recent pushes, plus a list of known projects | Scratch scripts, not kept |
| Maintenance | Stars, licence, last push, commits on the default branch since 2026-09-01 (counted up to 300), latest release, for 49 projects | Measured on 2026-11-30 through the GitHub API |
| Reading | Shallow clones of 24 repositories; 11 read at source level, 3 skimmed (headings and descriptions), the rest measured only | Commits in the data file |
| Lessons | Each with file, line and a phrase of the source | `python tools/check_survey.py` finds every phrase in its cited line |

Limits, stated plainly:

- "Read at source level" means the files named in the lessons, not whole repositories. DeepPaperNote was read
  most widely: its skill file, type profiles, rubric, evaluator prompt, expectation files and text extraction.
  Of docling, MinerU, langextract, paper-qa, olmOCR and pdf-inspector one to three files each were read.
- Cloned and not opened: pymupdf4llm, liteparse, the GROBID guidelines, OmniDocBench, instructor, ragas,
  Zotero AI Butler, pdfplumber, docling-core. They are in the table as measured only.
- Six helper agents were to read the sources in parallel. They could not be started in this session, so
  one session read less than planned.
- Contest entries of other participants were left out on purpose (decision D6).

## Projects

Depth: read = files opened and cited below; skimmed = headings and descriptions; measured = repository facts only.

### Paper to notes

| Project | Depth | Stars | Licence | Last push | Commits in 90 days | Latest release | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 917Dhj/DeepPaperNote | read | 1464 | MIT | 2026-11-28 | 244 | v3.0.0 (2026-11-09) | One paper into one Obsidian note; scripts, paper-type profiles, lint gates and a regression corpus with expectation files. The closest project to this Skill |
| huangkiki/dailypaper-skills | read | 1384 | Apache-2.0 | 2026-11-02 | 17 | none | Agent skills for reading papers into notes; a prompt-led workflow with helper scripts for Zotero and images |
| K-Dense-AI/scientific-agent-skills | skimmed | 58988 | MIT | 2026-11-23 | 63 | v2.72.0 (2026-10-01) | Large skill collection for science; its literature-review and critical-thinking skills work across many papers, not on one |
| WUBING2023/PaperSpine | skimmed | 6458 | MIT | 2026-11-30 | 81 | none | Skill suite for writing papers with bound evidence; reading is a step of writing there |
| steven-jianhao-li/zotero-AI-Butler | measured | 1914 | AGPL-3.0 | 2026-11-30 | 135 | v5.1.1 (2026-10-27) | Zotero plugin that writes reading notes with a model; AGPL, cloned and not opened |
| WenyuChiou/ai-research-skills | measured | 708 | MIT | 2026-11-30 | 84 | v1.7.18 (2026-10-29) | Catalogue of research skills |
| fcakyon/labrat | measured | 493 | MIT | 2026-11-29 | 21 | v2.2.0 (2026-11-28) | Skills for paper reproduction and review |
| lfnovo/open-notebook | measured | 42349 | MIT | 2026-11-29 | 284 | v1.16.0 (2026-11-29) | Notebook application over documents; a product, not a skill |
| aipoch/open-science | measured | 5598 | Apache-2.0 | 2026-11-30 | 300 or more | v1.4.0 (2026-11-29) | Research workbench |
| binary-husky/gpt_academic | measured | 71739 | GPL-3.0 | 2026-01-25 | 0 | version3.91 (2024-12-19) | Academic assistant with paper summaries; no commit in the last 90 days |
| kaixindelele/ChatPaper | measured | 20040 | not classified by GitHub | 2026-03-02 | 0 | none | Paper summaries with a model; no commit in the last 90 days |
| khoj-ai/khoj | measured | 38291 | AGPL-3.0 | 2026-08-02 | 0 | 2.0.0-beta.28 (2026-03-26) | Personal knowledge assistant; no commit in the last 90 days |
| stanford-oval/storm | measured | 31977 | MIT | 2025-09-30 | 0 | v1.1.0 (2025-01-23) | Report writing with citations; last commit 2025-09 |
| assafelovic/gpt-researcher | measured | 30999 | Apache-2.0 | 2026-11-28 | 300 or more | v3.8.0 (2026-11-09) | Web research agent with cited reports; other task |
| neuml/paperai | measured | 1795 | Apache-2.0 | 2026-07-14 | 0 | v2.5.0 (2025-07-01) | Semantic search and report tables over papers; no commit in the last 90 days |
| windingwind/zotero-better-notes | measured | 8491 | AGPL-3.0 | 2026-11-27 | 7 | v3.3.5 (2026-11-10) | Note templates and links to annotations in Zotero |
| 54yyyu/zotero-mcp | measured | 6125 | MIT | 2026-11-24 | 300 or more | v0.17.4 (2026-11-24) | Zotero library for agents through MCP |

### Skill format

| Project | Depth | Stars | Licence | Last push | Commits in 90 days | Latest release | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| anthropics/skills | skimmed | 202474 | none stated | 2026-11-16 | 12 | none | Reference skills; skill-creator describes with-skill against baseline runs and blind comparison, the pdf skill is a how-to of pypdf, pdfplumber and poppler |
| agentskills/agentskills | read | 27761 | Apache-2.0 | 2026-11-04 | 2 | none | The Agent Skills specification and its authoring guides |

### Grounding

| Project | Depth | Stars | Licence | Last push | Commits in 90 days | Latest release | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Future-House/paper-qa | read | 9714 | Apache-2.0 | 2026-11-16 | 2 | v2026.08.12 (2026-08-12) | Question answering over papers with citations to page ranges; prompts read |
| google/langextract | read | 39407 | Apache-2.0 | 2026-11-29 | 52 | v1.7.2 (2026-11-07) | Structured extraction whose every item is aligned to its place in the source; resolver read |
| 567-labs/instructor | measured | 14157 | MIT | 2026-11-27 | 257 | v1.18.0 (2026-11-26) | Structured output with validators; citation examples not opened |
| vibrantlabsai/ragas | measured | 16475 | Apache-2.0 | 2026-11-14 | 12 | v0.4.4 (2026-11-14) | Faithfulness metrics that need a judge model |
| Liyan06/MiniCheck | measured | 235 | Apache-2.0 | 2025-08-27 | 0 | none | Small fact-checking models; needs model weights |
| THUDM/LongCite | measured | 525 | Apache-2.0 | 2024-12-31 | 0 | none | Sentence-level citations; last commit 2024-12 |
| princeton-nlp/ALCE | measured | 534 | MIT | 2024-10-09 | 0 | none | Citation benchmark; last commit 2024-10 |
| amazon-science/RefChecker | measured | 439 | Apache-2.0 | 2025-05-16 | 0 | v0.2.17 (2025-05-16) | Claim checking; archived |

### Pdf parsing

| Project | Depth | Stars | Licence | Last push | Commits in 90 days | Latest release | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| docling-project/docling | read | 71209 | MIT | 2026-11-28 | 300 or more | v2.154.0 (2026-11-26) | Document conversion with layout models; its rule-based reading order read |
| datalab-to/marker | read | 41127 | Apache-2.0 | 2026-11-28 | 50 | v2.2.0 (2026-11-12) | PDF to Markdown; three rule-based processors read in full |
| opendatalab/MinerU | read | 84518 | Apache-2.0 with added terms | 2026-11-29 | 300 or more | mineru-4.2.3-released (2026-11-16) | PDF to Markdown and JSON; Apache 2.0 with added terms; text-layer checks and the model-aided post-processing read |
| PDFMathTranslate/PDFMathTranslate | read | 38790 | AGPL-3.0 | 2026-11-30 | 300 or more | v1.9.11 (2025-07-11) | Translation that keeps the layout; its formula test by font name read; AGPL, idea only |
| firecrawl/pdf-inspector | read | 20161 | MIT | 2026-11-26 | 72 | v1.27.0 (2026-11-20) | Classifies a PDF as text, scanned, image-based or mixed; the decision read |
| allenai/olmocr | read | 19869 | Apache-2.0 | 2026-03-25 | 0 | v0.4.27 (2026-03-12) | OCR with a vision model; the unit tests of its benchmark read |
| pymupdf/pymupdf4llm | measured | 2311 | AGPL-3.0 | 2026-11-26 | 37 | v0.3.4 (2026-02-14) | Markdown from PyMuPDF; AGPL, cloned and not opened |
| run-llama/liteparse | measured | 13531 | Apache-2.0 | 2026-11-29 | 300 or more | node-v2.21.4 (2026-11-27) | Fast local document parser; cloned and not opened |
| grobidOrg/grobid | measured | 5253 | Apache-2.0 | 2026-11-29 | 74 | 0.9.1 (2026-08-04) | Scholarly PDF to TEI with trained models; a Java service, its guidelines cloned and not opened |
| jsvine/pdfplumber | measured | 10940 | MIT | 2026-11-21 | 8 | v0.11.11 (2026-11-21) | One of the extractors this Skill can use |
| pymupdf/PyMuPDF | measured | 11222 | AGPL-3.0 | 2026-11-29 | 243 | 2.2 (2026-11-25) | One of the extractors this Skill can use |
| py-pdf/pypdf | measured | 10322 | not classified by GitHub | 2026-11-30 | 300 or more | 7.2.0 (2026-11-26) | One of the extractors this Skill can use |
| pdfminer/pdfminer.six | measured | 7059 | MIT | 2026-11-23 | 2 | 20260107 (2026-01-07) | One of the extractors this Skill can use |
| microsoft/markitdown | measured | 199048 | MIT | 2026-11-07 | 108 | v0.1.9 (2026-10-21) | Files to Markdown; no page or block provenance |
| Unstructured-IO/unstructured | measured | 15808 | Apache-2.0 | 2026-11-24 | 131 | 0.27.38 (2026-11-24) | Document partitioning; heavy dependencies |
| opendatalab/OmniDocBench | measured | 2200 | Apache-2.0 | 2026-11-30 | 17 | none | Benchmark of document parsing |
| PaddlePaddle/PaddleOCR | measured | 93483 | Apache-2.0 | 2026-09-16 | 2 | v3.7.0 (2026-06-11) | OCR and layout models |
| datalab-to/surya | measured | 21635 | Apache-2.0 | 2026-11-13 | 16 | v0.24.0 (2026-11-13) | OCR and layout models |
| HKUDS/RAG-Anything | measured | 24993 | MIT | 2026-11-23 | 160 | v1.4.4 (2026-10-28) | Multimodal retrieval |
| infiniflow/ragflow | measured | 94925 | Apache-2.0 | 2026-11-30 | 300 or more | v1.0.0 (2026-11-06) | Retrieval product with a document parser |
| facebookresearch/nougat | measured | 10104 | MIT | 2025-02-21 | 0 | 0.1.0-base (2023-08-22) | Vision model for papers; last commit 2025-02 |
| allenai/papermage | measured | 821 | Apache-2.0 | 2024-11-08 | 0 | v0.18.0 (2024-03-17) | Layered representation of papers; last commit 2024-11 |

## Lessons, each with its place in the source

| ID | Project and file | Line | What the source does | What was done here | Verdict |
| --- | --- | --- | --- | --- | --- |
| L01 | 917Dhj/DeepPaperNote `skills/deeppapernote/references/paper-types.md` | 3 | Ten paper types; each sets the middle sections of the note and the questions it must answer | prepare now tells a review from a research article and prints what the card fields mean for a review. The ten types are not copied: the contract of a case fixes the fields, and a wrong guess of the type would mislead | adopted |
| L02 | 917Dhj/DeepPaperNote `skills/deeppapernote/references/paper-types.md` | 40 | What does not fit a kind of paper is answered with what the paper does instead, not listed as a gap | The review hint says: do not write 'no experiments' as a limitation of a review | adopted |
| L03 | 917Dhj/DeepPaperNote `skills/deeppapernote/scripts/type_profiles.py` | 404 | The questions a note on a review must answer: kind of review, search and selection, taxonomy, strength of evidence, synthesis | Used to word the meaning of data_materials, methods and key_conditions for a review | adopted |
| L04 | 917Dhj/DeepPaperNote `evals/expectations/arxiv-resnet.json` | 9 | One expectation file per real paper: traits, title, every figure and table label, starts and ends of captions, known gaps | tests/test_page_truth.py holds such expectations for the three bench papers; tools/corpus_check.py measures the index against their 21 arXiv papers | adopted |
| L05 | 917Dhj/DeepPaperNote `evals/note-quality-rubric.md` | 93 | Hard gates that are pass, fail or unknown, before any score | The review states what it could not check as unknown instead of scoring it | adopted |
| L06 | 917Dhj/DeepPaperNote `evals/note-evaluator-prompt.md` | 48 | A blinded evaluator compares two notes and must cite evidence for every difference | Rule taken for the review. The blinded pair itself could not be run: no helper agent could be started | later |
| L07 | 917Dhj/DeepPaperNote `skills/deeppapernote/SKILL.md` | 31 | Every workflow step names the condition that completes it | Each command of the Skill prints the next command and check decides completion; SKILL.md is at its size limit | already there |
| L08 | 917Dhj/DeepPaperNote `skills/deeppapernote/SKILL.md` | 111 | Status words are tied to conditions | The status of a result is computed by the program from its checks | already there |
| L09 | 917Dhj/DeepPaperNote `skills/deeppapernote/scripts/extract_source_text.py` | 320 | A text layer that does not read as language blocks the run | Reported as garbled_text, with OCR as the way out when it is installed | already there |
| L10 | 917Dhj/DeepPaperNote `skills/deeppapernote/SKILL.md` | 89 | The run stops rather than deliver a partial note | The challenge asks for an honest partial result saved early, so the Skill keeps writing one | not adopted |
| L11 | huangkiki/dailypaper-skills `skills/paper-reader/SKILL.md` | 97 | Every figure, formula and table of the paper must appear in the note | A list in check of figures and tables that no note cites would serve the same end; not built, because under 900 seconds it could push the model to cite everything | later |
| L12 | agentskills/agentskills `docs/specification.mdx` | 65 | The name in the frontmatter must be the name of the folder | The contest installs the Skill in /skills/weekly-skill, so the name is now weekly-skill | adopted |
| L13 | agentskills/agentskills `docs/specification.mdx` | 224 | Instructions under 500 lines and about 5,000 tokens | SKILL.md has 202 lines and about 4,000 tokens | already there |
| L14 | agentskills/agentskills `docs/skill-creation/optimizing-descriptions.mdx` | 23 | The description says when to use the skill, and errs on the side of being pushy | The description names the tasks and says to load the Skill first; a test now holds it to the 500 characters the harness shows | already there |
| L15 | agentskills/agentskills `docs/skill-creation/evaluating-skills.mdx` | 207 | Grade with evidence, and compare versions blind | Rule taken for the review | adopted |
| L16 | Future-House/paper-qa `src/paperqa/prompts.py` | 42 | The prompt shows valid and invalid forms of a citation key | check already names the wrong form and how to write it | already there |
| L17 | Future-House/paper-qa `src/paperqa/prompts.py` | 21 | Tables go to the model as pictures beside their text | Crops of a table or a formula for a model that can see would answer the formula defect below; not built | later |
| L18 | google/langextract `langextract/resolver.py` | 58 | The model writes the quote and the program aligns it to the source, exactly or within a threshold | Here the model never writes a quote, so nothing has to be aligned; fuzzy alignment would let an altered quote pass | not adopted |
| L19 | datalab-to/marker `marker/processors/text.py` | 102 | A block goes on in the next column or page when its last line is full or hyphenated and the next block has no indent | The same rule now joins Latin paragraphs, as it did Chinese ones | adopted |
| L20 | datalab-to/marker `marker/processors/ignoretext.py` | 23 | First and last blocks that recur on a fifth of the pages, compared fuzzily, are headers and footers | Text pages already did this by position; pages read by OCR now compare their first and last lines letters only | adopted |
| L21 | datalab-to/marker `marker/processors/sectionheader.py` | 89 | Heading levels from clusters of line heights of headers that a layout model found | Needs the layout model; levels here come from numbering, bookmarks and type size | not adopted |
| L22 | docling-project/docling `docling/models/postprocessing/reading_order_rb.py` | 857 | Reading order as a graph: each element follows the one above it that overlaps it, unless something stands between | It orders any number of columns. Here the gutter split and the new side bands cover two columns and floats; three columns stay a known gap | later |
| L23 | opendatalab/MinerU `mineru/backend/analysis/pdf/text/native.py` | 939 | Text with runs of private-use characters goes to OCR, span by span | Private-use characters count as undecodable here, page by page | already there |
| L24 | opendatalab/MinerU `mineru/backend/postprocess/title_leveling.py` | 93 | Heading levels and tables split over pages are settled by a model | A model call per paper is outside the budget; a table over a page break is now joined by a rule | not adopted |
| L25 | PDFMathTranslate/PDFMathTranslate `pdf2zh/converter.py` | 212 | A character is formula material when its font is a mathematical one | Would make the formula test firmer than counting letters; needs font names kept per run, and the licence allows the idea only | later |
| L26 | firecrawl/pdf-inspector `src/detector.rs` | 371 | A file is text, scanned, image-based or mixed, with the pages that need OCR | Pages without a text layer are sent to OCR one by one and reported | already there |
| L27 | allenai/olmocr `olmocr/bench/tests.py` | 29 | Unit tests of a parse: a phrase is present, absent, before another, a cell is beside another | The kinds of expectation of tests/test_page_truth.py | adopted |

## What the iteration changed

Each change has a test that fails on the scripts as they were before: 54 of the 70 tests of
`tests/test_review_fixes.py` fail on them, and the 16 that pass are the ones that hold behaviour that
must not move (measured on 2026-12-01 by running the test file against version 1.0.0, commit c016083 of the
public repository; the file had 31 tests, 27 of them failing there, when this survey was first written).

| From | Change | Test |
| --- | --- | --- |
| L12 | Frontmatter name `weekly-skill` | `test_frontmatter_name_is_the_folder_the_contest_installs_the_skill_in` |
| L01, L02, L03 | A review is told apart from a research article; prepare prints what the card fields mean for a review | `test_review_article_gets_the_meaning_of_the_card_fields_for_a_review` |
| L19 | A Latin paragraph goes on over a column or page break when its last row is full and the next block has no indent | `test_abstract_cut_at_a_page_break_is_joined_past_the_notes_at_the_foot_of_the_first_page` |
| L20 | Running headers of pages read by OCR are found although OCR reads them differently each time | `test_running_headers_of_scanned_pages_are_removed_though_ocr_reads_them_differently` |
| L04, L27 | Expectations written from page images, and a measurement against an independent corpus | `tests/test_page_truth.py`, `tools/corpus_check.py` |
| L05, L15 | The review reports what it could not check as unknown and asks evidence for every pass | `docs/reports/multimodal-review.md` |

The other changes of T17 came from the page review, not from the survey; they are listed in
`docs/reports/multimodal-review.md`, section "Changes".

## Facts about the harness that the survey turned up

Read in the installed package `@deepseek-ai/dsh` 0.2.2-rc.5 on this machine (not a clone, so not in the check).

| Fact | Where | Consequence |
| --- | --- | --- |
| The name of a skill is the `name` of its frontmatter; the folder name is not compared | `dsh-skill-filesystem/src/index.ts`, `discoverRoot` and `parseSkillFile` | This harness loads either name. The specification asks for the folder name, so `weekly-skill` is the name that holds everywhere |
| The model sees one line per skill: the name and at most 500 characters of the description | `dsh-tool-skill/src/index.ts`, `DEFAULT_CATALOG_DESCRIPTION_MAX_LENGTH = 500` | The description has 333 characters; a test holds it under 500 |
| A frontmatter field `whenToUse` is read but not shown to the model | The same file: catalog lines are name and description only | Not used |
| A custom model endpoint is a provider of `llm-pi-ai` with protocol `openai-completions` | `docs/user/guide/providers.md` | `bench/run_case.py --gateway bohrium` (T6, not run yet) |

## Left for later

- L06 (917Dhj/DeepPaperNote): Rule taken for the review. The blinded pair itself could not be run: no helper
  agent could be started
- L11 (huangkiki/dailypaper-skills): A list in check of figures and tables that no note cites would serve the
  same end; not built, because under 900 seconds it could push the model to cite everything
- L17 (Future-House/paper-qa): Crops of a table or a formula for a model that can see would answer the formula
  defect below; not built
- L22 (docling-project/docling): It orders any number of columns. Here the gutter split and the new side bands
  cover two columns and floats; three columns stay a known gap
- L25 (PDFMathTranslate/PDFMathTranslate): Would make the formula test firmer than counting letters; needs
  font names kept per run, and the licence allows the idea only

## Second round, 2026-12-01: six helper readers

The first round was read by one reader. On the user's request six helper agents then read at source level,
each with one question, and wrote a report with the file and line each lesson rests on. The reports are in
`docs/reports/oss-notes/`. Their citations are not covered by `tools/check_survey.py`, which checks the 27
lessons above; they were checked by their writers against local clones.

| Report | Question | Read | Taken into version 1.2.0 | Left |
| --- | --- | --- | --- | --- |
| `S1-paper-notes.md` | What do paper-to-notes projects ask of a note that we do not | The paper-to-notes projects of the list above that were cloned; each with a section of its report | Warnings for a card that cites only the abstract, findings without numbers, a term that is not in the paper | Guidance per kind of paper other than review; 16 further mechanical checks |
| `S2-skill-authoring.md` | How should a Skill be written so that a weak model follows it | The Agent Skills specification and published skill collections (clones `agentskills`, `anthropic-skills` and others named in the report) | `SKILL.md` rewritten: the first step is a literal command, every step names the output that shows it is done | None |
| `S3-grounding.md` | Can a wrong anchor be found without a model | paper-qa, langextract, instructor, ragas | The warning `anchor_unsupported` and the line `support:` of `check`, with the rule and thresholds the report measured on 345 pairs; the fault "anchor moved elsewhere" | An audit list of the weakest pairs for the model to re-read; a lower threshold for same-language notes |
| `S4-docling-marker.md` | How do docling and marker order a page and join paragraphs | docling, docling-core, marker | The continuation rule for Latin paragraphs (first round, lesson L19); the idea that a line must not start a block by itself | A reading-order graph for three columns; formula fragments joined by line merging |
| `S5-mineru-pymupdf4llm.md` | Tables and formulas in MinerU and PyMuPDF4LLM | MinerU, PyMuPDF4LLM, pdfplumber | The table that spans both columns is found from its caption | Text tables without rules; a narrower pattern for math fonts |
| `S6-scan-bench.md` | Scans and benchmarks of parsers | olmocr, pdf-inspector, OmniDocBench | Running headers of OCR pages by similarity (first round, lesson L20); OCR output is kept only when it reads like text | Word boxes of tesseract for scanned pages |

No code was copied from any of these projects and none of their models is used (decision D28).
