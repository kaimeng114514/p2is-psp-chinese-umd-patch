# -*- coding: utf-8 -*-
"""Generate main_v40.c: log every hook entry to prove whether it is reached."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v39.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 39);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 40);')
src = src.replace('=== P2CN patch v39 (ARK, no recursion) ===',
                  '=== P2CN patch v40 (entry logging) ===')

src = src.replace(
    "\thook_calls++;\n\tif (!real_open) return -1;",
    "\thook_calls++;\n\tif (!real_open) return -1;\n\tif (hook_calls <= 12) lg_hex(\"HOOK_OPEN #\", (unsigned int)hook_calls);")

src = src.replace(
    "\tread_calls++;\n\tif (!real_read || !real_lseek) return -1;",
    "\tread_calls++;\n\tif (!real_read || !real_lseek) return -1;\n\tif (read_calls <= 12) lg_hex(\"HOOK_READ #\", (unsigned int)read_calls);")

open(os.path.join(base, 'main_v40.c'), 'w', encoding='utf-8').write(src)
print('written main_v40.c')
