# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v122.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 122);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 131);')
src = src.replace('=== P2CN patch v122 (+ 0x4B0-0x4B5 runs) ===',
                  '=== P2CN patch v131 (+ embedded CN font pages) ===')
src = src.replace('#include "cn_data_extra5b.h"',
                  '#include "cn_data_extra5b.h"\n#include "cn_fontpages.h"')
old = '\t\t\tlg_hex("extra5b=", (unsigned int)CN_EXTRA5B_RUNS);'
new = ('\t\t\tlg_hex("extra5b=", (unsigned int)CN_EXTRA5B_RUNS);\n'
       '\t\t\t{\n'
       '\t\t\t\tunsigned char *fp = (unsigned char *)(base + CN_FP_VMA);\n'
       '\t\t\t\tfor (k = 0; k < (int)CN_FP_SIZE; k++) fp[k] = cn_fontpages[k];\n'
       '\t\t\t\tlg_hex("fontpages=", (unsigned int)CN_FP_SIZE);\n'
       '\t\t\t}')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v131.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v131 written ok')
