# -*- coding: utf-8 -*-
"""Validate PS packet chain: each PES length must land on a start code."""

def walk(path, label):
    data = open(path, 'rb').read()[0x800:]
    n = len(data)
    i = 0
    errors = 0
    count = 0
    first_err = None
    while i + 4 <= n:
        if data[i:i+3] != b'\x00\x00\x01':
            errors += 1
            if first_err is None:
                first_err = (i, data[i:i+8].hex())
            j = data.find(b'\x00\x00\x01', i + 1)
            if j < 0:
                break
            i = j
            continue
        pid = data[i+3]
        count += 1
        if pid == 0xBA:
            if i + 14 > n:
                break
            ln = 14 + (data[i+13] & 0x07)
            i += ln
            continue
        plen = int.from_bytes(data[i+4:i+6], 'big')
        total = 6 + plen
        nxt = i + total
        if nxt + 3 <= n and data[nxt:nxt+3] not in (b'\x00\x00\x01',):
            # length may disagree; find next start code
            errors += 1
            if first_err is None:
                first_err = (i, 'pid=0x%02X plen=%d next=%s' % (pid, plen, data[nxt:nxt+4].hex()))
            j = data.find(b'\x00\x00\x01', i + 4)
            if j < 0:
                break
            i = j
            continue
        i = nxt
    print('%-8s packets=%d errors=%d first_err=%s' % (label, count, errors, first_err))

walk(r'D:\ds工作区\p2umd\work\jp_movies_F0141.pmf', 'JP')
walk(r'D:\ds工作区\p2umd\work\cavlc\F0141_remux7.pmf', 'OURS7')
walk(r'D:\ds工作区\p2umd\work\cavlc\F0141_remux6.pmf', 'OURS6')
