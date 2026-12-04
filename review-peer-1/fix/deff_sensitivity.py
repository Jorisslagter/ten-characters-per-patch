#!/usr/bin/env python3
"""F1 sensitivity: design effect (DEFF) at which the one-sided 95% upper bound of the error difference crosses the 2 pp margin.
Model: n items of a call set behave like n/DEFF independent items; k errors scale to k/DEFF (the text arm has 0 errors in all three cases).
Bound for k=0: 1-0.05^(DEFF/n). For k>0 the Clopper-Pearson one-sided bound with fractional (n/DEFF, k/DEFF) via the beta quantile.
Inputs: exp/results.json (counts) and review-peer-1/out/verify_out.txt section 5 (document-level DEFF of the error arms of this study).
  python deff_sensitivity.py [results.json] [verify_out.txt]"""
import sys, os, json, re
import numpy as np
from scipy.stats import beta
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__)); PE = os.path.dirname(os.path.dirname(HERE))
RJ = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PE, 'exp', 'results.json')
VO = sys.argv[2] if len(sys.argv) > 2 else os.path.join(PE, 'review-peer-1', 'out', 'verify_out.txt')
H = json.load(open(RJ))['H']
MARGIN = 0.02
def bound(n, k, deff):
    ne, ke = n / deff, k / deff
    return 1 - 0.05 ** (1 / ne) if k == 0 else beta.ppf(0.95, ke + 1, ne - ke)
arms = {'Opus 5.5': H['H1'], 'Sonnet 5.5': H['H2:sonnet'], 'Fable 5.2': H['H2:fable']}
print('== one-sided 95% upper bound (pp) of the error difference page - text, by DEFF')
grid = (1, 1.25, 1.5, 1.6, 2, 2.5, 3, 3.2, 4)
print('DEFF       ' + ''.join(f'{d:>7}' for d in grid))
cross = {}
for name, h in arms.items():
    n, k = h['n'], h['err_a']
    print(f'{name:11s}' + ''.join(f'{100*bound(n,k,d):7.2f}' for d in grid) + f'   (n={n}, errors={k}, text errors={h["err_b"]}, item-level exact bound {100*h["exact_upper_a"]:.2f}, bootstrap bound {100*h["upper95"]:.2f})')
    f = lambda d: bound(n, k, d) - MARGIN
    if f(1) >= 0: cross[name] = 1.0
    else: cross[name] = brentq(f, 1, 50)
print('\n== DEFF at which the bound equals the 2 pp margin (above it, non-inferiority is not shown)')
for name, d in cross.items(): print(f'{name:11s} DEFF* = {d:.2f}')
# closed form check for zero errors
for name, n in (('Opus 5.5', 480), ('Sonnet 5.5', 240)):
    print(f'closed form {name}: n*ln(0.98)/ln(0.05) = {n*np.log(0.98)/np.log(0.05):.2f}')
print('\n== Fable, effect of the rule: bound with one error, item-level exact, vs six-cluster percentile bootstrap')
h = arms['Fable 5.2']
print(f'exact item-level one-sided CP bound {100*h["exact_upper_a"]:.2f} pp; percentile bootstrap over 6 documents {100*h["upper95"]:.2f} pp; per-document errors {h["per_doc"]}')
print('with one error in six clusters the bootstrap 95th percentile can only take values k/240 (k = 0, 1, 2, ...): it is the value of 1 error of 240 in the resample mean, not an exact bound')
print('\n== DEFF observed in this study (document level, ANOVA ICC, arms with >=5 errors), strong models only')
txt = open(VO).read().split('== 5.')[1].split('-- what the H1')[0]
d = []
for l in txt.splitlines():
    m = re.match(r'(\S+)\s+errors (\d+)/(\d+).*deff_doc ([\d.]+)', l)
    if m and not m.group(1).replace('post:', '').startswith('haiku'): d.append((m.group(1), float(m.group(4))))
for a, v in d: print(f'{a:32s} deff_doc {v}')
print(f'range over {len(d)} strong-model arms: {min(v for _,v in d):.2f} to {max(v for _,v in d):.2f}; arms above 1.6: {[a for a,v in d if v>1.6]}')
print('Haiku arms with whole pages abstained reach deff_doc 5 to 26 (same table): large design effects occur in this harness.')
