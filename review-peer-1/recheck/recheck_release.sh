#!/bin/zsh
# REVIEW-peer-2: re-run the release from a fresh copy in which ../../tokenizer does not exist.
# Usage: recheck_release.sh <paper-en-release dir>   (needs python3.11, cargo, macOS Menlo, pdftotext)
set -e
REL=${1:A}; H=${0:A:h}; W=${SCRATCH:-$(mktemp -d)}/recheck; rm -rf $W; mkdir -p $W
cp -R $REL $W/pkg; cd $W/pkg/exp; export PYTHONDONTWRITEBYTECODE=1
python3.11 -m venv $W/venv && $W/venv/bin/pip -q install numpy==2.4.6 scipy==1.17.1 pillow==13.0.0 typst==0.15.2; PY=$W/venv/bin/python
$PY verify_lock_pkg.py | grep -v '^OK' || true                     # expect: EXTERNAL ... not present
cp results.json $W/results.orig.json; $PY analysis.py >/dev/null
$PY $W/pkg/review-peer-1/jsondiff.py $W/results.orig.json results.json 0   # expect one 1e-9 float line
cp ../tex/tables.typ $W/tables.orig; $PY tables.py; diff $W/tables.orig ../tex/tables.typ && echo TABLES_IDENTICAL
(cd renderer_b && cargo build --release --locked)
export KRIMP_BIN=$W/pkg/exp/renderer_b/target/release/renderer_b
$PY $W/pkg/review-peer-1/check_renderer_b.py .                     # expect 60/60
$PY $H/../verify.py . > $W/verify_rel.txt; grep -E 'mismatches|DIFF|ERROR' $W/verify_rel.txt; grep -c ': MATCH' $W/verify_rel.txt
$PY $H/../sensitivity.py . > $W/sens_rel.txt; grep -E 'ratio|p5:|p6:' $W/sens_rel.txt
$PY -c "import typst; typst.compile('../tex/main.typ', output='$W/rebuilt.pdf', root='..')"
pdftotext -layout $W/rebuilt.pdf $W/a.txt; pdftotext -layout ../paper-en.pdf $W/b.txt; diff -q $W/a.txt $W/b.txt && echo PDF_TEXT_IDENTICAL
$PY $H/deff_check.py
AUDIT_PRIVATE=${AUDIT_PRIVATE:?} $H/audit_release_independent.sh $REL > $W/audit_rel.txt; echo "audit in $W/audit_rel.txt"
