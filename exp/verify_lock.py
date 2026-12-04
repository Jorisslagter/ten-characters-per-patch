#!/usr/bin/env python3
"""Check the files on disk against PREREG.lock. PREREG.md is checked up to its '## Deviation log' heading, which was appended later."""
import hashlib, os
H = os.path.dirname(os.path.abspath(__file__)); bad = 0
for l in open(os.path.join(H, 'PREREG.lock')):
    p = l.split()
    if len(p) != 2 or len(p[0]) != 64: continue
    f = os.path.join(H, p[1])
    if not os.path.exists(f):
        print('EXTERNAL not present (not part of this package):', p[1]) if p[1].startswith('..') else print('MISSING', p[1])
        bad += not p[1].startswith('..'); continue
    d = open(f, 'rb').read()
    if p[1] == 'PREREG.md': d = d.split(b'\n## Deviation log')[0]
    ok = hashlib.sha256(d).hexdigest() == p[0]; bad += not ok; print('OK ' if ok else 'DIFF', p[1])
raise SystemExit(bad)
