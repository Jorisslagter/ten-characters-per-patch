#!/usr/bin/env python3
"""Strict scorer. One row per (call, item): correct / abstained / missing / wrong, wrong subclassified as
misbinding (exactly the same field of another line), near (Hamming distance <= 2, equal length), other.
  python score.py            writes runs/scored.json and prints a table per condition"""
import glob, json, os, re, sys
import core, gen_docs, design
LINE = re.compile(r'^\s*\**(\d+)\s*[:.]\**\s*(.*?)\s*$')


def norm(s): return re.sub(r'\s+', ' ', s.strip().strip('`*').strip()).strip()


def parse(answer):
    got = {}
    for l in (answer or '').splitlines():
        m = LINE.match(l)
        if m and int(m.group(1)) not in got: got[int(m.group(1))] = norm(m.group(2))
    return got


def ham(a, b): return sum(x != y for x, y in zip(a, b)) if len(a) == len(b) else 99


def score_call(c, answer, recs_items=None):
    task, doc = c['task'], c['doc']
    recs = None
    if task in ('lookup', 'computed'):
        recs, _ = gen_docs.gen_log(doc); items = (gen_docs.items_lookup if task == 'lookup' else gen_docs.items_computed)(doc, recs)
    else: items = gen_docs.genre_items(task, doc, gen_docs.genre_doc(task, doc))
    got, rows = parse(answer), []
    for i, it in enumerate(items, 1):
        v = got.get(i); row = dict(i=i, field=it.get('field') or it.get('kind'), step=it.get('step'), page=it.get('page'), tercile=it.get('tercile'), truth=it['truth'], value=v)
        truths = [norm(x) for x in it.get('alt', [it['truth']])]
        if v is None: row['cls'] = 'missing'
        elif v.startswith('?') or v == '': row['cls'] = 'abstained'
        elif any(v == t if task in ('prose', 'code') else v.lower() == t.lower() for t in truths): row['cls'] = 'correct'
        else:
            row['cls'] = 'other'
            if task == 'lookup':
                key = it['field']
                hits = [x['step'] for x in recs if str(x[key]) == v.lower() and x['step'] != it['step']]
                if hits:
                    row['cls'] = 'misbinding'; row['dist'] = min((h - it['step'] for h in hits), key=abs)
                elif ham(v.lower(), it['truth']) <= 2: row['cls'] = 'near'; row['ham'] = ham(v.lower(), it['truth'])
                else:
                    nb = min(recs, key=lambda x: core.lev(v.lower(), str(x[key]))); row['lev_true'] = core.lev(v.lower(), it['truth'])
                    if nb['step'] != it['step'] and core.lev(v.lower(), str(nb[key])) <= 2 and row['lev_true'] > 4: row['near_row'] = nb['step'] - it['step']
        rows.append(row)
    return rows


def load(sub='main'):
    out = []
    for p in sorted(glob.glob(os.path.join(core.HERE, 'runs', sub, '*.json'))):
        r = json.load(open(p)); c = r['call']
        ok = 'failure' not in r and not r.get('is_error') and 'mcp__doc__read_document' in (r.get('tool_calls') or []) and r.get('stop') == 'end_turn'
        q = r.get('requests') or []
        mem = (sum(q[-1][k] for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')) - sum(q[0][k] for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')) - q[0]['output_tokens']) if len(q) == 2 else None
        t = r.get('total') or {}
        w = sum((t.get(k) or 0) * f for k, f in (('input_tokens', 1), ('cache_creation_input_tokens', 2), ('cache_read_input_tokens', .05), ('output_tokens', 5)))
        out.append(dict(call=c, ok=ok, mem=mem, total=t, thinking=r.get('thinking'), weighted=w, served=r.get('served'), cli=r.get('cli'), n_calls=len(r.get('tool_calls') or []), n_req=len(q),
                        stop=r.get('stop'), failure=r.get('failure'), patches=(r.get('meta') or {}).get('patches'), chars=r.get('chars'), started=r.get('started'), tries=r.get('tries'),
                        rows=score_call(c, r.get('answer') if ok else None)))
    return out


if __name__ == '__main__':
    R = load(sys.argv[1] if len(sys.argv) > 1 else 'main')
    json.dump(R, open(os.path.join(core.HERE, 'runs', 'scored.json'), 'w'))
    G = {}
    for r in R: G.setdefault((r['call']['x'], r['call']['task'], r['call']['cond'], r['call']['model'][7:], r['call']['effort'], r['call']['rep']), []).append(r)
    for k, v in sorted(G.items()):
        rows = [x for r in v for x in r['rows'] if k[1] != 'lookup' or x['field'] == 'hash']
        n = {c: sum(x['cls'] == c for x in rows) for c in ('correct', 'near', 'misbinding', 'other', 'abstained', 'missing')}
        print(k, 'docs', len(v), 'ok', sum(r['ok'] for r in v), 'n', len(rows), n, 'mem', sorted({r['mem'] for r in v if r['mem'] is not None})[:3], 'out', round(sum(r['total'].get('output_tokens') or 0 for r in v) / len(v)))
