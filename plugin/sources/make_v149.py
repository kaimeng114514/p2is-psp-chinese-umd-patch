# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v147.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 147);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 149);')
src = src.replace('=== P2CN patch v147 (patches moved out of else) ===',
                  '=== P2CN patch v149 (+ 0x416480 text table) ===')
src = src.replace('#include "cn_data_extra5d.h"',
                  '#include "cn_data_extra5d.h"\n#include "cn_data_extra5e.h"')
anchor = '\t\t\tlg_hex("extra5d=", (unsigned int)CN_EXTRA5D_RUNS);'
add = (anchor + '\n'
       '\t\t{\n'
       '\t\t\tint k5, j5;\n'
       '\t\t\tfor (k5 = 0; k5 < CN_EXTRA5E_RUNS; k5++) {\n'
       '\t\t\t\tunsigned char *d10 = (unsigned char *)(base + cn_extra5e_run[k5][0]);\n'
       '\t\t\t\tconst unsigned char *s10 = cn_extra5e_blob + cn_extra5e_run[k5][2];\n'
       '\t\t\t\tfor (j5 = 0; j5 < (int)cn_extra5e_run[k5][1]; j5++) d10[j5] = s10[j5];\n'
       '\t\t\t}\n'
       '\t\t\tlg_hex("extra5e=", (unsigned int)CN_EXTRA5E_RUNS);\n'
       '\t\t}')
assert anchor in src
src = src.replace(anchor, add, 1)
io.open(BASE + r'\main_v149.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v149 written ok')
