import sys, struct

def split_aus(path):
    d = open(path, 'rb').read()
    starts = []
    i = 0
    while True:
        j = d.find(b'\x00\x00\x01\x09', i)
        if j < 0:
            break
        starts.append(j)
        i = j + 3
    if not starts:
        raise SystemExit('no AUD in %s' % path)
    if starts[0] != 0:
        starts = [0] + starts
    out = []
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else len(d)
        out.append(d[s:e])
    return out

if __name__ == '__main__':
    cn_path, jp_path, out_path, n_cn = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    cn = split_aus(cn_path)
    jp = split_aus(jp_path)
    print('CN AUs', len(cn), 'JP AUs', len(jp))
    assert len(cn) == len(jp), 'AU count mismatch'
    n = min(n_cn, len(cn))
    out = b''.join(cn[:n]) + b''.join(jp[n:])
    open(out_path, 'wb').write(out)
    print('wrote', out_path, len(out), 'CN until AU', n)
