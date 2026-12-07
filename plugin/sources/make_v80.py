# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v72.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 72);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 80);')
src = src.replace('=== P2CN patch v72 (single site) ===',
                  '=== P2CN patch v80 (thin dispatch) ===')
old = ('\t\t\t\tlg_hex("one_site_old=", *p);\n'
       '\t\t\t\t*p = 0x0C000000u | (((unsigned int)block >> 2) & 0x03FFFFFFu);\n'
       '\t\t\t\tlg_hex("one_site_new=", *p);\n')
new = ('\t\t\t\t{\n'
       '\t\t\t\t\tunsigned int *d = (unsigned int *)(block + 0x8700u);\n'
       '\t\t\t\t\tunsigned int hook = (unsigned int)block;\n'
       '\t\t\t\t\tunsigned int orig = base + 0x8F6Cu;\n'
       '\t\t\t\t\td[0] = 0x8C880000u;\n'
       '\t\t\t\t\td[1] = 0x2409000Eu;\n'
       '\t\t\t\t\td[2] = 0x15090003u;\n'
       '\t\t\t\t\td[3] = 0x00000000u;\n'
       '\t\t\t\t\td[4] = 0x08000000u | ((hook >> 2) & 0x03FFFFFFu);\n'
       '\t\t\t\t\td[5] = 0x00000000u;\n'
       '\t\t\t\t\td[6] = 0x3C190000u | ((orig >> 16) & 0xFFFFu);\n'
       '\t\t\t\t\td[7] = 0x37390000u | (orig & 0xFFFFu);\n'
       '\t\t\t\t\td[8] = 0x03200008u;\n'
       '\t\t\t\t\td[9] = 0x00000000u;\n'
       '\t\t\t\t\tlg_hex("disp_old=", *p);\n'
       '\t\t\t\t\t*p = 0x0C000000u | (((unsigned int)d >> 2) & 0x03FFFFFFu);\n'
       '\t\t\t\t\tlg_hex("disp_new=", *p);\n'
       '\t\t\t\t}\n')
assert old in src
src = src.replace(old, new)
io.open(BASE + r'\main_v80.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v80 ok')
