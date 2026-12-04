#!/usr/bin/env python3
"""X14 (post hoc, decided after the main run): where do the renderers collapse? Density sweep beyond the locked conditions,
Opus, documents 1-6. Written after seeing that renderer A is not monotone in density (the 4.0 px and 4.67 px cells)."""
import concurrent.futures as cf, os, sys
import core, run, design
run.OUT = os.path.join(core.HERE, 'runs', 'post'); os.makedirs(run.OUT, exist_ok=True)
C = []
for c in ('s7', 't7', 'k7', 'p8', 's8', 't8', 'k8', 's9', 't9', 'k9'):
    for d in range(1, 7): C.append(dict(x='X14', task='lookup', cond=c, model=design.OPUS, doc=d, effort='low', rep=1))
for c in ('s6', 't6', 'k6', 's7', 't7', 'k7'):
    for m in (design.SONNET, design.HAIKU, design.FABLE):
        for d in range(1, 5): C.append(dict(x='X14', task='lookup', cond=c, model=m, doc=d, effort='low', rep=1))
if __name__ == '__main__':
    import random
    random.Random('post').shuffle(C)
    with cf.ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 5) as ex:
        for i, r in enumerate(ex.map(run.one, C), 1):
            if r and r[1].get('failure'): print(r[0], r[1]['failure'], flush=True)
            elif i % 25 == 0: print(i, 'done', flush=True)
