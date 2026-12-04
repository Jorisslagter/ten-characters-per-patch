# Ten Characters per Patch: paper package

Code, data, run records and an independent re-computation script: https://github.com/Jorisslagter/ten-characters-per-patch

Paper: `paper-en.pdf` (source in `tex/`, web version built by `tex/build_html.py`).

| path | content |
|---|---|
| `exp/PREREG.md`, `PREREG.lock` | plan and SHA-256 lock (self-attested); `python3 verify_lock_pkg.py` checks it (first command to run; it lists the external renderer-B binary as EXTERNAL, see below, and counts only shipped files; `verify_lock.py` is the same check; if the external binary is absent it reports it as EXTERNAL, if a rebuilt one is present it reports a DIFF) |
| `exp/gen_docs.py` | materials and questions (seeds) |
| `exp/core.py`, `conditions.py` | renderers, conditions, corpus; `design.py` lists all calls; `run.py` runs them |
| `exp/server.py` | MCP server with one tool, `read_document` |
| `exp/score.py`, `analysis.py`, `stats.py` | strict scorer, all numbers (`results.json`), statistics; `tables.py`, `figures.py` |
| `exp/renderer_b/` | Rust source of renderer B (page renderer only); built with `cargo build --release --locked` |
| `exp/runs/main` | 347 confirmatory calls (one JSON each) |
| `exp/runs/post` | 132 post-hoc calls (`post.py`) |
| `exp/runs/e0_cost_*.json` | image cost calibration (`e0_cost.py`) |
| `LICENSE`, `LICENSE-CC-BY-NC-4.0.txt` | PolyForm Noncommercial 1.0.0 for the code and scripts, CC BY-NC 4.0 for the paper text, figures and own data; free for science and other non-commercial use with attribution, commercial use only with a separate licence from the author; `exp/material/NOTICE` holds the statsmodels BSD-3 licence and the origin of the public-domain material |
| `CITATION.cff` | citation metadata (see How to cite) |
| `SHA256SUMS` | SHA-256 of every file in the package (check: `shasum -a 256 -c SHA256SUMS`), including the full `exp/PREREG.md` with its deviation log |
| `review-peer-1/` | scripts of the independent review and of the revision (`fix/`, with their outputs); `run_all.sh` re-runs them on a copy |

## Rebuild

Pinned versions (what the checks of the revision ran with; `exp/requirements.txt`):
`python -m venv .venv; .venv/bin/pip install numpy==2.4.6 scipy==1.17.1 pillow==13.0.0 matplotlib==3.11.2 typst==0.15.2`.
Pillow 13.0.0 gave byte-identical page images (25 of 25 bundles of renderers A, C and D regenerated). `matplotlib` is needed only for `figures.py`; the metadata of every shipped SVG records Matplotlib v3.11.2, which is the pinned version (`figures.py` was not re-run under the pin). The earlier README listed `statsmodels`; no script imports it.

```
cd exp
python analysis.py && python tables.py && python figures.py
python -c "import typst; typst.compile('../tex/main.typ', output='../paper-en.pdf', root='..')"
```

The PDF shipped here was compiled with the `typst` Python package 0.15.2; its metadata reports Typst 0.15.1, the same as the PDF reviewed.

Fonts: renderers need Menlo from macOS, `/System/Library/Fonts/Menlo.ttc` (SHA-256 `dc256e0b39c2a6fec947129d421fef41b8b429f58f9b6e5d1b148c87f775c1f6`, macOS 26.7.3; with this file all tested bundles regenerate with the SHA-256 stored in the run records). The paper's own text is set in STIX / Times and Menlo, which also ship with macOS.

Renderer B is built from `exp/renderer_b/` (`cd exp/renderer_b && cargo build --release --locked`) and is passed to the harness with `KRIMP_BIN=<path to target/release/renderer_b>`; conditions.py otherwise looks for an external binary that is not shipped. With that build `python review-peer-1/check_renderer_b.py exp` gives 60 of 60 bundles matching the stored SHA-256 (output in `review-peer-1/fix/check_renderer_b_minimal_out.txt`). The external binary named in `PREREG.lock` (`../../tokenizer/bin/krimp`) was rebuilt after the lock; that line is the only difference `verify_lock.py` finds.

The experiment calls Claude through Claude Code 2.1.333 (subscription login; the path of the CLI is set in `core.py`, which is locked and therefore not changed) and costs about 7.2M price-weighted tokens in total.

## Notes on the raw records

- Per-request `output_tokens` in `requests` are streaming snapshots: in none of the 347 calls do they sum to the call total (`total`), and the gap is up to 7,380 tokens (Haiku). The analysis uses `total`. "Document tokens" use the first request's output snapshot as the tool-call output, so the request structure is not exact accounting.
- Request bodies are not stored. Model identifiers are the undated aliases the service reported.
- The pilot mentioned in the paper (Dutch, one log) is unpublished and its data are not in this package; `runs/pilotdoc/` holds the three present-harness calls on that document, which is not shipped.

## Release

This public package is produced from the author's working folder by a script that copies an allowlist of files with rsync and removes nothing from the working folder; it leaves out logs, caches, backups, internal reviews and the stale `runs/scored.json`.

## Licence

Free for science, education and other non-commercial use, with attribution: code and scripts under the PolyForm Noncommercial License 1.0.0, paper text, figures and data under CC BY-NC 4.0 (see `LICENSE`). Commercial use needs a separate written licence from the author (contact via https://github.com/Jorisslagter). Versions of this repository published before 4 December 2026 were briefly released under MIT / CC BY 4.0.

## How to cite

```bibtex
@misc{slagter2026tencharacters,
  author = {Slagter, Joris},
  title  = {Ten Characters per Patch: Cost, Exact Recall and Errors When Claude Reads Its Context as Images},
  year   = {2026},
  month  = dec,
  url    = {https://github.com/Jorisslagter/ten-characters-per-patch},
  note   = {Pre-registered study; code, data and paper package}
}
```
