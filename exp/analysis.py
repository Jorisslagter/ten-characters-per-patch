#!/usr/bin/env python3
"""All numbers of the paper, from runs/main/*.json (via score.py) and runs/e0_cost_*.json. Writes results.json; prints the ledger."""
import json, os
import numpy as np
import core, conditions, gen_docs, score, stats, design
R = score.load('main')
MODELS = {'opus': design.OPUS, 'sonnet': design.SONNET, 'haiku': design.HAIKU, 'fable': design.FABLE}
OUT, H, A = {}, {}, {}


def sel(x=None, task='lookup', cond=None, model='opus', effort='low', rep=1):
    """{doc: call} for one arm; x may be a set of experiments."""
    d = {}
    for r in R:
        c = r['call']
        if (c['task'], c['cond'], c['model'], c['effort'], c['rep']) == (task, cond, MODELS[model], effort, rep) and (x is None or c['x'] in x):
            d[c['doc']] = r
    return d


def rows(call, field='hash'):
    if call['call']['task'] != 'lookup' and field == 'hash': field = None
    return [z for z in call['rows'] if field is None or z['field'] == field]


def err(rs): return sum(z['cls'] != 'correct' for z in rs)


CLS = ('correct', 'near', 'misbinding', 'other', 'abstained', 'missing')
def counts(rs): return {k: sum(z['cls'] == k for z in rs) for k in CLS}


def tot_out(c): return c['total'].get('output_tokens') or 0


def arm(d, field='hash'):
    rs = [z for c in d.values() for z in rows(c, field)]
    n, k = len(rs), len(rs) - err(rs)
    mem = [c['mem'] for c in d.values() if c['mem'] is not None]
    return dict(docs=len(d), calls_ok=sum(c['ok'] for c in d.values()), n=n, correct=k, acc=k / n if n else None, ci=list(stats.cp(k, n)) if n else None,
                docs_with_error=sum(err(rows(c, field)) > 0 for c in d.values()), cls=counts(rs), mem=float(np.mean(mem)) if mem else None,
                mem_range=[min(mem), max(mem)] if mem else None, out=float(np.mean([tot_out(c) for c in d.values()])),
                think=float(np.mean([c['thinking'] or 0 for c in d.values()])), weighted=float(np.mean([c['weighted'] for c in d.values()])))


def paired(a, b, field='hash', B=10000):
    """err(a) - err(b) on common documents: estimate, one-sided 95% upper bound, two-sided CI, sign-flip p, McNemar p."""
    docs = sorted(set(a) & set(b)); per = []; disc = [0, 0]
    if not docs: return None
    for d in docs:
        ra, rb = {z['i']: z for z in rows(a[d], field)}, {z['i']: z for z in rows(b[d], field)}
        ea = [ra[i]['cls'] != 'correct' for i in ra]; eb = [rb[i]['cls'] != 'correct' for i in ra]
        per.append((sum(ea), sum(eb), len(ea)))
        disc[0] += sum(x and not y for x, y in zip(ea, eb)); disc[1] += sum(y and not x for x, y in zip(ea, eb))
    per = np.array(per, float); n = per[:, 2].sum(); est = (per[:, 0].sum() - per[:, 1].sum()) / n
    rng = np.random.default_rng(7); idx = rng.integers(0, len(docs), (B, len(docs)))
    bs = (per[idx, 0].sum(1) - per[idx, 1].sum(1)) / per[idx, 2].sum(1)
    deg = per[:, :2].sum() == 0
    up = 1 - 0.05 ** (1 / n) if deg else float(np.percentile(bs, 95))
    k = per[:, 0].sum()
    return dict(docs=len(docs), n=int(n), err_a=int(k), err_b=int(per[:, 1].sum()), diff=float(est), upper95=float(up),
                ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], degenerate=bool(deg),
                exact_upper_a=float(stats.S.beta.ppf(.95, k + 1, n - k)), signflip_p=stats.sign_flip(per[:, 0] - per[:, 1]),
                mcnemar_p=stats.mcnemar(*disc), discordant=disc, per_doc=(per[:, 0] - per[:, 1]).tolist())


