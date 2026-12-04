#!/usr/bin/env python3
"""Figures 1-6 from results.json. Vector PDF -> SVG for typst. Palette validated with the dataviz skill (all pairs)."""
import base64, io, json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import core, conditions, gen_docs, stats
F = os.path.join(core.HERE, 'fig')
R = json.load(open(os.path.join(core.HERE, 'results.json'))); A, H, G = R['arms'], R['H'], R['genres']
COL = {'opus': '#2a78d6', 'sonnet': '#1baf7a', 'haiku': '#eda100', 'fable': '#4a3aa7'}
MK = {'opus': 'o', 'sonnet': 's', 'haiku': '^', 'fable': 'D'}
NAME = {'opus': 'Opus 5.5', 'sonnet': 'Sonnet 5.5', 'haiku': 'Haiku 5.5', 'fable': 'Fable 5.2'}
INK, MUT, GRID = '#191919', '#666666', '#e4e4e4'
plt.rcParams.update({'font.family': 'STIXGeneral', 'font.size': 8.5, 'axes.edgecolor': MUT, 'axes.linewidth': .6, 'xtick.color': MUT, 'ytick.color': MUT, 'text.color': INK, 'axes.labelcolor': INK,
                     'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'path', 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .5, 'axes.axisbelow': True, 'mathtext.fontset': 'stix'})


def save(fig, n):
    fig.savefig(os.path.join(F, n + '.svg'), bbox_inches='tight', pad_inches=.03)
    fig.savefig(os.path.join(F, n + '.png'), bbox_inches='tight', pad_inches=.03, dpi=200); plt.close(fig)


# ---------- F2: what the model gets, with the billing grid ----------
def fig_crops():
    recs, t = gen_docs.gen_log(901)

    def get(c, k=0):
        b, _ = conditions.build(c, t); im = Image.open(io.BytesIO(base64.b64decode(b[k]['data'])))
        if im.mode == 'RGBA':
            w = Image.new('RGBA', im.size, (255, 255, 255, 255)); w.alpha_composite(im); im = w
        return np.array(im.convert('RGB'))
    items = [('rgba', 'Stacked R, G, B, A (as sent; shown on white)'), ('p5', 'Page: one channel unpacked, 10 characters per patch'), ('p6', 'Renderer A, 12 characters per patch'),
             ('s6', 'Renderer C, 12 characters per patch'), ('k6', 'Renderer B, 12 characters per patch'), ('p7', 'Renderer A, 14 characters per patch')]
    fig, ax = plt.subplots(6, 1, figsize=(3.45, 4.15))
    for a, (c, l) in zip(ax, items):
        a.imshow(get(c)[28:84, 0:392], interpolation='nearest', extent=(0, 392, 56, 0)); a.grid(False)
        for x in range(0, 393, 28): a.axvline(x, color='#d03b3b', lw=.35, alpha=.55)
        for y in range(0, 57, 28): a.axhline(y, color='#d03b3b', lw=.35, alpha=.55)
        a.set_xticks([]); a.set_yticks([]); a.set_title(l, loc='left', fontsize=7.4, pad=1.5)
        for s in a.spines.values(): s.set_visible(False)
    fig.subplots_adjust(hspace=.42); save(fig, 'f2_crops')


# ---------- F3: accuracy against density ----------
def fig_density():
    fig, ax = plt.subplots(figsize=(3.45, 2.6)); off = {'opus': -.12, 'sonnet': -.04, 'haiku': .04, 'fable': .12}
    for m in COL:
        xs, ys, lo, hi = [], [], [], []
        for c, x in (('p4', 8), ('p5', 10), ('p6', 12), ('p7', 14)):
            v = A.get(f'{m}:{c}')
            if v: xs.append(x + off[m]); ys.append(v['acc'] * 100); lo.append((v['acc'] - v['ci'][0]) * 100); hi.append((v['ci'][1] - v['acc']) * 100)
        ax.errorbar(xs, ys, yerr=[lo, hi], color=COL[m], marker=MK[m], ms=4.2, lw=1.5, elinewidth=.7, capsize=1.6, label=NAME[m], zorder=3, markeredgecolor='white', markeredgewidth=.5)
    ax.set_xticks([8, 10, 12, 14]); ax.set_xlabel('characters per 28 × 28 px patch (renderer A)'); ax.set_ylabel('hash items exactly right (%)')
    ax.set_ylim(min(0, 0), 103); ax.grid(axis='x', visible=False)
    ax2 = ax.secondary_xaxis('top', functions=(lambda x: x, lambda x: x)); ax2.set_xticks([8, 10, 12, 14]); ax2.set_xticklabels(['7.0 px', '5.6 px', '4.67 px', '4.0 px'], fontsize=7); ax2.spines['top'].set_visible(False); ax2.tick_params(length=0)
    ax.legend(frameon=False, fontsize=7.6, loc='lower left', handlelength=1.8); save(fig, 'f3_density')


# ---------- F4: cost against accuracy ----------
def fig_cost():
    fig, ax = plt.subplots(figsize=(3.45, 2.35)); rows = []
    for k, l in (('log', 'log'), ('prose', 'prose'), ('code', 'code'), ('json', 'JSON')):
        if k == 'log': t, p = A['opus:text'], A['opus:p5']; rows.append((l, t['mem'], p['mem'], t['acc'], p['acc']))
        elif 'opus:' + k in G: g = G['opus:' + k]; rows.append((l, np.mean(g['mem_text']), np.mean(g['mem_page']), g['text'] / g['n'], g['page'] / g['n']))
    y = np.arange(len(rows))[::-1]
    for yi, (l, t, p, at, ap) in zip(y, rows):
        ax.plot([p, t], [yi, yi], color='#bbbbbb', lw=1.2, zorder=1)
        ax.scatter([t], [yi], s=34, color='#8a8a8a', zorder=3, marker='s', edgecolor='white', lw=.5); ax.scatter([p], [yi], s=38, color=COL['opus'], zorder=3, edgecolor='white', lw=.5)
        ax.text(t, yi + .17, f'{at*100:.1f}%', ha='center', fontsize=7, color=MUT); ax.text(p, yi + .17, f'{ap*100:.1f}%', ha='center', fontsize=7, color=MUT)
        ax.text(max(t, p) * 1.02 + 260, yi, f'{t/p:.2f}×', va='center', fontsize=8)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows]); ax.set_ylim(-.5, len(rows) - .35); ax.set_xlim(0, max(r[1] for r in rows) * 1.22); ax.grid(axis='y', visible=False)
    ax.set_xlabel('document tokens (labels: items exactly right)'); ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{int(v):,}'))
    ax.scatter([], [], color=COL['opus'], s=34, label='page'); ax.scatter([], [], color='#8a8a8a', s=30, marker='s', label='text'); ax.legend(frameon=False, fontsize=7.6, loc='upper right', bbox_to_anchor=(1.0, .5)); save(fig, 'f4_cost')


