#!/usr/bin/env python3
"""Materials. gen_log(seed): 150-line synthetic log (~20k chars) with items and ground truth. Genre documents: prose, code, json."""
import json, os, random, re
HERE = os.path.dirname(os.path.abspath(__file__))
MODULES = ['render', 'gateway', 'kernel', 'ticker', 'mapper']
LEVELS = ['INFO', 'INFO', 'WARN', 'ERROR']
HEX = '0123456789abcdef'


def gen_log(seed, n=150):
    r = random.Random(f'paper-log-{seed}')
    recs = []
    for i in range(n):
        recs.append(dict(step=i, time=f'15:{r.randint(10,59)}:{r.randint(10,59)}', level=r.choice(LEVELS), module=r.choice(MODULES),
                         line=r.randint(100, 999), ms=r.randint(1000, 9999), hash=''.join(r.choice(HEX) for _ in range(12))))
    lines = [f"2026-03-14T{x['time']} {x['level']} /srv/app/releases/2026-03-14/backend/services/src/{x['module']}/step_{x['step']:03d}.rs:{x['line']} done in {x['ms']} ms commit {x['hash']}" for x in recs]
    return recs, '\n'.join(lines)


def parts(recs, k=4):
    """Line ranges of the k pages (equal split on lines), as [(first, last+1)]."""
    n = -(-len(recs) // k)
    return [(i * n, min(len(recs), (i + 1) * n)) for i in range(k)]


def items_lookup(seed, recs):
    """50 items: 40 hashes (10 per page, stratified by line tercile within the page), 5 durations, 5 source lines."""
    r = random.Random(f'paper-items-{seed}')
    out = []
    used = set()
    for p, (a, b) in enumerate(parts(recs)):
        third = [list(range(a, b))[i * (b - a) // 3:(i + 1) * (b - a) // 3] for i in range(3)]
        take = [4, 3, 3]; r.shuffle(take)
        for t, (grp, k) in enumerate(zip(third, take)):
            for i in r.sample(grp, k):
                out.append(dict(step=i, field='hash', page=p, tercile=t, truth=recs[i]['hash'])); used.add(i)
    rest = [i for i in range(len(recs)) if i not in used]; r.shuffle(rest)
    for i in rest[:5]: out.append(dict(step=i, field='ms', truth=str(recs[i]['ms'])))
    for i in rest[5:10]: out.append(dict(step=i, field='line', truth=str(recs[i]['line'])))
    r.shuffle(out)
    Q = {'hash': 'Commit hash (12 characters) of step_{:03d}?', 'ms': 'Duration in ms of step_{:03d}?', 'line': 'Source line number (after .rs:) of step_{:03d}?'}
    for x in out: x['q'] = Q[x['field']].format(x['step'])
    return out


def items_computed(seed, recs):
    """12 computed-answer items: 3 counts, 3 slowest-in-module hashes, 3 next-line hashes, 3 comparisons."""
    r = random.Random(f'paper-comp-{seed}')
    out = []
    mods = r.sample(MODULES, 3)
    for m in mods:
        l = r.choice(['INFO', 'WARN', 'ERROR'])
        out.append(dict(kind='count', truth=str(sum(x['module'] == m and x['level'] == l for x in recs)),
                        q=f'How many lines have level {l} and module {m}? (a number)'))
    for m in r.sample(MODULES, 3):
        c = [x for x in recs if x['module'] == m]; top = max(x['ms'] for x in c)
        w = [x for x in c if x['ms'] == top]
        out.append(dict(kind='argmax', truth=w[0]['hash'], alt=[x['hash'] for x in w],
                        q=f'Commit hash of the slowest step (largest ms) in module {m}?'))
    for i in r.sample(range(len(recs) - 1), 3):
        out.append(dict(kind='next', truth=recs[i + 1]['hash'], q=f'Commit hash on the line directly after step_{i:03d}?'))
    for _ in range(3):
        i, j = r.sample(range(len(recs)), 2)
        while recs[i]['ms'] == recs[j]['ms']: i, j = r.sample(range(len(recs)), 2)
        t = i if recs[i]['ms'] > recs[j]['ms'] else j
        out.append(dict(kind='compare', truth=f'step_{t:03d}', q=f'Which step took longer (more ms), step_{i:03d} or step_{j:03d}? (answer step_NNN)'))
    r.shuffle(out)
    return out


# ---------- genres ----------
PROSE = ['fr-2026-23812.txt', 'fr-2026-23936.txt', 'fr-2026-24097.txt', 'fr-2026-24140.txt']
CODE = ['sm-inter_rater.py', 'sm-power.py', 'sm-meta_analysis.py', 'sm-mediation.py']
SIZE = 20000


def _cut(t, start, size=SIZE):
    a = t.find('\n', start) + 1; b = t.rfind('\n', 0, a + size)
    return t[a:b]


def genre_doc(genre, k):
    if genre == 'prose':
        t = open(os.path.join(HERE, 'material', PROSE[k]), encoding='utf-8', errors='replace').read()
        t = re.sub(r'<[^>]+>', '', t)
        t = re.sub(r'[ \t]+', ' ', t); t = re.sub(r'(?<!\n)\n(?![\n ])', ' ', t); t = re.sub(r' *\n[ \n]*', '\n', t); t = re.sub(r' +', ' ', t)
        return _cut(t.encode('ascii', 'ignore').decode(), 12000)
    if genre == 'code':
        t = open(os.path.join(HERE, 'material', CODE[k]), encoding='utf-8').read()
        t = '\n'.join(l.rstrip() for l in t.split('\n')).encode('ascii', 'ignore').decode()
        t = re.sub(r'\n{3,}', '\n\n', t)
        return _cut(t, 1500) if len(t) > SIZE + 2000 else t[:SIZE].rsplit('\n', 1)[0]
    d = json.load(open(os.path.join(HERE, 'material', 'quakes.geojson')))['features']
    keep = ['mag', 'place', 'time', 'updated', 'sig', 'net', 'code', 'nst', 'dmin', 'rms', 'gap', 'magType']
    out, n = [], 0
    for f in d[k * 110:]:
        p = {x: f['properties'].get(x) for x in keep}; p['lon'], p['lat'], p['depth'] = f['geometry']['coordinates']; p['id'] = f['id']
        l = json.dumps(p, separators=(',', ':'))
        if n + len(l) > SIZE: break
        out.append(l); n += len(l) + 1
    return '\n'.join(out).encode('ascii', 'ignore').decode()


def genre_items(genre, k, text):
    r = random.Random(f'paper-genre-{genre}-{k}')
    out = []
    if genre == 'prose':
        w = [(m.group(), m.start()) for m in re.finditer(r'\S+', text)]
        ws = [x for x, _ in w]
        cand = list(range(0, len(ws) - 9)); r.shuffle(cand); used = []
        for i in cand:
            ctx = ' '.join(ws[i:i + 6])
            flat = ' '.join(ws)
            if '\n' in text[w[i][1]:w[i + 8][1]] or any(abs(i - u) < 25 for u in used) or flat.count(ctx) != 1: continue
            used.append(i); out.append(dict(kind='continue', q=f'Which exact three words (with punctuation) come directly after: "{ctx}"?', truth=' '.join(ws[i + 6:i + 9]), frac=i / len(ws)))
            if len(out) == 30: break
    elif genre == 'code':
        ls = text.split('\n'); cand = [i for i, l in enumerate(ls) if len(l.strip()) >= 36]; r.shuffle(cand)
        for i in cand:
            s = ls[i].strip(); toks = s.split(' ')
            pre = s[:16]; 
            if ' ' in s[14:22]: pre = s[:s.index(' ', 14)]
            ans = s[len(pre):].strip()
            if len(ans) < 10 or len(ans) > 60 or text.count(pre) != 1: continue
            out.append(dict(kind='line-rest', q=f'Give the rest of the line that contains: `{pre}`', truth=ans, frac=i / len(ls)))
            if len(out) == 30: break
    else:
        rows = [json.loads(l) for l in text.split('\n')]
        cand = [(i, f) for i, x in enumerate(rows) for f in ('time', 'updated', 'sig', 'lon', 'lat', 'rms', 'nst', 'gap') if x.get(f) is not None]
        r.shuffle(cand); seen = {}
        for i, f in cand:
            if seen.get(i, 0) >= 1: continue
            seen[i] = 1
            out.append(dict(kind='field', field=f, row=i, q=f'Value of "{f}" in the record with id "{rows[i]["id"]}"?', truth=json.dumps(rows[i][f]), frac=i / len(rows)))
            if len(out) == 30: break
    return out


if __name__ == '__main__':
    for s in range(1, 13):
        recs, t = gen_log(s); it = items_lookup(s, recs); c = items_computed(s, recs)
        assert len(it) == 50 and len({x['hash'] for x in recs}) == 150
        if s == 1: print(len(t), it[0], c[0])
    allh = [x['hash'] for s in range(1, 13) for x in gen_log(s)[0]]; print('distinct hashes', len(set(allh)), 'of', len(allh))
    for g in ('prose', 'code', 'json'):
        for k in range(4):
            t = genre_doc(g, k); it = genre_items(g, k, t); print(g, k, len(t), len(it), it[0]['q'][:90], '->', it[0]['truth'])
