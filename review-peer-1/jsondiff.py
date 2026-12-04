#!/usr/bin/env python3
"""Deep diff of two results.json files: python jsondiff.py A.json B.json [tol]"""
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); tol = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-9
def walk(x, y, p):
    if isinstance(x, dict) and isinstance(y, dict):
        for k in sorted(set(x) | set(y), key=str):
            if k not in x or k not in y: print('KEY', p + '/' + str(k), 'only in', 'B' if k not in x else 'A'); continue
            walk(x[k], y[k], p + '/' + str(k))
    elif isinstance(x, list) and isinstance(y, list):
        if len(x) != len(y): print('LEN', p, len(x), len(y)); return
        for i, (u, v) in enumerate(zip(x, y)): walk(u, v, f'{p}[{i}]')
    elif isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
        if abs(x - y) > tol * max(1, abs(x)): print('NUM', p, x, y)
    elif x != y: print('VAL', p, repr(x)[:80], repr(y)[:80])
walk(a, b, '')
