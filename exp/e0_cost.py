#!/usr/bin/env python3
"""E0: token cost of one image as a function of its size, content and mode. Fixed prompt text and fixed nonce, so the
difference to the no-image control is the image alone. Deterministic quantity: one call per cell, repeated cells as check."""
import core, json, random, concurrent.futures as cf, sys, os
from PIL import Image
NONCE = 'Run id calibration.'
Q = 'Answer only: ok.'
MODEL = sys.argv[1] if len(sys.argv) > 1 else 'claude-opus-5-5'

def make(w, h, kind):
    if kind == 'blank': return Image.new('L', (w, h), 255)
    if kind == 'text':
        rows, n = core.rows_of(core.log_text(core.log(7)), 5, w, 'flow', 'space')
        return core.sheet(rows[:h // 14], 5, 2, w, height=h)
    r = random.Random(1)
    if kind == 'noise': return Image.frombytes('RGB', (w, h), r.randbytes(w * h * 3))
    if kind == 'rgba': return Image.frombytes('RGBA', (w, h), r.randbytes(w * h * 4))

CELLS = [(0, 0, 'none')] * 2
for w, h in [(28, 28), (56, 56), (280, 280), (560, 280), (1092, 280), (1092, 252), (1092, 392), (1092, 420), (1092, 728), (1092, 1092),
             (281, 281), (279, 279), (290, 290), (307, 307), (1092, 281), (1092, 265), (1100, 280), (1119, 280), (1120, 280),
             (1568, 1092), (1568, 1568), (2000, 1000), (2576, 1400), (3000, 600)]:
    CELLS.append((w, h, 'text' if w % 28 == 0 and h % 28 == 0 and w >= 280 else 'blank'))
CELLS += [(1092, 280, 'blank'), (1092, 280, 'noise'), (1092, 280, 'rgba'), (1092, 420, 'blank'), (1092, 420, 'noise')]

import uuid
def run(c):
    w, h, k = c
    b = [] if k == 'none' else [core.png_block(make(w, h, k))]
    real = uuid.uuid4; uuid.uuid4 = lambda: type('U', (), {'hex': 'calibration0'})()
    o = core.call(b, Q, MODEL)
    return dict(w=w, h=h, kind=k, input=o.get('input'), out=(o.get('usage') or {}).get('output_tokens'), text=o['text'][:60], error=o.get('error'), stop=o.get('stop'))
with cf.ThreadPoolExecutor(4) as ex: R = list(ex.map(run, CELLS))
json.dump(R, open(os.path.join(core.HERE, 'runs', f'e0_cost_{MODEL}.json'), 'w'), indent=0)
base = R[0]['input']; print('control', [r['input'] for r in R if r['kind'] == 'none'])
for r in R[2:]:
    p = -(-r['w'] // 28) * -(-r['h'] // 28)
    print(r['w'], r['h'], r['kind'], 'net', (r['input'] or 0) - base, 'ceil-patches', p, 'diff', (r['input'] or 0) - base - p, 'wh/750', round(r['w'] * r['h'] / 750), r['error'] or '')
