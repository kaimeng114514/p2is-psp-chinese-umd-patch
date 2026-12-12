import sys, os, glob, struct

def video_es(pmf_path):
    d = open(pmf_path, 'rb').read()
    n = len(d) // 2048
    es = bytearray()
    for i in range(n):
        p = d[i*2048:(i+1)*2048]
        if p[0:4] != b'\x00\x00\x01\xba':
            continue
        k = p.find(b'\x00\x00\x01\xe0', 14)
        if k < 0:
            continue
        fl = p[k+7]
        hl = p[k+8]
        st = k + 9 + hl
        ln = struct.unpack('>H', p[k+4:k+6])[0]
        ent = st + ln
        if ent > len(p):
            ent = len(p)
        es += p[st:ent]
    return bytes(es)

def max_au(es):
    starts = []
    i = 0
    while True:
        j = es.find(b'\x00\x00\x01\x09', i)
        if j < 0:
            break
        starts.append(j)
        i = j + 3
    if not starts:
        return None, 0, 0
    sizes = []
    for k, s in enumerate(starts):
        e = starts[k+1] if k+1 < len(starts) else len(es)
        sizes.append(e - s)
    return max(sizes), len(sizes), sum(sizes)//len(sizes)

if __name__ == '__main__':
    d = sys.argv[1]
    for p in sorted(glob.glob(os.path.join(d, '*.pmf'))):
        es = video_es(p)
        mx, n, avg = max_au(es)
        flag = '  <<< OVER LIMIT' if (mx or 0) > 98000 else ''
        print('%-12s AUs=%-5d max=%-7d avg=%-6d%s' % (os.path.basename(p), n, mx or 0, avg, flag))
