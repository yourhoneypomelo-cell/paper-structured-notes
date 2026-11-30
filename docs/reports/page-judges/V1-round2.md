# V1, round 2: the same 15 pages after the program was changed

Independent review in the worker role, under the rules of round 1: I did not read the program's code, its tests, `docs\`, `tools\` or `submission\`, did not run `ws`, used no network, and wrote only this file. I was not told what was changed. `V1.md` is untouched.

- Date: 2026-12-01
- Pages: the same 15 pages of 7 papers. The program now lists 265 blocks on them (266 in round 1). Block numbers have shifted. The numbers below are the new ones; I matched blocks by their text.
- Material: the rebuilt page pictures and `python .tmp/review/judge/page_blocks.py <paper> <page> --full`. I read every picture again and ran the command again for every page.
- How I compared with round 1: for each of the 69 findings I looked at the place again on the new picture and in the new block text. A program check then confirmed, finding by finding, whether the text quoted in `V1.md` still occurs in the new block text. To find new faults I compared the number of blocks of each type per page with round 1, listed every word with a hyphen and every "- " sequence in the prose blocks, listed the prose blocks that start in lower case or end without punctuation, and compared the 30 sentences of round 1 again.
- "(text only)" marks block text of a neighbouring page of which I have no picture.

Result in short: of the 69 findings, 15 are gone, 47 are still there, 6 have changed and 1 is worse. There is 1 new finding. 55 findings are left: 3 high, 32 medium, 20 low (round 1: 6 high, 39 medium, 24 low). One page is clean now (lostmiddle 2).

What went away: paragraphs that cross a page break are joined (5 more than before), the two paragraphs that were joined to foreign text are right, the table header no longer stands inside a sentence, the page footer of 3dgs is dropped, formula pairs carry both numbers in their label, and 18 of the 22 words that had lost their hyphen have it back. What did not move: formulas mixed with prose, text inside figures, table notes and footnotes, references, merged paragraphs, and the low character faults other than hyphens.

How I use the four states:

- `gone`: the page and the program now agree at that place.
- `still there`: unchanged.
- `changed`: different but still wrong. This includes findings of which one part is gone and another part is unchanged; the row says which.
- `worse`: the fault at that place is more severe than in round 1.

Severity is used as in round 1. "sev. R1" is the severity of round 1, "sev. now" the severity of what is left.

## 1. The 69 findings of round 1

In the column "now", quoted text is copied from `page_blocks.py`. `^` is the program's mark for a raised run, `�` is printed by `page_blocks.py`, ` | ` inside a quote is the program's cell separator.

