#!/usr/bin/env python3
"""Sensitivity checks: price weights, H8 bootstrap seeds, call-level H6 bounds, wrap fallback in p5/p6.
  python sensitivity.py /path/to/exp"""
import sys, os, json, glob
import numpy as np
EXP = os.path.abspath(sys.argv[1]); sys.path.insert(0, EXP)
import gen_docs, core
R = [json.load(open(p)) for p in glob.glob(os.path.join(EXP, 'runs', 'main', '*.json'))]
def arm(x, cond, model='claude-opus-5-5', eff='low', task='lookup'):
    return {r['call']['doc']: r for r in R if r['call']['x'] in x and r['call']['cond'] == cond and r['call']['model'] == model and r['call']['effort'] == eff and r['call']['task'] == task and r['call']['rep'] == 1}
def w(r, write, read, inp=1, out=5):
    t = r['total']; return t['input_tokens'] * inp + t['cache_creation_input_tokens'] * write + t['cache_read_input_tokens'] * read + t['output_tokens'] * out
T, P = arm({'X1'}, 'text'), arm({'X1'}, 'p5')
print('== H1b price-weighted ratio text/page (Opus X1, 12 docs) under alternative weights')
for name, wr, rd in (('paper: 1h write 2, read 0.05', 2, .05), ('5-min write 1.25, read 0.05', 1.25, .05), ('5-min write 1.25, read 0.1', 1.25, .1), ('no caching: all input at 1', 1, 1)):
    a = np.array([w(T[d], wr, rd) for d in sorted(T)]); b = np.array([w(P[d], wr, rd) for d in sorted(T)])
    rng = np.random.default_rng(7); idx = rng.integers(0, 12, (10000, 12)); bs = a[idx].mean(1) / b[idx].mean(1)
    print(f'{name:32s} ratio {a.mean()/b.mean():.3f}  one-sided 95% lower {np.percentile(bs,5):.3f}')
print('mean token components Opus text', {k: np.mean([T[d]['total'][k] for d in T]) for k in T[1]['total']})
print('mean token components Opus page', {k: np.mean([P[d]['total'][k] for d in P]) for k in P[1]['total']})
print('\n== H8 high effort (Opus X10): bootstrap upper bound of page/text output ratio over seeds')
a, b = arm({'X10'}, 'p5', eff='high'), arm({'X10'}, 'text', eff='high'); ds = sorted(a)
x = np.array([a[d]['total']['output_tokens'] for d in ds], float); y = np.array([b[d]['total']['output_tokens'] for d in ds], float)
print('per-doc output page', x.tolist(), 'text', y.tolist())
ups = []
for s in range(20):
    rng = np.random.default_rng(s); idx = rng.integers(0, len(ds), (10000, len(ds))); bs = x[idx].mean(1) / y[idx].mean(1); ups.append((np.percentile(bs, 95), np.percentile(bs, 97.5)))
ups = np.array(ups); print(f'95th pct range {ups[:,0].min():.3f}-{ups[:,0].max():.3f}; 97.5th pct range {ups[:,1].min():.3f}-{ups[:,1].max():.3f}; max possible ratio (all resamples = max doc) {x.max()/y[np.argmax(x)]:.3f}')
print('\n== H6 call-level view: calls, and one-sided 95% bound if the call is the unit')
for x_, c, m in (('X6', 'rgba', 'claude-opus-5-5'), ('X6', 'rgb3', 'claude-opus-5-5'), ('X6', 'alpha', 'claude-opus-5-5'), ('X6', 'rgba', 'claude-fable-5-2')):
    d = arm({x_}, c, m); n = len(d); print(f'{m[7:]} {c}: {n} calls; P(call reads >=1 hash) one-sided 95% upper bound {100*(1-0.05**(1/n)):.1f}%')
print('\n== wrap fallback: rows of p5/p6 that end inside a token (no space or line mark within 40 columns)')
for cols in (5, 6):
    cut = tot = 0
    for s in range(1, 13):
        _, text = gen_docs.gen_log(s)
        for page in core.split_lines(text, 4):
            rows, ncol = core.rows_of(page, cols, 1092, 'flow', 'space')
            for (o, r), nxt in zip(rows, rows[1:]):
                tot += 1; cut += not (r.endswith(' ') or r.endswith('¶'))
    print(f'p{cols}: {cut} of {tot} row breaks fall inside a token (ncol {ncol})')
