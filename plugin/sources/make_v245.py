# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 245').replace('v226 (keep driver ret; gallery fix)',
                                               'v245 (passthrough small/header reads)')
# condition: also require outlen > 0x800 to substitute
old = '''	if (ret >= 0 && indata && outdata && outlen > 0 &&
	    (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u)) {'''
new = '''	if (ret >= 0 && indata && outdata && outlen > 0x800 &&
	    (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u)) {'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v245.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v245 ok')