| # | paper | page | cat. | sev. R1 | finding of round 1, in a few words | state | now | sev. now |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F01 | resnet | 3 | j | low | "34- layer": space after a line-end hyphen | still there | B048: "Our 34- layer baseline has 3.6 billion FLOPs" | low |
| F02 | resnet | 3 | j | low | "H(x) −x": no space after the minus sign | still there | B031: "H(x) −x (assuming", "F(x) := H(x) −x." | low |
| F03 | resnet | 3 | i | low | Footnote number fused to the word; block listed under section 3.2 | still there | B038: "2This hypothesis, however, …", listed under 3.2 | low |
| F04 | resnet | 5 | f | high | Table 1 in a left and a right half; the right half without row names | changed | B069 is one table of 21 lines (29 before). Right now: one header line with all five networks; "conv1 \| 112×112 \| 7×7, 64, stride 2"; the FLOPs row holds all five values; for conv3_x to conv5_x the line with the row name holds the multipliers of all five networks. Still wrong: the header has 6 cells ("layer name output size" is one cell), the value rows have up to 15; each of conv2_x to conv5_x is spread over 4 lines with the row name on one of them, the 1st for conv2_x and the 3rd for the others, so the line with the conv2_x multipliers has no row name; "1×1" of the pooling row stands in the first cell; 16 "�" and 48 private-use characters stand where the page has brackets. Row text in section 4 (i) | medium |
| F05 | resnet | 5 | j | low | Underscore printed as a space: "conv2 x", "conv3 1" | still there | B069: "conv2 x" to "conv5 x"; B070: "conv3 1, conv4 1, and conv5 1" | low |
| F06 | resnet | 5 | j | low | "34- layer residual nets" | still there | B076: "18-layer and 34- layer residual nets" | low |
| F07 | resnet | 5 | d | medium | Last paragraph of the page not joined to its rest on p. 6 | still there | B078 is "Second, compared to its plain counterpart, the 34-layer", not marked as running over pages. B087 on p. 6 still begins "ResNet reduces the top-1 error by 3.5%" (text only) | medium |
| F08 | resnet | 5 | i | low | Footnote number fused: "3We have experimented" | still there | B079 | low |
| F09 | resnet | 7 | j | low | "101- layer" | still there | B098: "We construct 101- layer and 152-layer ResNets" | low |
| F10 | resnet | 7 | d | medium | Last paragraph ("… deep and thin") not joined to its rest on p. 8 | gone | B111 is marked "runs over pages 7-8", drawn "(1/2)", and reads "… than other deep and thin networks such as FitNet [35] and Highway [42] (Table 6), yet is among the state-of-the-art results (6.43%, Table 6)." The p. 8 half is judged from the text | – |
| F11 | resnet | 7 | i | low | Footnote number fused: "5With an initial learning rate" | still there | B112 | low |
| F12 | informer | 3 | g | medium | Formula (1) typed para, its index "j" a second para; no label Eq. (1) | still there | B033 para "� k(qi, kj) A(qi, K, V) = … , (1) �"; B034 para "j" | medium |
| F13 | informer | 3 | d | medium | Lemma 1 in three blocks | still there | B045 para ends "+ ln LK. When"; B046 equation "LK j=1{qik⊤"; B047 para "qi ∈K, it also holds." | medium |
| F14 | informer | 3 | j | medium | Root sign before "Softmax" and before the word "selects" | still there | B032: "= √ Softmax(QK⊤/ d)V"; B035: "k(qi, kj) √ selects". The same displaced root signs stand in B038 ("divergence √ √ KL(q\|\|p) = …") and in B045 ("≤ √ √ maxj{…"). Round 1 did not list these two blocks; they are not counted separately | medium |
| F15 | informer | 3 | j | medium | Bar of Q̄ and M̄ lost | still there | B043: "where Q is a sparse matrix"; B050: "from them as Q.", "the M(qi, K)" | medium |
| F16 | informer | 3 | j | low | "selfattention" in two blocks | gone | B036: "the cyclical pattern in self-attention and forces"; B043: "makes the ProbSparse self-attention only need" | – |
| F17 | informer | 4 | j | low | "multihead", "dotproducts", "“starttoken”" | changed | One of the three is right now: B059 "two identical multi-head attention layers". Unchanged: B061 "masked dotproducts to −∞", B062 "as “starttoken”, and feed" | low |
| F18 | informer | 4 | j | low | Exponent not marked: "∈RLx×dmodel" | still there | B054: "X^t en ∈RLx×dmodel" | low |
| F19 | informer | 8 | d | high | Paragraph from p. 7 joined to the two notes of Table 5; its real rest a block of its own | gone | B106 "runs over pages 7-8" reads "… The LogTrans gets OOM in extreme cases because its public implementation is the mask of the full-attention, …"; its second part is drawn on that paragraph under Figure 5. The two notes are a block of their own now (N1) | – |
| F20 | informer | 8 | f | high | Table 5: header cells "336" and "480" missing | still there | B107: the first row is "Prediction length", one cell. "336" and "480" of that row stand in no block | high |
| F21 | informer | 8 | f | medium | Table 6: the offset row is one cell short | still there | B110: "Prediction offset \| +0 \| +12 \| …" has 11 cells, the value rows have 12 | medium |
| F22 | informer | 8 | i | medium | Notes of Table 6 typed para, both in one block | still there | B111: "1 Informer§ replaces … 2 The ‘-’ indicates …" | medium |
| F23 | informer | 8 | h | medium | Text of Figure 5 typed table, list, table, para | still there | B113 table (7 lines), B114 list "1 Reformer 2", B115 table, B116 para | medium |
| F24 | informer | 8 | j | low | "selfattention mechanism" twice; "(the ⋆in Table 4)" | changed | The hyphen is right now: "self-attention mechanism" in B121 and B123. Unchanged: "(the ⋆in Table 4)" in B121 | low |
| F25 | sd3 | 3 | g | medium | Prose lines inside five equation blocks; two paragraphs cut inside a sentence | still there | B021 "For a0 = 1, … the marginals, pt(zt) = …"; B026 "… While regressing ut with the Flow Matching objective …"; B030 "To convert the loss … into (5) …"; B032 "… we can rewrite Equation (^9) as …"; B036 "Kingma & Gao (2023)): …". B031 ends "With t", B035 ends "(following" | medium |
| F26 | sd3 | 3 | g | medium | No label for (4) and for (6) | gone | The labels are "Eq. (4)-(5)" (B024) and "Eq. (6)-(7)" (B026), also on the picture. Each pair is still one block; the prose line between (6) and (7) belongs to F25 | – |
| F27 | sd3 | 3 | g | medium | Formulas (11), (12) and a prose line typed table | still there | B034 table, 11 lines; no label Eq. (11) or Eq. (12) | medium |
| F28 | sd3 | 3 | g | medium | Formula (14) inside a para | still there | B043: "… of the form zt = x0 + btϵ (14) where (Kingma & Gao, 2023) …" | medium |
| F29 | sd3 | 3 | j | low | "LCF M" | still there | B037, B042 | low |
| F30 | sd3 | 7 | d | high | Header row of Table 4 inside a body sentence | gone | B111 reads "… This is due to the oftentimes simplistic nature of the human-generated captions …" and is drawn in two parts | – |
| F31 | sd3 | 7 | f | medium | Table 4 without header; its header rows outside the table | changed | The second header row left the body paragraph and is a para of its own, B113 "success rate [%] success rate [%]", after para B112 "Original Captions 50/50 Mix". Table B114 still begins "Color Attribution \| 11.75 \| 24.75" and has no header | medium |
| F32 | sd3 | 7 | d | high | Paragraph joined to figure text of p. 8 | gone | B118 "runs over pages 7-9" reads "… a special case of MM-DiT with one shared set of weights for all modalities. Finally, we consider the UViT …". Pages 8 and 9 are not pictured: judged from the text | – |
| F33 | lostmiddle | 2 | j | low | Five words without their hyphen | gone | "multi-document" (B017), "key-value" (B018, B021), "query-aware" (B019), "training-time" (B020) | – |
| F34 | lostmiddle | 5 | h | medium | Panel titles and axis titles of Figure 5 typed para | still there | B058 para, B060 para | medium |
| F35 | lostmiddle | 5 | d | medium | "(16K).⁵ GPT-3.5-Turbo …" not joined to its beginning on p. 4 | gone | B057 "runs over pages 4-5", drawn "(2/2)": "Closed models. We use the OpenAI API to experiment with GPT-3.5-Turbo and GPT-3.5-Turbo (16K).^5 GPT-3.5-Turbo has …" | – |
| F36 | lostmiddle | 5 | d | medium | Last paragraph ("These results") not joined to its rest on p. 6 | gone | B069 "runs over pages 5-6": "… in Figure 5). These results indicate that extended-context models are not necessarily better …". The p. 6 half is judged from the text | – |
| F37 | lostmiddle | 5 | i | medium | Footnotes 5 and 6 in one block | still there | B066: "5We use the 0613 OpenAI model versions. 6We also evaluate …" | medium |
| F38 | lostmiddle | 5 | j | low | Seven hyphen faults | changed | Four are right now: "multi-document" (B062, B064, B066), "closed-book" (B065). Unchanged: "Ushaped" (B065), "Claude- 1.3" (B057), "GPT-3.5- Turbo’s" (B065) | low |
| F39 | 3dgs | 5 | h | medium | Labels inside Figure 3 typed para | still there | B070 para: "Shrunken Original Gaussians" | medium |
| F40 | 3dgs | 5 | d | medium | Two paragraphs in one block | still there | B083: "… illustrated in Fig. 4. For small Gaussians …" | medium |
| F41 | 3dgs | 5 | d | medium | Last paragraph ("… every N = 3000") not joined to its rest on p. 6 | worse | Joined now: B085 "runs over pages 5-6", drawn "(1/3)". But the joined text has 12 foreign words inside the sentence: "… close to zero every 𝑁= 3000 number of tiles they overlap and assign each instance a key that iterations. The optimization then increases …". The same 12 words are missing from B092 on p. 6: "… according to the combines view space depth and tile ID." In round 1 these words stood at the head of the p. 6 block, outside the reviewed pages (text only) | high |
| F42 | 3dgs | 5 | b | medium | Page footer kept as a para | gone | The footer line has no rectangle, and no block holds it | – |
| F43 | 3dgs | 5 | j | low | "underreconstruction" | gone | B081: "(“under-reconstruction”)" | – |
| F44 | 3dgs | 5 | j | low | Space lost after symbols | still there | "𝛼to constrain" (B075), "𝜆= 0.2" (B078), "𝛼less than" (B080), "𝜙= 1.6" (B084), "𝑁= 3000" (B085), "𝜎in the NeRF" (B086) | low |
| F45 | 3dgs | 5 | i | low | Footnote number fused: "1Density" | still there | B086 | low |
| F46 | 3dgs | 13 | i | medium | 10 reference entries in 8 blocks, cut at the wrong places | still there | B183 to B190, the same cuts | medium |
| F47 | 3dgs | 13 | g | medium | No label for (8) | gone | B193 has the label "Eq. (8)-(9)", also on the picture. It is still one block, with the word "and" between the two formulas | – |
| F48 | 3dgs | 13 | d | high | One paragraph in five blocks, two of them typed equation | still there | B195 equation "Next, we seek the derivatives …"; B196 ends "ma-"; B197 equation; B198 begins "trix Σ"; B199 "… we recall the 0 otherwise conversion …" | high |
| F49 | 3dgs | 13 | g | medium | Formula (10) in three blocks | still there | B200 equation, B201 para "𝑘)", B202 table | medium |
| F50 | 3dgs | 13 | g | medium | Formula (11) typed table; "(11)" a para | still there | B204 table (6 lines), B205 para "(11)" | medium |
| F51 | 3dgs | 13 | h | medium | Two lines of Algorithm 1 typed para | still there | B211 para: "else ⊲Under-reconstruction CloneGaussian(…)" | medium |
| F52 | 3dgs | 13 | d | medium | Last paragraph ("… radix sort. After") not joined to its rest on p. 14 | gone | B214 "runs over pages 13-14", drawn "(1/2)": "… with a single radix sort. After sorting, we can efficiently produce per-tile lists …". The p. 14 half is judged from the text | – |
| F53 | 3dgs | 13 | b | medium | Page footer kept as a para | gone | The footer line has no rectangle, and no block holds it | – |
| F54 | 3dgs | 13 | j | low | Spaces lost next to symbols | still there | B192: "𝑞is the rotation, and 𝑠the scaling"; B194: "using𝑈= 𝐽𝑊and", "matrix of𝑈Σ𝑈𝑇" | low |
| F55 | dust3r | 5 | g | medium | Formula (3) inside a para | still there | B041: "… to the origin: 1 � � norm(X^1, X^2) = ∥X^v i ∥. (3) …"; B042 equation without label | medium |
| F56 | dust3r | 5 | d | medium | One paragraph cut inside a sentence | still there | B045 ends "This has the effect of forcing i i"; B046 begins "the network to extrapolate" | medium |
| F57 | dust3r | 5 | d | medium | Two paragraphs in one block | still there | B048: "… with relative ease. Point matching. …" | medium |
| F58 | dust3r | 5 | g | medium | One formula in an equation block and a para | still there | B049 equation ends "(i) = j∈{0,...,W H}"; B050 para "arg min …" | medium |
| F59 | dust3r | 5 | d | medium | End of a formula, three paragraphs and a second formula in one para | still there | B053, unchanged; equation B052 holds the beginning of the first formula | medium |
| F60 | dust3r | 5 | d | medium | Two paragraphs in one block | still there | B055: "… pixel-to-3D mapping. Pairwise graph. …" | medium |
| F61 | dust3r | 5 | j | low | Mark of a raised run on "and" and on "e.g." | still there | B053: "^and j′ = j", "^e.g. based on" | low |
| F62 | bert | 3 | i | medium | Footnotes 2 and 3 in one block | still there | B035: "2http://… 3In all cases …" | medium |
| F63 | bert | 3 | i | medium | Footnote 4 cut at "Trans-", not joined to its rest on p. 4 | still there | B036 ends "Trans-"; footnote B043 on p. 4 still begins "former is often referred to" (text only) | medium |
| F64 | bert | 3 | j | low | "finetuning" | gone | B029: "For fine-tuning, the BERT model" | – |
| F65 | bert | 3 | i | low | Footnote numbers fused | still there | "1https://github.com/…", "2http://nlp…", "4We note …" | low |
| F66 | bert | 6 | d | medium | Two paragraphs in one block | still there | B065: "… classifier layer initialization.^9 Results are presented in Table 1. …" | medium |
| F67 | bert | 6 | d | medium | One paragraph in three blocks | still there | B071 ends "Pi = e^S·Ti"; B072 "� j ^eS·Tj ."; B073 begins "The analogous formula" | medium |
| F68 | bert | 6 | j | low | "singlemodel"; "finetuning" twice | changed | "fine-tuning" is right now in B065 and B075. Unchanged: B064 "are singlemodel, single task" | low |
| F69 | bert | 6 | i | low | Footnote numbers fused | still there | "9The GLUE …", "10https://…", "11QANet …" | low |

