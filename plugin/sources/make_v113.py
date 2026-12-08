# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v112.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 112);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 113);')
src = src.replace('=== P2CN patch v112 (menu table transplant) ===',
                  '=== P2CN patch v113 (full CN data transplant) ===')
src = src.replace('#include "cn_menu_tbl.h"', '#include "cn_data_full.h"')
old = ('\t\t{\n'
       '\t\t\tunsigned char *md = (unsigned char *)(base + CN_MENU_TBL_VMA);\n'
       '\t\t\tfor (i = 0; i < CN_MENU_TBL_SIZE; i++) md[i] = cn_menu_tbl[i];\n'
       '\t\t\tlg_hex("menu_tbl=", (unsigned int)md);\n'
       '\t\t}')
new = ('\t\t{\n'
       '\t\t\tint k, j;\n'
       '\t\t\tfor (k = 0; k < CN_DATA_RUNS; k++) {\n'
       '\t\t\t\tunsigned char *dst3 = (unsigned char *)(base + cn_data_run[k][0]);\n'
       '\t\t\t\tconst unsigned char *src3 = cn_data_blob + cn_data_run[k][2];\n'
       '\t\t\t\tfor (j = 0; j < (int)cn_data_run[k][1]; j++) dst3[j] = src3[j];\n'
       '\t\t\t}\n'
       '\t\t\tlg_hex("data_runs=", (unsigned int)CN_DATA_RUNS);\n'
       '\t\t\tlg_hex("data_bytes=", (unsigned int)CN_DATA_BLOB_SIZE);\n'
       '\t\t}')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v113.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v113 written ok')
