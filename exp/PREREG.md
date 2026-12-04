# Analysis plan, fixed before the confirmatory calls (1 December 2026)

Self-attested: this file is hashed in PREREG.lock together with the generator, renderers, server, prompts, harness and scorer
before the first confirmatory call. It is not registered with a third party. Design by Claude Fable 5.2 (ADVICE-fable-1.md),
implementation by Claude Opus 5.5. Both belong to the model family under test.

## What was already seen
- The 59 exploratory runs of 1 December (Dutch prompts, one log, Opus 5.5). They set the standard page: 5.6 x 14 px cell, wrap at a space.
- E0, the image-cost calibration (24 sizes, 4 models, direct prompt route). Deterministic; run before this plan. H9 is therefore not a prediction.
- Eight smoke calls on documents 901 to 903 and JSON document 0. They do not count (JSON document 0 is run again).

## Terms
Item = one (document, line, field). Document = one seed. Call = one request to the model = one cluster.
"Page" = condition p5: renderer A (PIL, Menlo), 10 characters per patch, wrap at a space, four grey pages unpacked from one RGBA PNG.
Renderer A = PIL hinted; B = krimp (Rust binary, stretched, heavier ink); C = A drawn at 8x and averaged down; D = C plus vertical stretch
to the 14 px row. B, C and D use exactly the rows of A. m6 = A wrapped mid-word.

## Hypotheses and decision rules
| # | Hypothesis | Rule |
|---|---|---|
| H1 primary | Opus 5.5: error on hash items, page vs text, is non-inferior | one-sided 95% upper bound of err(page) - err(text) < 2 pp (cluster bootstrap; if both arms have zero errors, exact item-level bound) |
| H1b | Cost | document-token ratio text/page >= 4 on logs; price-weighted per-call ratio: bootstrap 95% lower bound > 2 |
| H2 | H1 per model for Sonnet 5.5, Haiku 5.5, Fable 5.2 | same rule, per model, not pooled |
| H3a | Accuracy falls with density | Opus p6 lower than p5 by >= 5 pp and sign-flip p < .05 |
| H3b | Renderer B beats A at 12 characters per patch | difference >= 5 pp and sign-flip p < .05 |
| H3c (descriptive) | Which part of B matters | k6, t6, s6, p6 side by side on the same items |
| H4 | Errors are silent | at p6, among non-correct hash answers, abstention share has 95% upper bound < 50% |
| H5 | Misbinding exists and is local | >= 3 misbindings in >= 2 documents, and share with line distance <= 2 exceeds 4/149 (exact binomial). Pooled over all Opus page conditions, repeat 1 |
| H6 | Stacked channels are unreadable | 95% upper bound of accuracy < 5% (rgba, rgb3, alpha; Opus; and rgba on Fable) while p5 passes H1 |
| H7 | Beyond lookup | computed answers: one-sided 95% upper bound of err(page) - err(text) < 5 pp; otherwise all claims say "lookup" |
| H8 | Output tokens | ratio of mean output tokens page/text (X1 and X10): "no inflation" only if 95% upper bound < 1.5; "inflation" if lower bound > 1 |
| H9 (not a prediction) | Cost rule | tokens = ceil(w/28) ceil(h/28) + c, one c per model, zero residual |
| H10 (descriptive) | Repeats are dependent | P(wrong on repeat 2 or 3 given wrong on repeat 1) against the marginal error rate |
| H11 (descriptive) | Wrapping | m6: error of hashes split over two rows against hashes on one row, and against the same items in p6 |

Multiplicity: H1 is the only primary test (one-sided, .05). Holm over {H3a, H3b, H5, X4 contrast}. H2, H4, H6, H7 are interval
criteria at 95%, unadjusted. Everything else is descriptive.

## Protocol
- Documents 1 to 12 (gen_docs.gen_log): 150 lines, ~20,000 characters. 50 items: 40 hashes (10 per page, stratified by tercile), 5 durations,
  5 source lines. The primary outcome uses hash items only. Computed items (X8): 12 per document. Genres (X7): 4 documents each of prose
  (US Federal Register, November 2026), code (statsmodels), JSON (USGS feed, fetched 1 December 2026); 30 items; primary analysis on items that the closed-book arm did not get.
- Scorer: score.py (strict). Markdown backticks and asterisks around a value are stripped; hashes compare case-insensitively; prose and code
  compare exactly after collapsing whitespace. `?` = abstained. No line = missing = error, reported separately.
- Call failures: timeout or no output, one retry. Refusal, safety stop, or no tool call: all items of that call fail, reported separately.
- Only repeat 1 in the main analyses. Calls run in one seeded shuffled order.
- Intervals: Clopper-Pearson on items for single proportions (stated as ignoring clustering), cluster bootstrap over documents (B = 10,000)
  for differences and ratios, exact sign-flip over documents for paired contrasts, exact McNemar as a sensitivity check. Degenerate bootstrap
  (no errors): report the exact bound 1 - .05^(1/n) and "documents with at least one error".
- Effort low unless stated. No temperature or sampling seed is available.
- Price weights (input 1, 1-hour cache write 2, cache read 0.05, output 5) follow Anthropic's published multipliers for Opus 5.5; raw token components are reported beside them.

## Deviations
Recorded at the end of this file after the run, below the lock line.

## Deviation log (appended after the lock; everything above is the locked text)
- The lock file was written in the same command that started the first call (18:28:36 UTC; the first call started within the same second). It proves that the locked files did not change afterwards, not that the plan was public before the run.
- Not locked: analysis.py, figures.py, tables.py, post.py, e0_cost.py. They were written or edited after the main run had started; analysis.py was last extended at 19:38 local time with descriptive extras (H11 span table, stacked other fields, post-hoc arms).
- 2026-12-01 19:34:34 local: X14 (post.py), a renderer and density sweep beyond the locked conditions, was started after 253 of the 347 main calls had started. 13 condition codes, 28 model-by-condition cells, 132 calls; exploratory, not corrected for multiple comparison; stored in runs/post/.
- E0: the plan said 24 sizes; the script ran 27 cells up to 2,000 px (22 distinct sizes) and 2 cells above 2,000 px per model, 31 rows including two controls.
- Two of the three non-correct Opus answers at p6 carry a trailing question mark; the locked scorer counts them as wrong, not as abstained.
- 2026-12-04 (peer review 1, appended; earlier lines unchanged): (a) Correction: the file time of analysis.py is 2026-12-01 20:11:38 local (results.json 20:11:41), later than the 19:38 stated above. (b) The ledger of the paper reports verdicts beyond the locked scope: H4 for Sonnet, Fable and Haiku (the locked analysis computes H4 for Opus at p6 only, two-sided Clopper-Pearson), and H8 for Sonnet, Haiku, Fable and computed answers (H8 is fixed to X1 and X10, Opus low and high). These were computed in unlocked code (the 'extras' of analysis.py), were not planned, and are marked post hoc. (c) H11: the comparison with the same items in p6 (0 of 36 wrong) was computed but not reported before; it is now reported. (d) The external binary of the lock (../../tokenizer/bin/krimp) was rebuilt on 2026-12-03 18:49, after the lock, so verify_lock.py reports DIFF for that one line. Renderer B is now built from the source in renderer_b/ (a minimal extract with only the page renderer); that build regenerates 60 of 60 renderer-B bundles with the SHA-256 stored in the run records (review-peer-1/fix/check_renderer_b_minimal_out.txt). renderer_b/ is not in the lock. (e) Bounds printed in the paper that are not in results.json (one-sided 1-0.05^(1/n) for H6, one-sided H4 bounds) are given with their formula in the paper.