Notes on four judgments:

- F26 and F47 are marked gone because the fault I reported was the missing number. A pair of formulas is still one block with a range label ("Eq. (4)-(5)"). I count that as right: each formula is in an equation block and each number is in a label.
- F41 is marked worse because the block on the reviewed page now holds wrong words where it was only cut before. The join itself is right, and the wrong words are not new to the document: they were in the p. 6 block before.
- F04 dropped from high to medium: every value now stands in a line of one table and in the order of the header, but the header cells and the row names do not line up with all of them.
- F17, F24, F38 and F68 are marked changed because a part of each is gone. All four stay low.

## 2. New findings

| # | paper | page | block(s) | cat. | what the page shows | what the program has | severity | origin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N1 | informer | 8 | B108 | i | Two notes under Table 5: "¹ Informer‡ removes the self-attention distilling from Informer†." and "² The ‘-’ indicates failure for the out-of-memory." | Typed para, both notes in one block: "1 Informer‡ removes the self-attention distilling from Informer†. 2 The ‘-’ indicates failure for the out-of-memory." | medium | Neither of the two cases asked for: it was wrong before in another way. In round 1 this text was inside the body paragraph of F19. Now it is a block of its own, with the same fault as the notes of Table 6 (F22) |

I found nothing that was right in round 1 and is wrong now, apart from the wrong words inside B085, which are recorded under F41.

