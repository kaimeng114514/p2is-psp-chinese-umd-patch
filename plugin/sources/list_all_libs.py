# -*- coding: utf-8 -*-
import re, subprocess, struct

PSPSH = r'D:\ds工作区\psplink\pc\psplinkusb-windows\pspsh.exe'

def dump(addr, size):
    bs = bytearray()
    off = 0
    while off < size:
        chunk = min(0x80, size - off)
        out = subprocess.run([PSPSH, '-p', '20000', '-e', 'memdump 0x%08X 0x%X' % (addr + off, chunk)],
                             capture_output=True, text=True, encoding='utf-8', errors='ignore').stdout
        got = 0
        for line in out.splitlines():
            m = re.match(r'^([0-9a-f]{8}) - ((?:[0-9A-F]{2} ){2,16})- ', line)
            if m:
                data = bytes(int(b, 16) for b in m.group(2).split())
                bs += data
                got += len(data)
        if got == 0:
            break
        off += got
    return bytes(bs)

TOP = 0x08B9661C
SIZE = 0x2E4
d = dump(TOP, SIZE)
print('got', len(d), 'bytes')
entries = []
for i in range(0, len(d) - 19, 20):
    name, va, cnt, nidp, stubp = struct.unpack_from('<IIIII', d, i)
    if not name or not nidp or not stubp:
        continue
    entries.append((name, cnt & 0xFFFF, nidp, stubp))
print('entries', len(entries))
for name, cnt, nidp, stubp in entries:
    raw = dump(name, 32)
    lib = raw.split(b'\x00')[0].decode('latin-1')
    print('%-24s cnt=%-3d nidp=0x%08X stubp=0x%08X' % (lib, cnt, nidp, stubp))
