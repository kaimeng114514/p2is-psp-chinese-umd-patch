# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v72.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 72);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 76);')
src = src.replace('=== P2CN patch v72 (single site) ===',
                  '=== P2CN patch v76 (sites 0,2) ===')
old = ('\t\t\t\tlg_hex("one_site_old=", *p);\n'
       '\t\t\t\t*p = 0x0C000000u | (((unsigned int)block >> 2) & 0x03FFFFFFu);\n'
       '\t\t\t\tlg_hex("one_site_new=", *p);\n')
new = ('\t\t\t\t{\n'
       '\t\t\t\t\tint sel[2] = { 0, 2 };\n'
       '\t\t\t\t\tint n;\n'
       '\t\t\t\t\tfor (n = 0; n < 2; n++) {\n'
       '\t\t\t\t\t\tunsigned int s2 = base + qfont_slots[sel[n]] - 8u;\n'
       '\t\t\t\t\t\tunsigned int *q = (unsigned int *)s2;\n'
       '\t\t\t\t\t\tlg_hex("old_", *q);\n'
       '\t\t\t\t\t\t*q = 0x0C000000u | (((unsigned int)block >> 2) & 0x03FFFFFFu);\n'
       '\t\t\t\t\t}\n'
       '\t\t\t\t}\n')
assert old in src
src = src.replace(old, new)
io.open(BASE + r'\main_v76.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v76 ok')
