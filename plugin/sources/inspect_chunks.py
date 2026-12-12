import sys, struct

def parse(path):
    d = open(path, 'rb').read()
    n = len(d) // 2048
    packs = []
    for i in range(n):
        p = d[i * 2048:(i + 1) * 2048]
        if p[0:4] != b'\x00\x00\x01\xba':
            packs.append({'i': i, 'kind': 'bad'})
            continue
        rec = {'i': i, 'kind': 'pack'}
        # system header in pack 0
        j = 14
        if i == 0 and p[j:j+4] == b'\x00\x00\x01\xbb':
            slen = struct.unpack('>H', p[j+4:j+6])[0]
            j += 6 + slen
        if p[j:j+4] != b'\x00\x00\x01' and p[j+1:j+4] != b'\x00\x00\x01':
            pass
        # find first PES start code in this pack (payload begins after 14-byte pack hdr)
        k = p.find(b'\x00\x00\x01', 14)
        if k < 0:
            rec['kind'] = 'padding'
            packs.append(rec)
            continue
        sid = p[k+3]
        rec['sid'] = sid
        flags = p[k+7]
        hl = p[k+8]
        es = k + 9 + hl
        rec['has_pts'] = bool(flags & 0x80)
        rec['dts'] = bool(flags & 0x40)
        if flags & 0x80 and k + 14 <= len(p):
            b = p[k+9:k+14]
            v = ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | (b[4] >> 1)
            rec['pts'] = v
        rec['es0'] = p[es:es+2].hex() if es < len(p) else ''
        packs.append(rec)
    return packs

def chunks(packs):
    out = []
    for idx, r in enumerate(packs):
        if r['kind'] == 'pack' and r.get('sid') == 0xE0 and r.get('es0', '').startswith('bf'):
            # PSM: next bytes: 01 E0 ... count at +7? decode: bf 01 E0 tt tt tt tt tt tt tt
            out.append(idx)
    return out

def describe(path, maxchunks=8):
    packs = parse(path)
    ch = chunks(packs)
    print(path)
    print('  packs:', len(packs), 'chunks(BF):', len(ch))
    for ci in ch[:3] + ch[-3:]:
        r = packs[ci]
        print('   chunk@%d pts=%s dts=%s' % (r['i'], hex(r.get('pts', 0)) if 'pts' in r else '-', r.get('dts')))
    # pack counts between chunk starts
    if len(ch) >= 2:
        gaps = [ch[i+1]-ch[i] for i in range(len(ch)-1)]
        print('  gap head:', gaps[:5], 'tail:', gaps[-5:])
    return packs, ch

if __name__ == '__main__':
    describe(sys.argv[1], 6)
