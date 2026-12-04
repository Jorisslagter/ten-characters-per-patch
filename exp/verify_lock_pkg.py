#!/usr/bin/env python3
"""Same check as verify_lock.py (which is unchanged), for a package that does not contain the external renderer-B binary.
Every file of PREREG.lock that lies inside the package is checked as before (PREREG.md up to its '## Deviation log' heading).
Lines whose path leaves the package (the external binary ../../tokenizer/bin/krimp) are printed as EXTERNAL with the result of
the comparison if the file exists, and are not counted: that binary was rebuilt after the lock (see the paper, Limitations).
Exit code = number of shipped files that differ."""
import hashlib, os
H = os.path.dirname(os.path.abspath(__file__)); bad = 0
for l in open(os.path.join(H, 'PREREG.lock')):
    p = l.split()
    if len(p) != 2 or len(p[0]) != 64: continue
    f = os.path.join(H, p[1])
    if p[1].startswith('..'):
        st = 'not present' if not os.path.exists(f) else ('matches' if hashlib.sha256(open(f, 'rb').read()).hexdigest() == p[0] else 'DIFFERS (rebuilt after the lock)')
        print('EXTERNAL', p[1], st); continue
    d = open(f, 'rb').read()
    if p[1] == 'PREREG.md': d = d.split(b'\n## Deviation log')[0]
    ok = hashlib.sha256(d).hexdigest() == p[0]; bad += not ok; print('OK ' if ok else 'DIFF', p[1])
raise SystemExit(bad)
