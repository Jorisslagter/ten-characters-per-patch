#!/usr/bin/env python3
"""Independent checks for REVIEW-peer-1.md. Read-only on exp/: imports gen_docs/conditions only to regenerate
materials and images; scoring, bounds and bootstraps are re-implemented here.
  python verify.py /path/to/paper-en/exp  > verify_out.txt
Needs numpy, scipy, Pillow 13.0.0 (macOS Menlo for image regeneration)."""
import glob, hashlib, json, math, os, re, sys, random, statistics
from collections import Counter, defaultdict
import numpy as np
from scipy import stats as S

EXP = os.path.abspath(sys.argv[1]); sys.path.insert(0, EXP)
import gen_docs  # noqa: E402

def load(sub):
    out = []
    for p in sorted(glob.glob(os.path.join(EXP, 'runs', sub, '*.json'))):
        r = json.load(open(p)); r['_file'] = os.path.basename(p); out.append(r)
    return out

MAIN, POST = load('main'), load('post')
print('== counts', len(MAIN), len(POST))

# ---------- 1. timestamps against the lock ----------
lock_t = open(os.path.join(EXP, 'PREREG.lock')).readline().strip()
print('\n== 1. timestamps; lock line:', lock_t, '(UTC; local = UTC+1)')
for name, R in (('main', MAIN), ('post', POST)):
    st = sorted(r['started'] for r in R)
    print(name, 'first start', st[0], 'last start', st[-1])
sm = load('smoke'); print('smoke files', len(sm), 'starts', sorted(r.get('started', '?') for r in sm)[:1], sorted(r.get('started', '?') for r in sm)[-1:])
post0 = min(r['started'] for r in POST)
print('main calls started strictly before first post call:', sum(r['started'] < post0 for r in MAIN), '; at same second:', sum(r['started'] == post0 for r in MAIN))
print('main calls started before lock second 19:28:36:', sum(r['started'] < '2026-12-01T19:28:36' for r in MAIN))

# ---------- 2. materials ----------
print('\n== 2. materials')
allh, chars, lens = [], [], []
for s in range(1, 13):
    recs, t = gen_docs.gen_log(s); allh += [x['hash'] for x in recs]; chars.append(len(t)); lens += [len(l) for l in t.split('\n')]
print('hashes', len(allh), 'distinct', len(set(allh)), '| doc chars mean', statistics.mean(chars), 'min', min(chars), 'max', max(chars), '| line length mean %.1f' % statistics.mean(lens))
print('X1 p5 Opus stored chars:', sorted({r['chars'] for r in MAIN if r['call']['x'] == 'X1'})[:3], '... mean', statistics.mean(r['chars'] for r in MAIN if r['call']['x'] == 'X1' and r['call']['cond'] == 'p5'))

# ---------- 3. independent hash scorer ----------
LINE = re.compile(r'^\s*[*_]*\s*(\d+)\s*[:.)]\s*[*_`]*\s*(.*?)\s*[*_`]*\s*$')
def parse(ans):
    got = {}
    for l in (ans or '').splitlines():
        m = LINE.match(l)
        if m and int(m.group(1)) not in got: got[int(m.group(1))] = m.group(2).strip().strip('`*').strip()
    return got
def ok_call(r):
    return 'failure' not in r and not r.get('is_error') and 'mcp__doc__read_document' in (r.get('tool_calls') or []) and r.get('stop') == 'end_turn'
def hash_rows(r):
    c = r['call']; recs, _ = gen_docs.gen_log(c['doc']); items = gen_docs.items_lookup(c['doc'], recs)
    got = parse(r.get('answer')) if ok_call(r) else {}
    out = []
    for i, it in enumerate(items, 1):
        if it['field'] != 'hash': continue
        v = (got.get(i) or '').lower()
        out.append(dict(i=i, page=it['page'], truth=it['truth'], value=v, correct=v == it['truth'], abst=v.startswith('?') or v == ''))
    return out
arms = defaultdict(dict)
for r in MAIN + POST:
    c = r['call']
    if c['task'] != 'lookup': continue
    key = f"{'post:' if r in POST else ''}{c['model'][7:]}:{c['cond']}:{c['effort']}:r{c['rep']}"
    arms[key][c['doc']] = hash_rows(r)
print('\n== 3. independent hash scoring (arm: correct/n, docs, docs with error)')
IND = {}
for k in sorted(arms):
    rs = [z for d in arms[k].values() for z in d]; kk = sum(z['correct'] for z in rs)
    IND[k] = (kk, len(rs)); print(f'{k:32s} {kk}/{len(rs)} docs {len(arms[k])} docs_err {sum(any(not z["correct"] for z in d) for d in arms[k].values())} abst {sum(z["abst"] for z in rs)}')
