#!/bin/zsh
# Re-run the scripts of the peer-1 revision on the package (reads exp/, never writes into exp/ or tex/).
#   SCRATCH=/some/dir ./run_fix.sh        (needs python3.11 with numpy, scipy, pillow==13.0.0; cargo; macOS Menlo)
set -e
HERE=${0:A:h}; PE=${HERE:h:h}
W=${SCRATCH:-$(mktemp -d)}/fix; mkdir -p $W
[ -x $W/venv/bin/python ] || { python3.11 -m venv $W/venv && $W/venv/bin/pip -q install numpy scipy pillow==13.0.0 }
PY=$W/venv/bin/python
export PYTHONDONTWRITEBYTECODE=1
$PY $HERE/deff_sensitivity.py $PE/exp/results.json $PE/review-peer-1/out/verify_out.txt > $W/deff_sensitivity_out.txt
$PY $HERE/extra_numbers.py $PE/exp > $W/extra_numbers_out.txt
$PY $PE/review-peer-1/sensitivity.py $PE/exp > $W/sensitivity_out.txt
for f in deff_sensitivity extra_numbers sensitivity; do diff -q $W/${f}_out.txt $HERE/${f}_out.txt && echo "$f: same as saved output"; done
# renderer B from the shipped minimal source
rm -rf $W/rb && cp -R $PE/exp/renderer_b $W/rb && (cd $W/rb && cargo build --release --locked 2>&1 | tail -1)
BIN=$(ls $W/rb/target/release/renderer_b $W/rb/target/release/krimp 2>/dev/null | head -1)
KRIMP_BIN=$BIN $PY $PE/review-peer-1/check_renderer_b.py $PE/exp
