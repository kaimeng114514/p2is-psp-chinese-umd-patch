# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v122.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 122);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 126);')
src = src.replace('=== P2CN patch v122 (+ 0x4B0-0x4B5 runs) ===',
                  '=== P2CN patch v126 (+ low head + tail runs only) ===')
src = src.replace('#include "cn_data_extra5b.h"',
                  '#include "cn_data_extra5b.h"\n#include "cn_data_extra5c.h"')
old = '\t\t\tlg_hex("extra5b=", (unsigned int)CN_EXTRA5B_RUNS);'
new = ('\t\t\tlg_hex("extra5b=", (unsigned int)CN_EXTRA5B_RUNS);\n'
       '\t\t\tfor (k = 0; k < CN_EXTRA5C_RUNS; k++) {\n'
       '\t\t\t\tunsigned char *dst5 = (unsigned char *)(base + cn_extra5c_run[k][0]);\n'
       '\t\t\t\tconst unsigned char *src5 = cn_extra5c_blob + cn_extra5c_run[k][2];\n'
       '\t\t\t\tfor (j = 0; j < (int)cn_extra5c_run[k][1]; j++) dst5[j] = src5[j];\n'
       '\t\t\t}\n'
       '\t\t\tlg_hex("extra5c=", (unsigned int)CN_EXTRA5C_RUNS);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v126.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v126 written ok')