# ---------- F5: anatomy of errors ----------
def fig_errors():
    order = [('opus:p5', 'Opus · A 10'), ('opus:p6', 'Opus · A 12'), ('opus:p6-ng', 'Opus · A 12, no abstain instr.'), ('opus:m6', 'Opus · A 12, mid-word wrap'), ('opus:s6', 'Opus · C 12'), ('opus:t6', 'Opus · D 12'), ('opus:k6', 'Opus · B 12'), ('opus:p7', 'Opus · A 14'),
             ('sonnet:p5', 'Sonnet · A 10'), ('sonnet:p6', 'Sonnet · A 12'), ('sonnet:p7', 'Sonnet · A 14'), ('haiku:p4', 'Haiku · A 8'), ('haiku:p5', 'Haiku · A 10'), ('haiku:p6', 'Haiku · A 12'), ('haiku:p7', 'Haiku · A 14'),
             ('fable:p5', 'Fable · A 10'), ('fable:p6', 'Fable · A 12'), ('fable:p7', 'Fable · A 14')]
    order = [o for o in order if o[0] in A]
    cls = [('near', 'near miss (≤ 2 characters)', '#257de0'), ('other', 'other wrong value', '#f2a600'), ('misbinding', 'value of another line', '#ee7fac'), ('abstained', 'abstained (?) or missing', '#6a4ce2')]
    fig, ax = plt.subplots(figsize=(3.45, 4.4)); y = np.arange(len(order))[::-1]
    for yi, (k, l) in zip(y, order):
        v = A[k]; x = 0
        for c, _, col in cls:
            w = (v['cls'][c] + (v['cls']['missing'] if c == 'abstained' else 0)) / v['n'] * 100
            ax.barh(yi, w, left=x, color=col, height=.66, edgecolor='white', lw=.6); x += w
        ax.text(x + .8, yi, f"{v['n']-v['correct']}/{v['n']}", va='center', fontsize=6.8, color=MUT)
    ax.set_yticks(y); ax.set_yticklabels([l for _, l in order], fontsize=7.2); ax.grid(axis='y', visible=False); ax.set_xlabel('hash items not exactly right (%)'); ax.tick_params(axis='y', length=0)
    ax.set_xlim(0, 112); ax.set_xticks([0, 25, 50, 75, 100])
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in cls], labels=[l for _, l, _ in cls], frameon=False, fontsize=7, loc='upper center', bbox_to_anchor=(.32, -.13), ncol=2, handlelength=1, columnspacing=1); save(fig, 'f5_errors')


