#!/usr/bin/env python3
"""Statistics used in the paper. Items (distinct hashes) are the unit; documents (seeds) are the cluster."""
import math, random
import numpy as np
from scipy import stats as S


def cp(k, n, a=0.05):
    """Clopper-Pearson exact interval."""
    lo = 0.0 if k == 0 else S.beta.ppf(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else S.beta.ppf(1 - a / 2, k + 1, n - k)
    return lo, hi


def mcnemar(b, c):
    """Exact two-sided McNemar on discordant pairs (binomial, p = 1/2)."""
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * S.binom.cdf(min(b, c), n, 0.5))


def cluster_boot(table, stat, B=10000, seed=0):
    """table: {cluster: list of rows}; stat: function(list of rows) -> float. Percentile interval over clusters."""
    rng = random.Random(seed); ks = list(table); out = []
    for _ in range(B):
        rows = []
        for _ in ks: rows += table[rng.choice(ks)]
        out.append(stat(rows))
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def sign_flip(d, B=20000, seed=0):
    """Paired sign-flip permutation test on per-cluster differences (exact if 2^n <= B)."""
    d = np.array(d, float); obs = abs(d.sum()); n = len(d)
    if 2 ** n <= B:
        tot = [abs(sum(x if (m >> i) & 1 else -x for i, x in enumerate(d))) for m in range(2 ** n)]
    else:
        rng = np.random.default_rng(seed); tot = np.abs((rng.choice([-1, 1], size=(B, n)) * d).sum(1))
    return float(np.mean(np.array(tot) >= obs - 1e-12))


def holm(ps):
    """Holm-adjusted p-values, same order as given."""
    o = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0] * len(ps); m = 0
    for r, i in enumerate(o):
        m = max(m, min(1, (len(ps) - r) * ps[i])); adj[i] = m
    return adj


if __name__ == '__main__':
    assert abs(cp(0, 51)[1] - 0.0697) < 1e-3 and cp(51, 51)[1] == 1.0
    assert abs(mcnemar(1, 9) - 0.021484375) < 1e-12
    assert holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
    assert abs(sign_flip([1, 1, 1, 1, 1]) - 2 / 32) < 1e-12
    print('stats ok; 0/51 upper 95% two-sided', round(cp(0, 51)[1], 4), 'one-sided', round(1 - 0.05 ** (1 / 51), 4))