Two things I under-reported in round 1 and that need no new row:

- F14 named two blocks; the same displaced root signs stand in two more blocks of the page (see the row).
- "minibatch" on resnet p. 7 was on my list of words I could not decide. It reads "mini-batch" now, as the program's text of pp. 4, 10 and 12 has it (text only). So the old form was a lost hyphen that I did not count.

## 3. Counts

### The 69 findings by state and by their severity in round 1

| state | high | medium | low | all |
| --- | --- | --- | --- | --- |
| gone | 3 | 8 | 4 | 15 |
| still there | 2 | 29 | 16 | 47 |
| changed | 1 | 1 | 4 | 6 |
| worse | 0 | 1 | 0 | 1 |
| all | 6 | 39 | 24 | 69 |

- Gone: F19, F30, F32 (high); F10, F26, F35, F36, F42, F47, F52, F53 (medium); F16, F33, F43, F64 (low).
- Changed: F04 (high, now medium); F31 (medium); F17, F24, F38, F68 (low).
- Worse: F41 (medium, now high).

### New findings

| high | medium | low | all |
| --- | --- | --- | --- |
| 0 | 1 | 0 | 1 |

### Findings left, by severity now

54 of the 69 are left (47 still there, 6 changed, 1 worse), plus 1 new: 55.

