# -*- coding: utf-8 -*-
import re, io

RO = open(r'D:\ds工作区\p2umd\work\retail_rodata_rt.bin', 'rb').read()
pairs = []
for m in re.finditer(rb'disc0:/PSP_GAME/USRDIR/pack/movie/(F\d{4}\.pmf)\x00', RO):
    name = m.group(1).decode()
    seg = RO[m.end():m.end() + 128]
    ms = re.search(rb'disc0:/sce_lbn0x([0-9a-fA-F]+)_size0x([0-9a-fA-F]+)', seg)
    if ms:
        pairs.append((name, int(ms.group(1), 16), int(ms.group(2), 16)))

L = ['#ifndef P2CN_MOVIE_LBA_H', '#define P2CN_MOVIE_LBA_H',
     '#define CN_MOVIE_LBA_N %d' % len(pairs),
     'static const unsigned int cn_lba_top[CN_MOVIE_LBA_N] = {']
for n, l, s in pairs:
    L.append('\t0x%Xu,' % l)
L.append('};')
L.append('static const unsigned int cn_lba_size[CN_MOVIE_LBA_N] = {')
for n, l, s in pairs:
    L.append('\t0x%Xu,' % s)
L.append('};')
L.append('static const char *cn_lba_name[CN_MOVIE_LBA_N] = {')
for n, l, s in pairs:
    L.append('\t"%s",' % n)
L.append('};')
L.append('#endif')
L.append('')
io.open(r'D:\ds工作区\p2umd\plugin\cn_movie_lba.h', 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
print('cn_movie_lba.h written:')
for n, l, s in pairs:
    print('  %s lbn=0x%X size=0x%X' % (n, l, s))
