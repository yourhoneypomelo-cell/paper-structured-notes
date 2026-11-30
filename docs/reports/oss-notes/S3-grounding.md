# S3 — Grounding model output in source text: source-level read and a measured support check for AnchorNote 1.1.0

Worker report (WS_ROLE=worker), written 2026-12-01. Read-only on the project; `ws.py` was not run; no network.
Files written by this work: this report, and scratch under `.tmp/oss/` (`s3_support_rule.py`, `s3_sim.py`,
`s3_sim_out.txt`, `s3_locate.py`, `s3_verify_report.py`).

How each statement is known: **read in code** unless it says *measured* (a number printed by `s3_sim.py`, kept in
`s3_sim_out.txt`) or *inferred* (the gap is named). Grades: **A** = standard-library Python or wording within our
budget; **B** = needs an optional library; **C** = not feasible for us.

## 0. Answer in one page

- None of the four projects checks mechanically whether a *paraphrase* is supported by the text it cites.
  paper-qa checks that a citation key exists; langextract and instructor check that a *model-typed quote* occurs in
  the source; ragas asks a model. instructor says so in its own words: the strict check does not "verify a
  paraphrase" (IN-5). AnchorNote already has the two things they work hardest for: quotes are copied by the program,
  and anchors are validated. What is missing is the step after that.
- A check that needs no model and no translation exists and was measured on four finished runs (345 statement and
  anchor pairs): compare the statement with the cited block through the features that survive translation (numbers,
  Latin-script tokens, Greek letters) plus CJK bigrams when note and paper share a script; count only features that
  occur somewhere in the paper; weight by rarity. Rule: at least 2 such features, at most 10% of their weight in the
  cited block, and another block holding at least 50%.
- *Measured*: 0 false alarms on 345 true pairs. Detection of a wrong anchor that points at a random other block:
  54.5% (Chinese note on English paper), 76.8% to 79.0% (same language). For the blind spot proper, statements
  without a checked number: 44.0% cross-language, 75.1% to 79.9% same language. A wrong anchor to the neighbouring
  block is caught less often (27.9% cross-language without numbers).
- The same score ranks pairs far better than it classifies them: with 5 anchors replaced at random, the 8 weakest
  pairs contain 79% of them cross-language and 97% to 100% same language (*measured*). That is the case for a
  "cheap audit" list, which costs model attention and is therefore recommended only after a trial.
- Earlier numbers from the interrupted session that must not be used are listed in section 3.6.

## 1. Sources read at source level

| Repo (under `.tmp/oss/src/`) | Commit | License (from `.tmp/oss/facts.json`) | Checkout | Files read in full |
| --- | --- | --- | --- | --- |
| `paper-qa` | `c692d0d` (2026-10-25) | Apache-2.0 | sparse: `src`, `docs`, `README.md` | `src/paperqa/prompts.py`, `core.py`, `types.py`, `docs.py`, `readers.py`, `utils.py`; `settings.py` L85–185, L385–515, L1170–1250; `agents/*` only through search hits |
| `langextract` | `efbccf3` (2026-11-29) | Apache-2.0 | full | `langextract/resolver.py`, `core/data.py`, `core/tokenizer.py`, `annotation.py`, `prompting.py`, `prompt_validation.py`, `chunking.py`, `docs/examples/japanese_extraction.md` |
| `instructor` | `b01fff4` (2026-11-26) | MIT | sparse: `docs/examples`, `examples/citation_with_extraction`, `examples/validators` | `docs/examples/exact_citations.md`, `product_fact_provenance.md`, `self_critique.md`, `medication_adherence.md`; `examples/citation_with_extraction/citation_fuzzy_match.py`, `main.py`, `README.md`; `examples/validators/citations.py`, `just_a_guy.py`, `llm_validator.py`, `chain_of_thought_validator.py`, `readme.md` |
| `ragas` | `8c63f10` (2026-11-14) | Apache-2.0 | sparse: `src/ragas/metrics`, `README.md` | `_faithfulness.py`, `quoted_spans.py`, `_string.py`, `_rouge_score.py`, `_chrf_score.py`, `_context_entities_recall.py`; `collections/faithfulness/{metric,util}.py`, `collections/quoted_spans/{metric,util}.py`, `collections/response_groundedness/{metric,util}.py`; `_context_recall.py` L20–234, `_context_precision.py` L180–248 |

All paths in the lessons are relative to the repo. Every excerpt below was compared with its cited lines by
`s3_verify_report.py` after this file was written (result in section 5).

### 1.1 paper-qa: evidence context, citation, prompts, cleaning