| | high | medium | low | all |
| --- | --- | --- | --- | --- |
| left of the 69 | 3 | 31 | 20 | 54 |
| new | 0 | 1 | 0 | 1 |
| all left | 3 | 32 | 20 | 55 |
| round 1 | 6 | 39 | 24 | 69 |

The three high ones: F20 (Table 5 header cells lost), F48 (paragraph in five blocks), F41 (foreign words inside the joined paragraph).

### Findings left per page, by severity now

| paper | page | high | medium | low | round 1 (high / medium / low) |
| --- | --- | --- | --- | --- | --- |
| resnet | 3 | 0 | 0 | 3 | 0 / 0 / 3 |
| resnet | 5 | 0 | 2 | 3 | 1 / 1 / 3 |
| resnet | 7 | 0 | 0 | 2 | 0 / 1 / 2 |
| informer | 3 | 0 | 4 | 0 | 0 / 4 / 1 |
| informer | 4 | 0 | 0 | 2 | 0 / 0 / 2 |
| informer | 8 | 1 | 4 | 1 | 2 / 3 / 1 |
| sd3 | 3 | 0 | 3 | 1 | 0 / 4 / 1 |
| sd3 | 7 | 0 | 1 | 0 | 2 / 1 / 0 |
| lostmiddle | 2 | 0 | 0 | 0 | 0 / 0 / 1 |
| lostmiddle | 5 | 0 | 2 | 1 | 0 / 4 / 1 |
| 3dgs | 5 | 1 | 2 | 2 | 0 / 4 / 3 |
| 3dgs | 13 | 1 | 4 | 1 | 1 / 7 / 1 |
| dust3r | 5 | 0 | 6 | 1 | 0 / 6 / 1 |
| bert | 3 | 0 | 2 | 1 | 0 / 2 / 2 |
| bert | 6 | 0 | 2 | 2 | 0 / 2 / 2 |
| all | | 3 | 32 | 20 | 6 / 39 / 24 |

lostmiddle 2 is clean. Three pages have only low findings (resnet 3, resnet 7, informer 4). dust3r 5 is unchanged in every finding.

### Findings left by category