def ratio(a, b, key, B=10000):
    docs = sorted(set(a) & set(b))
    if not docs: return None
    x = np.array([key(a[d]) for d in docs], float); y = np.array([key(b[d]) for d in docs], float)
    rng = np.random.default_rng(7); idx = rng.integers(0, len(docs), (B, len(docs))); bs = x[idx].mean(1) / y[idx].mean(1)
    return dict(ratio=float(x.mean() / y.mean()), ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                lo95=float(np.percentile(bs, 5)), up95=float(np.percentile(bs, 95)), a=float(x.mean()), b=float(y.mean()), docs=len(docs))


def weighted(c): return c['weighted']
def mem(c): return c['mem']


# ---------- arms ----------
for m in MODELS:
    for c in ('text', 'p4', 'p5', 'p6', 'p7', 'm6', 'k5', 'k6', 's6', 't6', 'p6-ng', 'rgba', 'rgb3', 'alpha'):
        d = sel(None, 'lookup', c, m)
        if d: A[f'{m}:{c}'] = arm(d)
for c in ('text', 'p5'):
    d = sel(None, 'lookup', c, 'opus', 'high')
    if d: A[f'opus-high:{c}'] = arm(d)
for m in ('opus', 'sonnet'):
    for c in ('text', 'p5'):
        d = sel(None, 'computed', c, m)
        if d:
            A[f'{m}:computed:{c}'] = arm(d, None)
            A[f'{m}:computed:{c}']['by_kind'] = {k: [sum(z['cls'] == 'correct' for r in d.values() for z in r['rows'] if z['field'] == k), sum(1 for r in d.values() for z in r['rows'] if z['field'] == k)] for k in ('count', 'argmax', 'next', 'compare')}
OUT['arms'] = A
OUT['other_fields'] = {f'{m}:{c}:{f}': {k: arm(sel(None, 'lookup', c, m), f)[k] for k in ('n', 'correct', 'cls')} for m in MODELS for c in ('text', 'p4', 'p5', 'p6', 'p7') for f in ('ms', 'line') if sel(None, 'lookup', c, m)}
# ---------- H1, H2 ----------
for m in MODELS: H['H1' if m == 'opus' else 'H2:' + m] = paired(sel(None, 'lookup', 'p5', m), sel(None, 'lookup', 'text', m))
T1, P1 = sel({'X1'}, 'lookup', 'text'), sel({'X1'}, 'lookup', 'p5')
H['H1b_doc'] = ratio(T1, P1, mem); H['H1b_weighted'] = ratio(T1, P1, weighted)
# ---------- H3 ----------
P6 = sel(None, 'lookup', 'p6')
H['H3a'] = paired(P6, P1); H['H3b'] = paired(P6, sel(None, 'lookup', 'k6'))
for c in ('s6', 't6', 'm6'): H[f'p6-{c}'] = paired(P6, sel(None, 'lookup', c))
H['p7-p5'] = paired(sel(None, 'lookup', 'p7'), P1); H['p4-p5'] = paired(sel(None, 'lookup', 'p4'), P1); H['k5-p5'] = paired(sel(None, 'lookup', 'k5'), P1)
# ---------- H4 ----------
a = A['opus:p6']['cls']; bad = sum(v for k, v in a.items() if k != 'correct')
H['H4'] = dict(noncorrect=bad, abstained=a['abstained'], upper=stats.cp(a['abstained'], bad)[1] if bad else None)
H['H4_all'] = {k: dict(noncorrect=v['n'] - v['correct'], abstained=v['cls']['abstained'], wrong=v['cls']['near'] + v['cls']['misbinding'] + v['cls']['other'],
                       ci=stats.cp(v['cls']['abstained'], v['n'] - v['correct']) if v['n'] > v['correct'] else None) for k, v in A.items() if 'computed' not in k}
# ---------- H5 ----------
PAGE = ('p4', 'p5', 'p6', 'p7', 'm6', 'k5', 'k6', 's6', 't6', 'p6-ng')
mb = []
for m in MODELS:
    for c in PAGE:
        for d, call in sel(None, 'lookup', c, m).items():
            for z in call['rows']:
                if z['cls'] == 'misbinding' and z['field'] == 'hash': mb.append(dict(model=m, cond=c, doc=d, dist=z['dist'], step=z['step'], value=z['value'], truth=z['truth']))
