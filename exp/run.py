#!/usr/bin/env python3
"""Run the calls of design.py through Claude Code with one MCP tool. Resumable: one JSON per call in runs/main/.
  python run.py smoke | all [workers]"""
import concurrent.futures as cf, datetime, hashlib, json, os, re, subprocess, sys, tempfile, time, uuid
import core, conditions, gen_docs, design
OUT = os.path.join(core.HERE, 'runs', 'main'); os.makedirs(OUT, exist_ok=True)
SYSTEM = 'Answer briefly. You read your context document with read_document.'
NG = ' Do not guess: write ? if you cannot read a value.'
FORM = ' Answer only with lines of the form "1: value", one line per question.'
INTRO = {
    'lookup': 'First call read_document once. It returns a log with one line per step, step_000 to step_149. Then answer every question from that document.',
    'computed': 'First call read_document once. It returns a log with one line per step, step_000 to step_149. Then answer every question from that document.',
    'prose': 'First call read_document once. It returns a piece of prose. Then answer every question from that document, character for character.',
    'code': 'First call read_document once. It returns a piece of source code. Then answer every question from that document, character for character.',
    'json': 'First call read_document once. It returns JSON records, one per line. Then answer every question from that document, character for character.'}


def material(task, doc):
    if task in ('lookup', 'computed'):
        recs, text = gen_docs.gen_log(doc)
        return text, (gen_docs.items_lookup if task == 'lookup' else gen_docs.items_computed)(doc, recs)
    text = gen_docs.genre_doc(task, doc)
    return text, gen_docs.genre_items(task, doc, text)


def prompt(task, cond, items):
    ng = '' if cond.endswith('-ng') else NG
    return INTRO[task] + ng + FORM + '\n' + '\n'.join(f'{i+1}. {x["q"]}' for i, x in enumerate(items))


def claude(text_prompt, bundle, model, effort):
    mcp = json.dumps({'mcpServers': {'doc': {'type': 'stdio', 'command': sys.executable, 'args': [os.path.join(core.HERE, 'server.py')], 'env': {'DOC_BUNDLE': bundle}}}})
    env = {k: v for k, v in os.environ.items() if not k.startswith('CLAUDE') or k == 'CLAUDE_CONFIG_DIR'}
    env.update({'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC': '1', 'CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION': 'false', 'ENABLE_TOOL_SEARCH': 'false', 'ENABLE_CLAUDEAI_MCP_SERVERS': 'false'})
    cmd = [core.CL, '--setting-sources', '', '--strict-mcp-config', '--mcp-config', mcp, '--tools', '', '--disable-slash-commands', '--allowedTools', 'mcp__doc__read_document',
           '--permission-mode', 'default', '--system-prompt', SYSTEM, '-p', '--model', model, '--effort', effort, '--output-format', 'stream-json', '--verbose', '--no-session-persistence',
           f'Run id {uuid.uuid4().hex[:10]}. ' + text_prompt]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=1500, env=env, cwd=core.EMPTY, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {'failure': 'timeout'}
    ev = []
    for l in p.stdout.splitlines():
        try: ev.append(json.loads(l))
        except ValueError: pass
    init = next((e for e in ev if e.get('type') == 'system' and e.get('subtype') == 'init'), {})
    reqs, order, calls, stops, served = {}, [], [], [], set()
    for e in ev:
        if e.get('type') != 'assistant': continue
        m = e['message']; u = m.get('usage') or {}
        if m['id'] not in reqs: order.append(m['id'])
        reqs[m['id']] = {k: u.get(k) or 0 for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens')}
        served.add(m.get('model')); stops.append(m.get('stop_reason'))
        calls += [b['name'] for b in m.get('content', []) if b.get('type') == 'tool_use']
    res = next((e for e in reversed(ev) if e.get('type') == 'result'), None)
    if not res: return {'failure': 'no result', 'stderr': re.sub(r'\S+@\S+', '<email>', p.stderr[-400:])}
    u = res.get('usage') or {}
    return dict(answer=res.get('result'), subtype=res.get('subtype'), is_error=res.get('is_error'), stop=res.get('stop_reason'), requests=[reqs[i] for i in order],
                total={k: u.get(k) for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens')},
                thinking=(u.get('output_tokens_details') or {}).get('thinking_tokens'), tool_calls=calls, served=sorted(x for x in served if x),
                cli=init.get('claude_code_version') or init.get('version'), num_turns=res.get('num_turns'), tools=init.get('tools'), duration_ms=res.get('duration_ms'))


def one(c):
    path = os.path.join(OUT, design.cid(c) + '.json')
    if os.path.exists(path): return None
    text, items = material(c['task'], c['doc'])
    blocks, meta = conditions.build(c['cond'], text)
    q = prompt(c['task'], c['cond'], items)
    with tempfile.TemporaryDirectory() as t:
        b = os.path.join(t, 'bundle.json'); json.dump(blocks, open(b, 'w'))
        tries = 0
        while True:
            tries += 1; start = datetime.datetime.now().isoformat(timespec='seconds'); r = claude(q, b, c['model'], c['effort'])
            if 'failure' not in r or tries == 2: break
    r.update(call=c, started=start, tries=tries, chars=len(text), bundle_sha=hashlib.sha256(json.dumps(blocks).encode()).hexdigest(),
             prompt_sha=hashlib.sha256(q.encode()).hexdigest(), meta={k: v for k, v in meta.items() if k != 'rows'})
    json.dump(r, open(path, 'w'), indent=0, ensure_ascii=False)
    return design.cid(c), r


if __name__ == '__main__':
    W = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    if sys.argv[1] == 'smoke':
        OUT = os.path.join(core.HERE, 'runs', 'smoke'); os.makedirs(OUT, exist_ok=True)
        C = [dict(x='S', task=t, cond=k, model=m, doc=d, effort='low', rep=1) for t, k, m, d in
             [('lookup', 'p5', design.OPUS, 901), ('lookup', 'text', design.OPUS, 901), ('lookup', 'k6', design.OPUS, 902), ('computed', 'p5', design.OPUS, 901),
              ('lookup', 'p5', design.HAIKU, 901), ('lookup', 's6', design.OPUS, 903), ('lookup', 't6', design.OPUS, 903), ('json', 'p5', design.OPUS, 0)]]
    else: C = design.calls()
    n = 0
    with cf.ThreadPoolExecutor(W) as ex:
        for x in ex.map(one, C):
            n += 1
            if x and (sys.argv[1] == 'smoke' or x[1].get('failure')): print(x[0], {k: v for k, v in x[1].items() if k in ('failure', 'requests', 'tool_calls', 'served', 'cli', 'thinking', 'stop', 'meta', 'tools', 'stderr')}, (x[1].get('answer') or '')[:200].replace('\n', ' | '), flush=True)
            elif n % 25 == 0: print(n, 'done', flush=True)