# ---------- F6: position ----------
def fig_position():
    P = R['position']; cs = [c for c in ('p5', 'p6', 'p7') if f'{c}:0:0' in P]
    fig, ax = plt.subplots(1, len(cs), figsize=(3.45, 1.45), sharey=True)
    vmax = max(e / n for k, (e, n) in P.items()) * 100 or 1
    cm = matplotlib.colors.LinearSegmentedColormap.from_list('b', ['#f4f8fd', '#2a78d6'])
    for a, c in zip(np.atleast_1d(ax), cs):
        M = np.array([[P[f'{c}:{p}:{t}'][0] / P[f'{c}:{p}:{t}'][1] * 100 for p in range(4)] for t in range(3)]); a.imshow(M, cmap=cm, vmin=0, vmax=vmax, aspect='auto'); a.grid(False)
        for t in range(3):
            for p in range(4): a.text(p, t, f"{P[f'{c}:{p}:{t}'][0]}/{P[f'{c}:{p}:{t}'][1]}", ha='center', va='center', fontsize=5.9, color='white' if M[t, p] > .6 * vmax else INK)
        a.set_xticks(range(4)); a.set_xticklabels(['1', '2', '3', '4'], fontsize=7); a.set_yticks(range(3)); a.set_yticklabels(['top', 'middle', 'bottom'], fontsize=7); a.set_title({'p5': '10 per patch', 'p6': '12 per patch', 'p7': '14 per patch'}[c], fontsize=7.6, pad=2); a.tick_params(length=0); a.set_xlabel('page', fontsize=7, labelpad=1)
        for s in a.spines.values(): s.set_visible(False)
    fig.subplots_adjust(wspace=.08); save(fig, 'f6_position')




