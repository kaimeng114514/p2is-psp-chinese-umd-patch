# -*- coding: utf-8 -*-
import io

BASE = r'D:\ds工作区\p2umd\plugin'
s = io.open(BASE + r'\main_v302.c', encoding='utf-8').read()

s = s.replace('1, 302', '1, 313')
s = s.replace('v302 (faster prefetch)', 'v313 (1.25MB ring covers 1MB reads)')
s = s.replace('#define RING_SIZE 0x100000u', '#define RING_SIZE 0x140000u')
s = s.replace('ring_served + 0xC0000u', 'ring_served + 0x130000u')

io.open(BASE + r'\main_v313.c', 'w', encoding='utf-8', newline='\n').write(s)
print('main_v313.c written')
