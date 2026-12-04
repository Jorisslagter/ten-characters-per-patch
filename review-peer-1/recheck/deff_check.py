#!/usr/bin/env python3
"""Independent recomputation of the design effect at which the 2 pp margin is reached (REVIEW-peer-2)."""
import math
from scipy import stats as S
from scipy.optimize import brentq
for name, n in (('Opus', 480), ('Sonnet', 240)):
    print(f'{name}: zero errors, DEFF* = n*ln(0.98)/ln(0.05) = {n*math.log(0.98)/math.log(0.05):.3f}')
# Fable: 1 error in 240; effective sample n/deff with the error count scaled k/deff (beta form allows non-integer)
f = lambda deff: S.beta.ppf(.95, 1 / deff + 1, (240 - 1) / deff) - 0.02
print('Fable (k scaled): bound at deff=1 = %.4f; DEFF* = %.3f' % (S.beta.ppf(.95, 2, 239), brentq(f, 0.5, 3)))
# alternative: keep k=1 fixed, shrink n only
g = lambda deff: S.beta.ppf(.95, 2, 240 / deff - 1) - 0.02
print('Fable (k fixed at 1): DEFF* = %.3f' % brentq(g, 0.5, 3))
