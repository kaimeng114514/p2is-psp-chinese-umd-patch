# -*- coding: utf-8 -*-
import io
import sys

cpk = r'D:\ds工作区\p2umd\cpk\P2PT_ALL_cn.cpk'
d = io.open(cpk, 'rb').read()
for name in ('datapack.bin', 'P2PT_ALL.cpk'):
    u16 = name.encode('utf-16-le')
    ascii_b = name.encode('ascii')
    for label, pat in (('utf16', u16), ('ascii', ascii_b)):
        hits = []
        i = d.find(pat)
        while i >= 0:
            hits.append(i)
            i = d.find(pat, i + 1)
            if len(hits) >= 8:
                break
        if hits:
            print('%s %s: %s' % (name, label, [hex(h) for h in hits]))
print('cpk size', len(d))
