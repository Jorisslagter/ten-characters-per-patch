#!/usr/bin/env python3
"""Numbers added to the paper in the peer-1 revision that are not printed elsewhere (F5, F6, F7, F9, H11-in-p6, H6 call level).
Reads exp/results.json and the raw call records; never writes into exp/.   python extra_numbers.py [path/to/exp]"""
import sys, os, json, glob
import numpy as np
PE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXP = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(PE, 'exp'); sys.path.insert(0, EXP)
import gen_docs, core
H = json.load(open(os.path.join(EXP, 'results.json')))['H']
print('== F6 wrap rule (core.wrap, brk=space): cut after the last space/pilcrow if it lies within the last 40 columns, else at the column limit')
for cols in (5, 6):
    cut = tot = 0; pages = 0
    for s in range(1, 13):
        _, text = gen_docs.gen_log(s)
        for page in core.split_lines(text, 4):
            rows, ncol = core.rows_of(page, cols, 1092, 'flow', 'space')
            for (o, r), nxt in zip(rows, rows[1:]):
                tot += 1; cut += not (r.endswith(' ') or r.endswith('¶'))
    print(f'p{cols}: {cut} of {tot} row breaks inside a token ({100*cut/tot:.1f}%), ncol {ncol}')
sp = H['H11_span']
print('H11_span p6 (wrong, n, abstained):', sp['p6']); print('H11_span m6:', sp['m6'])
n_label_split_p6 = sp['p6']['label split'][1]
print(f'p6: {n_label_split_p6} of 480 hash items have the step label split across rows; {sp["p6"]["label split"][0]} of them wrong')
print('H11 p6 comparison: split_items_err_in_p6 =', H['H11']['split_items_err_in_p6'], 'of', H['H11']['split_n'], 'items that are split under m6')
print('H11 whole items:', H['H11']['whole_n'], '=', sp['m6']['same row'][1], '+', sp['m6']['label and hash on different rows'][1], '+', sp['m6']['label split'][1])
print('\n== F9 printed bounds (formula 1-0.05^(1/n), one-sided 95%, zero errors); results.json holds two-sided Clopper-Pearson')
for n in (240, 120, 80): print(f'n={n}: {100*(1-0.05**(1/n)):.2f}%')
print('results.json H6 two-sided CP uppers:', {k: round(100*v['upper'], 2) for k, v in H['H6'].items()})
print('H4 Opus in results.json (two-sided): ', H['H4'])
from scipy.stats import beta
for k, n in ((0, 3), (0, 15), (0, 28)): print(f'H4 one-sided CP bound {k}/{n}: {100*(1-0.05**(1/n)):.1f}%')
print('\n== F5 H8 high effort')
R = [json.load(open(p)) for p in glob.glob(os.path.join(EXP, 'runs', 'main', 'X10_*.json'))]
for r in sorted(R, key=lambda r: (r['call']['cond'], r['call']['doc'])): print(r['call']['cond'], 'doc', r['call']['doc'], 'output_tokens', r['total']['output_tokens'])
print('H8:high', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in H['H8:high'].items() if k != 'ci'}, 'ci', [round(x, 3) for x in H['H8:high']['ci']])
