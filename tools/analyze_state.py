# -*- coding: utf-8 -*-
"""Decompress a PPSSPP savestate (zlib chunks) and search for interesting data."""
import io
import struct
import zlib

STATE = r'D:\ds工作区\ppsspp\app\memstick\PSP\PPSSPP_STATE\NPJH50329_1.01_0.ppst'
CN_EBOOT = r'D:\ds工作区\p2umd\work\iso_eboot.bin'
OUT = r'D:\ds工作区\p2umd\work\state_raw.bin'


def decompress_all(data):
    out = bytearray()
    pos = 0
    n = len(data)
    while pos < n:
        # find a zlib header candidate
        idx = data.find(b'\x78', pos)
        if idx < 0:
            break
        for hdr in (b'\x78\x9c', b'\x78\x01', b'\x78\xda'):
            if data[idx:idx + 2] == hdr:
                try:
                    d = zlib.decompressobj()
                    chunk = d.decompress(data[idx:])
                    if chunk:
                        out.extend(chunk)
                        pos = idx + 2
                        break
                except Exception:
                    continue
        else:
            pos = idx + 1
            continue
        pos = idx + 2
    return bytes(out)


def main():
    data = io.open(STATE, 'rb').read()
    print('state size', len(data), 'head', data[:16].hex())
    raw = decompress_all(data)
    print('decompressed', len(raw), 'head', raw[:16].hex())
    io.open(OUT, 'wb').write(raw)
    cn = io.open(CN_EBOOT, 'rb').read()
    # CN .rodata replacement block at 0x3D246C (14,614 bytes)
    blk = cn[0x393240 + (0x3D246C - 0x393180):][:0x3916]
    i = raw.find(blk[:64])
    print('CN rodata block prefix in state:', hex(i) if i >= 0 else None)
    # the Japanese settings table from .data (exact bytes from the CN EBOOT .data)
    tbl = cn[0x416140 + (0x4750BA - 0x416080) - 0x40:][:0x200]
    j = raw.find(tbl[:48])
    print('settings table prefix in state:', hex(j) if j >= 0 else None)
    # search for ASCII 'P2PT_ALL'
    k = raw.find(b'P2PT_ALL')
    print('P2PT_ALL in state:', hex(k) if k >= 0 else None)


if __name__ == '__main__':
    main()
