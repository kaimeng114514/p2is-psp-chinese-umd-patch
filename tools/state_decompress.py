# -*- coding: utf-8 -*-
"""Try to decompress a PPSSPP savestate: zlib / raw deflate at any offset."""
import io
import zlib

STATE = r'D:\ds工作区\ppsspp\app\memstick\PSP\PPSSPP_STATE\NPJH50329_1.01_0.ppst'
OUT = r'D:\ds工作区\p2umd\work\state_raw.bin'


def try_at(data, off, wbits):
    try:
        d = zlib.decompressobj(wbits)
        out = d.decompress(data[off:])
        return out if len(out) > 1000 else None
    except Exception:
        return None


def main():
    data = io.open(STATE, 'rb').read()
    print('size', len(data))
    best = None
    for off in range(0, 0x400):
        for wbits in (-15, 15, 47):
            out = try_at(data, off, wbits)
            if out:
                print('decompress ok at off 0x%X wbits %d -> %d bytes' % (off, wbits, len(out)))
                if best is None or len(out) > len(best):
                    best = out
    if best:
        io.open(OUT, 'wb').write(best)
        print('saved', OUT, len(best), 'head', best[:32].hex())


if __name__ == '__main__':
    main()
