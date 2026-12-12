import struct, sys, json

def jp_plan(path):
    d = open(path, 'rb').read()
    n = len(d) // 2048
    chunks = []  # (pack_index, first_video_pts)
    for i in range(n):
        p = d[i*2048:(i+1)*2048]
        if p[0:4] != b'\x00\x00\x01\xba':
            continue
        k = p.find(b'\x00\x00\x01\xbf', 14)
        if k >= 0:
            # find first video PES with PTS at/after this pack
            pts = None
            for j in range(i, min(i+4, n)):
                q = d[j*2048:(j+1)*2048]
                t = q.find(b'\x00\x00\x01\xe0', 14)
                if t >= 0 and t + 14 <= len(q):
                    fl = q[t+7]
                    if fl & 0x80:
                        b = q[t+9:t+14]
                        pts = ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | (b[4] >> 1)
                        break
            chunks.append([i, pts])
    return n, chunks

if __name__ == '__main__':
    n, ch = jp_plan(sys.argv[1])
    print('packs', n, 'chunks', len(ch))
    pts = [c[1] for c in ch]
    print('first 6 pack/pts:', [(c[0], c[1]) for c in ch[:6]])
    print('last 6 pack/pts:', [(c[0], c[1]) for c in ch[-6:]])
    # AU counts from PTS deltas (3003 ticks/AU)
    counts = []
    for k in range(len(ch) - 1):
        if pts[k] is None or pts[k+1] is None:
            counts.append(None); continue
        counts.append((pts[k+1] - pts[k]) // 3003)
    print('counts head', counts[:8], 'tail', counts[-8:])
    print('sum known', sum(c for c in counts if c))
    json.dump({'packs': n, 'chunks': ch, 'counts': counts}, open(sys.argv[2], 'w'))
    print('written', sys.argv[2])
