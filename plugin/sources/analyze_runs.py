# -*- coding: utf-8 -*-
"""Analyze v235 run structure: per-run reads, lengths, byte ranges."""
import re

log = open(r'D:\ds工作区\p2umd\work\p2cn_v235.log', 'rb').read().decode('utf-8', 'replace')
pat = re.compile(r'(?:rq_run=([0-9A-F]+)\s+)?rq_i=([0-9A-F]+)\s+rq_rel=([0-9A-F]+)\s+rq_len=([0-9A-F]+)\s+rq_got=([0-9A-F]+)')
runs = []
cur = None
for m in pat.finditer(log):
    run = m.group(1)
    if run is not None:
        cur = {'run': int(run, 16), 'reads': []}
        runs.append(cur)
    if cur is None:
        continue
    cur['reads'].append({
        'i': int(m.group(2), 16),
        'rel': int(m.group(3), 16),
        'len': int(m.group(4), 16),
        'got': int(m.group(5), 16),
    })

for r in runs:
    rd = r['reads']
    total = sum(x['got'] for x in rd)
    lens = sorted(set(x['len'] for x in rd))
    print('run %d: %d reads, %d bytes, lens=%s' % (r['run'], len(rd), total, [hex(x) for x in lens[:8]]))
    print('   first rel=0x%X last rel=0x%X' % (rd[0]['rel'], rd[-1]['rel']))
    seq = [x['rel'] for x in rd[:6]]
    print('   first rels: %s' % [hex(x) for x in seq])
    # detect jumps (non-sequential)
    jumps = 0
    for a, b in zip(rd, rd[1:]):
        if b['rel'] != a['rel'] + a['got']:
            jumps += 1
    print('   non-sequential transitions: %d' % jumps)
