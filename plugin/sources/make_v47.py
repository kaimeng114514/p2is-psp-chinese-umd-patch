# -*- coding: utf-8 -*-
"""Generate main_v47.c: dump 20 MB of user RAM instead of 6 MB."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v46.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 46);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 47);')
src = src.replace('v46 (memory dump)', 'v47 (memory dump 20MB)')
src = src.replace('#define DUMP_SIZE 0x00600000u   /* 6 MB of user RAM */',
                  '#define DUMP_SIZE 0x01400000u   /* 20 MB of user RAM */')

open(os.path.join(base, 'main_v47.c'), 'w', encoding='utf-8').write(src)
print('written main_v47.c')
