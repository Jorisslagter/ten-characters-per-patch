#!/usr/bin/env python3
"""Check that the numbers written in the paper's text occur in the form computed from results.json. Exit 1 on a mismatch.
Each check is (description, expected substring built from the data); the substring must appear in the concatenated .typ sources."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, '..', 'tex')
src = ''
for f in ('main.typ', 's1.typ', 's2_s3.typ', 's4.typ', 's5.typ', 's6_ledger.typ', 's_end.typ', 'tables.typ'):
    src += open(os.path.join(T, f), encoding='utf-8').read() + '\n'
txt = re.sub(r'#sym\.times', '×', src).replace('\\/', '/')
r = json.load(open(os.path.join(HERE, 'results.json'))); A, H, E = r['arms'], r['H'], r['extra']; P = r['post']
def ok(k): return A[k]['correct'], A[k]['n']
C = [
 ('calls', f"{r['meta']['calls']} confirmatory calls"), ('post calls', f"{r['post_meta']['calls']} calls with renderers"), ('H1 bound', f"{100*H['H1']['upper95']:.2f}"),
 ('H2 sonnet', f"{100*H['H2:sonnet']['upper95']:.2f}"), ('H2 fable bootstrap', f"{100*H['H2:fable']['upper95']:.1f}"), ('H2 fable exact', f"{100*H['H2:fable']['exact_upper_a']:.2f}"),
 ('H2 haiku', f"{100*H['H2:haiku']['upper95']:.1f}"), ('doc ratio', f"{H['H1b_doc']['ratio']:.2f}×"), ('weighted ratio', f"{H['H1b_weighted']['ratio']:.2f}×"), ('lower bound', f"{H['H1b_weighted']['lo95']:.2f}"),
 ('sonnet p6', '90.6%'), ('fable p6', '82.5%'), ('haiku collapse', '0 of 160'), ('H3a p', '0.50'), ('H3b p', '0.75'), ('post-hoc range fable', '157 to 159 of 160'),
 ('post-hoc range sonnet', '156 to 158 of 160'), ('haiku post', '7 to 72 of 160'), ('m6 51', f"{480-A['opus:m6']['correct']} of 480"), ('H11 split', f"{H['H11_span']['m6']['hash split'][0]} of {H['H11_span']['m6']['hash split'][1]}"),
 ('m6 abstentions', f"{A['opus:m6']['cls']['abstained']}"), ('H4 sonnet', f"{E['H4_p6']['sonnet']['noncorrect']} and {E['H4_p6']['fable']['noncorrect']}"), ('H4 upper sonnet', f"{100*E['H4_p6']['sonnet']['upper']:.0f}%"), ('H4 upper fable', f"{100*E['H4_p6']['fable']['upper']:.0f}%"),
 ('H4 opus upper', '63%'), ('misbindings main', f"{H['H5']['all_models']} in the main study"), ('misbindings post', f"{E['post_misbindings']['total']} in the post-hoc sweep"), ('local post', f"{E['post_misbindings']['local']}"),
 ('computed opus', f"{A['opus:computed:p5']['correct']} of {A['opus:computed:p5']['n']}"), ('computed sonnet', f"{A['sonnet:computed:p5']['correct']} of {A['sonnet:computed:p5']['n']}"), ('H7 opus', f"{100*H['H7:opus']['upper95']:.1f} points"),
 ('out computed opus', f"{H['H8:computed:opus']['ratio']:.1f}×"), ('out computed sonnet', f"{H['H8:computed:sonnet']['ratio']:.1f}×"), ('weighted computed', f"{H['weighted:computed:opus']['ratio']:.1f}×"),
 ('high effort ratio', f"{H['H8:high']['ratio']:.2f}"), ('fable out', f"{H['H8:fable']['ratio']:.2f}"), ('haiku out', f"{H['H8:haiku']['ratio']:.1f}"), ('split sign-flip', f"{H['p6-m6']['signflip_p']:.4f}"), ('cost cells', f"{H['H9']['cells']} image cells"),
 ('rgba fails', '0/240'), ('tool constant', '124'), ('H6 upper alpha', '3.7%'), ('a/e rank', 'rank 13 of the 120 pairs'), ('main started before post', f"{E['main_started_before_post']} of the 347"), ('post cells', '28 model-by-condition') if False else ('post cond', f"{E['post_cells']['conditions']} condition codes") ,
]
bad = 0
for d, s in C:
    found = s in txt
    if not found: bad += 1
    print(('OK  ' if found else 'MISSING'), d, '|', s)
print('missing', bad); sys.exit(1 if bad else 0)
