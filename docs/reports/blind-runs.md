# Blind runs of the Skill with a stand-in agent

What four trial runs of `submission/` showed and what was changed because of them.
Owner of the facts below: this file. State rows refer to it by path.
Codes such as D8, T13 and Q5 name decisions, tasks and questions in the working records of the
project; those records and the run folders under `.tmp/` are not part of the public repository.

## What a blind run is, and what it is not

A helper agent is given only the Skill folder and one case folder and is told to act as the
evaluation agent would: read `SKILL.md`, run the Skill's commands, write `result.json`, stay
inside 64 tool calls and 900 seconds. It may not read tests, state files or earlier runs.
It reports the `TIME` lines the Skill printed, every error or warning it met, and every place
where the instructions made it guess.

Limits of the method:

- The stand-in is not DeepSeek and does not run inside DeepSeek Harness. Its speed and its
  habits differ, so the seconds below are a rough guide, not a prediction. The comparison on
  official DeepSeek Harness (task T6, requirement R6) is still open.
- One run per condition. No statement here is a statistic.
- The contract shapes are guesses: the real `case.json` is not published (decision D3).

## Runs

| Run | Date | Paper and contract | Outcome | Seconds on the Skill's clock |
| --- | --- | --- | --- | --- |
| 1 `mace-blind-1` | 2026-11-30 | MACE paper (English, 18 pages), contract as a list of objects | Stopped after `prepare` and four `show` calls: the agent went looking for reference files that did not exist yet | not measured |
| 2 `mace-blind-skill-2` | 2026-11-30 | Same case, complete Skill | `success`; `result.json` 147,921 bytes; replayed later against the new checks: 194 anchors, 124 numbers, 0 errors | about 803 to a finished result |
| 2b `mace-blind-base-2` | 2026-11-30 | Same case, no Skill: the agent wrote its own extraction and checks | A result of 201,608 bytes with its own status field | about 980, over the budget |
| 3 `zh-blind-3` | 2026-11-30 | Chinese journal paper (arXiv 2512.18979, 12 pages), contract as `fields` mapping of name to description, wrong `field` label | `success`; 9 of 9 fields; 140 anchors resolved into 74 evidence rows; 141 numbers checked, 0 failed; all 72 readable blocks shown | first `check` 374, first `finalize` 407, second `finalize` 655 |
| 4 `zh-blind-4` | 2026-11-30 | Traditional Chinese review (arXiv 2512.24678, 37 pages, text layer without most of its punctuation), contract as a JSON schema with an enum for `status` | `success`; 9 of 9 fields; 113 anchors resolved into 46 evidence rows; 24 numbers checked, 0 failed; all 119 readable blocks shown; `result.json` 85,000 bytes | first `check` 520, first `finalize` 528, second `finalize` 609 |

Run folders are under `.tmp/runs/` (scratch, not part of the project). The numbers of runs 3 and 4
were read from `output/result.json` and `work/an/state.json` of their folders; the seconds are the
`TIME` lines the agents quoted. Run 3 used 30 tool calls, 10 of them Skill commands; run 4 used 21,
9 of them Skill commands.

## What run 2 changed

Recorded as decisions D8 to D11 and task T9 (`tests/test_limits.py`).

- 803 seconds is too close to 900. The Skill now asks for a compact complete draft first and for
  additions only while the `TIME` line allows (D8). Run 3 reached its first `finalize` at 407 seconds.
- A string `status` left the reasons out of sight: `status_detail` was added (D9, since replaced by D15).
- Length limits in contract descriptions are enforced, numbers in unanchored section summaries are
  checked, and `source_blocks.txt` lets a reader resolve anchors without the Skill.

## What run 3 found

The run ended with `success`, and still three things in the first result did not fit the contract.
None of them was flagged by `check`: that is the finding. Fixed under task T12, tests in
`tests/test_run_feedback.py` and `tests/test_limits.py`.

| Finding | Cause | Change |
| --- | --- | --- |
| `status` was a seven-key object; the contract described it as "success, partial, cannot_determine or refused" | The word was given only for a typed string or enum | `status` is the state word unless the contract types it as an object; the object is always in `status_detail` (D15) |
| `sources` held the list of input files; the contract asked for the place of each key note | The template chose the directive by field name alone | The description decides: note locations get the evidence table, the file list moves to `source_documents` (D16); `prepare` prints what every directive returns |
| Three of eight `missing` declarations vanished | Declarations were stored by field name, the last one won | Every declaration is kept; a field may carry several |
| The label conflict was listed twice | The program adds its own entry | A conflict the draft states for a label replaces the program's entry; `prepare` names the field to use |
| `find` printed no `TIME` line | Left out | Added |
| After `finalize` the `TIME` line said "run finalize now" | One wording for all commands | After `finalize` the line says whether adding more is still worth it |
| Regression table: `0.027 | 0.028 | 0.028` read as models 1 to 3, they belong to models 2 to 4 | Rows were written without their empty cells; row labels sat on rows of their own | Tables are laid out by column, empty cells are kept, a label between two rows joins the upper one |
| Appendix captions reused `Table 1`, `Figure 1` | Labels were taken as written | A repeated label inside an appendix becomes `Appendix Table 1` |
| The skeleton did not list the four sub-sections of the results section (3,573 characters) | The limit of 9,000 characters was set for Latin text | 3,000 for Chinese text |
| A 200-character field passed with 223 characters including anchors | Limits are measured without anchors (D10) | Unchanged rule, plus a warning that says how many characters over the field is with its anchors |
| Second use of `draft.part2.json` unclear; merge order not stated | Two sections of SKILL.md each described one use | One paragraph states the merge rule |

