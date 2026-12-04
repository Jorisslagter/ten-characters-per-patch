#!/bin/zsh
# Re-run the whole review check. Never writes into exp/ or tex/: works on a copy.
set -e
PE=${0:A:h:h}                       # paper-en/
W=${SCRATCH:-$(mktemp -d)}/review-peer-1; mkdir -p $W
python3.11 -m venv $W/venv && $W/venv/bin/pip -q install numpy scipy pillow==13.0.0
PY=$W/venv/bin/python
rm -rf $W/exp && cp -R $PE/exp $W/exp && rm -rf $W/exp/__pycache__ && mkdir -p $W/tex
(cd $W/exp && python3 verify_lock.py || true) > $W/lock.txt            # expect DIFF on ../../tokenizer/bin/krimp
(cd $W/exp && $PY analysis.py > $W/analysis_stdout.txt)                 # rewrites results.json in the COPY
$PY ${0:A:h}/jsondiff.py $PE/exp/results.json $W/exp/results.json 0      # expect one float-rounding line
(cd $W/exp && $PY tables.py) && diff $W/tex/tables.typ $PE/tex/tables.typ && echo TABLES_IDENTICAL
$PY ${0:A:h}/verify.py $W/exp > $W/verify_out.txt
$PY ${0:A:h}/sensitivity.py $W/exp > $W/sens_out.txt
# renderer B from the package source (needs cargo and macOS Menlo)
cp -R $PE/exp/renderer_b $W/rb && (cd $W/rb && cargo build --release --locked)
KRIMP_BIN=$(ls $W/rb/target/release/renderer_b $W/rb/target/release/krimp 2>/dev/null | head -1) $PY ${0:A:h}/check_renderer_b.py $W/exp
echo "outputs in $W"
