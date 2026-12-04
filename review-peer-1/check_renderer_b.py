#!/usr/bin/env python3
"""Regenerate renderer-B (kN) bundles with the binary in $KRIMP_BIN and compare with stored bundle_sha.
  KRIMP_BIN=/path/to/krimp python check_renderer_b.py /path/to/exp"""
import sys, os, json, glob, hashlib
EXP = os.path.abspath(sys.argv[1]); sys.path.insert(0, EXP)
import gen_docs, conditions
print('KRIMP_BIN', conditions.KRIMP)
n = ok = 0
for p in sorted(glob.glob(os.path.join(EXP, 'runs', 'main', '*_lookup_k*.json')) + glob.glob(os.path.join(EXP, 'runs', 'post', '*_lookup_k*.json'))):
    r = json.load(open(p)); c = r['call']
    b, _ = conditions.build(c['cond'], gen_docs.gen_log(c['doc'])[1])
    n += 1; ok += hashlib.sha256(json.dumps(b).encode()).hexdigest() == r['bundle_sha']
print(f'renderer B bundles matching stored bundle_sha: {ok}/{n}')
