# -*- coding: utf-8 -*-
"""Minimal ISO9660 extractor: pull PSP_GAME/USRDIR/pack/datapack.bin from a UMD image."""
import io
import struct
import sys

ISO = r'C:\Users\凯梦\Downloads\女神异闻录2罪_完成版_20261116_11\女神异闻录2罪_完成版_20261116_11.iso'
OUT = r'D:\ds工作区\p2umd\work\datapack_cn_iso.bin'


def read_sectors(f, lba, count):
    f.seek(lba * 2048)
    return f.read(count * 2048)


def main():
    f = io.open(ISO, 'rb')
    f.seek(0, 2)
    size = f.tell()
    print('ISO size', size)
    f.seek(16 * 2048)
    pvd = f.read(2048)
    assert pvd[1:6] == b'CD001', pvd[1:6]
    root_rec = pvd[156:156 + 34]
    root_lba = struct.unpack_from('<I', root_rec, 2)[0]
    root_len = struct.unpack_from('<I', root_rec, 10)[0]
    print('root lba', root_lba, 'len', root_len)

    def parse_dir(lba, length):
        data = read_sectors(f, lba, (length + 2047) // 2048)
        entries = []
        pos = 0
        while pos < len(data):
            rec_len = data[pos]
            if rec_len == 0:
                pos = ((pos // 2048) + 1) * 2048
                if pos >= len(data):
                    break
                continue
            rec = data[pos:pos + rec_len]
            ext_attr = rec[1]
            elba = struct.unpack_from('<I', rec, 2)[0]
            dlen = struct.unpack_from('<I', rec, 10)[0]
            flags = rec[25]
            name_len = rec[32]
            name = rec[33:33 + name_len].decode('ascii', 'replace')
            entries.append((name, elba, dlen, flags))
            pos += rec_len
        return entries

    def find(path_parts):
        cur = (root_lba, root_len)
        for part in path_parts:
            ents = parse_dir(cur[0], cur[1])
            hit = None
            for name, lba, dlen, flags in ents:
                if name.split(';')[0].upper() == part.upper():
                    hit = (lba, dlen)
                    break
            if not hit:
                print('missing', part, 'in', [e[0] for e in ents])
                return None
            cur = hit
        return cur

    tgt = find(['PSP_GAME', 'USRDIR', 'pack', 'DATAPACK.BIN'])
    print('target', tgt)
    if tgt:
        lba, dlen = tgt
        f.seek(lba * 2048)
        data = f.read(dlen)
        io.open(OUT, 'wb').write(data)
        print('wrote', OUT, len(data), 'first bytes', data[:16].hex())
    f.close()


if __name__ == '__main__':
    main()