def fig_pipeline():
    """F1: the routes. The stacked route is the negative control, the unpacked route is the standard page."""
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(7.1, 2.2)); ax.set_xlim(0, 100); ax.set_ylim(0, 36); ax.axis('off')
    def box(x, y, w, h, t, fc='#ffffff', ec='#8a8a8a'): ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=.2,rounding_size=.8', fc=fc, ec=ec, lw=.8)); ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=7.4, linespacing=1.2)
    def arr(x0, y0, x1, y1): ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', lw=.9, color='#555555', shrinkA=0, shrinkB=0))
    box(1, 13, 17, 11, 'context document\n(150-line log,\n~20,000 characters)')
    box(25, 26, 21, 8, 'text route: characters')
    box(25, 3, 21, 16, 'page route: four layers\ndrawn in Menlo, stored\nin one RGBA PNG')
    arr(18.5, 20, 24.5, 29); arr(18.5, 16, 24.5, 12)
    box(54, 26, 21, 8, 'tool result: text', '#f4f4f4'); arr(46.5, 30, 53.5, 30)
    box(54, 14.2, 21, 8, 'stacked image, as is\n(negative control)', '#fff3e4', '#d08a2a'); arr(46.5, 13.5, 53.5, 18)
    box(54, 1, 21, 8.5, 'channels unpacked into\n4 grey pages', '#eaf2fc', COL['opus']); arr(46.5, 8.5, 53.5, 5.2)
    box(84, 13, 15, 11, 'model answers;\nprogrammatic\nscorer')
    arr(75.5, 30, 83.5, 22); arr(75.5, 18, 83.5, 18.5); arr(75.5, 5.2, 83.5, 15)
    ax.text(64.5, 35, r'$\approx$ characters / 1.9 tokens', ha='center', fontsize=7, color=MUT)
    ax.text(64.5, -.8, r'$\sum\lceil w/28\rceil\lceil h/28\rceil + c$ tokens', ha='center', va='top', fontsize=7, color=MUT)
    save(fig, 'f1_pipeline')



def fig_post():
    """F6 (post hoc): renderer A, B, C, D; left Opus against density, right the four renderers at 12 characters per patch per model."""
    P = R['post']; fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.1, 2.35), gridspec_kw={'width_ratios': [1.15, 1]})
    RC = {'A': ('#257de0', 'o', 'A: hinted'), 'B': ('#f2a600', 's', 'B: Rust, stretched'), 'C': ('#1baf7a', '^', 'C: unhinted'), 'D': ('#4a3aa7', 'D', 'D: unhinted, stretched')}
    def val(m, r, c):
        k = {'A': 'p', 'B': 'k', 'C': 's', 'D': 't'}[r] + str(c)
        v = A.get(f'{m}:{k}') or P.get(f'{m}:{k}'); return v
    for r, (col, mk, lab) in RC.items():
        xs, ys, lo, hi = [], [], [], []
        for c in (4, 5, 6, 7, 8, 9):
            v = val('opus', r, c)
            if v: xs.append(2 * c + {'A': -.15, 'B': -.05, 'C': .05, 'D': .15}[r]); ys.append(v['acc'] * 100); lo.append((v['acc'] - v['ci'][0]) * 100); hi.append((v['ci'][1] - v['acc']) * 100)
        ax.errorbar(xs, ys, yerr=[lo, hi], color=col, marker=mk, ms=4.2, lw=1.3, elinewidth=.6, capsize=1.4, label=lab, zorder=3, markeredgecolor='white', markeredgewidth=.5)
    ax.set_ylim(80, 101); ax.set_xticks([8, 10, 12, 14, 16, 18]); ax.set_xlabel('characters per patch (Opus 5.5)'); ax.set_ylabel('hash items right (%)'); ax.legend(frameon=False, fontsize=7.2, loc='lower left')
    ms = ['opus', 'sonnet', 'fable', 'haiku']; w = .19
    for i, r in enumerate('ABCD'):
        ys = []
        for j, m in enumerate(ms):
            v = val(m, r, 6); ys.append(v['acc'] * 100 if v else np.nan); bx.bar(j + (i - 1.5) * w, ys[-1], w * .9, color=RC[r][0], label=RC[r][2] if j == 0 else None)
            bx.errorbar(j + (i - 1.5) * w, ys[-1], yerr=[[(v['acc'] - v['ci'][0]) * 100], [(v['ci'][1] - v['acc']) * 100]], color='#444', lw=.6, capsize=1)
    bx.set_xticks(range(4)); bx.set_xticklabels([NAME[m] for m in ms], fontsize=7.6); bx.set_ylabel('right at 12 chars/patch (%)', fontsize=7.6); bx.set_ylim(0, 104); bx.grid(axis='x', visible=False); bx.tick_params(axis='x', length=0)
    save(fig, 'f6_post')


if __name__ == '__main__':
    fig_crops(); fig_density(); fig_cost(); fig_errors(); fig_pipeline(); fig_post(); print('figures ok')
