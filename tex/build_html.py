#!/usr/bin/env python3
"""main.typ -> one self-contained HTML page. Resolves @sec/@fig/@tab labels to numbers, then pandoc --citeproc."""
import re, subprocess, sys, os
D = os.path.dirname(os.path.abspath(__file__))
def rd(f): return open(os.path.join(D, f), encoding='utf-8').read()
main = rd('main.typ')
inc = [m for m in re.findall(r'#include "([^"]+)"', main)]
body = main
for f in inc:
    body = body.replace(f'#include "{f}"', re.sub(r'#import "template\.typ": \*\n?', '', rd(f)))
tabs = re.sub(r'#import "template\.typ": \*\n', '', rd('tables.typ'))
body = body.replace('#import "tables.typ": *', '')
for name in ('tab_models', 'tab_genres', 'tab_computed'):
    m = re.search(rf'#let {name} = (figure\(.*?\n  caption: .*?, kind: table\))', tabs, re.S)
    body = body.replace(f'#{name} <', f'#{m.group(1)} <')
# number labels in order of definition (figures/images vs tables separate; sections numbered from headings)
fig = tab = 0; num = {}
h1 = h2 = 0
for m in re.finditer(r'^(=+)\s[^\n<]*?(?:<(sec:[\w-]+)>)?\s*$|<((?:fig|tab):[\w-]+)>', body, re.M):
    if m.group(1):
        if len(m.group(1)) == 1: h1 += 1; h2 = 0
        else: h2 += 1
        if m.group(2): num[m.group(2)] = f'{h1}.{h2}' if h2 else f'{h1}'
    else:
        l = m.group(3)
        if l.startswith('fig'): fig += 1; num[l] = str(fig)
        else: tab += 1; num[l] = str(tab)
# labelled headings like "== Title <sec:x>" already handled; also "Post-hoc" label without heading
body = re.sub(r'<sec:posthoc>', '', body)
def sub(m):
    l = m.group(1); n = num.get(l)
    if not n: return m.group(0)
    return f'Section {n}' if l.startswith('sec') else (f'Figure {n}' if l.startswith('fig') else f'Table {n}')
body = re.sub(r'@((?:sec|fig|tab):[\w-]+)', sub, body)
body = re.sub(r'<(?:sec|fig|tab):[\w-]+>', '', body)
body = re.sub(r'Section 8 \(hypothesis ledger\)', 'Section 8', body)
src_for_heads = body
open(os.path.join(D, '_web.typ'), 'w', encoding='utf-8').write(body)
subprocess.run(['pandoc', '_web.typ', '-f', 'typst', '-t', 'html5', '--mathml', '--embed-resources', '--standalone', '--citeproc', '--bibliography=refs.bib', '--toc', '--toc-depth=2',
                '--metadata', 'title=Ten Characters per Patch', '--resource-path=.:../exp/fig', '-o', sys.argv[1]], cwd=D, check=True)
h = open(sys.argv[1], encoding='utf-8').read()
heads = []; c1 = c2 = 0
for m in re.finditer(r'^(=+)\s+(.+?)(?:\s*<sec:[\w-]+>)?\s*$', src_for_heads, re.M):
    if len(m.group(1)) == 1: c1 += 1; c2 = 0; heads.append((1, f'{c1}'))
    elif len(m.group(1)) == 2: c2 += 1; heads.append((2, f'{c1}.{c2}'))
it = iter(heads)
def head(m):
    lvl, n = next(it, (1, ''))
    if 'References' in re.sub('<[^>]*>', '', m.group(1)): lvl, n = 1, ''
    return f'<h{lvl + 1} id="{n.replace(".", "-") or "references"}">{n + " " if n else ""}{m.group(1).strip()}</h{lvl + 1}>'
h = re.sub(r'<h1[^>]*>((?:(?!</h1>).)*)</h1>', lambda m: head(m) if 'class="title"' not in m.group(0) else m.group(0), h, flags=re.S)
k = {'i': 0, 't': 0}
def cap_fig(m):
    k['i'] += 1
    return re.sub(r'<figcaption[^>]*>(?:<p>)?', lambda x: x.group(0) + f"<b>Figure {k['i']}.</b> ", m.group(0), count=1)
def cap_tab(m):
    k['t'] += 1
    return f"<caption><p><b>Table {k['t']}.</b> "
h = re.sub(r'<figure.*?</figure>', cap_fig, h, flags=re.S)
h = re.sub(r'<caption><p>', cap_tab, h)
open(sys.argv[1], 'w', encoding='utf-8').write(h)

print('numbers', num)
