# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v99.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 99);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 112);')
src = src.replace('=== P2CN patch v99 (text diffs + CN table) ===',
                  '=== P2CN patch v112 (menu table transplant) ===')
src = src.replace('#include "cn_table_rt.h"', '#include "cn_table_rt.h"\n#include "cn_menu_tbl.h"')
old = '\t\tlg_hex("table_at=", (unsigned int)dst);'
new = ('\t\tlg_hex("table_at=", (unsigned int)dst);\n'
       '\t\t{\n'
       '\t\t\tunsigned char *md = (unsigned char *)(base + CN_MENU_TBL_VMA);\n'
       '\t\t\tfor (i = 0; i < CN_MENU_TBL_SIZE; i++) md[i] = cn_menu_tbl[i];\n'
       '\t\t\tlg_hex("menu_tbl=", (unsigned int)md);\n'
       '\t\t}')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v112.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v112 written ok')
