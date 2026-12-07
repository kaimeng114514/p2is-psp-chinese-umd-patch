# -*- coding: utf-8 -*-
"""Extract the font GIM files from the CN CPK using the research crilayla decompressor."""
import importlib.util
import io
import os
import struct

CPK = r'D:\ds工作区\p2umd\cpk\P2PT_ALL_cn.cpk'
CRL = r'D:\ds工作区\persona2-research\tools\crilayla.py'
OUT = r'D:\ds工作区\p2umd\work'
CONTENT_OFF = 0x3800

ENTRIES = {
    'm_ef00.gim': (0xEBE7800, 26340),
    'm_ef00a.gim': (0xEBEE000, 37860),
}


def main():
    spec = importlib.util.spec_from_file_location('crl', CRL)
    crl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(crl)
    f = io.open(CPK, 'rb')
    for name, (off, size) in ENTRIES.items():
        f.seek(CONTENT_OFF + off)
        comp = f.read(size)
        print(name, 'stored', len(comp), 'magic', comp[:8])
        try:
            data = crl.decompress(comp)
        except Exception as e:
            print('  decompress failed:', e)
            continue
        path = os.path.join(OUT, name.replace('.', '_cn.'))
        io.open(path, 'wb').write(data)
        print('  ->', path, len(data))
    f.close()


if __name__ == '__main__':
    main()
