# -*- coding: utf-8 -*-
"""Extract byte ranges from the ISO; scan printable ASCII strings in a range."""
import sys, os, re

def extract(iso, off, size, out):
    with open(iso, 'rb') as f:
        f.seek(off)
        d = f.read(size)
    with open(out, 'wb') as g:
        g.write(d)
    print('wrote', out, len(d))

def strings(path, minlen=4, filt=None):
    d = open(path, 'rb').read()
    pat = re.compile(rb'[\x20-\x7e]{%d,}' % minlen)
    res = []
    for m in pat.finditer(d):
        s = m.group().decode('ascii')
        if filt and not re.search(filt, s):
            continue
        res.append((m.start(), s))
    return res

if __name__ == '__main__':
    iso = sys.argv[1]
    off = int(sys.argv[2], 0)
    size = int(sys.argv[3], 0)
    out = sys.argv[4]
    extract(iso, off, size, out)
