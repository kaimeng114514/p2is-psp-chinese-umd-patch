# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v110.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 110);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 111);')
src = src.replace('=== P2CN patch v110 (full 16KB CN table) ===',
                  '=== P2CN patch v111 (table + extra rodata diffs) ===')
src = src.replace('#include "cn_table_rt2.h"', '#include "cn_table_rt2.h"\n#include "cn_extra.h"')
old = '\t\tlg_hex("table_sz=", (unsigned int)CN_TABLE_RT2_SIZE);'
new = ('\t\tlg_hex("table_sz=", (unsigned int)CN_TABLE_RT2_SIZE);\n'
       '\t\t{\n'
       '\t\t\tint k;\n'
       '\t\t\tfor (k = 0; k < CN_EXTRA_COUNT; k++)\n'
       '\t\t\t\t*(volatile unsigned int *)(base + cn_extra_off[k]) = cn_extra_val[k];\n'
       '\t\t\tlg_hex("extra=", (unsigned int)CN_EXTRA_COUNT);\n'
       '\t\t}')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v111.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v111 written ok')
