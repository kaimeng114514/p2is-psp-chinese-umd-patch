#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract P2PT_ALL.CPK from the CN hanization ISO.

The CN ISO stores the CPK at a fixed offset (0x42DB7800) with size 253,613,232
bytes. This script verifies the CPK magic and writes the file with the official
filename, printing its SHA256 so it can be compared with the release manifest.

Usage:
    python tools/extract_cn_cpk.py <iso path> [output path]
"""
import hashlib
import sys

CPK_OFF = 0x42DB7800
CPK_SIZE = 253613232
EXPECTED_SHA256 = '490d6c6cad878c9cfd39da421c546bdf3149a026095f956fd5841dd457b28dc6'


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    iso = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'P2PT_ALL.CPK'

    f = open(iso, 'rb')
    f.seek(CPK_OFF)
    if f.read(4) != b'CPK ':
        print('ERROR: no CPK magic at 0x%X -- wrong ISO?' % CPK_OFF)
        return 1
    f.seek(CPK_OFF)

    h = hashlib.sha256()
    remain = CPK_SIZE
    with open(out, 'wb') as dst:
        while remain > 0:
            chunk = f.read(min(1 << 20, remain))
            if not chunk:
                print('ERROR: unexpected EOF')
                return 1
            dst.write(chunk)
            h.update(chunk)
            remain -= len(chunk)
    f.close()

    digest = h.hexdigest()
    print('written %s (%d bytes)' % (out, CPK_SIZE))
    print('sha256  %s' % digest)
    if digest.lower() == EXPECTED_SHA256:
        print('OK: matches release v1.0')
        return 0
    print('WARNING: sha256 differs from release v1.0 expectation')
    return 2


if __name__ == '__main__':
    sys.exit(main())