RES = json.load(open(os.path.join(EXP, 'results.json')))
print('-- mismatches against results.json (arms with effort low, rep 1):')
mm = 0
for k, v in RES['arms'].items():
    if 'computed' in k: continue
    m, cond = k.split(':'); eff = 'high' if m.endswith('-high') else 'low'; m = m.replace('-high', '')
    name = {'opus': 'opus-5-5', 'sonnet': 'sonnet-5-5', 'haiku': 'haiku-5-5', 'fable': 'fable-5-2'}[m]
    ik = IND.get(f'{name}:{cond}:{eff}:r1')
    if ik is None or ik != (v['correct'], v['n']): mm += 1; print('MISMATCH', k, 'results.json', (v['correct'], v['n']), 'independent', ik)
for k, v in RES['post'].items():
    m, cond = k.split(':'); name = {'opus': 'opus-5-5', 'sonnet': 'sonnet-5-5', 'haiku': 'haiku-5-5', 'fable': 'fable-5-2'}[m]
    ik = IND.get(f'post:{name}:{cond}:low:r1')
    if ik != (v['correct'], v['n']): mm += 1; print('MISMATCH post', k, (v['correct'], v['n']), ik)
print('mismatches:', mm)

# ---------- 4. bounds ----------
print('\n== 4. bounds')
def exact0(n): return 1 - 0.05 ** (1 / n)
def cp1(k, n): return 1 - 0.05 ** (1 / n) if k == 0 else S.beta.ppf(.95, k + 1, n - k)
def cp2(k, n): return (0.0 if k == 0 else S.beta.ppf(.025, k, n - k + 1), 1.0 if k == n else S.beta.ppf(.975, k + 1, n - k))
for n in (480, 240, 120, 80, 160, 48, 24, 12, 6):
    print(f'1-0.05^(1/{n}) = {100*exact0(n):.2f}%')
print('one-sided 95%% CP upper 1/240 = %.2f%%, 2/240 = %.2f%%' % (100 * cp1(1, 240), 100 * cp1(2, 240)))
for k, n in ((145, 160), (132, 160), (158, 160), (152, 160), (240, 240), (0, 160), (1, 160), (477, 480)):
    lo, hi = cp2(k, n); print(f'CP two-sided {k}/{n}: {100*lo:.1f}-{100*hi:.1f}')
print('H4 one-sided bounds 0/3, 0/15, 0/28:', [round(100 * exact0(n), 1) for n in (3, 15, 28)])
# own cluster bootstrap (by document) for err(page)-err(text), different RNG from analysis.py
def boot(pa, pb, B=20000, seed=12345):
    docs = sorted(set(pa) & set(pb)); rng = np.random.default_rng(seed)
    e = np.array([[sum(not z['correct'] for z in pa[d]), sum(not z['correct'] for z in pb[d]), len(pa[d])] for d in docs], float)
    idx = rng.integers(0, len(docs), (B, len(docs))); bs = (e[idx, 0].sum(1) - e[idx, 1].sum(1)) / e[idx, 2].sum(1)
    return float(np.percentile(bs, 95)), e
for m in ('opus-5-5', 'sonnet-5-5', 'fable-5-2', 'haiku-5-5'):
    pa, pb = arms[f'{m}:p5:low:r1'], arms[f'{m}:text:low:r1']
    ub, e = boot(pa, pb); print(f'H1/H2 {m}: page err {int(e[:,0].sum())}/{int(e[:,2].sum())} text err {int(e[:,1].sum())}; own bootstrap 95th pct {100*ub:.2f} pp; per-doc page errors {e[:,0].astype(int).tolist()}')
# H3a own sign-flip (exact, two- and one-sided)
def signflip(d):
    d = np.array(d, float); n = len(d); obs = d.sum()
    tot = np.array([sum(x if (mm >> i) & 1 else -x for i, x in enumerate(d)) for mm in range(2 ** n)])
    return float(np.mean(np.abs(tot) >= abs(obs) - 1e-12)), float(np.mean(tot >= obs - 1e-12))
def perdoc(a, b): return [sum(not z['correct'] for z in arms[a][d]) - sum(not z['correct'] for z in arms[b][d]) for d in sorted(set(arms[a]) & set(arms[b]))]
for name, a, b in (('H3a p6-p5', 'opus-5-5:p6:low:r1', 'opus-5-5:p5:low:r1'), ('H3b p6-k6', 'opus-5-5:p6:low:r1', 'opus-5-5:k6:low:r1'),
                   ('X4 ng-p6', 'opus-5-5:p6-ng:low:r1', 'opus-5-5:p6:low:r1'), ('m6-p6', 'opus-5-5:m6:low:r1', 'opus-5-5:p6:low:r1'),
                   ('sonnet p6-p7', 'sonnet-5-5:p6:low:r1', 'sonnet-5-5:p7:low:r1'), ('fable p6-p7', 'fable-5-2:p6:low:r1', 'fable-5-2:p7:low:r1')):
    d = perdoc(a, b); two, one = signflip(d); print(f'{name}: per-doc diff {d}; exact sign-flip two-sided p={two:.4g}, one-sided p={one:.4g}')