**PQA-1** · paper-qa · `src/paperqa/types.py` L279–282 · grade A (parity, nothing to copy)
```text
CONTEXT_ENCODING_LENGTH: ClassVar[int] = 500  # chars
ID_HASH_LENGTH: ClassVar[int] = 8  # chars
# pqac stands for "paper qa context"
REFERENCE_TEMPLATE: ClassVar[str] = "pqac-{id}"
```
- Does: the evidence unit is `Context` (class at L238): `id`, `context` ("Summary of the text with respect to a
  question", L256), `question`, `text: Text` (L268, the chunk with its document) and `score`. The key the model
  cites, `pqac-<8 hex>`, is a hash of the question plus the first 500 characters of a *model-written summary*.
- For us: their citation points at a summary of a chunk, ours at a sentence of the source, and our quote is copied
  by the program. Do not add a summary layer between source and note.

**PQA-2** · paper-qa · `src/paperqa/readers.py` L100–102 · grade A (parity)
```text
# pretty formatting of pages (e.g. 1-3, 4, 5-7)
name = "-".join([lower_page, upper_page])
return Text(text=text, name=f"{doc.docname} pages {name}", media=media, doc=doc)
```
- Does: the locator is the page range of a chunk; chunks are 5000 characters with 250 overlap by default
  (`chunk_chars: int = 5000,` L431, `overlap: int = 250,` L432). The range is correct by construction and is never
  checked again; there is no paragraph or sentence locator.
- For us: block, sentence and page rectangle are finer. Nothing to adopt.

**PQA-3** · paper-qa · `src/paperqa/prompts.py` L10–13 · grade A (wording)
```text
" instead summarize to give evidence to help answer the question."
" Stay detailed; report specific numbers, equations, or direct quotes"
' (marked with quotation marks). Reply "Not applicable" if the excerpt is'
" irrelevant. At the end of your response,"
```
- Does: the summary prompt gives the model an exit for an irrelevant excerpt and asks for a relevance score; a
  context with score 0 is dropped (`if c is not None and c.score > 0 and c not in session.contexts`,
  `src/paperqa/docs.py` L583).
- For us: every hint of the support check and every audit line needs the same exit ("原文句不能支撑 → 改锚或删除"),
  see section 3.7.

**PQA-4** · paper-qa · `src/paperqa/prompts.py` L56–61 · grade A (parity)
```text
"Write an answer based on the context. "
"If the context provides insufficient information reply "
f'"{CANNOT_ANSWER_PHRASE}." '
"For each part of your answer, indicate which sources most support "
"it via citation keys at the end of sentences, like {example_citation}. "
"Only cite from the context above and only use the citation keys from the context."
```
- Does: the answer prompt constrains citations to keys of the shown context, at the end of sentences, and names a
  fixed refusal phrase (`CANNOT_ANSWER_PHRASE = "I cannot answer"`, L28, with the comment at L25–27 that the phrase
  must lead to `has_successful_answer=False`).
- For us: same contract as "anchor at the end of each statement" plus `missing` declarations. Note "which sources
  *most* support it": even there, support is asked of the model and not checked.

**PQA-5** · paper-qa · `src/paperqa/prompts.py` L39–45 · grade A (parity)
```text
"## Valid citation examples, only use comma/space delimited parentheticals:\n"
"- (pqac-d79ef6fa, pqac-0f650d59)\n"
"- (pqac-d79ef6fa)\n"
"## Invalid citation examples:\n"
"- (pqac-d79ef6fa and pqac-0f650d59)\n"
"- (pqac-d79ef6fa;pqac-0f650d59)\n"
"- (pqac-d79ef6fa-pqac-0f650d59)\n"
```
- Does: teaches the key format by valid and invalid examples; the list of valid keys is appended to the context
  (`CONTEXT_OUTER_PROMPT`, L164; `valid_keys=", ".join([c.id for c in filtered_contexts]),`,
  `src/paperqa/settings.py` L1249).
- For us: `references/anchor-format.md` plays this role; no change.

**PQA-6** · paper-qa · `src/paperqa/docs.py` L649–653 · grade A (parity)
```text
if len(context_str.strip()) <= EMPTY_CONTEXTS:
    answer_text = (
        f"{CANNOT_ANSWER_PHRASE} this question due to"
        f" {'having no papers' if not self.docs else 'insufficient information.'}."
    )
```
- Does: with no usable evidence the program writes the refusal itself and makes no model call.
- For us: equals the `cannot_determine` status computed by the program.

**PQA-7** · paper-qa · `src/paperqa/types.py` L510–515 · grade A (do not copy the behaviour)
```text
# strip out any leftover hallucinated citations
included_keys = get_citation_ids(self.raw_answer)
for hallucinated_key in set(included_keys) - set(id_to_name_map):
    formatted_without_references = formatted_without_references.replace(
        hallucinated_key, ""
    )
```
- Does: the only validation after the answer is key membership; an unknown key is deleted and the sentence stays,
  now without a citation. Keys are found by one pattern (`src/paperqa/utils.py` L192). Nothing tests whether the
  cited context supports the sentence.
- For us: `anchor_unknown_block` is an error the agent must fix; keep it that way. Silent removal hides the fault.

**PQA-8** · paper-qa · `src/paperqa/docs.py` L683–685 · grade A
```text
# it still happens
if (ex_citation := prompt_config.EXAMPLE_CITATION) in answer_text:
    answer_text = answer_text.replace(ex_citation, "")
```
- Does: models copy the example key of the prompt into answers often enough that code removes it.
- For us: an anchor copied from our documentation would pass `anchor exists` whenever the paper has that many
  blocks. Two cheap guards: use a block number in documentation examples that cannot exist (*inferred*: I did not
  check which numbers `SKILL.md` uses), and the support check of section 3, which fires on such a copy.

**PQA-9** · paper-qa · `src/paperqa/core.py` L357–359 · grade A (parity)
```text
# remove citations that collide with our grounded citations (for the answer LLM)
if not skip_citation_strip:
    context = strip_citations(context)
```
- Does: the paper's own citation marks are stripped from summaries so the answer model cannot mistake them for
  grounded keys.
- For us: quotes are verbatim, so marks stay; the related guard exists (`anchor_reference_entry`). For the support
  check it means citation numbers are weak features; rarity weighting handles that.

**PQA-10** · paper-qa · `src/paperqa/core.py` L214–220 · grade A (parity)
```text
if _prior_attempt is not None:
    llm_results = _prior_attempt.llm_results
    append_msgs = [
        Message(
            content=(
                "In a prior attempt, we failed with this failure message:"
                f" {_prior_attempt!s}."
```
- Does: one retry that carries the failure message (`return await _map_fxn_summary(**kwargs, _prior_attempt=exc)`,
  L397), then gives up.
- For us: the check rounds already feed back `[code] path: message → hint`.

**PQA-11** · paper-qa · `src/paperqa/settings.py` L1191–1195 · grade C (cost)
```text
# sort by first score, then name
filtered_contexts = sorted(
    contexts,
    key=lambda x: (-x.score, x.text.name),
)[: answer_config.answer_max_sources]
```
- Does: relevance is a model judgement per chunk and question (one summary call per retrieved chunk,
  `evidence_k` default 10 at L98; at most 5 sources reach the answer, L127; cutoff at L1200).
- For us: a model call per statement and block is outside 64 requests. The lexical score of section 3 is the
  no-model stand-in for this relevance score.

**PQA-12** · paper-qa · `src/paperqa/utils.py` L110–114 · grade A (as a counter-example)
```text
ss1 = set(s1.lower().split()) if case_insensitive else set(s1.split())
ss2 = set(s2.lower().split()) if case_insensitive else set(s2.split())
# return the similarity ratio
return len(ss1.intersection(ss2)) / len(ss1.union(ss2))
```
- Does: the only lexical similarity in paper-qa, word Jaccard, used to match titles from metadata providers
  (threshold `title_similarity_threshold: float = 0.75`, `src/paperqa/clients/crossref.py` L258), not for grounding.
- For us: two things not to copy. `split()` yields one "word" for a Chinese sentence. Jaccard divides by the union,
  which punishes a short statement against a long sentence; the right measure is containment with the statement as
  denominator.

### 1.2 langextract: aligning extraction text to the source

Algorithm, step by step (`langextract/resolver.py`, read in full):

1. Source text and all extraction texts are tokenized and lowercased (L921–923, L1285–1311).
2. Exact phase, default `dp` (L69): for each extraction all occurrences of its token sequence are found, and an
   order-preserving selection picks at most one occurrence per extraction, maximizing matched tokens
   (`_select_monotonic_matches`, L1152; applied at L988). Result `MATCH_EXACT`.
3. What is left goes through `difflib.SequenceMatcher(autojunk=False)` (L583) over the source tokens and the
   extraction tokens joined by a delimiter token (L834). A matching block that starts at the start of an extraction
   gives `MATCH_EXACT` when it covers the whole extraction, else `MATCH_LESSER` (LX-5).
4. Fuzzy phase for the rest (L1066): a longest-common-subsequence table finds, for each achievable match count, the
   tightest source span; counts are tried from high to low until both gates of LX-3 pass. Result `MATCH_FUZZY`.
5. An extraction that passes nothing keeps `alignment_status`, `token_interval` and `char_interval` as `None` and
   is still returned (LX-6).

**LX-1** · langextract · `langextract/resolver.py` L58–59 · grade A (structure, not the values)
```text
_FUZZY_ALIGNMENT_MIN_THRESHOLD = 0.75
_FUZZY_ALIGNMENT_MIN_DENSITY = 1 / 3
```
- Does: the two thresholds of fuzzy alignment: at least 75% of the extraction's tokens found in order, and matched
  tokens at least one third of the source span they are spread over.
- For us: these values are for a quote the model typed, in the language of the source. Applied to a paraphrase they
  would fire on more than one true pair in ten: *measured* 10th percentile of the share of a statement's features
  found in its cited sentences is 0.72 (cross-language), 0.71 and 0.48 (same language). Copy the idea of two gates,
  not 0.75.

**LX-2** · langextract · `langextract/resolver.py` L197–202 · grade A
```text
Alignment Status Results:
- MATCH_EXACT: Perfect token-level match
- MATCH_LESSER: Partial exact match (extraction longer than matched text)
- MATCH_FUZZY: Best overlap window meets threshold (>=
fuzzy_alignment_threshold)
- None: No alignment found
```
- Does: alignment quality is a field on every result (enum at `langextract/core/data.py` L43–47), not a pass or
  fail of the run.
- For us: give each evidence row a field for lexical support (a share between 0 and 1, or `n/a` when the rule
  cannot judge), next to the existing `numbers_check` and `sentence_selected_by`.

**LX-3** · langextract · `langextract/resolver.py` L1437–1443 · grade A
```text
if span.matches == 0 or extraction_len == 0:
  return False
needed = math.ceil(extraction_len * threshold)
if span.span_len <= 0:
  return False
density = span.matches / span.span_len
return span.matches >= needed and density >= min_density
```
- Does: coverage gate and density gate together; density rejects matches scattered over a long span.
- For us: one gate alone is not enough either. Section 3 pairs "little of the statement is in the cited block" with
  "much of it is in another block"; the second gate is what keeps true pairs with low overlap silent.

**LX-4** · langextract · `langextract/resolver.py` L1314–1320 · grade A (adopted in the measured rule)
```text
@functools.lru_cache(maxsize=10000)
def _normalize_token(token: str) -> str:
  """Lowercases and applies light pluralisation stemming."""
  token = token.lower()
  if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
    token = token[:-1]
  return token
```
- Does: the whole normalisation of fuzzy matching is lowercase plus dropping a plural "s".
- For us: enough for Latin tokens inside Chinese notes ("MPNNs" in the paper, "MPNN" in the note).

**LX-5** · langextract · `langextract/resolver.py` L1044–1051 · grade A (parity)
```text
if extraction_text_len == n:
  extraction.alignment_status = data.AlignmentStatus.MATCH_EXACT
  exact_matches += 1
  aligned_extractions.append(extraction)
else:
  # Partial match (extraction longer than matched text)
  if accept_match_lesser:
    extraction.alignment_status = data.AlignmentStatus.MATCH_LESSER
```
- Does: exact match versus a match of only the beginning of the extraction.
- For us: not needed, because the model never types a quote.

**LX-6** · langextract · `langextract/resolver.py` L1106–1107 · grade A
```text
for extraction, group_index in index_to_extraction_group.values():
  aligned_extraction_groups[group_index].append(extraction)
```
- Does: aligned or not, every extraction is returned; the docstring says "its token interval is set to None"
  (L852), and the annotator stores all of them (`per_doc[text_chunk.document_id].append(extraction)`,
  `langextract/annotation.py` L444).
- For us: report, do not drop. A statement with weak support stays in the notes and is marked.

**LX-7** · langextract · `langextract/prompt_validation.py` L59–60 · grade A (tests)
```text
FAILED = "failed"  # alignment_status is None
NON_EXACT = "non_exact"  # MATCH_FUZZY or MATCH_LESSER
```
- Does: before any model call, the few-shot examples of the prompt are aligned against their own text
  (`validate_prompt_alignment`, L130) and a failure can stop the run (L258–263).
- For us: run the support check over the Skill's own worked example in the test suite; the example the agent
  imitates must pass every check the output must pass.

**LX-8** · langextract · `langextract/core/tokenizer.py` L148–151 · grade B (as written), A (our replacement)
```text
_LETTERS_PATTERN = r"[^\W\d_]+"
_DIGITS_PATTERN = r"\d+"
# Group identical symbols (e.g. "!!") but split mixed ones.
_SYMBOLS_PATTERN = r"([^\w\s]|_)\1*"
```
- Does: the default tokenizer takes a run of letters as one token, so an unspaced Chinese sentence is one token;
  the tokenizer for such scripts splits per character ("# CJK and Non-Spaced scripts require fragmentation.",
  L382) and needs the third-party `regex` module (`import regex`, L30). Their own example says to switch tokenizer
  for Japanese (`docs/examples/japanese_extraction.md` L5).
- For us: character bigrams over `[\u3400-\u4dbf\u4e00-\u9fff]` runs with the standard `re` module.

**LX-9** · langextract · `langextract/annotation.py` L434–438 · grade A (parity)
```text
aligned_extractions = resolver.align(
    resolved_extractions,
    text_chunk.chunk_text,
    token_offset,
    char_offset,
```
- Does: an extraction is aligned only against the chunk the model was shown, not the whole document.
- For us: `cited_unread_block` is the same idea (an anchor to a block that was never shown).

### 1.3 instructor: validating a quote, feedback on retry

**IN-1** · instructor · `examples/validators/citations.py` L9–15 · grade A (parity)
```text
def citation_exists(v: str, info: ValidationInfo):
    context = info.context
    if context:
        context = context.get("text_chunk")
        if v not in context:
            raise ValueError(f"Citation `{v}` not found in text")
    return v
```
- Does: the quote must be a substring of the context passed as validation context; the error text names the quote.
- For us: unnecessary, quotes are copied. The error wording is the model: name the item and what was not found.

**IN-2** · instructor · `examples/citation_with_extraction/citation_fuzzy_match.py` L37–38 · grade A (do not copy)
```text
# Replace the substring_phrase with the actual substring
self.substring_phrase = [text_chunks[span[0] : span[1]] for span in spans]
```
**IN-2b** · instructor · `examples/citation_with_extraction/citation_fuzzy_match.py` L78 · grade A (do not copy)
```text
self.answer = [fact for fact in self.answer if len(fact.substring_phrase) > 0]
```
- Does: a quote that is found is replaced by the source span; a quote that is not found is removed; a fact left
  without quotes is removed from the answer, silently.
- For us: silent removal again. The newer example in the same repo reverses it (IN-4).

**IN-3** · instructor · `examples/citation_with_extraction/main.py` L45–49 · grade B
```text
max_edits = min(3, len(quote) // 20)
if max_edits:
    pattern = f"(?:{regex.escape(quote)}){{e<={max_edits}}}"
    try:
        match = regex.search(pattern, context, regex.BESTMATCH, timeout=0.05)
```
- Does: repairs a nearly exact quote with an edit budget of one per 20 characters, at most 3, through the
  third-party `regex` module. The older file builds the pattern from the unescaped quote
  (`s = regex.search(f"({minor}){{e<={errs_}}}", major)`, `citation_fuzzy_match.py` L48), which breaks on any quote
  holding regex syntax.
- For us: not needed.

**IN-4** · instructor · `docs/examples/product_fact_provenance.md` L14–16 · grade A
```text
1. The source ID exists.
2. The quote appears exactly in that source.
3. The extracted value appears in the quote after case and whitespace normalization.
```
- Does: three local checks. The third is the closest thing in the four repos to a support check: the *value* the
  model extracted must occur in the quote it cites. "Unsupported facts stay in the result with an `unverified`
  status" (L18).
- For us: checks 1 and 2 we have. Check 3 is what section 3 generalizes from one value to every feature of a
  statement that can be matched without translation.

**IN-5** · instructor · `docs/examples/product_fact_provenance.md` L107–111 · grade A (scope statement)
```text
This check is intentionally strict. It catches missing sources, invented quotes,
and values that do not appear in the cited text. It does not prove that a source
document is correct, resolve conflicting supplier documents, or verify a
paraphrase. Those cases should stay unverified until a human or a separate
domain-specific check reviews them.
```
- Does: states the limit of deterministic checking.
- For us: keep the sentence in `NEEDS_HUMAN` after adding the support check, and name the new field "lexical
  overlap", never "faithful".

**IN-6** · instructor · `docs/examples/product_fact_provenance.md` L23–26 · grade A
```text
The example models compute `verified`, `status`, and `confidence` locally. These
fields are not requested from the model, so the model cannot mark its own claim
as verified. Here, `confidence` means the fraction of evidence items that passed
the deterministic checks. It is not a probability supplied by the LLM.
```
- Does: status fields are computed by code, never written by the model.
- For us: if the cheap audit is adopted, an agent's "保留" must not turn a weak pair into a verified one; record
  it as "weak overlap, confirmed by the agent".

**IN-7** · instructor · `docs/examples/self_critique.md` L58 · grade A (parity)
```text
raise a `ValidationError` with a helpful error message as it will be used as part of the self correction prompt.
```
- Does: the feedback on retry is the validator's error message ("By adding the `max_retries` parameter, we can
  retry the request with corrections. and use the error message to correct the output.", L112).
- Could not find: how the message is placed into the next request. The library core and
  `docs/concepts/reask_validation.md` are not in the sparse checkout.

**IN-8** · instructor · `docs/examples/exact_citations.md` L196–199 · grade A (as a warning)
```text
{
    "statement": "Jason Liu studied Computational Mathematics and physics in university.",
    "substring_phrase": ["university"],
},
```
- Does: in the documentation's own output a whole statement is "validated" by the one-word quote "university".
- For us: this is our blind spot shown from the other side. That a quote exists says nothing about support. (The
  same page defines the fields as `fact` and `substring_quote` at L34–35 and prints them as `statement` and
  `substring_phrase`: example and schema have drifted apart.)

**IN-9** · instructor · `docs/examples/medication_adherence.md` L35 · grade A (scope statement)
```text
Verbatim matching establishes that the words occur in the transcript. The reviewer checks that they support the extracted status.
```
- Does: assigns the support judgement to a human reviewer.

**IN-10** · instructor · `docs/examples/self_critique.md` L74–76 · grade C (cost)
```text
llm_validator(
    "don't say objectionable things", client=client, allow_override=True
)
```
- Does: a validator that is itself a model call, per field and per retry.

### 1.4 ragas: faithfulness prompts, metrics without a model

**RG-1** · ragas · `src/ragas/metrics/_faithfulness.py` L37 · grade A (wording only)
```text
instruction = "Given a question and an answer, analyze the complexity of each sentence in the answer. Break down each sentence into one or more fully understandable statements. Ensure that no pronouns are used in any statement. Format the outputs in JSON."
```
- Does: step 1 of the metric: a model call splits the answer into statements without pronouns.
- For us: our notes are already one statement per anchor. "No pronouns" matters for the support check: a statement
  that names its subject has features to match.

**RG-2** · ragas · `src/ragas/metrics/_faithfulness.py` L74 · grade A (wording), C (as a metric)
```text
instruction = "Your task is to judge the faithfulness of a series of statements based on a given context. For each statement you must return verdict as 1 if the statement can be directly inferred based on the context or 0 if the statement can not be directly inferred based on the context."
```
- Does: step 2: a second model call returns statement, reason and verdict (fields at L58–61) for every statement.
  The criterion is "can be directly inferred".
- For us: the criterion for the audit wording in section 3.7.

**RG-3** · ragas · `src/ragas/metrics/_faithfulness.py` L122–126 · grade A (wording)
```text
StatementFaithfulnessAnswer(
    statement="Albert Einstein was a genius.",
    reason="The context and statement are unrelated",
    verdict=0,
)
```
- Does: the few-shot example for our exact case, a statement whose context has nothing to do with it.

**RG-4** · ragas · `src/ragas/metrics/_faithfulness.py` L184–189 · grade A (parity)
```text
faithful_statements = sum(
    1 if answer.verdict else 0 for answer in answers.statements
)
num_statements = len(answers.statements)
if num_statements:
    score = faithful_statements / num_statements
```
- Does: the score is the share of supported statements. The newer version has the same three steps
  (`src/ragas/metrics/collections/faithfulness/metric.py` L116, L123, L127).

**RG-5** · ragas · `src/ragas/metrics/collections/response_groundedness/util.py` L33–37 · grade A (wording)
```text
A. If there is no context or no assertion or context is empty or assertion is empty, say 0.
B. If the assertion is not supported by the context, say 0.
C. If the assertion is partially supported by the context, say 1.
D. If the assertion is fully supported by the context, say 2.
You must provide a rating of 0, 1, or 2, nothing else.
```
- Does: a three-level verdict (not, partially, fully supported), asked of two differently worded judges and
  averaged, each with up to 5 retries (`max_retries: int = 5,`,
  `src/ragas/metrics/collections/response_groundedness/metric.py` L72).
- For us: the three levels map onto three actions of the audit (re-anchor or delete, narrow the statement, keep).
  Two judges and retries are not affordable.

**RG-6** · ragas · `src/ragas/metrics/quoted_spans.py` L53–55 · grade A (as a counter-example)
```text
# filter out spans shorter than min_len words
if len(span.split()) >= min_len:
    spans.append(span)
```
**RG-6b** · ragas · `src/ragas/metrics/quoted_spans.py` L114–117 · grade A (parity)
```text
span_norm = _normalize(span) if casefold else span
# check if the normalized span appears in the normalized sources
if span_norm and span_norm in normalized_sources:
    matched += 1
```
- Does: the one metric here that needs no model and no library: the share of quoted spans in an answer that occur
  in the sources after whitespace and case folding, for spans of at least 3 words.
- For us: a Chinese quote has no spaces, counts as one word and is skipped, so the metric is blind for Chinese
  without saying so. And "nothing to check" is scored 0.0 in this file (L119) and 1.0 in the newer class
  (`src/ragas/metrics/collections/quoted_spans/metric.py` L100–101). Lesson: report "not judgeable" as its own
  count, neither pass nor fail.

**RG-7** · ragas · `src/ragas/metrics/_context_recall.py` L176–179 · grade B
```text
_distance_measure: SingleTurnMetric = field(
    default_factory=lambda: NonLLMStringSimilarity()
)
threshold: float = 0.5
```
**RG-7b** · ragas · `src/ragas/metrics/_string.py` L94–96 · grade B
```text
return 1 - self.distance_measure_map[self.distance_measure].normalized_distance(
    reference, response
)
```
- Does: the lexical metrics with a threshold: similarity of whole strings by edit distance from the optional
  `rapidfuzz` library (L71), counted as a hit above 0.5 (`_context_recall.py` L219; `>=` in
  `src/ragas/metrics/_context_precision.py` L234, same default at L200). They compare a retrieved passage with a
  reference passage, that is, near-duplicates.
- For us: whole-string edit distance between a short statement and a long sentence, or across languages, measures
  length and script, not support. This is the only lexical threshold in the ragas files read; ROUGE and chrF return
  a score without one.

**RG-8** · ragas · `src/ragas/metrics/_context_entities_recall.py` L128–131 · grade A (the formula), C (the extraction)
```text
num_entities_in_both = len(
    set(context_entities).intersection(set(ground_truth_entities))
)
return num_entities_in_both / (len(ground_truth_entities) + 1e-8)
```
- Does: containment of entities, `| CN ∩ GN | / | GN |` (L98); the entities are listed by a model call per text
  (instruction at L31), and the examples show what an entity is: names and numbers (L40).
- For us: the score of section 3 is this formula with the model replaced by a regular expression. Names, numbers
  and identifiers are also exactly what survives translation.

**RG-9** · ragas · `src/ragas/metrics/_chrf_score.py` L50 · grade B
```text
score = self.corpus_chrf(hypotheses, references, **self.kwargs).score / 100
```
- Does: character n-gram F-score through `sacrebleu` (L21); ROUGE through `rouge_score` with a stemmer
  (`src/ragas/metrics/_rouge_score.py` L37). Character n-grams are the family our bigram overlap belongs to.

**RG-10** · ragas · `src/ragas/metrics/_faithfulness.py` L230–232 · grade C
```text
self.nli_classifier = AutoModelForSequenceClassification.from_pretrained(
    "vectara/hallucination_evaluation_model", trust_remote_code=True
)
```
- Does: replaces the verdict call by a downloaded classifier model.
- For us: no models besides the agent, no network.

## 2. What AnchorNote already does, and what it lacks

Read in `submission/scripts/an_verify.py` as it stands now (1015 lines; it grew during this work, so line numbers
are those of the current file).

| Reference practice | AnchorNote today | Verdict |
| --- | --- | --- |
| Citation key must exist (PQA-7) | `anchor_unknown_block` L581, `anchor_sentence_range` L606, as errors | ahead: error, not silent removal |
| Quote must occur in the source (LX, IN-1, RG-6b) | the program copies the sentence; the model never types it | ahead: the fault cannot occur |
| Value must occur in the quote (IN-4, check 3) | `number_not_in_evidence` L679, `number_not_in_source` L684, with extension to a neighbouring sentence (`anchor_extended`, L661) | parity for numbers only |
| Alignment restricted to what the model saw (LX-9) | `cited_unread_block` L693 | parity |
| Evidence type guards (PQA-9) | `anchor_reference_entry` L588, `anchor_equation` L594, `anchor_heading` L598, `section_anchor_outside` L928 | parity |
| Meaning-level cue | `direction_mismatch` L624; `findings_without_numbers` L848; `card_abstract_only` L837; `term_not_in_source` L949 | ours only |
| Honest exit (PQA-3, PQA-4) | `missing` with search receipts, `cannot_determine` | parity |
| Limit stated (IN-5) | `NEEDS_HUMAN` (AN-1) | parity |
| Status per item (LX-2, IN-6) | `numbers_check`, `sentence_selected_by` per evidence row | partial: no support field |
| Statement supported by the cited text | nothing for an explicit anchor | **the gap** |

**AN-1** · AnchorNote · `submission/scripts/an_verify.py` L84 · the limit as the program states it
```text
u"转述是否忠实于引文的含义（程序只核对数值、位置和方向词，不判断语义）",
```

**AN-2** · AnchorNote · `submission/scripts/an_verify.py` L214–219 · the overlap score that already exists
```text
score = 3.0 * len(seg_numbers & numbers) + len(seg_terms & _terms(text)) + 0.5 * len(seg_grams & _bigrams(text))
if best[0] <= 0:
return [1], "auto_weak"
```

**AN-3** · AnchorNote · `submission/scripts/an_result.py` L383–385 · what happens to a zero score
```text
weak = sum(1 for e in report["_book"].entries.values() if e["selected_by"] == "auto_weak")
if weak:
    add("needs_review", u"%d 条锚点只给了块号且找不到匹配句，引文取该块首句" % weak)
```

What these three show:

- A lexical overlap between statement and sentence is already computed, but only to *choose* a sentence for an
  anchor without a sentence number (`[@B037]`), and only inside the cited block. A zero score becomes one counted
  line in the result; `check` does not warn.
- *Measured*: the agent almost never writes that form. `sentence_selected_by` is `explicit` for 152 of 156, 16 of
  16, 71 of 74 and 46 of 46 evidence rows in the four runs; the rest are `whole` (one-sentence blocks);
  `auto_weak` occurs 0 times. So the existing signal never fires where the mistakes can be.
- `_terms` (pattern `_WORD` at L29) keeps Latin words of four letters or more without digits. It cannot see `KE`,
  `3BPA`, `rMD17`, `TiO2`, the tokens that carry most of the evidence in a Chinese note on an English paper.
- Nothing compares a statement with blocks *other* than the cited one, so nothing can say "the words of this
  statement are in B088, not in B079".

## 3. The mechanical support check that was measured

### 3.1 Which features can be matched without translation

All text is first normalized: NFKC (full-width forms, ligatures, mathematical italics such as 𝜂 become plain),
dash variants to `-`, thousands separators removed.

| Class | Rule | Match | Notes |
| --- | --- | --- | --- |
| Number | `(?<![A-Za-z_\d.])\d+(?:\.\d+)?(?!\d\|\.\d)`; trailing zeros trimmed; on the statement side integers up to 12 are skipped | equal value | in the product reuse `statement_numbers` and `evidence_numbers`, which also know number words, Chinese numerals and superscripts |
| Unit | no token of its own next to the number; the letters count as a Latin token when 3 or more characters, or 2 with a capital (`meV`, `GPU`, `eV`); `nm`, `K` are dropped | as Latin token | the number check already normalizes units and formats |
| Latin term, acronym, name | runs `[A-Za-z0-9]+(?:[-_/.+'][A-Za-z0-9]+)*`, split at the joiners; keep parts with a letter, 2 or more characters, not all-lowercase two-letter, not in a stop list of about 100 words | lowercase, plural `s` removed (LX-4) | covers acronyms (`MACE`), identifiers with digits (`3BPA`, `rMD17`), capitalized names (`Adam`, `Wu`), lowercase words kept in a Chinese sentence (`equivariant`) |
| Chemical formula | as Latin token (`tio2`, `ch3nh3pbi3`) | same | PDF text with a spaced subscript (`TiO 2`) does not match; the token then occurs nowhere in the paper and is ignored, so the cost is silence, not a false alarm. Optional refinement: match the raw formula against the block text with whitespace removed |
| Symbol | Greek letters and Å, `[\u0391-\u03a9\u03b1-\u03c9\u00c5]` after NFKC | same character | operators and signs such as ± ≤ × are not used: frequent and unstable in PDF text |
| Citation mark | `[17]`, `[5-7]`: the numbers inside are number features | equal value | weak, many blocks hold them |
| CJK bigram | overlapping pairs inside runs of `[\u3400-\u4dbf\u4e00-\u9fff]{2,}` | same pair | matches only when note and paper share the script |

A feature counts only if it occurs in at least one body block of the paper (types abstract, para, list, caption,
table, equation, footnote, code, figtext). That single filter makes the rule cross-language safe: in the Chinese
note on the English paper, 0 of 2867 statement bigrams occur in the paper (*measured*), so they drop out and the
Latin tokens decide alone.

How often the classes occur (*measured* on our own runs; the clones hold no bilingual statement and quote pairs:
a search for CJK characters finds none in `paper-qa`, `ragas` and `instructor`, and in `langextract` only tokenizer
tests and one Japanese example). Share of statements holding at least one token of the class:

| Run | Statements | Number | Formula | Identifier with digit | Acronym | Capitalized | Lowercase Latin | Greek | Citation mark | Any except number |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mace-blind-skill-2 (zh note, en paper) | 149 | 26% | 5% | 19% | 56% | 9% | 54% | 13% | 0% | 86% |
| mace-blind-1 (en note, en paper; statements are copies) | 19 | 21% | 0% | 11% | 58% | 37% | 100% | 5% | 32% | 100% |
| zh-blind-3 (zh note, zh paper) | 121 | 36% | 0% | 6% | 36% | 17% | 4% | 6% | 0% | 58% |
| zh-blind-4 (zh note, zh paper, traditional) | 56 | 16% | 16% | 12% | 59% | 5% | 4% | 9% | 0% | 64% |

Statements by number of in-paper features without bigrams (none / one / two / three or more): 20 / 23 / 18 / 88 of
149 (mace-blind-skill-2), 36 / 34 / 16 / 35 of 121 (zh-blind-3), 18 / 18 / 10 / 10 of 56 (zh-blind-4). With
bigrams the two Chinese-on-Chinese runs have 120 of 121 and 54 of 56 statements with two or more.

### 3.2 Score and rule in words

- Weight of a feature: `ln(1 + B / df)`, B = number of body blocks, df = number of body blocks holding it.
- Share of a statement in a text: weight of the statement's in-paper features found in the text, divided by the
  weight of all its in-paper features (containment, RG-8).
- Warn `anchor_unsupported` when all three hold:
  1. the statement has at least **2** in-paper features;
  2. its share in the cited block or blocks (whole blocks, all blocks of the anchor group together) is at most
     **0.10**;
  3. another body block has a share of at least **0.50**. That block is named in the hint.
- Scope is the block, not the sentence, on purpose: a statement whose subject is named one sentence earlier in the
  same block is close enough, and the number check extends within the block in the same way.
- Inputs: statement text without anchors and without the `【…】` label; text of the cited sentences (for the
  reported share only); text of the cited blocks; ids of the cited blocks; per body block its feature set; the
  count of blocks per feature. The last two are built once per paper from the index.

### 3.3 The rule in Python

This is the code that produced the numbers (`.tmp/oss/s3_support_rule.py`, comments shortened; standard library,
no syntax newer than Python 3.8). The rule proper is `weights`, `share` and `check`, 20 lines; `features` is the
tokenizer.

```python
import math, re, unicodedata

_STOP = set("""a an the of and or to in on at by for with from as is are was were be been it its this that these those
we our their not no but if than so such can may will has have had also only both each all any some more most very
about after before between through within while where when which over under into using used use based via per et al
etc vs fig figure table section eq paper study work result results method methods show shows shown data model models
respectively however thus""".split())
_RUN = re.compile(r"[A-Za-z0-9]+(?:[-_/.+'][A-Za-z0-9]+)*")
_NUM = re.compile(r"(?<![A-Za-z_\d.])\d+(?:\.\d+)?(?!\d|\.\d)")
_GREEK = re.compile(u"[\u0391-\u03a9\u03b1-\u03c9\u00c5]")
_CJK = re.compile(u"[\u3400-\u4dbf\u4e00-\u9fff]{2,}")

def features(text, strict=False, cjk=True):          # strict=True: the statement side
    text = unicodedata.normalize("NFKC", text or "")
    text = re.sub(u"[\u2010-\u2015\u2212]", "-", text)
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    out = set()
    for num in _NUM.findall(text):
        if strict and "." not in num and int(num) <= 12:
            continue
        out.add("n:" + (num.rstrip("0").rstrip(".") if "." in num else str(int(num))))
    for run in _RUN.findall(text):
        for part in re.split(r"[-_/.+']", run):
            low = part.lower()
            if not re.search("[A-Za-z]", part) or low in _STOP or len(part) < 2 or (len(part) == 2 and part.islower()):
                continue
            if len(low) > 3 and low.endswith("s") and not low.endswith("ss"):
                low = low[:-1]
            out.add("w:" + low)
    out.update("g:" + ch for ch in _GREEK.findall(text))
    if cjk:
        for run in _CJK.findall(text):
            out.update("c:" + run[i:i + 2] for i in range(len(run) - 1))
    return out

def weights(statement, df, n_blocks, cjk=True):      # only features that occur somewhere in the paper
    return dict((tok, math.log(1.0 + float(n_blocks) / df[tok]))
                for tok in features(statement, strict=True, cjk=cjk) if df.get(tok))

def share(weight, feats):
    total = sum(weight.values())
    return sum(w for tok, w in weight.items() if tok in feats) / total if total else 0.0

def check(statement, cited_sentences, cited_blocks, cited_ids, block_feats, df,
          min_tokens=2, max_block=0.1, min_other=0.5):
    weight = weights(statement, df, len(block_feats))
    if len(weight) < min_tokens:
        return None                                   # too little to judge: stay silent
    in_block = share(weight, features(cited_blocks))
    other, where = max([(share(weight, f), bid) for bid, f in block_feats.items() if bid not in cited_ids]
                       or [(0.0, None)])
    if in_block <= max_block and other >= min_other and other > in_block:
        return {"in_sentence": share(weight, features(cited_sentences)), "in_block": in_block,
                "better_block": where, "better_share": other, "tokens": sorted(weight)}
    return None

# once per paper:  block_feats = {block id: features(block text)} for body blocks
#                  df = collections.Counter(tok for f in block_feats.values() for tok in f)
```

Proposed message, in the format `check` already prints:

```text
[anchor_unsupported] notes.sections[3].points[2]: 这句话里能在原文定位的词（MACE、rMD17、RMSE）在所引的 B079 里几乎没有，却集中在 B088 → 先 show --blocks B088 核对并改锚；若所引句只是用了代词或换了说法，保留即可
```

### 3.4 Measurement

Method (*measured*, `s3_sim.py`, 3.8 seconds for everything):

- Pairs are rebuilt from `output/notes.json` of four finished runs: every stretch of note text in front of a group
  of evidence tags, with the blocks and sentences those tags resolved to. Contract fields are not included.
- "True pairs" are the pairs as the agent wrote them. They are assumed correct; nobody checked them by hand.
- Wrong anchors are simulated by replacing the cited block with another body block, exhaustively and without
  sampling: every other block ("random"), the block before and the block after in reading order ("neighbour"), and
  every other block of the same section ("same section"). A wrong anchor counts as detected when the rule fires.
  Rates are averaged over all pairs, including those the rule cannot judge.
- Self-test in every run: each row scores 1.0 against its own text, and a fresh computation reproduces the stored
  share; 0 bad rows. `check()` above gives the same decisions as the grid on all four runs.

Result for the recommended rule (2 features, 0.10, 0.50). Features: numbers, Latin tokens, Greek letters and CJK
bigrams; for the two MACE runs the bigrams change nothing, row by row.

| Run | Pairs | Of them without a checked number | Eligible (2 or more in-paper features) | False alarms on true pairs | Detected: random / neighbour / same section | Same, pairs without a number |
| --- | --- | --- | --- | --- | --- | --- |
| mace-blind-skill-2 (zh note, en paper) | 149 | 111 | 106 (71%); 68 of 111 | 0 / 149 | 54.5% / 37.6% / 35.5% | 44.0% / 27.9% / 27.5% |
| mace-blind-1 (en note, en paper; copies) | 19 | 15 | 19 (100%) | 0 / 19 | 79.0% / 50.0% / 51.9% | 79.9% / 53.3% / 56.0% |
| zh-blind-3 (zh note, zh paper) | 121 | 78 | 120 (99%); 77 of 78 | 0 / 121 | 78.3% / 56.6% / 49.8% | 76.4% / 52.6% / 47.2% |
| zh-blind-4 (zh note, zh paper, traditional) | 56 | 47 | 54 (96%); 45 of 47 | 0 / 56 | 76.8% / 69.6% / 64.2% | 75.1% / 74.5% / 64.2% |

Zero false alarms in 345 pairs bounds the rate at about 0.9% with 95% confidence (3 / 345), no better.

Other thresholds, same features, 2 features required (false alarms; detected random / neighbour / same section):

| Share allowed in cited block | mace-blind-skill-2 | mace-blind-1 | zh-blind-3 | zh-blind-4 |
| --- | --- | --- | --- | --- |
| 0.00 | 0; 50.1 / 29.2 / 29.1 | 0; 58.3 / 28.9 / 30.9 | 0; 52.0 / 36.4 / 28.1 | 0; 34.9 / 17.9 / 23.1 |
| **0.10** | 0; 54.5 / 37.6 / 35.5 | 0; 79.0 / 50.0 / 51.9 | 0; 78.3 / 56.6 / 49.8 | 0; 76.8 / 69.6 / 64.2 |
| 0.20 | 0; 59.8 / 43.6 / 44.9 | 0; 89.6 / 65.8 / 65.6 | 0; 91.2 / 75.2 / 68.0 | 0; 89.4 / 88.4 / 84.3 |
| 0.34 | 0; 64.3 / 52.3 / 52.5 | 0; 97.3 / 78.9 / 82.0 | 0; 96.5 / 92.1 / 87.0 | 2 of 56; 93.4 / 91.1 / 92.1 |
| 0.50 | 2 of 149; 67.6 / 60.1 / 60.2 | 0; 99.2 / 89.5 / 93.7 | 1 of 121; 98.3 / 97.5 / 95.5 | 3 of 56; 94.2 / 93.8 / 95.3 |

Why 0.10 and not 0.20: at 0.20 the count is still 0, but one true pair of zh-blind-4 has a block share of 0.15 and
stays silent only because no other block reaches 0.50. At 0.10 every true pair with two or more features is above
the line by itself (lowest block shares: 0.38, 0.34, 0.15).

Why 2 features and not 1: with one feature allowed, true pairs fire in three of the four runs, all of one kind.

| Run, features | Fires with 1 feature allowed (0.10) | What fired |
| --- | --- | --- |
| mace-blind-skill-2 | 0 / 149 (detection rises to 67.9 / 45.6 / 45.1) | nothing |
| zh-blind-3, without bigrams | 3 / 121 | three statements whose only token is `KE`; the cited sentences say "该指标" or define L and N |
| zh-blind-3, with bigrams | 1 / 121 | "；公式见公式块", one bigram, citing an equation block |
| zh-blind-4, without bigrams | 1 / 56 | a knowledge point on LHE whose statement names only `IPCE`; the subject is in the `term` field |
| zh-blind-4, with bigrams | 1 / 56 | "，並以結語收束", one bigram |

What the Latin tokens alone can do on a Chinese paper (bigrams switched off, 2 features, 0.10), as an estimate of a
cross-language note on a paper with few Latin terms: zh-blind-3 eligible 51 of 121, 0 false alarms, detected 38.8 /
34.3 / 31.6, and for pairs without a number only 15.5 / 12.8 / 10.6; zh-blind-4 eligible 20 of 56, 0 false alarms,
29.1 / 20.5 / 25.0 and 17.1 / 12.8 / 14.0. Cross-language coverage depends on how much Latin text the note keeps:
71% eligible on the MACE paper, about 40% here.

How true pairs look to the score (share of the statement's features found in the *cited sentences*):

| Run | Lowest | 5th percentile | 10th percentile | 25th percentile | Median | Cited block is the best-scoring block |
| --- | --- | --- | --- | --- | --- | --- |
| mace-blind-skill-2 (pairs with a feature: 129) | 0.30 | 0.59 | 0.72 | 1.00 | 1.00 | 123 of 129 (95%) |
| zh-blind-3, with bigrams (121) | 0.00 | 0.41 | 0.71 | 0.87 | 0.95 | 117 of 121 (97%) |
| zh-blind-4, with bigrams (56) | 0.00 | 0.22 | 0.48 | 0.84 | 0.92 | 49 of 56 (88%) |

The last column also says how good the hint is: when the rule names "the block where the words are", that block is
the right one in about 9 cases of 10.

### 3.5 Where the rule must stay silent, and its false-alarm cases

Silent by construction:

- Fewer than 2 in-paper features. That is 43 of 149 statements (29%) in the cross-language run, 1 of 121 and 2 of
  56 in the same-language runs. Report them as "not judgeable" (RG-6), not as passed.
- Cross-language notes: bigrams never occur in the paper and drop out. A statement written entirely in Chinese
  about an English paper cannot be judged.
- Short statements and fragments ("；公式见公式块").
- Features that occur nowhere in the paper: translated terms, the reader's own abbreviations, a formula whose
  subscripts are spaced in the PDF text.
- Recommended in addition (not simulated): skip a pair whose cited block is an equation (already warned by
  `anchor_equation`; its text layer is unreliable) or carries the `ocr` flag.

False-alarm cases, most likely first:

1. Subject carried by context. The note names the method (`KE`, `IPCE`, `MACE`), the cited block says "the model",
   "该指标", "it". All six fires in the table of section 3.4 with one feature allowed are of this kind or
   fragments. Requiring two features removed them here; a statement with two context-only names would still fire.
   The hint therefore ends with the exit "若所引句只是用了代词或换了说法，保留即可".
2. Knowledge points: the subject is in `term`, not in the statement. Prepend term and aliases to the statement
   before computing features (*inferred* to remove the LHE case; not run).
3. Abbreviation against full form: the note writes `GNN`, the cited block "graph neural network", and `GNN` occurs
   elsewhere. The index already holds the pairs the paper states (`abbreviations`); treat both forms as one feature
   (*inferred*, not run).
4. A statement that joins two places and cites one. Half of its features are missing; the share stays well above
   0.10, so it is silent.
5. Extraction noise in the cited block (a word hyphenated across lines, a spaced formula) while a clean block
   elsewhere holds the tokens.
6. Simplified note on a traditional-character paper, or the reverse: pairs with a differing character drop out,
   shared pairs still match (*inferred*; not measured, the agent wrote traditional characters in zh-blind-4, where
   87% of statement bigrams occur in the paper).

What the rule misses: a wrong anchor to a block on the same topic. Neighbouring blocks share vocabulary, so
detection there is 28% to 75% where random blocks give 44% to 80%. Real mistakes are probably nearer the
neighbour figure (*inferred*). And a statement that uses the right words to say the wrong thing passes; that
remains under `NEEDS_HUMAN`.

### 3.6 Numbers from the interrupted session: what stands and what does not

- **Invalid**: the detection rates printed by the first weighted simulation for mace-blind-skill-2 (random 78% to
  82%, same section 76% to 79%, neighbour 74% to 81%). The function that scored a simulated wrong anchor was
  defined inside the loop over rows and called after the loop, so every row was scored with the tokens and weights
  of the last row.
- **Valid, but for another rule**: the false-alarm counts of that run (0, 0, 0, 1, 0, 5, 5 of 149) were computed
  inside the loop with each row's own values; they belong to a rule that looked at the cited sentences only. The
  rates of the re-run just before the interruption (random 74% to 80%, same section 59% to 69%, neighbour 58% to
  69%) used each row's own tokens, but scored one random *sentence* of the wrong block and drew 40 samples; they
  are higher than the table above because a single sentence shares less than a whole block.
- **Valid**: the unweighted trial (count of tokens with a frequency cap) and the class frequencies of the first
  session; the frequencies were recomputed here and differ by at most 4 points because the tokenizer and the splitting of statements changed.
- The Chinese-on-Chinese runs had no numbers before; the first attempt stopped with an error.
- Everything in sections 3.1 to 3.5 comes from one run of `s3_sim.py` on 2026-12-01 with the self-test above.

### 3.7 The cheap audit: K weakest pairs in one model turn

Ranking instead of deciding uses the score where it is strong. *Measured*: replace 5 anchors by random blocks and
sort all judgeable pairs by share in the cited sentences, weakest first (300 trials):

| Run | Of the 5 replaced, among the 8 weakest | Among the 12 weakest |
| --- | --- | --- |
| mace-blind-skill-2 (pairs with 1 or more features ranked) | 79% | 80% |
| mace-blind-skill-2 (2 or more) | 68% | 69% |
| mace-blind-1 | 100% | 100% |
| zh-blind-3, with bigrams | 97% | 99% |
| zh-blind-4, with bigrams | 98% | 100% |

The cross-language ceiling is the 13% of statements with no feature at all. More than 8 lines buy almost nothing.

Wording to print (6 lines of instruction), then the pairs:

```text
【证据抽查】下面 8 对“笔记句 ⇄ 所引原文句”是程序算出的词面重合最低的几对，不代表有错。逐对判断：只凭这句原文，能否直接得出这句笔记？
- 能：回“保留”，不要改动。
- 只能得出一部分：把笔记句收窄到原文句能支撑的范围，锚点不动。
- 不能，但原文别处有依据：用 find 找到那一句并改锚；括号里的候选块只是线索。
- 全文都找不到依据：删掉这句，或按规则写进 missing；不要为了留住这句话去凑锚点。
每对只回一行：序号 + 保留 / 收窄 / 改锚 / 删除 + 新锚点（如有）。原文句由程序逐字复制，不要改写引文。
```

```text
3. notes.card.methods  重合 0.00（所引块 0.00；候选 B057 0.92）
   笔记：用参考文献之间存在引用关系的数量 L 和参考文献数量 N 计算 KE
   原文 B022.3：其中，L 表示论文 v 的参考文献之间存在引用关系的数量，N 表示论文 v 的参考文献数量。
```

Where the wording comes from: the criterion "只凭这句原文，能否直接得出" is RG-2 ("can be directly inferred based
on the context"); the three grades and their actions are RG-5 (not, partially, fully supported); "不代表有错" and
"保留" first are the exit of PQA-3 and PQA-4; "不要为了留住这句话去凑锚点" answers IN-8; the one-line reply
keeps the output small; the status stays computed by the program (IN-6).

Cost (*inferred* from text lengths, not run with an agent): 8 pairs of about 40 + 60 + 200 characters and the
instruction are about 2.6 KB, roughly 1,300 to 1,600 tokens of input; the reply is 8 short lines. Printed inside a
`check` round that happens anyway it adds no request; printed after a clean check it adds one.

## 4. Recommendations, ranked

### Adopt now

| # | What | Reason | Risk |
| --- | --- | --- | --- |
| 1 | Warning `anchor_unsupported` in `verify`, per anchor group, with the rule of section 3.2 (2 features, 0.10, 0.50) and the hint naming the better block | Closes the stated blind spot; 0 false alarms on 345 true pairs; catches 44% (cross-language) to 75–80% (same language) of random wrong anchors on statements without numbers; cost under a second | The bound on false alarms is 0.9%, not zero; thresholds were chosen and scored on the same four runs; warnings compete for the 18 printed lines, so itemize at most 3 and add one summary line |
| 2 | One field per evidence row and one summary line: lexical overlap of the statement with its quote, or `n/a`; in `check` for example `support: 106 judged, 0 weak, 43 not judgeable` | A status on every item instead of a hidden pass (LX-2, IN-6, RG-6); makes the limits of the rule visible | A reader may take 1.00 for "faithful": name it overlap and keep the `NEEDS_HUMAN` sentence |
| 3 | For knowledge points, add `term` and aliases to the statement before computing features | Removes the one false alarm of that kind seen; more statements become judgeable | None seen; not run |
| 4 | Replace `_terms` by the Latin tokenizer of section 3.3 in `choose_sentences` as well | The present pattern drops `KE`, `3BPA`, `TiO2`; better sentence choice for anchors without a sentence number | Changes which sentence is chosen in existing expected outputs; the form is rare (0 `auto` rows in four runs), so the effect is small both ways |
| 5 | Tests: a fault case "anchor moved to an unrelated block" in the fault benchmark, and the worked example must score 1.0 (LX-7) | Keeps the rule honest when the index or tokenizer changes | None |

### Later, after a trial on more runs

| # | What | Reason to wait | Risk |
| --- | --- | --- | --- |
| 6 | The cheap audit of section 3.7 | Ranking recall is high (79% to 100% in the 8 weakest), but how an agent reacts was not measured: it may rewrite faithful paraphrases or move correct anchors | About 1.5k tokens and possibly one more request out of 64; one of the three check rounds |
| 7 | Threshold 0.20 when the statement has CJK bigrams in the paper | Plus 11 to 20 points of detection at 0 false alarms here, but one true pair sits at 0.15 | False alarms on terse same-language notes |
| 8 | Allow a single feature when it is rare (in 1 or 2 blocks) | 23 of 149 cross-language statements have exactly one feature; the four single-token fires (`KE` three times, `IPCE` once) had a frequent subject token, the other two were fragments | Untested |
| 9 | Treat an abbreviation and its full form from the index as one feature | Removes false-alarm case 3 | Untested; the table holds only pairs the paper states in "full (ABBR)" form |
| 10 | Extend the evidence to the sentence of the same block that holds the features, as `anchor_extended` does for numbers | Seen once in 345 pairs (cited sentence at most 0.10, block at least 0.50) | Low value; longer quotes |
| 11 | Skip rules for equation and OCR blocks; a hint that a statement should name its subject (RG-1) | Not simulated; `SKILL.md` has no room, so only as hint text | None |

### Do not adopt

| # | What | Why |
| --- | --- | --- |
| 12 | A model or classifier as judge of every statement: ragas faithfulness (two calls per answer, RG-1, RG-2), two judges with retries (RG-5), a downloaded classifier (RG-10), instructor's model validator (IN-10), paper-qa's summary call per chunk (PQA-11) | Cost against 64 requests; no models besides the agent; the judge would be the same model that wrote the note |
| 13 | Letting the model type quotes and repairing them (LX, IN-3) | We never have the problem; needs the `regex` module; the older example builds a pattern from raw text |
| 14 | Silent removal of a bad citation or an unsupported fact (PQA-7, IN-2b) | Hides the fault from agent and reader; our errors must stay visible |
| 15 | Whole-string edit distance with a fixed 0.5 (RG-7), word Jaccard (PQA-12) | Measures length and script, not support; needs `rapidfuzz`; useless across languages |
| 16 | langextract's 0.75 as a pass mark for paraphrases (LX-1) | Would fire on more than 10% of true pairs (10th percentile 0.48 to 0.72) |
| 17 | Counting words by `split()` for any limit or eligibility (RG-6, PQA-12) | One Chinese sentence is one word |
| 18 | Scoring "nothing to check" as pass or as fail (RG-6) | Both conventions exist in one repo; print the count of statements that could not be judged |

## 5. Limits of this work

Not read:

- paper-qa: `agents/` beyond search hits, `llms.py`, `clients/` except two lines found by search, tests and docs.
  How the agent decides `has_successful_answer` is known only from the tool docstring (`agents/tools.py` L424–425).
- langextract: `tests/` (including `fuzzy_alignment_cases_test.py`, which would show the intended fuzzy cases),
  `benchmarks/fuzzy_benchmark.py`, `extraction.py`, `core/format_handler.py`, providers, visualization. The default
  `max_char_buffer` quoted is the annotator's (`annotation.py` L213); the public entry point may set another.
- instructor: the library itself is not in the checkout. How a validation error reaches the next request is taken
  from documentation text (IN-7). The runnable examples that the docs point to (`examples/product_fact_provenance`,
  `examples/medication_adherence`, `examples/claim-extraction`) are absent, so IN-4 to IN-6 rest on the
  documentation page, not on code.
- ragas: `ragas/prompt` is not in the checkout, so how instruction and examples are assembled into the final prompt
  was not seen. Listed but not read: `_factual_correctness.py`, `_noise_sensitivity.py`, `_summarization.py`,
  `_answer_correctness.py`, `_nv_metrics.py`, `_bleu_score.py`.
- AnchorNote: only `an_verify.py` (first read at 934 lines, now 1015; the checks added in between were seen only
  through a search for issue codes) and 24 lines of `an_result.py`. `SKILL.md` and the references were not opened.

Inferred, not measured:

- That the true pairs are correct. A fire on a "true pair" could be a real mistake of the agent; the ones looked at
  were not.
- That simulated wrong anchors resemble real ones. Real mistakes are likely nearer to the neighbour and
  same-section figures than to the random figure.
- The behaviour for a simplified note on a traditional paper, an English note on a Chinese paper, OCR blocks, and
  anchors to tables; none occurs in the four runs as a separate case.
- The effect of prepending knowledge-point terms, of abbreviation expansion, and of the skip rules.
- Any effect of the audit wording on an agent, and its token cost.

Measured, with these limits:

- Four runs, three papers (MACE twice, one Chinese bibliometrics paper, one Chinese review in traditional
  characters), one agent. 345 pairs, of which 19 are copies of their quotes. `runs/mace-blind-base-2` was not used:
  it has no `notes.json`.
- No held-out data: the thresholds were chosen on the pairs they are reported on.
- The simulation rebuilds pairs from `notes.json`; it does not call the product's `verify`, and contract fields
  are not covered.
- A detection figure is an average over every possible wrong block, not over an observed distribution of mistakes.

Excerpt check: `python .tmp/oss/s3_verify_report.py` compares every excerpt block under a lesson header with the
cited lines of the cited file. Result at the time of writing: see the last line of this file.

Excerpt check result (run after the last edit): 47 excerpt blocks, 0 mismatches, none longer than 8 lines.
