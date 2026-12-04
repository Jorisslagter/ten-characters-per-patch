#!/usr/bin/env python3
"""Turn a document into the content blocks of one condition. Every image condition starts from the same wrapped rows."""
import base64, io, os, re, subprocess, tempfile, glob
import numpy as np
from PIL import Image
import core
W = 1092
KRIMP = os.environ.get('KRIMP_BIN', os.path.join(core.HERE, '..', '..', 'tokenizer', 'bin', 'krimp'))
NOGUESS = ' If you cannot read something, say so; do not guess.'
CAP_PAGE = 'This is your context document: {n} page images, in order. Continuous monospace text; ¶ marks a line end.'
CAP_TEXT = 'This is your context document, as text.'
CAP_RGBA = ('This image is your context document: four text layers on top of each other, one per channel. Red channel = layer 1 (appears as cyan ink), '
            'green = layer 2 (magenta), blue = layer 3 (yellow), alpha = layer 4 (transparent ink). Where layers overlap the colours mix '
            '(cyan+magenta = blue, cyan+yellow = green, magenta+yellow = red, all three = black). Read each layer separately by attending only to its colour. '
            'Each layer is continuous monospace text; ¶ marks a line end.')
CAP_RGB = ('This image is your context document: three text layers on top of each other, one per channel. Red channel = layer 1 (appears as cyan ink), '
           'green = layer 2 (magenta), blue = layer 3 (yellow). Where layers overlap the colours mix '
           '(cyan+magenta = blue, cyan+yellow = green, magenta+yellow = red, all three = black). Read each layer separately by attending only to its colour. '
           'Each layer is continuous monospace text; ¶ marks a line end.')
CAP_ALPHA = ('This image is your context document. The text is in the alpha channel: transparent ink on opaque white paper. '
             'Continuous monospace text; ¶ marks a line end.')


def img(im):
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True)
    return {'type': 'image', 'data': base64.b64encode(b.getvalue()).decode(), 'mimeType': 'image/png'}


def layers(text, k, cols, brk='space'):
    """k greyscale layers of equal height (PIL renderer)."""
    R = [core.rows_of(p, cols, W, 'flow', brk)[0] for p in core.split_lines(text, k)]
    h = max(-(-len(r) * 14 // 28) * 28 for r in R)
    return [core.sheet(r, cols, 2, W, height=h) for r in R], R


def krimp_pages(text, cols):
    """Renderer B on the same rows: one row per line, so only rasterisation differs."""
    out, R = [], [core.rows_of(p, cols, W, 'flow', 'space')[0] for p in core.split_lines(text, 4)]
    h = max(-(-len(r) * 14 // 28) * 28 for r in R)
    for r in R:
        with tempfile.TemporaryDirectory() as t:
            subprocess.run([KRIMP, 'beeld', f'{cols}x2', t + '/b'], input='\n'.join(x for _, x in r), text=True, check=True, capture_output=True)
            fs = glob.glob(t + '/b-*.png'); assert len(fs) == 1, fs
            p = Image.open(fs[0]).convert('L'); c = Image.new('L', (W, h), 255); c.paste(p, (0, 0)); out.append(c)
    return out, R


def super_pages(text, cols, stretch, S=8):
    """Renderer C: same rows and cells as A, but drawn at S times the size and area-averaged down (no hinting, sub-pixel positions).
    stretch=True additionally scales each text row vertically so ascent+descent fills the 14-px row (renderer D)."""
    out, R = [], [core.rows_of(p, cols, W, 'flow', 'space')[0] for p in core.split_lines(text, 4)]
    h = max(-(-len(r) * 14 // 28) * 28 for r in R); cw = 28 / cols
    f = core.font_for(cw * S); asc, desc = f.getmetrics(); fh = asc + desc
    for r in R:
        page = Image.new('L', (W, h), 255)
        for i, (_, s) in enumerate(r):
            strip = Image.new('L', (W * S, fh if stretch else 14 * S), 255); d = core.ImageDraw.Draw(strip)
            y = 0 if stretch else (14 * S - fh) / 2
            for j, ch in enumerate(s):
                if ch != ' ': d.text((j * cw * S, y), ch, fill=0, font=f)
            page.paste(strip.resize((W, 14), Image.BOX), (0, i * 14))
        out.append(page)
    return out, R


def build(cond, text):
    """cond -> (blocks, meta). Conditions: text, closed, pN (renderer A), mN (A, wrap mid-word), kN (B), sN (C), tN (D), rgba, rgb3, alpha; suffix '-ng' removes the abstention instruction."""
    ng = cond.endswith('-ng'); c = cond[:-3] if ng else cond; tail = '' if ng else NOGUESS
    if c == 'text': return [{'type': 'text', 'text': CAP_TEXT + tail + '\n' + text}], {}
    if c == 'closed': return [{'type': 'text', 'text': 'The document is not available.'}], {}
    if c[0] in 'pkstm' and c[1:].isdigit():
        n = int(c[1:])
        if c[0] in 'pm':
            L, R = layers(text, 4, n, 'space' if c[0] == 'p' else 'mid')
            rgba = Image.merge('RGBA', L); b = io.BytesIO(); rgba.save(b, 'PNG', optimize=True)  # stored as one RGBA png, then unpacked
            P = list(Image.open(io.BytesIO(b.getvalue())).split())
            assert all(np.array_equal(np.array(x), np.array(y)) for x, y in zip(P, L))
        elif c[0] == 'k':
            P, R = krimp_pages(text, n)
        else:
            P, R = super_pages(text, n, c[0] == 't')
        return [img(p) for p in P] + [{'type': 'text', 'text': CAP_PAGE.format(n=4) + tail}], dict(px=[p.size for p in P], patches=sum(core.patches(p) for p in P), rows=[[(o, len(s)) for o, s in r] for r in R])
    if c == 'rgba':
        L, _ = layers(text, 4, 5); im = Image.merge('RGBA', L)
        return [img(im), {'type': 'text', 'text': CAP_RGBA + tail}], dict(px=[im.size], patches=core.patches(im))
    if c == 'rgb3':
        L, _ = layers(text, 3, 5); im = Image.merge('RGB', L)
        return [img(im), {'type': 'text', 'text': CAP_RGB + tail}], dict(px=[im.size], patches=core.patches(im))
    if c == 'alpha':
        L, _ = layers(text, 1, 5); w = Image.new('L', L[0].size, 255); im = Image.merge('RGBA', [w, w, w, L[0]])
        return [img(im), {'type': 'text', 'text': CAP_ALPHA + tail}], dict(px=[im.size], patches=core.patches(im))
    raise ValueError(cond)
