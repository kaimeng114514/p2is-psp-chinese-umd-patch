# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v158.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 158);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 160);')
src = src.replace('=== P2CN patch v158 (yes/no: first code only, keep FFFF) ===',
                  '=== P2CN patch v160 (merged 0x49B800 block) ===')
src = src.replace('#include "cn_data_extra5e.h"',
                  '#include "cn_data_extra5e.h"\n#include "cn_fix49b800.h"')
anchor = '\t\t\tlg_hex("data_runs=", (unsigned int)CN_DATA_RUNS);'
add = (anchor + '\n'
       '\t\t\t{\n'
       '\t\t\t\tint q9;\n'
       '\t\t\t\tvolatile unsigned char *f9 = (volatile unsigned char *)(base + 0x49B800u);\n'
       '\t\t\t\tfor (q9 = 0; q9 < (int)FIX49_SIZE; q9++) f9[q9] = fix49_blob[q9];\n'
       '\t\t\t\tlg_hex("fix49=", (unsigned int)FIX49_SIZE);\n'
       '\t\t\t}')
assert anchor in src
src = src.replace(anchor, add, 1)
io.open(BASE + r'\main_v160.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v160 written ok')
