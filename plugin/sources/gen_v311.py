# -*- coding: utf-8 -*-
import io

BASE = r'D:\ds工作区\p2umd\plugin'
s = io.open(BASE + r'\main_v310.c', encoding='utf-8').read()

s = s.replace('1, 310', '1, 311')
s = s.replace('v310 (v285 + nested-read dump at EOF)', 'v311 (nested dump near end)')

# add flag
old = 'static volatile int ring_rewind;'
new = ('static volatile int ring_rewind;\n'
       'static volatile int end_dump;')
if old not in s:
    old = 'static volatile unsigned int ring_size_file;'
    new = ('static volatile unsigned int ring_size_file;\n'
           'static volatile int end_dump;')
assert old in s
s = s.replace(old, new, 1)

# in thread: after each chunk, if near end, dump nested reads once
old = '\t\tring_written = pos; sceKernelDelayThread(8000);'
new = ('\t\tring_written = pos; sceKernelDelayThread(8000);\n'
       '\t\tif (!end_dump && ring_size_file > 0x1000000u &&\n'
       '\t\t    ring_served + 0x600000u >= ring_size_file) {\n'
       '\t\t\tunsigned int q;\n'
       '\t\t\tend_dump = 1;\n'
       '\t\t\tlg_hex("end_pos=", pos);\n'
       '\t\t\tlg_hex("end_sv=", ring_served);\n'
       '\t\t\tlg_hex("end_subn=", d_sub_n);\n'
       '\t\t\tfor (q = 0; q < d_sub_n && q < 16; q++) {\n'
       '\t\t\t\tlg_hex("end_sub_rel=", d_sub[q * 4 + 1]);\n'
       '\t\t\t\tlg_hex("end_sub_got=", d_sub[q * 4 + 2]);\n'
       '\t\t\t}\n'
       '\t\t}')
assert old in s
s = s.replace(old, new, 1)

io.open(BASE + r'\main_v311.c', 'w', encoding='utf-8', newline='\n').write(s)
print('main_v311.c written')
