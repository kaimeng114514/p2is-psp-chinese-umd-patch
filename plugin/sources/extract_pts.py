import struct, sys, json

def extract(jp_path, out_json):
    d = open(jp_path, 'rb').read()
    n = len(d) // 2048
    # build video ES with mapping from ES offset -> AU index
    es = bytearray()
    stamps = []  # (es_offset_of_pes_payload, pts)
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
        pts = None
        if fl & 0x80:
            b = p[k+9:k+14]
            pts = ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | (b[4] >> 1)
        if pts is not None:
            stamps.append((len(es), pts))
        es += p[st:ent]

    # AU boundaries
    aus = []
    j = 0
    while True:
        j = es.find(b'\x00\x00\x01\x09', j)
        if j < 0:
            break
        aus.append(j)
        j += 3

    # map es offset -> AU index
    table = [None] * len(aus)
    ai = 0
    for off, pts in stamps:
        while ai + 1 < len(aus) and aus[ai + 1] <= off:
            ai += 1
        if table[ai] is None:
            table[ai] = pts

    print('AUs:', len(aus), 'stamps:', len(stamps), 'stamped AUs:', sum(1 for t in table if t))
    print('first stamped:', [(i, table[i]) for i in range(len(table)) if table[i]][:5])
    print('last stamped:', [(i, table[i]) for i in range(len(table)) if table[i]][-5:])
    json.dump(table, open(out_json, 'w'))
    print('written', out_json)

if __name__ == '__main__':
    extract(sys.argv[1], sys.argv[2])
