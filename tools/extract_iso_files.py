# -*- coding: utf-8 -*-
import io
import struct

ISO = r'C:\Users\凯梦\Downloads\女神异闻录2罪_完成版_20261116_11\女神异闻录2罪_完成版_20261116_11.iso'
OUTDIR = r'D:\ds工作区\p2umd\work'


def rd(f, lba, ln):
    f.seek(lba * 2048)
    return f.read(ln)


def entries(f, lba, ln):
    data = rd(f, lba, ln)
    pos = 0
    out = []
    while pos < len(data):
        rl = data[pos]
        if rl == 0:
            pos = ((pos // 2048) + 1) * 2048
            continue
        rec = data[pos:pos + rl]
        elba = struct.unpack_from('<I', rec, 2)[0]
        dlen = struct.unpack_from('<I', rec, 10)[0]
        flags = rec[25]
        nl = rec[32]
        raw = rec[33:33 + nl]
        if nl > 1:
            name = raw.decode('ascii', 'replace').split(';')[0]
            out.append((name, elba, dlen, flags))
        pos += rl
    return out


def find(f, path_parts):
    f.seek(16 * 2048)
    pvd = f.read(2048)
    root = struct.unpack_from('<I', pvd, 158)[0]
    rlen = struct.unpack_from('<I', pvd, 166)[0]
    cur = (root, rlen)
    for part in path_parts:
        hit = None
        for name, lba, dlen, flags in entries(f, cur[0], cur[1]):
            if name.upper() == part.upper():
                hit = (lba, dlen)
                break
        if not hit:
            raise SystemExit('missing ' + part)
        cur = hit
    return cur


def main():
    f = io.open(ISO, 'rb')
    for path, out in (
        (['PSP_GAME', 'SYSDIR', 'EBOOT.BIN'], OUTDIR + r'\iso_eboot.bin'),
        (['PSP_GAME', 'SYSDIR', 'BOOT.BIN'], OUTDIR + r'\iso_boot.bin'),
        (['PSP_GAME', 'USRDIR', 'pack', 'P2PT_ALL.cpk'], OUTDIR + r'\iso_cpk.bin'),
    ):
        lba, dlen = find(f, path)
        data = rd(f, lba, dlen)
        io.open(out, 'wb').write(data)
        print(out, dlen, 'head', data[:16].hex())
    f.close()


if __name__ == '__main__':
    main()
