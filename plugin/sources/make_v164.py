# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v158.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 158);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 164);')
src = src.replace('=== P2CN patch v158 (yes/no: first code only, keep FFFF) ===',
                  '=== P2CN patch v164 (+ remaining .rodata/.data diffs) ===')
src = src.replace('#include "cn_data_extra5e.h"',
                  '#include "cn_data_extra5e.h"\n#include "cn_rodata_fix.h"\n#include "cn_data_rem.h"')
anchor = '\t\t\tlg_hex("extra5e=", (unsigned int)CN_EXTRA5E_RUNS);'
add = (anchor + '\n'
       '\t\t\t{\n'
       '\t\t\t\tint kr, jr;\n'
       '\t\t\t\tfor (kr = 0; kr < CN_RODATA_FIX_RUNS; kr++) {\n'
       '\t\t\t\t\tunsigned char *d11 = (unsigned char *)(base + cn_rodata_fix_run[kr][0]);\n'
       '\t\t\t\t\tconst unsigned char *s11 = cn_rodata_fix_blob + cn_rodata_fix_run[kr][2];\n'
       '\t\t\t\t\tfor (jr = 0; jr < (int)cn_rodata_fix_run[kr][1]; jr++) d11[jr] = s11[jr];\n'
       '\t\t\t\t}\n'
       '\t\t\t\tlg_hex("rofix=", (unsigned int)CN_RODATA_FIX_RUNS);\n'
       '\t\t\t\tfor (kr = 0; kr < CN_DATA_REM_RUNS; kr++) {\n'
       '\t\t\t\t\tunsigned char *d12 = (unsigned char *)(base + cn_data_rem_run[kr][0]);\n'
       '\t\t\t\t\tconst unsigned char *s12 = cn_data_rem_blob + cn_data_rem_run[kr][2];\n'
       '\t\t\t\t\tfor (jr = 0; jr < (int)cn_data_rem_run[kr][1]; jr++) d12[jr] = s12[jr];\n'
       '\t\t\t\t}\n'
       '\t\t\t\tlg_hex("datarem=", (unsigned int)CN_DATA_REM_RUNS);\n'
       '\t\t\t}')
assert anchor in src, 'anchor missing'
src = src.replace(anchor, add, 1)
io.open(BASE + r'\main_v164.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v164 written ok')