o = [x for x in mb if x['model'] == 'opus']; loc = sum(abs(x['dist']) <= 2 for x in o)
H['H5'] = dict(n=len(o), docs=len({x['doc'] for x in o}), local=loc, p=float(stats.S.binom.sf(loc - 1, len(o), 4 / 149)) if o else None,
               all_models=len(mb), all_local=sum(abs(x['dist']) <= 2 for x in mb), dists=[x['dist'] for x in mb], by={m: sum(x['model'] == m for x in mb) for m in MODELS})
H['H5_list'] = mb
H['near_row'] = [dict(model=r['call']['model'], cond=r['call']['cond'], doc=r['call']['doc'], **{k: z[k] for k in ('step', 'value', 'truth', 'near_row')})
                 for r in R if r['call']['task'] == 'lookup' for z in r['rows'] if z.get('near_row') is not None]
# ---------- H6 ----------
H['H6'] = {k: dict(n=A[k]['n'], correct=A[k]['correct'], upper=stats.cp(A[k]['correct'], A[k]['n'])[1], cls=A[k]['cls']) for k in ('opus:rgba', 'opus:rgb3', 'opus:alpha', 'fable:rgba') if k in A}
# ---------- H7 and genres ----------
for m in ('opus', 'sonnet'): H['H7:' + m] = paired(sel(None, 'computed', 'p5', m), sel(None, 'computed', 'text', m), None)
G = {}
for m in ('opus', 'sonnet'):
    for g in ('prose', 'code', 'json'):
        T, P, C = (sel(None, g, c, m) for c in ('text', 'p5', 'closed'))
        ds = sorted(set(T) & set(P) & set(C))
        if not ds: continue
        ks = [(d, z['i']) for d in ds for z in C[d]['rows'] if z['cls'] != 'correct']
        ok = lambda D, d, i: [z for z in D[d]['rows'] if z['i'] == i][0]['cls'] == 'correct'
        nt, np_ = sum(ok(T, d, i) for d, i in ks), sum(ok(P, d, i) for d, i in ks)
        po = sum(ok(T, d, i) and not ok(P, d, i) for d, i in ks); to = sum(ok(P, d, i) and not ok(T, d, i) for d, i in ks)
        G[f'{m}:{g}'] = dict(n=len(ks), docs=len(ds), closed_hits=sum(z['cls'] == 'correct' for d in ds for z in C[d]['rows']), text=nt, page=np_, text_ci=stats.cp(nt, len(ks)), page_ci=stats.cp(np_, len(ks)),
                             text_cls=counts([z for d in ds for z in T[d]['rows']]), page_cls=counts([z for d in ds for z in P[d]['rows']]), chars=[T[d]['chars'] for d in ds], mem_text=[T[d]['mem'] for d in ds], mem_page=[P[d]['mem'] for d in ds],
                             ratio=float(np.mean([T[d]['mem'] for d in ds]) / np.mean([P[d]['mem'] for d in ds])), cpt=float(np.sum([T[d]['chars'] for d in ds]) / np.sum([T[d]['mem'] for d in ds])),
                             out_text=float(np.mean([tot_out(T[d]) for d in ds])), out_page=float(np.mean([tot_out(P[d]) for d in ds])), only_page_wrong=po, only_text_wrong=to, mcnemar=stats.mcnemar(po, to),
                             page_wrong=[(d, z['i'], z['field'], z['truth'], z['value']) for d in ds for z in P[d]['rows'] if z['cls'] != 'correct'], text_wrong=[(d, z['i'], z['field'], z['truth'], z['value']) for d in ds for z in T[d]['rows'] if z['cls'] != 'correct'])
OUT['genres'] = G
# ---------- H8 ----------
H['H8:low'] = ratio(P1, T1, tot_out); H['H8:high'] = ratio(sel(None, 'lookup', 'p5', 'opus', 'high'), sel(None, 'lookup', 'text', 'opus', 'high'), tot_out)
for m in ('sonnet', 'haiku', 'fable'):
    H['H8:' + m] = ratio(sel(None, 'lookup', 'p5', m), sel(None, 'lookup', 'text', m), tot_out)
    H['weighted:' + m] = ratio(sel(None, 'lookup', 'text', m), sel(None, 'lookup', 'p5', m), weighted)
