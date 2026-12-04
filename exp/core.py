#!/usr/bin/env python3
"""Shared code for the paper experiments: corpus, renderer, model call, scoring.

Everything is a pure function of its arguments and seeds, except call(), which runs `claude -p`.
Raw model output of every call is stored by run.py; nothing is recomputed from memory.
"""
import base64, io, json, math, os, random, re, subprocess, tempfile, time, uuid
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CL = os.path.expanduser('~/.local/bin/claude')
EMPTY = os.path.join(tempfile.gettempdir(), 'paper-en-empty'); os.makedirs(EMPTY, exist_ok=True)
PATCH = 28
MENLO = '/System/Library/Fonts/Menlo.ttc'
DIRS = ['render', 'core', 'ticker', 'gate', 'map', 'audio', 'store', 'net']
LEVELS = ['INFO', 'INFO', 'WARN', 'FAIL']


# ---------- corpus ----------
def log(seed, n=150):
    """n records; every value is drawn independently, all hashes distinct within and (w.h.p.) across seeds."""
    r = random.Random(f'log-{seed}')
    recs = []
    for i in range(n):
        recs.append(dict(step=f'step_{i:03d}', time=f'{r.randint(0,23):02d}:{r.randint(0,59):02d}:{r.randint(0,59):02d}',
                         level=r.choice(LEVELS), dir=r.choice(DIRS), line=r.randint(100, 999), ms=r.randint(1000, 9999),
                         hash=''.join(r.choice('0123456789abcdef') for _ in range(12))))
    return recs


def rec_line(x):
    return f"2026-03-14T{x['time']} {x['level']} src/{x['dir']}/{x['step']}.rs:{x['line']} done in {x['ms']} ms commit {x['hash']}"


def log_text(recs):
    return '\n'.join(rec_line(x) for x in recs)


# ---------- renderer ----------
def font_for(cw, path=MENLO):
    f0 = ImageFont.truetype(path, 100)
    return ImageFont.truetype(path, cw / (f0.getlength('M') / 100))


def wrap(text, ncol, brk):
    """brk = 'mid' (any character), 'space' (after a space or ¶)."""
    rows, i = [], 0
    while i < len(text):
        s = text[i:i + ncol]
        cut = len(s)
        if brk == 'space' and i + ncol < len(text):
            k = max(s.rfind(' '), s.rfind('¶')) + 1
            if k >= ncol - 40: cut = k
        rows.append((i, s[:cut])); i += cut
    return rows


def rows_of(text, cols_per_patch, width, layout, brk):
    ncol = int(width / (PATCH / cols_per_patch) + 1e-6)
    if layout == 'flow':
        return wrap('¶'.join(text.split('\n')), ncol, brk), ncol
    if layout == 'record':  # one record per row
        out, i = [], 0
        for l in text.split('\n'):
            out.append((i, l[:ncol])); i += len(l) + 1
        return out, ncol
    raise ValueError(layout)


def sheet(rows, cols_per_patch, rows_per_patch, width, height=None, font=MENLO):
    cw, lh = PATCH / cols_per_patch, PATCH / rows_per_patch
    f = font_for(cw, font); asc, desc = f.getmetrics()
    h = height or max(1, math.ceil(len(rows) * lh / PATCH - 1e-9)) * PATCH
    im = Image.new('L', (width, h), 255); d = ImageDraw.Draw(im)
    off = (lh - (asc + desc)) / 2
    for i, (_, r) in enumerate(rows):
        for j, ch in enumerate(r):
            if ch != ' ': d.text((j * cw, i * lh + off), ch, fill=0, font=f)
    return im


def split_lines(text, k):
    ls = text.split('\n'); n = -(-len(ls) // k)
    return ['\n'.join(ls[i * n:(i + 1) * n]) for i in range(k)]


def patches(im):
    return math.ceil(im.width / PATCH) * math.ceil(im.height / PATCH)


def png_block(im):
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True)
    return {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/png', 'data': base64.b64encode(b.getvalue()).decode()}}


# ---------- model call ----------
def call(blocks, question, model, effort='low', system='You read a document and answer exactly what is asked.', timeout=900):
    """One isolated call: no tools, no settings, no MCP servers, fresh nonce so runs never share a cache entry."""
    nonce = f'Run id {uuid.uuid4().hex[:10]}.'
    msg = {'type': 'user', 'message': {'role': 'user', 'content': [{'type': 'text', 'text': nonce}] + blocks + [{'type': 'text', 'text': question}]}}
    env = {k: v for k, v in os.environ.items() if not k.startswith('CLAUDE') or k == 'CLAUDE_CONFIG_DIR'}
    env.update({'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC': '1', 'CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION': 'false',
                'ENABLE_CLAUDEAI_MCP_SERVERS': 'false'})
    t0 = time.time()
    try:
        p = subprocess.run([CL, '-p', '--model', model, '--effort', effort, '--tools', '', '--setting-sources', '', '--strict-mcp-config',
                            '--mcp-config', '{"mcpServers":{}}', '--disable-slash-commands', '--no-session-persistence',
                            '--system-prompt', system, '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose'],
                           input=json.dumps(msg) + '\n', capture_output=True, text=True, timeout=timeout, env=env, cwd=EMPTY)
    except subprocess.TimeoutExpired:
        return dict(error='timeout', text='', secs=time.time() - t0)
    res, stop, served = None, None, None
    for l in p.stdout.splitlines():
        try: d = json.loads(l)
        except ValueError: continue
        if d.get('type') == 'assistant':
            stop = d['message'].get('stop_reason') or stop; served = d['message'].get('model') or served
        if d.get('type') == 'result': res = d
    if not res:
        return dict(error='no result', text='', raw=(p.stdout[-500:] + p.stderr[-500:]), secs=time.time() - t0)
    u = res.get('usage') or {}
    return dict(text=res.get('result') or '', is_error=res.get('is_error'), subtype=res.get('subtype'), stop=res.get('stop_reason') or stop,
                served=served, input=u.get('input_tokens', 0) + u.get('cache_read_input_tokens', 0) + u.get('cache_creation_input_tokens', 0),
                usage={k: u.get(k) for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens')},
                thinking=((u.get('output_tokens_details') or {}).get('thinking_tokens')), secs=round(time.time() - t0, 1))


# ---------- scoring ----------
def lev(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1): q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


def parse(text, steps):
    """'step_042: value' lines → {step: value or '?'}; a missing line counts as abstention."""
    got = {}
    for l in (text or '').splitlines():
        m = re.search(r'(step_\d{3})\W+(.*)', l.strip().strip('*`|- '))
        if m and m.group(1) in steps: got[m.group(1)] = m.group(2).strip().strip('*`| .')
    return {s: got.get(s, '?') for s in steps}


def classify(value, truth, recs, step):
    """correct | abstain | row (exact hash of another record; with its distance) | glyph (<=3 edits) | other."""
    v = value.lower().split()[0] if value.split() else '?'
    if v.startswith('?') or v in ('', 'unreadable'): return 'abstain', None
    if v == truth: return 'correct', None
    for i, x in enumerate(recs):
        if x['hash'] == v: return 'row', i - int(step[-3:])
    near = min(range(len(recs)), key=lambda i: lev(v, recs[i]['hash']))
    d_true, d_near = lev(v, truth), lev(v, recs[near]['hash'])
    if d_true <= 3: return 'glyph', d_true
    if d_near <= 2: return 'row+glyph', near - int(step[-3:])
    return 'other', d_true
