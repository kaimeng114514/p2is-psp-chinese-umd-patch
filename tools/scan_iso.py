# -*- coding: utf-8 -*-
"""Whole-file magic scan of the ISO."""
import sys

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"
MAGICS = [b'\x00PSF', b'\x7fELF', b'disc0:', b'umd0:', b'P2PT_ALL', b'MIG.00.1PSP', b'CPK ', b'CRILAYLA', b'ms0:']
CHUNK = 16 * 1024 * 1024
MAXHITS = 40

def main():
    hits = {m: [] for m in MAGICS}
    with open(ISO, 'rb') as f:
        base = 0
        prev = b''
        while True:
            buf = f.read(CHUNK)
            if not buf:
                break
            data = prev + buf
            for m in MAGICS:
                if len(hits[m]) >= MAXHITS:
                    continue
                start = 0
                while True:
                    i = data.find(m, start)
                    if i < 0:
                        break
                    off = base - len(prev) + i
                    hits[m].append(off)
                    start = i + 1
                    if len(hits[m]) >= MAXHITS:
                        break
            prev = data[-64:]
            base += len(buf)
    for m in MAGICS:
        print(m, [hex(x) for x in hits[m]])

if __name__ == '__main__':
    main()
