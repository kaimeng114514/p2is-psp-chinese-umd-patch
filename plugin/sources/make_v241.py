# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v240.c', encoding='utf-8').read()
src = src.replace('1, 240', '1, 241').replace('v240 (dump sceMpeg_library module)',
                                               'v241 (dump module + log base)')
old = '''	if (!addr || !size || size > 0x100000u) { lg_hex("dump_bad=", size); mpl_dumped = 1; return; }'''
new = '''	lg_hex("mp_addr=", addr);
	lg_hex("mp_size=", size);
	if (!addr || !size || size > 0x100000u) { lg_hex("dump_bad=", size); mpl_dumped = 1; return; }'''
assert old in src
src = src.replace(old, new, 1)
# dump from addr-0x1000 too (header) -> prepend: change start addr to addr-0x1000 and size+0x1000
old2 = '''	unsigned int addr = mpl_addr;
	unsigned int size = mpl_size;'''
new2 = '''	unsigned int addr = mpl_addr - 0x1000u;
	unsigned int size = mpl_size + 0x1000u;'''
assert old2 in src
src = src.replace(old2, new2, 1)
src = src.replace('ms0:/P2CN/mpeg.bin', 'ms0:/P2CN/mpeg2.bin', 1)
io.open(BASE + r'\main_v241.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v241 ok')
