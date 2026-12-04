#!/usr/bin/env python3
"""The complete list of calls, per experiment. Order of execution is a seeded shuffle of the whole list."""
import random
OPUS, SONNET, HAIKU, FABLE = 'claude-opus-5-5', 'claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-fable-5-2'


def calls(nice=True):
    C = []
    def add(x, task, cond, model, docs, effort='low', rep=1):
        for d in docs: C.append(dict(x=x, task=task, cond=cond, model=model, doc=d, effort=effort, rep=rep))
    D12, D6, D4 = range(1, 13), range(1, 7), range(1, 5)
    for c in ('text', 'p5'): add('X1', 'lookup', c, OPUS, D12)
    add('X6', 'lookup', 'rgba', OPUS, D6); add('X6', 'lookup', 'rgb3', OPUS, D6); add('X6', 'lookup', 'alpha', OPUS, range(1, 3)); add('X6', 'lookup', 'rgba', FABLE, range(1, 4))
    add('X3', 'lookup', 'p6', OPUS, D12); add('X3', 'lookup', 'p4', OPUS, D6); add('X3', 'lookup', 'p7', OPUS, D6)
    for m in (SONNET, HAIKU, FABLE):
        for c in ('p4', 'p6', 'p7'): add('X3', 'lookup', c, m, D4)
    add('X3', 'lookup', 'k6', OPUS, D12); add('X3', 'lookup', 'k5', OPUS, D6)
    for c in ('s6', 't6'): add('X12', 'lookup', c, OPUS, D12)
    add('X13', 'lookup', 'm6', OPUS, D12)
    add('X4', 'lookup', 'p6-ng', OPUS, D12)
    for r in (2, 3): add('X5', 'lookup', 'p6', OPUS, D6, rep=r)
    for m in (SONNET, HAIKU, FABLE):
        for c in ('text', 'p5'): add('X2', 'lookup', c, m, D6)
    for c in ('text', 'p5'): add('X8', 'computed', c, OPUS, D12)
    for g in ('prose', 'code', 'json'):
        for c in ('text', 'p5', 'closed'): add('X7', g, c, OPUS, range(0, 4))
    for c in ('text', 'p5'): add('X10', 'lookup', c, OPUS, D6, effort='high')
    if nice:
        for c in ('text', 'p5'): add('X8s', 'computed', c, SONNET, D12)
        for g in ('prose', 'code', 'json'):
            for c in ('text', 'p5', 'closed'): add('X7s', g, c, SONNET, range(0, 4))
    random.Random('paper-order').shuffle(C)
    return C


def cid(c):
    return f"{c['x']}_{c['task']}_{c['cond']}_{c['model'][7:]}_{c['effort']}_d{c['doc']}_r{c['rep']}"


if __name__ == '__main__':
    from collections import Counter
    C = calls(); print(len(C), Counter(c['x'] for c in C)); assert len({cid(c) for c in C}) == len(C)
