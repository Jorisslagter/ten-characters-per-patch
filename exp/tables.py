#!/usr/bin/env python3
"""Generate the Typst tables from results.json so that no number is typed twice."""
import json, os
import numpy as np
import core
R = json.load(open(os.path.join(core.HERE, 'results.json'))); A, H, G = R['arms'], R['H'], R['genres']
OUT = []
pc = lambda x, d=1: f'{100 * x:.{d}f}'
ci = lambda v, d=1: f'[{pc(v[0], d)}, {pc(v[1], d)}]'
num = lambda x: f'{x:,.0f}'


def tab(name, caption, cols, rows, label, placement='auto', align='left'):
    # place wide tables over both columns
    cols_s = ', '.join(cols)
    body = ',\n  '.join('[' + '], ['.join(str(c) for c in r) + ']' for r in rows)
    head = ', '.join('[*' + h + '*]' for h in cols_s.split('|')) if '|' in cols_s else None
    OUT.append((name, caption, cols, rows, label))


def fig(name, cap, header, rows, label, widths, scope='parent', placement='top'):
    cells = []
    for r in rows: cells += [f'[{c}]' for c in r]
    hdr = ', '.join(f'[*{h}*]' for h in header)
    s = f'''#let {name} = figure(
  placement: {placement}, scope: "{scope}",
  table(columns: ({', '.join(widths)}), align: left, tr,
    {hdr}, rule,
    {(", ").join(cells)}, tr),
  caption: [{cap}], kind: table)
'''
    OUT.append(s)


def acc(v): return f"{v['correct']}/{v['n']}"


# T3: text against page per model
rows = []
for m, l in (('opus', 'Opus 5.5'), ('sonnet', 'Sonnet 5.5'), ('fable', 'Fable 5.2'), ('haiku', 'Haiku 5.5')):
    t, p = A[f'{m}:text'], A[f'{m}:p5']; h = H['H1' if m == 'opus' else f'H2:{m}']
    ra = lambda v: f"{num(v['mem'])} / {num(v['out'])}"
    wr = t['weighted'] / p['weighted'] if False else None
    rows.append([l, t['docs'], acc(t), acc(p), f"{pc(h['upper95'], 2)} {'✓' if h['upper95'] < .02 else '✗'}", num(t['mem']), num(p['mem']), f"{t['mem']/p['mem']:.2f}×", num(t['out']), num(p['out']), num(t['weighted']), num(p['weighted'])])
fig('tab_models', 'Text against page (renderer A, 10 characters per patch) per model. Correct hash items, one-sided 95% upper bound of the error difference in percentage points (margin 2; ✓ within), document tokens, output tokens per call, and price-weighted tokens per call. Documents: 12 for Opus, 6 otherwise. Weighted columns use the Opus 5.5 multipliers for every model.',
    ['Model', 'Docs', 'Text correct', 'Page correct', 'Upper bound', 'Doc. tok. text', 'page', 'ratio', 'Out. text', 'page', 'Weighted text', 'page'], rows, 'tab:models', ['1.1fr'] + ['auto'] * 11)
# T5 genre table
rows = []
for m, l in (('opus', 'Opus 5.5'), ('sonnet', 'Sonnet 5.5')):
    for g in ('prose', 'code', 'json'):
        x = G[f'{m}:{g}']; rows.append([l if g == 'prose' else '', {'prose': 'Prose', 'code': 'Code', 'json': 'JSON'}[g], f"{x['text']}/{x['n']}", f"{x['page']}/{x['n']}", f"{x['closed_hits']}/{x['n']}", f"{x['cpt']:.2f}", f"{num(np.mean(x['mem_text']))}", f"{num(np.mean(x['mem_page']))}", f"{x['ratio']:.2f}×", f"{num(x['out_text'])} / {num(x['out_page'])}", f"{x['mcnemar']:.2f}"])
fig('tab_genres', 'Genre check, 4 documents and 30 items each (items the closed-book arm did not answer; that arm answered 0 correctly). Characters per token of the text arm; document tokens; output tokens per call; exact McNemar p between page and text.',
    ['Model', 'Genre', 'Text', 'Page', 'Closed', 'Chars/token', 'Doc. text', 'page', 'Ratio', 'Output t / p', 'p'], rows, 'tab:genres', ['auto'] * 11)
# T computed
rows = []
for m, l in (('opus', 'Opus 5.5'), ('sonnet', 'Sonnet 5.5')):
    t, p = A[f'{m}:computed:text'], A[f'{m}:computed:p5']; h = H[f'H7:{m}']; o = H[f'H8:computed:{m}']; w = H[f'weighted:computed:{m}']
    bk = lambda v: ', '.join(f"{n} {v['by_kind'][k][0]}/{v['by_kind'][k][1]}" for k, n in (('count', 'count'), ('argmax', 'max'), ('next', 'next'), ('compare', 'cmp')))
    rows.append([l, acc(t), acc(p), f"{pc(h['upper95'], 1)} {'✓' if h['upper95'] < .05 else '✗'}", f"{num(t['out'])} / {num(p['out'])}", f"{o['ratio']:.1f}× {'['+str(round(o['ci'][0],1))+', '+str(round(o['ci'][1],1))+']'}", f"{w['ratio']:.2f}× [{w['ci'][0]:.2f}, {w['ci'][1]:.2f}]", bk(p)])
fig('tab_computed', 'Computed-answer questions (X8): 12 documents, 144 items per arm. Error difference upper bound in percentage points (margin 5); output tokens per call text / page; ratio of mean output, and of price-weighted cost text/page (>1 means the page is cheaper); page results by question type.',
    ['Model', 'Text', 'Page', 'Upper', 'Output t / p', 'Output ratio', 'Weighted ratio', 'Page, by type'], rows, 'tab:computed', ['auto'] * 7 + ['1.6fr'])
open(os.path.join(core.HERE, '..', 'tex', 'tables.typ'), 'w').write('#import "template.typ": *\n' + '\n'.join(OUT))
print('tables ok')
