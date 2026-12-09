# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v165.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 165);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 167);')
src = src.replace('=== P2CN patch v165 (rodata fix only) ===',
                  '=== P2CN patch v167 (+ merged 0x49B800 legend block) ===')
src = src.replace('#include "cn_data_rem.h"',
                  '#include "cn_data_rem.h"\n#include "cn_fix49b800.h"')
anchor = '\t\t\t\tlg_hex("rofix=", (unsigned int)CN_RODATA_FIX_RUNS);'
add = (anchor + '\n'
       '\t\t\t{\n'
       '\t\t\t\tint q8;\n'
       '\t\t\t\tvolatile unsigned char *f8 = (volatile unsigned char *)(base + 0x49B800u);\n'
       '\t\t\t\tfor (q8 = 0; q8 < (int)FIX49_SIZE; q8++) f8[q8] = fix49_blob[q8];\n'
       '\t\t\t\tlg_hex("fix49b=", (unsigned int)FIX49_SIZE);\n'
       '\t\t\t}')
assert anchor in src
src = src.replace(anchor, add, 1)
io.open(BASE + r'\main_v167.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v167 written ok')