# ---------- 5. clustering: how concentrated are errors? ----------
print('\n== 5. clustering of errors (arms with >=5 errors): per-page error counts and ANOVA ICC at page and document level')
def icc(groups):
    """one-way ANOVA ICC for binary outcomes, unequal group sizes allowed"""
    k = len(groups); N = sum(len(g) for g in groups); ybar = sum(sum(g) for g in groups) / N
    ssb = sum(len(g) * (np.mean(g) - ybar) ** 2 for g in groups); ssw = sum(sum((x - np.mean(g)) ** 2 for x in g) for g in groups)
    msb, msw = ssb / (k - 1), ssw / (N - k); n0 = (N - sum(len(g) ** 2 for g in groups) / N) / (k - 1)
    return (msb - msw) / (msb + (n0 - 1) * msw) if (msb + (n0 - 1) * msw) > 0 else float('nan')
for k in sorted(arms):
    rs = [z for d in arms[k].values() for z in d]; ne = sum(not z['correct'] for z in rs)
    if ne < 5 or ne == len(rs): continue
    pages = [[int(not z['correct']) for z in d if z['page'] == p] for d in arms[k].values() for p in range(4)]
    docs = [[int(not z['correct']) for z in d] for d in arms[k].values()]
    pe = sorted((sum(g) for g in pages), reverse=True)
    ip, idd = icc(pages), icc(docs)
    print(f'{k:30s} errors {ne}/{len(rs)}  page errs (desc) {pe[:8]}  ICC_page {ip:.3f} deff_page {1+9*ip:.2f}  ICC_doc {idd:.3f} deff_doc {1+39*idd:.2f}')
print('-- what the H1 zero-error bound becomes if the effective n is n/deff:')
for deff in (1, 1.5, 2, 3, 4, 10, 40):
    print(f'deff {deff:>4}: Opus n=480 -> {100*exact0(480/deff):.2f} pp; Sonnet n=240 -> {100*exact0(240/deff):.2f} pp')

# ---------- 6. a->e near misses, Fable p6 ----------
print('\n== 6. Fable p6 (renderer A, 12 chars/patch) near misses')
nm = [z for d in arms['fable-5-2:p6:low:r1'].values() for z in d if not z['correct'] and not z['abst'] and len(z['value']) == 12 and sum(a != b for a, b in zip(z['value'], z['truth'])) <= 2]
ae_items = sum(any(a == 'a' and b == 'e' for a, b in zip(z['truth'], z['value'])) for z in nm)
ae_subs = sum((a, b) == ('a', 'e') for z in nm for a, b in zip(z['truth'], z['value']))
print('near misses', len(nm), '| items with >=1 a->e', ae_items, '| a->e substitutions', ae_subs)

# ---------- 7. output tokens: result total vs sum of per-request outputs ----------
print('\n== 7. output tokens: total (result event) vs sum over requests')
diff = [(r['total']['output_tokens'] - sum(q['output_tokens'] for q in r['requests'])) for r in MAIN]
print('calls', len(diff), 'equal', sum(x == 0 for x in diff), 'median diff', statistics.median(diff), 'min', min(diff), 'max', max(diff))
thinking_gt_total = sum((r.get('thinking') or 0) > r['total']['output_tokens'] for r in MAIN); print('calls with thinking > total output:', thinking_gt_total)

# ---------- 8. bundle hashes: does the package regenerate the images that were sent? ----------
print('\n== 8. regenerate tool bundles and compare with stored bundle_sha (doc 1 and doc 7)')
import conditions  # noqa: E402
print('KRIMP_BIN =', conditions.KRIMP, 'exists', os.path.exists(conditions.KRIMP))
want = {}
for r in MAIN + POST:
    c = r['call']
    if c['task'] == 'lookup' and c['doc'] in (1, 7): want.setdefault((c['cond'], c['doc']), r['bundle_sha'])
for (cond, doc), sha in sorted(want.items()):
    _, text = gen_docs.gen_log(doc)
    try:
        blocks, _ = conditions.build(cond, text); got = hashlib.sha256(json.dumps(blocks).encode()).hexdigest()
        print(f'{cond:6s} d{doc}: {"MATCH" if got == sha else "DIFF "} stored {sha[:12]} regenerated {got[:12]}')
    except Exception as ex:
        print(f'{cond:6s} d{doc}: ERROR {type(ex).__name__}: {str(ex)[:100]}')

# ---------- 9. genre: prose item failed on pages by both models ----------
print('\n== 9. prose page errors')
for m in ('opus', 'sonnet'):
    for row in RES['genres'][f'{m}:prose']['page_wrong']: print(m, row[:3], 'truth', repr(row[3])[:60], 'value', repr(row[4])[:60])

# ---------- 10. served model ids and CLI ----------
print('\n== 10. served', sorted({s for r in MAIN + POST for s in r.get('served') or []}), 'cli', sorted({r.get('cli') for r in MAIN + POST}))
print('retries', sum(r.get('tries', 1) > 1 for r in MAIN + POST), 'failures', sum('failure' in r for r in MAIN + POST), 'requests!=2', sum(len(r.get('requests') or []) != 2 for r in MAIN + POST))
