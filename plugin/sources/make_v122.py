# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v121.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 121);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 122);')
src = src.replace('=== P2CN patch v121 (text banks + low text region) ===',
                  '=== P2CN patch v122 (+ 0x4B0-0x4B5 runs) ===')
src = src.replace('#include "cn_data_text8.h"',
                  '#include "cn_data_text8.h"\n#include "cn_data_extra5b.h"')
old = '\t\t\tlg_hex("data_bytes=", (unsigned int)CN_DATA_BLOB_SIZE);'
new = ('\t\t\tlg_hex("data_bytes=", (unsigned int)CN_DATA_BLOB_SIZE);\n'
       '\t\t\tfor (k = 0; k < CN_EXTRA5B_RUNS; k++) {\n'
       '\t\t\t\tunsigned char *dst4 = (unsigned char *)(base + cn_extra5b_run[k][0]);\n'
       '\t\t\t\tconst unsigned char *src4 = cn_extra5b_blob + cn_extra5b_run[k][2];\n'
       '\t\t\t\tfor (j = 0; j < (int)cn_extra5b_run[k][1]; j++) dst4[j] = src4[j];\n'
       '\t\t\t}\n'
       '\t\t\tlg_hex("extra5b=", (unsigned int)CN_EXTRA5B_RUNS);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v122.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v122 written ok')
