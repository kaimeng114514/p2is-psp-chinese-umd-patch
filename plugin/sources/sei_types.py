# -*- coding: utf-8 -*-
"""List SEI payload types in JP vs our ES."""
import io

def nals(data):
    starts = []
    i = 0
    n = len(data)
    while True:
        j = data.find(b'\x00\x00\x01', i)
        if j < 0:
            break
        starts.append(j + 3)
        i = j + 3
    out = []
    for k, s in enumerate(starts):
        e = starts[k + 1] - 3 if k + 1 < len(starts) else n
        out.append(data[s:e])
    return out

def sei_types(path, label, limit=40):
    data = open(path, 'rb').read()
    counts = {}
    shown = 0
    for nal in nals(data):
        if (nal[0] & 0x1F) != 6:
            continue
        p = 1
        types = []
        while p < len(nal) - 1:
            t = 0
            while p < len(nal) and nal[p] == 0xFF:
                t += 255
                p += 1
            if p >= len(nal):
                break
            t += nal[p]
            p += 1
            sz = 0
            while p < len(nal) and nal[p] == 0xFF:
                sz += 255
                p += 1
            if p >= len(nal):
                break
            sz += nal[p]
            p += 1
            types.append((t, sz))
            if p + sz > len(nal):
                break
            p += sz
        key = tuple(t for t, s in types)
        counts[key] = counts.get(key, 0) + 1
        if shown < 5:
            print('  %s SEI: %s (sizes %s)' % (label, key, [s for t, s in types]))
            shown += 1
    print('%s SEI pattern counts: %s' % (label, dict(counts)))

sei_types(r'D:\ds工作区\p2umd\work\cavlc\F0141_jp_ff.h264', 'JP')
sei_types(r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264', 'OURS')
