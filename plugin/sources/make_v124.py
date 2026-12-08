# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v123.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 123);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 124);')
src = src.replace('=== P2CN patch v123 (+ low head + tail runs) ===',
                  '=== P2CN patch v124 (+ 0x41C600 text table) ===')
src = src.replace('#include "cn_data_extra5c.h"',
                  '#include "cn_data_extra5c.h"\n#include "cn_data_extra5d.h"')
old = '\t\t\tlg_hex("extra5c=", (unsigned int)CN_EXTRA5C_RUNS);'
new = ('\t\t\tlg_hex("extra5c=", (unsigned int)CN_EXTRA5C_RUNS);\n'
       '\t\t\tfor (k = 0; k < CN_EXTRA5D_RUNS; k++) {\n'
       '\t\t\t\tunsigned char *dst6 = (unsigned char *)(base + cn_extra5d_run[k][0]);\n'
       '\t\t\t\tconst unsigned char *src6 = cn_extra5d_blob + cn_extra5d_run[k][2];\n'
       '\t\t\t\tfor (j = 0; j < (int)cn_extra5d_run[k][1]; j++) dst6[j] = src6[j];\n'
       '\t\t\t}\n'
       '\t\t\tlg_hex("extra5d=", (unsigned int)CN_EXTRA5D_RUNS);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v124.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v124 written ok')