| category | left | round 1 |
| --- | --- | --- |
| a reading order | 0 | 0 |
| b lost or wrongly kept text | 0 | 2 |
| c headings | 0 | 0 |
| d paragraph integrity | 11 | 18 |
| e captions | 0 | 0 |
| f tables | 4 | 4 |
| g formulas | 8 | 10 |
| h text inside figures | 4 | 4 |
| i footnotes and references | 12 | 11 |
| j text fidelity | 16 | 20 |
| all | 55 | 69 |

### Figures behind the patterns of round 1

- Paragraphs that cross a page break: 19 body paragraphs and 1 footnote, as before. 18 paragraphs are joined now (13 before). 17 of them read on without a break in the wording; 1 has foreign words inside (F41). 1 paragraph (F07) and the footnote (F63) are still two blocks.
- Numbered display formulas: 31. 25 have their number in the label of an equation block (22 before). 6 do not: (1) on informer p. 3; (11), (12), (14) on sd3 p. 3; (11) on 3dgs p. 13; (3) on dust3r p. 5.
- Real tables: 10. 6 are right as before; the other 4 are F04, F20, F21, F31.
- Words broken at a line end that had lost their hyphen: 22. 18 have it back, 4 do not ("dotproducts", "“starttoken”", "Ushaped", "singlemodel"). The 5 that kept the hyphen and gained a space are all unchanged.

### Checks with nothing wrong, as in round 1

Reading order on all 15 pages, also around the newly joined paragraphs. All 25 heading blocks, with their levels. All 18 caption blocks. Running headers and page numbers are in no block; the 3dgs footer is in no block either now. No body text, heading, caption or footnote is without a rectangle, except the two header cells of F20.

## 4. The five re-checks asked for

### (i) resnet p. 5, Table 1 (block B069)

The first four rows of the table block, as printed:

```
layer name output size | 18-layer | 34-layer | 50-layer | 101-layer | 152-layer
conv1 | 112×112 | 7×7, 64, stride 2
3×3 max pool, stride 2
conv2 x | 56×56 | � | � | � | � | ▯ | 1×1, 64 | ▯ | ▯ | 1×1, 64 | ▯ | ▯ | 1×1, 64 | ▯
```

`▯` stands for one private-use character (U+F8EE, U+F8F9, U+F8F0 or U+F8FB), a piece of a bracket, which the console prints as a blank.

Do row names and values stand in one row now? Partly.

- conv1: yes (row 2).
- FLOPs: yes. `FLOPs |  | 1.8×10^9 |  | 3.6×10^9 |  |  | 3.8×10^9 |  |  | 7.6×10^9 |  |  | 11.3×10^9`
- conv3_x, conv4_x, conv5_x: the row name stands in the line that holds the multipliers of all five networks, for example `conv4 x | 14×14 | 3×3, 256 | ×2 | 3×3, 256 | ×6 | ▯ | 3×3, 256 | ▯×6 | ▯ | 3×3, 256 | ▯×23 | ▯ | 3×3, 256 | ▯×36`. The other bracket lines of the stage are the two lines above and the line below it, without a row name.
- conv2_x: no. The row name stands in the first of its four lines (row 4 above), which holds only "1×1, 64" of the three deep networks. The line with its multipliers has no row name: ` |  | 3×3, 64 | ×2 | 3×3, 64 | ×3 | ▯ | 3×3, 64 | ▯×3 | ▯ | 3×3, 64 | ▯×3 | ▯ | 3×3, 64 | ▯×3`
- Header: one line with all five networks, but it has 6 cells and the value rows have up to 15.

The two halves of round 1 are joined line by line into one table of 21 lines. Every value I compared with the picture is right and stands in the order of the header: the multipliers ×2, ×3, ×3, ×3, ×3 (conv2_x), ×2, ×4, ×4, ×4, ×8 (conv3_x), ×2, ×6, ×6, ×23, ×36 (conv4_x), ×2, ×3, ×3, ×3, ×3 (conv5_x) and the five FLOPs values.

### (ii) informer p. 8, the paragraph that runs over from p. 7

Block B106, "para (runs over pages 7-8)". The 12 words after "gets OOM" are:

```
in extreme cases because its public implementation is the mask of the
```

The sentence in full: "The LogTrans gets OOM in extreme cases because its public implementation is the mask of the full-attention, which still has O(L^2) memory usage." From "in extreme cases" on, this is what p. 8 shows; the words before it are on p. 7, which is not pictured. On the picture the second part of B106 is the paragraph under Figure 5.

### (iii) sd3 p. 7, the two paragraphs

B111, the paragraph that had the table header inside. Its last 12 words:

