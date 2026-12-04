#import "template.typ": *
#set heading(numbering: "1.1")
#show: paper.with(
  title: [Ten Characters per Patch: Cost, Exact Recall and Errors When Claude Reads Its Context as Images],
  authors: "Joris Slagter",
  affil: "Preprint",
  date: "4 December 2026 (runs 1 December 2026)",
  abstract: [An agent that receives text through a vision-language model pays for image area, not for characters. We measure, through Claude Code with one tool that returns images, what a page of rendered text costs and whether four current Claude models recover exact values (12-character hexadecimal hashes) from it. A pre-specified study (347 calls; 480 distinct hash items per Opus arm and 240 or 160 per arm of the other models, from 12 synthetic log documents) and an exploratory post-hoc sweep (132 calls) give five results. (1) In 27 image cells (22 distinct sizes) on four models, a page cost exactly $ceil(w\/28) dot ceil(h\/28)$ tokens plus four (one image per request, so a constant per image cannot be told apart from one per request), independent of colour and content. (2) At ten characters per 28-px patch, text costs 4.4#sym.times the document tokens on logs (2.4--4.9#sym.times on prose, code and JSON), and the one-sided 95% upper bound of the difference in error, with items treated as independent, was 0.6, 1.2 and 1.96 percentage points for Opus 5.5, Sonnet 5.5 and Fable 5.2 (exact item-level bounds; margin 2); Haiku 5.5 (bound 8.8) did not meet it. A design-effect sensitivity shows that the Opus bound stays inside the margin up to a design effect of 3.2, but the Sonnet bound only up to 1.6 and the Fable bound only up to about 1.0, so we call Opus non-inferior and Sonnet and Fable conditionally non-inferior. (3) Text layers stacked in colour channels were not read in any of 600 hash questions (two models), nor was text carried in the alpha channel alone in 80. (4) Accuracy was not monotone in density for two models: with our default renderer, Sonnet and Fable read 91% and 83% at a 4.67-px cell against 99% and 95% at 4.0 px (4 documents each; descriptive), and three other renderers gave 97--99% at 4.67 px in the post-hoc sweep; the cause is not identified. (5) Errors differ by model, and on computed questions Opus and Sonnet write 5.6#sym.times and 4.3#sym.times the output on pages, which cuts the price-weighted saving from 2.4#sym.times to 1.7#sym.times and 1.4#sym.times. The evidence is one vendor, one harness, one day and mostly synthetic material, and the plan is self-attested.],
  keywords: "vision-language models, context compression, exact-string recall, glyph rendering, tool use, cost model",
)

#include "s1.typ"
#include "s2_s3.typ"
#include "s4.typ"
#include "s5.typ"
#include "s6_ledger.typ"
#include "s_end.typ"
#bibliography("refs.bib", style: "ieee", title: "References")
