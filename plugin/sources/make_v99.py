# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v98.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 98);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 99);')
src = src.replace('=== P2CN patch v98 (text diffs only) ===',
                  '=== P2CN patch v99 (text diffs + CN table) ===')
src = src.replace('#include "cn_port.h"', '#include "cn_port.h"\n#include "cn_table_rt.h"')
old = '\t/* stage 2 skipped in v98 */\n'
new = ('\t/* stage 2: only the CN codetable region in .rodata (0x2000 bytes) */\n'
       '\t{\n'
       '\t\tunsigned char *dst = (unsigned char *)(base + 0x3D246Cu);\n'
       '\t\tfor (i = 0; i < CN_TABLE_RT_SIZE; i++) dst[i] = cn_table_rt[i];\n'
       '\t\tlg_hex("table_at=", (unsigned int)dst);\n'
       '\t}\n')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v99.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v99 written ok')
