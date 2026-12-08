# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v99.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 99);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 109);')
src = src.replace('=== P2CN patch v99 (text diffs + CN table) ===',
                  '=== P2CN patch v109 (CN table in rodata AND data) ===')
old = ('\t\tunsigned char *dst = (unsigned char *)(base + 0x3D246Cu);\n'
       '\t\tfor (i = 0; i < CN_TABLE_RT_SIZE; i++) dst[i] = cn_table_rt[i];\n'
       '\t\tlg_hex("table_at=", (unsigned int)dst);')
new = ('\t\tunsigned char *dst = (unsigned char *)(base + 0x3D246Cu);\n'
       '\t\tunsigned char *dst2 = (unsigned char *)(base + 0x41CD20u);\n'
       '\t\tfor (i = 0; i < CN_TABLE_RT_SIZE; i++) { dst[i] = cn_table_rt[i]; dst2[i] = cn_table_rt[i]; }\n'
       '\t\tlg_hex("table_at=", (unsigned int)dst);\n'
       '\t\tlg_hex("table_data=", (unsigned int)dst2);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v109.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v109 written ok')