for m in ('opus', 'sonnet'):
    H['H8:computed:' + m] = ratio(sel(None, 'computed', 'p5', m), sel(None, 'computed', 'text', m), tot_out)
    H['weighted:computed:' + m] = ratio(sel(None, 'computed', 'text', m), sel(None, 'computed', 'p5', m), weighted)
# ---------- X4 ----------
H['X4'] = paired(sel(None, 'lookup', 'p6-ng'), P6)
# ---------- H10 ----------
r1, r2, r3 = (sel(None, 'lookup', 'p6', 'opus', 'low', k) for k in (1, 2, 3)); W = {}
for d in sorted(set(r1) & set(r2) & set(r3)):
    for z1, z2, z3 in zip(rows(r1[d]), rows(r2[d]), rows(r3[d])): W[(d, z1['i'])] = tuple(z['cls'] != 'correct' for z in (z1, z2, z3))
w = list(W.values())
H['H10'] = dict(items=len(w), marginal=[sum(x[k] for x in w) for k in range(3)], wrong1=sum(x[0] for x in w), again2=sum(x[0] and x[1] for x in w), again3=sum(x[0] and x[2] for x in w), ever=sum(any(x) for x in w), all3=sum(all(x) for x in w))
# ---------- H11 ----------
sp = []
for d, call in sel(None, 'lookup', 'm6').items():
    recs, text = gen_docs.gen_log(d); P = core.split_lines(text, 4); pr = gen_docs.parts(recs); p6 = {z['i']: z for z in rows(P6[d])} if d in P6 else {}
    for z in rows(call):
        a0, b0 = pr[z['page']]; ls = P[z['page']].split('\n'); k = z['step'] - a0; off = sum(len(l) + 1 for l in ls[:k]) + len(ls[k]) - 12
        rr = core.rows_of(P[z['page']], 6, conditions.W, 'flow', 'mid')[0]
        ri = lambda x: max(i for i, (q, _) in enumerate(rr) if q <= x)
        sp.append((ri(off) != ri(off + 11), z['cls'] != 'correct', z['cls'], p6[z['i']]['cls'] != 'correct' if p6 else None))
H['H11'] = dict(split_n=sum(x[0] for x in sp), split_err=sum(x[0] and x[1] for x in sp), whole_n=sum(not x[0] for x in sp), whole_err=sum((not x[0]) and x[1] for x in sp),
                split_abst=sum(x[0] and x[2] == 'abstained' for x in sp), split_items_err_in_p6=sum(x[0] and bool(x[3]) for x in sp))
# ---------- position ----------
pos = {}
for c in ('p5', 'p6', 'p7'):
    for d, call in sel(None, 'lookup', c).items():
        for z in rows(call):
            e = pos.setdefault(f"{c}:{z['page']}:{z['tercile']}", [0, 0]); e[0] += z['cls'] != 'correct'; e[1] += 1