```
use a ratio of 50 % original and 50 % synthetic captions.
```

At the place of the fault it reads "This is due to the oftentimes simplistic nature of the human-generated captions". The words "success rate" are no longer in the block.

B118, "para (runs over pages 7-9)", the paragraph that had the figure text of p. 8 at its end. Its last 12 words:

```
architecture as a hybrid between the widely used UNets and transformer variants.
```

At the place of the fault it reads "a special case of MM-DiT with one shared set of weights for all modalities." The words "an old rusted robot …" are a para of their own on p. 8 (text only).

### (iv) 3dgs pp. 5 and 13, the journal footer

The line "ACM Trans. Graph., Vol. 42, No. 4, Article 1. Publication date: August 2023." is not inside a block any more on either page. On both pictures it has no rectangle. A search of the block text of both pages for "ACM Trans. Graph." and for "Publication date" finds nothing. Page 5 has 19 blocks (20 before), page 13 has 32 (33 before).

### (v) Words that had lost their hyphen

Five of them as they stand now:

| paper | page | block | round 1 | now |
| --- | --- | --- | --- | --- |
| informer | 3 | B036 | "selfattention" | "notices the cyclical pattern in self-attention and forces" |
| lostmiddle | 2 | B018 | "keyvalue" | "with a synthetic key-value retrieval task" |
| lostmiddle | 2 | B020 | "trainingtime" | "within its training-time sequence length" |
| 3dgs | 5 | B081 | "underreconstruction" | "(“under-reconstruction”)" |
| bert | 3 | B029 | "finetuning" | "For fine-tuning, the BERT model" |

Of the 22 such words, 18 have their hyphen now. 4 do not:

| paper | page | block | now | what the page shows |
| --- | --- | --- | --- | --- |
| informer | 4 | B061 | "masked dotproducts to −∞" | "dot-" ends a line; "dot-product" is printed with its hyphen inside lines |
| informer | 4 | B062 | "as “starttoken”, and feed" | "“start-" ends a line; elsewhere "start token" is two words |
| lostmiddle | 5 | B065 | "a distinctive Ushaped performance curve" | "U-" ends the left column; "U-shaped" is printed inside lines of p. 2 |
| bert | 6 | B064 | "are singlemodel, single task" | "single-" ends a line of the caption |

The five words that kept their hyphen and gained a space are unchanged: "34- layer" (resnet 3 and 5), "101- layer" (resnet 7), "Claude- 1.3" and "GPT-3.5- Turbo’s" (lostmiddle 5). I found no word with a hyphen that should not have one.

## 5. What I could not check

1. **Old against new block text.** I had no copy of the round-1 output as a file. I compared the new text with what round 1 printed by reading, and with the program checks named at the top. A change that touches none of them could have escaped me: a changed word in the middle of a paragraph that I did not quote in round 1, for example.
2. **Small type.** As in round 1: indices and limits inside formulas, the matrix entries on 3dgs p. 13 and the tick labels inside plots are not reliably readable at this picture size. I did not compare formula text symbol by symbol or figtext word by word.
3. **The other half of blocks that run over a page.** 18 blocks run over to a page of which I have no picture. For the 4 newly joined ones that I marked gone (F10, F35, F36, F52) and the 2 that were joined wrongly before (F19, F32), "gone" rests on the half on my page and on the wording of the joined text. For F41 I have no picture of p. 6: that the 12 words are foreign rests on the text of B085 and of B092.
4. **Neighbouring pages.** To follow paragraphs I printed resnet 6 and 8, sd3 8 and 9, lostmiddle 4 and 6, 3dgs 6 and 14 and bert 4. They are not reviewed. Their text still holds items that look like faults, unconfirmed: resnet p. 6 (a para "method top-1 err. top-5 err.", a figtext block that begins with a body line, a caption that ends "for ResNet-" followed by a list block); resnet p. 8 (a caption that ends "on CIFAR-" followed by a list block); 3dgs p. 6 (B092 lacks the 12 words of F41); 3dgs p. 14 (lines of Algorithm 2 inside its caption and in a para); lostmiddle p. 6 (a para whose whole text is "3 How Well Can Language Models Retrieve From Input Contexts?", which looks like a section heading; I did not print that block in round 1, so I cannot say whether it is new).
5. **Line-end hyphens I cannot decide from the page.** "downsample" (informer 4) and "crowdsourced" (bert 6) are unchanged; each is broken at a line end and not printed elsewhere on the page.
6. **Private-use characters in Table 1.** The 48 characters in B069 are invisible in the console. My count of round 1 covered only "�", so I cannot say whether they were there before.
7. **Paragraph boundaries without an indent** (sd3, dust3r) and **the levels of the unnumbered informer headings**: judged as in round 1.
8. **The character "�".** Reported as `page_blocks.py` prints it.

