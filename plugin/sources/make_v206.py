# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v205.c', encoding='utf-8').read()
src = src.replace('1, 205', '1, 206').replace('v205 (sub fix: ret>=0, keep return value)',
                                               'v206 (sub fix: return bytes read)')
old = "\t\t\t\t\tgot = sceIoRead(d_fd, outdata, (int)want);\n\t\t\t\t\t(void)got;"
new = "\t\t\t\t\tgot = sceIoRead(d_fd, outdata, (int)want);\n\t\t\t\t\tif (got > 0) ret = got;"
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v206.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v206 ok')
