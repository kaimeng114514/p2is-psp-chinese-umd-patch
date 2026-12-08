# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v99.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 99);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 110);')
src = src.replace('=== P2CN patch v99 (text diffs + CN table) ===',
                  '=== P2CN patch v110 (full 16KB CN table) ===')
src = src.replace('#include "cn_table_rt.h"', '#include "cn_table_rt.h"\n#include "cn_table_rt2.h"')
old = ('\t\tfor (i = 0; i < CN_TABLE_RT_SIZE; i++) dst[i] = cn_table_rt[i];\n'
       '\t\tlg_hex("table_at=", (unsigned int)dst);')
new = ('\t\tif (CN_TABLE_RT2_SIZE >= CN_TABLE_RT_SIZE) {\n'
       '\t\t\tfor (i = 0; i < CN_TABLE_RT2_SIZE; i++) dst[i] = cn_table_rt2[i];\n'
       '\t\t} else {\n'
       '\t\t\tfor (i = 0; i < CN_TABLE_RT_SIZE; i++) dst[i] = cn_table_rt[i];\n'
       '\t\t}\n'
       '\t\tlg_hex("table_at=", (unsigned int)dst);\n'
       '\t\tlg_hex("table_sz=", (unsigned int)CN_TABLE_RT2_SIZE);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v110.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v110 written ok')
