# -*- coding: utf-8 -*-
import io

BASE = r'D:\ds工作区\p2umd\plugin'
s = io.open(BASE + r'\main_v285.c', encoding='utf-8').read()

s = s.replace('1, 285', '1, 310')
s = s.replace('v285 (512KB ring, start-time thread)', 'v310 (v285 + nested-read dump at EOF)')

old = '\t\tif (pos >= ring_size_file) break;'
new = ('\t\tif (pos >= ring_size_file) {\n'
       '\t\t\tunsigned int q;\n'
       '\t\t\tlg_hex("eof_pos=", pos);\n'
       '\t\t\tlg_hex("eof_subn=", d_sub_n);\n'
       '\t\t\tfor (q = 0; q < d_sub_n && q < 16; q++) {\n'
       '\t\t\t\tlg_hex("eof_sub_rel=", d_sub[q * 4 + 1]);\n'
       '\t\t\t\tlg_hex("eof_sub_got=", d_sub[q * 4 + 2]);\n'
       '\t\t\t}\n'
       '\t\t\tbreak;\n'
       '\t\t}')
assert old in s
s = s.replace(old, new, 1)

io.open(BASE + r'\main_v310.c', 'w', encoding='utf-8', newline='\n').write(s)
print('main_v310.c written')
