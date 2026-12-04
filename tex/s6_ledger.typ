#import "template.typ": *

= Conclusion

Through a tool that returns images, one current Claude model (Opus 5.5) read 12-character strings from logs, at ten characters per 28-px patch, within a margin of two points of text, robustly to the design effects observed in this study (up to 2.5), and two others (Sonnet 5.5 and Fable 5.2) did so conditionally, under independence of items (up to a design effect of 1.6 for Sonnet, about 1.0 for Fable), while text costs 4.4#sym.times the document tokens on logs (2.4--4.9#sym.times on other genres) and a price-weighted call 2.4#sym.times more on lookup. Text layers stacked in colour channels were not read in any of 600 hash questions on two models, nor was text in the alpha channel alone in 80. With the default renderer at a 4.67-px cell, Sonnet and Fable read 91% and 83% (160 items in 4 documents each); with three other renderers at the same density they read 97--99% (post hoc, exploratory). The errors that remain differ by model, and are near misses, abstentions, or values taken from a neighbouring line; computed questions raise the output cost several times over. The study is a measurement on one vendor, one day, synthetic-heavy material and two kinds of task; its claims should be read as such.

= Hypothesis ledger <sec:ledger>

@tab:ledger lists each pre-specified criterion, within its pre-specified scope, with what was observed and whether it was met. @tab:ledger_ext lists the verdicts we added for models and arms that the locked plan and analysis did not cover; they are post hoc and not planned.

#figure(
  placement: top, scope: "parent",
  table(columns: (auto, 2.0fr, 2.8fr, 1.7fr), align: left, tr,
    [*\#*], [*Pre-specified criterion*], [*Observed*], [*Verdict*], rule,
    [H1], [Opus, page vs text on hash items: one-sided 95% upper bound of error difference < 2 pp], [0/480 vs 0/480; exact upper bound 0.62 pp; stays below 2 pp up to DEFF 3.2], [met, robust to the design effects observed in this study (up to 2.5)],
    [H1b], [Document-token ratio ≥ 4; price-weighted call ratio: 95% lower bound > 2], [4.37; 2.42 (lower bound 2.41) with the assumed one-hour cache write; 2.24 (2.23) with a 5-minute write; 1.91 (1.91) without caching], [met at the assumed weights and in every cached scenario; not without caching],
    [H2], [Same as H1 for Sonnet, Haiku, Fable], [Sonnet 0/240 vs 0/240, item-level bound 1.24 (reaches 2 pp at DEFF 1.62); Fable 1/240 vs 0/240, exact item-level bound 1.96 (primary; DEFF 1.03; the six-document bootstrap gives 1.25, secondary); Haiku 16/240 vs 0/240, bound 8.75], [conditional (met under independence) for Sonnet and Fable; Haiku not met],
    [H3a], [Opus p6 below p5 by ≥ 5 pp, sign-flip p < .05], [3/480 vs 0/480, difference 0.6 pp, p = .50 (Holm-adjusted 1)], [not met],
    [H3b], [Renderer B beats A by ≥ 5 pp at 12 characters per patch], [1/480 vs 3/480, 0.4 pp, p = .75], [not met],
    [H4], [At p6 (Opus): abstention share of non-correct answers: 95% upper bound < 50%], [Opus 0/3 abstained (two-sided bound of the locked analysis 71%; one-sided 63%; two of three end in a question mark)], [undecided],
    [H5], [≥ 3 misbindings in ≥ 2 documents, local share above chance (Opus, pooled)], [0 in Opus main conditions; 12 in all models in the main study (11 local), 19 in the post-hoc sweep (17 local)], [not met for Opus; locality exploratory],
    [H6], [Stacked images: 95% upper bound of accuracy < 5%; page passes H1], [RGBA/RGB 0/240 (one-sided bound 1.2%), alpha-only 0/80 (3.7%), Fable RGBA 0/120 (2.5%); with the call as unit (6, 6, 2, 3 calls) the bounds are 39, 39, 78, 63%], [met by the item-level bound (assumes independent items); the count is 0 of 680],
    [H7], [Computed answers: upper bound of error difference < 5 pp], [Opus 143/144 vs 142/144, bound 1.4; Sonnet 135/144 vs 144/144, bound 8.3], [met for Opus; not met for Sonnet],
    [H8], [Output ratio (Opus, low and high effort): "no inflation" if upper bound < 1.5; "inflation" if lower bound > 1], [Opus low 1.00 [1.00, 1.00]; high 1.16 [1.00, 1.49] (upper bound 1.487, one document with 1,083 output tokens against about 550 for the others)], [no inflation (Opus low; high effort at the threshold)],
    [H9], [Cost = area rule plus one constant per model, zero residual (measured before the plan)], [Residual 4 in all 108 cells up to 2,000 px (27 per model)], [met],
    [H10], [Dependence between repeats], [No error in 3#sym.times#[]240 items], [not estimable],
    [H3c (descriptive)], [Opus at 12 characters per patch under A, B, C, D], [477, 479, 478, 480 of 480], [descriptive],
    [H11 (descriptive)], [Hash items cut by mid-word wrapping (m6), against items on one row and against the same items in p6], [35 of 36 cut items wrong; 16 of 444 others; the same 36 items in p6: 0 wrong], [descriptive],
    [X4], [Removing the "do not guess" instruction changes error (two-sided sign-flip)], [2/480 vs 3/480, p = 1], [no effect seen], tr),
  caption: [Hypotheses, pre-specified criteria, observed values and verdicts, within the pre-specified scope. Holm-adjusted p-values for the four secondary tests are 1. pp = percentage points; DEFF = design effect (@tab:deff).], kind: table) <tab:ledger>

#figure(
  placement: top, scope: "parent",
  table(columns: (auto, 2.0fr, 2.8fr, 1.7fr), align: left, tr,
    [*\#*], [*Extension beyond the pre-specified scope*], [*Observed*], [*Verdict (post hoc)*], rule,
    [H4 ext.], [Same criterion as H4 for Sonnet, Fable and Haiku at p6 (one-sided 95% bounds; the locked analysis computes H4 for Opus only)], [Sonnet 0/15 abstained (18%); Fable 0/28 (10%); Haiku 160/160; Opus at m6: 49 of 51], [met for Sonnet and Fable; contradicted for Haiku (exploratory)],
    [H8 ext.], [Same criteria as H8 for Sonnet, Haiku, Fable and for computed answers (the plan fixes H8 to Opus)], [Sonnet 1.00; Haiku 3.1 [2.6, 3.9]; Fable 1.27 [1.0, 1.8]; computed: Opus 5.6, Sonnet 4.3], [inflation for Haiku and for computed answers; Fable undecided; no inflation for Sonnet (exploratory)], tr),
  caption: [Extensions of the ledger: verdicts for models and arms that the locked plan and analysis did not cover. They were computed in unlocked code after the runs and are exploratory.], kind: table) <tab:ledger_ext>
