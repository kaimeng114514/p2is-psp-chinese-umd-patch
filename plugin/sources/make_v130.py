# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v127.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 127);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 130);')
src = src.replace('=== P2CN patch v127 (+ 0x416480 text table) ===',
                  '=== P2CN patch v130 (full .rodata transplant) ===')
src = src.replace('#include "cn_table_rt.h"', '#include "cn_table_rt.h"\n#include "cn_rodata_full.h"')
old = '\t\tlg_hex("table_at=", (unsigned int)dst);'
new = ('\t\tlg_hex("table_at=", (unsigned int)dst);\n'
       '\t\t{\n'
       '\t\t\tunsigned char *rd = (unsigned char *)(base + CN_RODATA_VMA);\n'
       '\t\t\tfor (i = 0; i < (int)CN_RODATA_SIZE; i++) rd[i] = cn_rodata_full[i];\n'
       '\t\t\tlg_hex("rodata=", (unsigned int)CN_RODATA_SIZE);\n'
       '\t\t}')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v130.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v130 written ok')