## Appendix A: tables checked again

For each table block I compared the header row and the cells of round 1 again with the picture.

| table block | header row | cell in the last row | cell in the last column | cell in the middle | result |
| --- | --- | --- | --- | --- | --- |
| resnet p. 5 B069 | one line of 6 cells; value rows have up to 15 | "11.3×10^9" stands in the FLOPs row now | "×36" stands in the line "conv4 x" now | conv3_x, 34-layer: "3×3, 128 \| ×4" right | F04, changed |
| resnet p. 5 B073 | right | "34 layers \| 28.54 \| 25.03" right | 27.88 right | 27.94 right | right |
| resnet p. 7 B104 | right | "# filters \| 16 \| 32 \| 64" right | "2n" right | "32" right | right |
| resnet p. 7 B106 | right, as in round 1 | "ResNet \| 1202 \| 19.4M \| 7.93" right | "6.43 (6.61±0.16)" right | "Highway [42, 43] \| 32 \| 1.25M \| 8.80" right | right |
| informer p. 8 B107 | first row lacks two cells | 0.370 right | 0.174 and 0.362 right | 0.197 right | F20 |
| informer p. 8 B110 | offsets one cell to the left | 0.484 right | 0.208 and 0.403 right | 0.211 right | F21 |
| sd3 p. 7 B106 | right | "PSNR (↑) \| 25.12 \| 26.40 \| 28.62" right | 1.06 right | 0.68 right | right |
| sd3 p. 7 B114 | none | "Overall score \| 43.27 \| 49.78" right | 52.53 right | "Counting \| 33.44 \| 41.56" right | F31, changed |
| lostmiddle p. 5 B067 | right | "Claude-1.3 (100K) \| 48.2% \| 76.4%" right | 88.6% right | "GPT-3.5-Turbo \| 56.1% \| 88.3%" right | right |
| bert p. 6 B063 | both header rows right | "BERTLARGE \| 86.7/85.9 \| … \| 82.1" right | 75.1 right | OpenAI GPT, CoLA: 45.4 right | right |

## Appendix B: the 30 sentences of round 1 compared again

All 30 sentences stand in the new block text as listed below; I compared them with the new pictures again. No wrong digit, unit, percentage, exponent or Greek letter.

| result now | sentences |
| --- | --- |
| identical, as in round 1 | resnet 3 "The convolutional layers mostly have 3×3 filters …"; resnet 5 "These plain networks are trained with BN [16] …", "First, the situation is reversed …"; resnet 7 "We start with a learning rate of 0.1 …", "So we use 0.01 to warm up …"; informer 3 "If the i-th query gains a larger M(qi, K) …"; informer 8 "in extreme cases because its public implementation …", "The comparison method Informer‡ removes …"; sd3 3 "Rectified Flow Rectified Flows (RFs) …", "In combination with an ϵ-parameterization …"; sd3 7 "To assess the effect of training …"; lostmiddle 2 "We empirically investigate this question …"; lostmiddle 5 "We experiment with input contexts …"; 3dgs 5 "Since both cases are good candidates …"; 3dgs 13 "We split the screen into 16x16 pixel tiles …", "We assign a key for each splats instance …"; dust3r 5 "In reality, and contrary to our assumption …", "To that aim, we either use existing …"; bert 3 "We primarily report results on two model sizes …", "In all cases we set the feed-forward/filter size …"; bert 6 "For each task, we selected the best fine-tuning learning rate …", "On the official GLUE leaderboard …" |
| identical now, not in round 1 | informer 3 "The LogSparse Transformer (Li et al. 2019) notices the cyclical pattern in self-attention …"; lostmiddle 2 "For example, when relevant information is placed … on the multi-document question task …" |
| better, not yet identical | lostmiddle 5 "For example, GPT-3.5- Turbo’s multi-document QA performance … (i.e., closed-book performance; 56.1%)." ("closed-book" right now; "GPT-3.5- Turbo’s" unchanged) |
| unchanged fault | resnet 3 "Our 34- layer baseline …" (F01); informer 4 "… as “starttoken”, and feed …" (F17), "… and downsample X^t … O((2 −ϵ)L log L) …" (space after the minus sign; "downsample" undecided); sd3 7 "… X ∈R^H×W ×3 …" (spaces); 3dgs 5 "… with 𝛼less than a threshold 𝜖𝛼." (F44) |
