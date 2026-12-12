import struct, sys, json

def parse(path):
    d = open(path, 'rb').read()
    n = len(d) // 2048
    es = bytearray()
    es_pack = []      # pack index per ES byte (only start of each PES payload chunk)
    seg = []          # (es_offset, pack_index)
    chunk_starts = []
    for i in range(n):
        p = d[i*2048:(i+1)*2048]
        if p[0:4] != b'\x00\x00\x01\xba':
            continue
        if p.find(b'\x00\x00\x01\xbf', 14) >= 0:
            chunk_starts.append(len(es))
        # first PES in pack
        k = p.find(b'\x00\x00\x01', 14)
        if k < 0:
            continue
        sid = p[k+3]
        if sid != 0xE0:
            continue
        fl = p[k+7]
        hl = p[k+8]
        st = k + 9 + hl
        ln = struct.unpack('>H', p[k+4:k+6])[0]
        ent = st + ln
        if ent > len(p):
            ent = len(p)
        seg.append((len(es), i))
        es += p[st:ent]
    return bytes(es), seg, chunk_starts, n

def aus(es):
    pos = []
    i = 0
    while True:
        j = es.find(b'\x00\x00\x01\x09', i)
        if j < 0:
            break
        pos.append(j)
        i = j + 3
    return pos

if __name__ == '__main__':
    path = sys.argv[1]
    es, seg, chunk_starts, npacks = parse(path)
    au = aus(es)
    # map es offset -> pack index
    def pack_of(off):
        import bisect
        idx = bisect.bisect_right([s[0] for s in seg], off) - 1
        if idx < 0:
            return seg[0][1] if seg else 0
        return seg[idx][1]
    # chunk index per AU
    cs = chunk_starts
    import bisect
    counts = []
    for k in range(len(cs)):
        a0 = cs[k]
        a1 = cs[k+1] if k+1 < len(cs) else len(es)
        c = sum(1 for a in au if a0 <= a < a1)
        counts.append(c)
    print('packs', npacks, 'chunks', len(cs), 'aus', len(au), 'sum', sum(counts))
    print('counts', counts)
    json.dump({'counts': counts, 'chunks': cs}, open(sys.argv[2], 'w'))
    print('written', sys.argv[2])
