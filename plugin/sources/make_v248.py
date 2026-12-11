# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v247.c', encoding='utf-8').read()
src = src.replace('1, 247', '1, 248').replace('v247 (log cmd of movie reads)',
                                               'v248 (log index + absolute offset)')
old = '''				lg_hex("c_cmd=", cmd);
				lg_hex("c_rel=", offl - sl);
				lg_hex("c_len=", (unsigned int)outlen);'''
new = '''				lg_hex("c_cmd=", cmd);
				lg_hex("c_i=", (unsigned int)il);
				lg_hex("c_off=", offl);
				lg_hex("c_rel=", offl - sl);
				lg_hex("c_len=", (unsigned int)outlen);'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v248.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v248 ok')
