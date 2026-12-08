# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v132.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 132);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 133);')
src = src.replace('=== P2CN patch v132 (savedata language hook) ===',
                  '=== P2CN patch v133 (savedata hook, guarded) ===')
old = '\t\t\tlg_hex("utility_orig=", orig);'
new = ('\t\t\tif (orig >= 0x80000000u || orig < 0x08800000u) orig = 0;\n'
       '\t\t\tlg_hex("utility_orig=", orig);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v133.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v133 written ok')
