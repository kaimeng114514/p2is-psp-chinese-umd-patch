# -*- coding: utf-8 -*-
import io

BASE = r'D:\ds工作区\p2umd\plugin'
s = io.open(BASE + r'\main_v311.c', encoding='utf-8').read()

s = s.replace('1, 311', '1, 312')
s = s.replace('v311 (nested dump near end)', 'v312 (periodic served/pos log)')

old = 'static volatile int end_dump;'
new = ('static volatile int end_dump;\n'
       'extern unsigned int sceKernelGetSystemTimeLow(void);\n'
       'static volatile unsigned int t_last;')
assert old in s
s = s.replace(old, new, 1)

old = '\t\tring_written = pos; sceKernelDelayThread(8000);'
new = ('\t\tring_written = pos; sceKernelDelayThread(8000);\n'
       '\t\tif (sceKernelGetSystemTimeLow() - t_last > 800000u) {\n'
       '\t\t\tt_last = sceKernelGetSystemTimeLow();\n'
       '\t\t\tlg_hex("p_sv=", ring_served);\n'
       '\t\t\tlg_hex("p_pos=", pos);\n'
       '\t\t\tlg_hex("p_sz=", ring_size_file);\n'
       '\t\t\tlg_hex("p_subn=", d_sub_n);\n'
       '\t\t}')
assert old in s
s = s.replace(old, new, 1)

io.open(BASE + r'\main_v312.c', 'w', encoding='utf-8', newline='\n').write(s)
print('main_v312.c written')
