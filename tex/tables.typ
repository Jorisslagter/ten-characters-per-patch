#import "template.typ": *
#let tab_models = figure(
  placement: top, scope: "parent",
  table(columns: (1.1fr, auto, auto, auto, auto, auto, auto, auto, auto, auto, auto, auto), align: left, tr,
    [*Model*], [*Docs*], [*Text correct*], [*Page correct*], [*Upper bound*], [*Doc. tok. text*], [*page*], [*ratio*], [*Out. text*], [*page*], [*Weighted text*], [*page*], rule,
    [Opus 5.5], [12], [480/480], [480/480], [0.62 ✓], [10,758], [2,464], [4.37×], [550], [550], [28,300], [11,711], [Sonnet 5.5], [6], [240/240], [240/240], [1.24 ✓], [10,762], [2,463], [4.37×], [552], [552], [28,328], [11,730], [Fable 5.2], [6], [240/240], [239/240], [1.25 ✓], [10,764], [2,464], [4.37×], [552], [700], [28,322], [12,465], [Haiku 5.5], [6], [240/240], [224/240], [8.75 ✗], [10,788], [2,488], [4.34×], [1,538], [4,787], [33,352], [32,996], tr),
  caption: [Text against page (renderer A, 10 characters per patch) per model. Correct hash items, one-sided 95% upper bound of the error difference in percentage points (margin 2; ✓ within), document tokens, output tokens per call, and price-weighted tokens per call. Documents: 12 for Opus, 6 otherwise. Weighted columns use the Opus 5.5 multipliers for every model.], kind: table)

#let tab_genres = figure(
  placement: top, scope: "parent",
  table(columns: (auto, auto, auto, auto, auto, auto, auto, auto, auto, auto, auto), align: left, tr,
    [*Model*], [*Genre*], [*Text*], [*Page*], [*Closed*], [*Chars/token*], [*Doc. text*], [*page*], [*Ratio*], [*Output t / p*], [*p*], rule,
    [Opus 5.5], [Prose], [119/120], [119/120], [0/120], [3.04], [6,455], [2,659], [2.43×], [310 / 307], [1.00], [], [Code], [119/120], [119/120], [0/120], [2.66], [7,489], [2,503], [2.99×], [752 / 590], [1.00], [], [JSON], [119/120], [119/120], [0/120], [1.76], [11,274], [2,308], [4.88×], [246 / 269], [1.00], [Sonnet 5.5], [Prose], [117/120], [116/120], [0/120], [3.04], [6,454], [2,658], [2.43×], [398 / 312], [1.00], [], [Code], [105/120], [110/120], [0/120], [2.66], [7,488], [2,502], [2.99×], [878 / 645], [0.27], [], [JSON], [120/120], [119/120], [0/120], [1.76], [11,274], [2,307], [4.89×], [389 / 529], [1.00], tr),
  caption: [Genre check, 4 documents and 30 items each (items the closed-book arm did not answer; that arm answered 0 correctly). Characters per token of the text arm; document tokens; output tokens per call; exact McNemar p between page and text.], kind: table)

#let tab_computed = figure(
  placement: top, scope: "parent",
  table(columns: (auto, auto, auto, auto, auto, auto, auto, 1.6fr), align: left, tr,
    [*Model*], [*Text*], [*Page*], [*Upper*], [*Output t / p*], [*Output ratio*], [*Weighted ratio*], [*Page, by type*], rule,
    [Opus 5.5], [142/144], [143/144], [1.4 ✓], [253 / 1,415], [5.6× [4.7, 6.9]], [1.73× [1.64, 1.83]], [count 35/36, max 36/36, next 36/36, cmp 36/36], [Sonnet 5.5], [144/144], [135/144], [8.3 ✗], [542 / 2,356], [4.3× [3.9, 4.9]], [1.39× [1.31, 1.46]], [count 27/36, max 36/36, next 36/36, cmp 36/36], tr),
  caption: [Computed-answer questions (X8): 12 documents, 144 items per arm. Error difference upper bound in percentage points (margin 5); output tokens per call text / page; ratio of mean output, and of price-weighted cost text/page (>1 means the page is cheaper); page results by question type.], kind: table)