OUT['position'] = pos
# ---------- H9 ----------
E0 = {}
for m in MODELS.values():
    q = json.load(open(os.path.join(core.HERE, 'runs', f'e0_cost_{m}.json'))); base = q[0]['input']
    E0[m] = [dict(w=x['w'], h=x['h'], kind=x['kind'], net=x['input'] - base, patches=-(-x['w'] // 28) * -(-x['h'] // 28)) for x in q if x['kind'] != 'none']
OUT['E0'] = E0
H['H9'] = dict(residuals={m: sorted({x['net'] - x['patches'] for x in v if max(x['w'], x['h']) <= 2000}) for m, v in E0.items()}, cells=sum(max(x['w'], x['h']) <= 2000 for x in E0[design.OPUS]), calls=sum(len(v) + 2 for v in E0.values()))
OUT['tool_route_const'] = {m: sorted({round(r['mem'] - r['patches']) for r in R if r['patches'] and r['mem'] and r['call']['cond'][0] in 'pkstm' and r['call']['cond'] != 'p6-ng' and r['call']['model'] == MODELS[m]}) for m in MODELS}

# ---------- extra descriptive: split-row analysis of m6, stacked arms other fields, post hoc sweep ----------
def span_table(cond):
    out = {}
    for d, call in sel(None, 'lookup', cond).items():
        recs, text = gen_docs.gen_log(d); P = core.split_lines(text, 4); pr = gen_docs.parts(recs)
        for z in rows(call):
            a0, _ = pr[z['page']]; ls = P[z['page']].split('\n'); k = z['step'] - a0
            base = sum(len(l) + 1 for l in ls[:k]); line = ls[k]
            rr = core.rows_of(P[z['page']], 6, conditions.W, 'flow', 'mid' if cond == 'm6' else 'space')[0]
            ri = lambda x: max(i for i, (q, _) in enumerate(rr) if q <= x)
            lab, hs = line.index('step_'), len(line) - 12
            kind = 'hash split' if ri(base + hs) != ri(base + hs + 11) else ('label split' if ri(base + lab) != ri(base + lab + 7) else ('label and hash on different rows' if ri(base + lab + 7) != ri(base + hs) else 'same row'))
            e = out.setdefault(kind, [0, 0, 0]); e[0] += z['cls'] != 'correct'; e[1] += 1; e[2] += z['cls'] == 'abstained'
    return out


H['H11_span'] = {c: span_table(c) for c in ('m6', 'p6')}
H['stacked_other'] = {}
for k in ('rgba', 'rgb3', 'alpha'):
    for m in ('opus', 'fable'):
        d = sel(None, 'lookup', k, m)
        if d: H['stacked_other'][f'{m}:{k}'] = {f: [sum(z['cls'] == 'correct' for c in d.values() for z in c['rows'] if z['field'] == f), sum(1 for c in d.values() for z in c['rows'] if z['field'] == f)] for f in ('ms', 'line')}
R_POST = score.load('post')
SUB = {}
R_keep = R
for r in R_POST:
    c = r['call']; SUB.setdefault((c['model'], c['cond']), {})[c['doc']] = r
OUT['post'] = {}
for (m, c), d in SUB.items():
    short = [k for k, v in MODELS.items() if v == m][0]
    OUT['post'][f'{short}:{c}'] = arm(d)
OUT['post_meta'] = dict(calls=len(R_POST), ok=sum(r['ok'] for r in R_POST), weighted=sum(r['weighted'] for r in R_POST))

# ---------- extras quoted in the prose (post hoc or descriptive) ----------
EX = {}
def nc(m, c, sub):
    v = A.get(f'{m}:{c}') if sub == 'main' else OUT['post'].get(f'{m}:{c}')
    return v
def one_sided_upper(k, n): return 1 - 0.05 ** (1 / n) if k == 0 else float(stats.S.beta.ppf(.95, k + 1, n - k))
EX['H4_p6'] = {m: dict(noncorrect=A[f'{m}:p6']['n'] - A[f'{m}:p6']['correct'], abstained=A[f'{m}:p6']['cls']['abstained'],
                       upper=one_sided_upper(0, A[f'{m}:p6']['n'] - A[f'{m}:p6']['correct']) if A[f'{m}:p6']['n'] > A[f'{m}:p6']['correct'] else None) for m in ('opus', 'sonnet', 'fable', 'haiku') if f'{m}:p6' in A}
EX['H4_trailing_q'] = [z['value'] for c in sel(None, 'lookup', 'p6').values() for z in rows(c) if z['cls'] != 'correct' and '?' in (z['value'] or '')]
sub = {}
for x in score.load('post'):
    for z in x['rows']:
        if z['cls'] == 'near' and x['call']['task'] == 'lookup' and z['field'] == 'hash':
            for a, b in zip(z['truth'], z['value'].lower()):
                if a != b: sub[f"{[k for k, v in MODELS.items() if v == x['call']['model']][0]}:{x['call']['cond']}:{a}>{b}"] = sub.get(f"{[k for k, v in MODELS.items() if v == x['call']['model']][0]}:{x['call']['cond']}:{a}>{b}", 0) + 1
EX['post_substitutions'] = dict(sorted(sub.items(), key=lambda t: -t[1]))
ae_main = sum(1 for c in sel(None, 'lookup', 'p6', 'fable').values() for z in rows(c) if z['cls'] == 'near' for a, b in zip(z['truth'], z['value'].lower()) if (a, b) == ('a', 'e'))
EX['fable_p6_a_to_e'] = ae_main
# glyph similarity of renderer A (hexadecimal characters), pixel L1 distance between bitmaps of one character, rank of a/e among all pairs
from PIL import Image as _I
def glyph(c, cw):
    f = core.font_for(cw); asc, desc = f.getmetrics(); im = _I.new('L', (int(cw + 3), 14), 255); core.ImageDraw.Draw(im).text((1, (14 - (asc + desc)) / 2), c, fill=0, font=f)
    return np.array(im).astype(float)
def ae_rank(cw):
    G = '0123456789abcdef'; B = {c: glyph(c, cw) for c in G}
    ds = sorted((np.abs(B[a] - B[b]).sum(), a + b) for i, a in enumerate(G) for b in G[i + 1:])
    return [p for _, p in ds].index('ae') + 1
EX['ae_rank'] = {f'{28 / k:.2f}': ae_rank(28 / k) for k in (5, 6, 7)}; EX['n_pairs'] = 120
# misbindings post hoc
pm = {}; pl = 0; pt = 0
for x in score.load('post'):
    if x['call']['task'] != 'lookup': continue
    for z in x['rows']:
        if z['cls'] == 'misbinding' and z['field'] == 'hash':
            m = [k for k, v in MODELS.items() if v == x['call']['model']][0]; pm[m] = pm.get(m, 0) + 1; pt += 1; pl += abs(z['dist']) <= 2
EX['post_misbindings'] = dict(by=pm, total=pt, local=pl)
_t0 = min(r['started'] for r in score.load('post'))
EX['main_started_before_post'] = sum(r['started'] < _t0 for r in R)
EX['post_cells'] = dict(conditions=len({r['call']['cond'] for r in score.load('post')}), model_conditions=len({(r['call']['model'], r['call']['cond']) for r in score.load('post')}))
EX['x2_fable'] = None
OUT['extra'] = EX
# ---------- Holm ----------
ps = dict(H3a=H['H3a']['signflip_p'], H3b=H['H3b']['signflip_p'], H5=H['H5']['p'] if H['H5']['p'] is not None else 1.0, X4=H['X4']['signflip_p'] if H['X4'] else 1.0)
H['holm'] = dict(zip(ps, stats.holm(list(ps.values()))))
OUT['H'] = H
OUT['meta'] = dict(calls=len(R), ok=sum(r['ok'] for r in R), not_ok=[(design.cid(r['call']), r['failure'], r['stop'], r['n_calls']) for r in R if not r['ok']], served=sorted({s for r in R for s in (r['served'] or [])}), cli=sorted({str(r['cli']) for r in R}),
                   start=min(r['started'] for r in R), end=max(r['started'] for r in R), retried=sum((r['tries'] or 1) > 1 for r in R), extra_reqs=sum(r['n_req'] != 2 for r in R),
                   input=sum(sum((r['total'].get(k) or 0) for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')) for r in R), output=sum(tot_out(r) for r in R), weighted=sum(r['weighted'] for r in R), items=sum(len(r['rows']) for r in R))
json.dump(OUT, open(os.path.join(core.HERE, 'results.json'), 'w'), indent=1, default=float)

if __name__ == '__main__':
    print(json.dumps(OUT['meta'])[:1500])
    for k, v in A.items(): print(f"{k:22s} docs {v['docs']:2d} n {v['n']:4d} acc {v['acc']:.4f} [{v['ci'][0]:.3f},{v['ci'][1]:.3f}] {v['cls']} mem {v['mem'] or 0:.0f} out {v['out']:.0f} think {v['think']:.0f} w {v['weighted']:.0f}")
    for k, v in H.items():
        if k not in ('H5_list', 'H4_all'): print(k, {a: b for a, b in v.items() if a != 'per_doc'} if isinstance(v, dict) else v)
    for k, v in G.items(): print(k, {a: b for a, b in v.items() if a not in ('page_wrong', 'text_wrong')})
