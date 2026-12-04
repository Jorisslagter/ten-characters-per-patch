#!/usr/bin/env python3
"""MCP server with exactly one tool, read_document. It returns the content blocks of the bundle in DOC_BUNDLE, unchanged."""
import json, os, sys
B = json.load(open(os.environ['DOC_BUNDLE']))
TOOL = {'name': 'read_document', 'description': 'Read your context document.', 'inputSchema': {'type': 'object', 'properties': {}}}


def send(i, result=None, error=None):
    sys.stdout.write(json.dumps({'jsonrpc': '2.0', 'id': i, **({'error': error} if error else {'result': result})}) + '\n'); sys.stdout.flush()


for l in sys.stdin:
    if not l.strip(): continue
    q = json.loads(l); m, i = q.get('method'), q.get('id')
    if i is None: continue
    if m == 'initialize': send(i, {'protocolVersion': (q.get('params') or {}).get('protocolVersion', '2025-06-18'), 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'doc', 'version': '1'}})
    elif m == 'tools/list': send(i, {'tools': [TOOL]})
    elif m == 'tools/call': send(i, {'content': B})
    elif m == 'ping': send(i, {})
    else: send(i, error={'code': -32601, 'message': m})