Reading-copy defects reported by the run and fixed before or with T12: a caption merged with its
table, a paragraph tail typed as an equation, rows of a paragraph in the wrong order
(`tests/test_zh_papers.py`).

Still open after run 3:

- An inline sum sign scrambles the word order of two sentences in block B023 of that paper. The
  agent noticed it and declared the formula as not determinable instead of guessing.
- A table that runs over a page break is two blocks; the second has no header row.
- The agent needed about 310 seconds to write the draft and about 250 more for the repairs listed
  above. With the fixes those repairs should not be needed, which is not yet measured.

## What run 4 found

Run 4 was made after the changes of run 3. `status` came out as the word the enum asks for, `evidence`
held the note locations, both `check` rounds reported 0 errors and 0 warnings, and the agent changed its
draft once, for one inner key name. What it found was mostly in the copy of the paper it had to read from.

Fixed under task T13, tests in `tests/test_run_feedback2.py`:

| Finding | Cause | Change |
| --- | --- | --- |
| Powers and unit exponents read as plain digits: `105 M1 cm1` for 10 to the 5th per mole per centimetre | Raised runs were joined to the text before them | A raised run that starts with a digit, a letter or a sign is written `^…`: `10^5`, `cm^−1`, `87.5%^12` (decision D17); the number check reads `10⁵` in a note the same way |
| "Sentences" of 700 characters; quotes were whole paragraphs | The text layer has no full stops, so a paragraph is one sentence | A Chinese sentence over 260 characters is cut at commas and at the spaces left by lost marks into pieces of at least 80 characters. In that paper: 192 sentences before, 355 after |
| List items cut where the next row is indented, at `[43]` on a line start, and at page breaks | A closing bracket counted as a sentence end; `[n]` at a line start counted as a reference entry; a hanging indent counted as a new paragraph | Three rules, see `submission/references/method.md` section 3 |
| Captions of figures 2, 7, 8 and 16 typed as text | The number is followed by a comma (`圖二， …`) | Accepted, except where the words after it read as a sentence. All 17 figures are listed now |
| Prose typed as an equation: a sentence that ends in a formula, `F1 score of 91.0%.`, `et al., 2013).` | Short lines with few letters counted as formula material and were cut from their paragraph | The tail of a sentence stays in its paragraph. In the BERT sample: 8 blocks typed equation before, 2 after |
| A small table typed as an equation (BERT, Table 4) | Rows with few letters looked like formula pieces | Loose pieces next to a table caption are the table |
| Pieces of a numbered formula typed as a table | No rule joined them | Pieces that hold `(9)` and an operator are one equation with that number |
| A formula row became a section heading (physics sample, seen during the fix) | Larger type, no forbidden character | A line with undecoded glyphs is not a heading |
| The mail subject of the first page was given as the paper title | The file starts with a printed acceptance mail and its metadata title is that subject | Such metadata titles are not used; the title is left empty for this file |
| `關鍵詞` glued to the first keyword | A label alone on its row was not a block | `摘要`, `關鍵詞` and the like alone on a row open their part |
| A quote cut at 700 characters was marked `verbatim` without a sign of the cut | Only `quote_chars` was added | `quote_truncated` is set |
| The whole draft was written in one file of 11,547 characters | SKILL.md asked for at most 4,000 characters per write and also for a complete `draft.json` | The limit is stated as a hard one with its reason (16,384 tokens per reply), and the split of a first draft over two files is spelled out; `show` repeats it at END |
| The `NEXT` line of `show` dropped `--max-chars` | Not carried over | Carried over |
| "declared missing 0" beside three declarations | The count is of fields left to a declaration | Both counts are printed |

Sections of the ten sample PDFs under `.tmp/samples/` are the same before and after T13, apart from two
headings that now read `S^2` and the new `關鍵詞` part; the text totals grew by the added marks only
(measured with `.tmp/diff_sections.py` and `.tmp/diff_stats.py`).

Fixed under task T14, tests in `tests/test_contract_fit.py`:

| Finding | Cause | Change |
| --- | --- | --- |
| A contract that names `出处` beside the definition of a term could not be met by a field map; the agent wrote those items by hand | A knowledge point had no key for its place in the paper | Each knowledge point carries `locator`, the evidence numbers and places its statement cites, and a map can read it |
| Three card fields the agent had written (`key_conditions`, `main_findings`, `preconditions`) were not in `result.json` | A field map wrote only the keys it named | A map writes its keys first and then every other non-empty content key of the note (decision D21). Two tests that pinned the old rule were changed with it: `tests/test_contract.py`, `tests/test_run_feedback.py` |
| The agent had to work out every field map from the wording of the contract | The template left such fields empty | The template proposes a directive for fields that ask for section notes, a paper card or knowledge points, and a field map in the contract's own key names when each name has a counterpart; otherwise the plain directive, with the names that have none printed by `prepare` |
| The evidence table stood twice in the result of run 3, 42,592 bytes each of 131,798 | The contract field `sources` held it and `evidence` was added as well | The table is written once; `skill_report.evidence_field` names its place (decision D22). In runs 2 and 4 the single table is 62 and 64 percent of `result.json` |

What the template proposes was tried on 18 field descriptions, among them those of the three bench
cases (`.tmp/try_pack.py`). It is a reading of free text and can be wrong for a wording not seen
yet, which is why `prepare` prints the proposal for the model to check.

Not planned: the first page of that file is a printed mail and is indexed as front matter; a table
that runs over a page break is two blocks; subscripts and fractions are not kept.

Drafting took the stand-in about 460 seconds in run 4 and about 310 in run 3. Neither says how long
DeepSeek needs.

## What the runs do not show

Whether the Skill raises the score of official DeepSeek Harness over the base agent, and by how
much. Run 2 against 2b is one pair with a different model. That measurement is task T6.
