# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v70.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 70);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 71);')
src = src.replace('=== P2CN patch v70 (qfont port) ===',
                  '=== P2CN patch v71 (dry run: block only) ===')
old = ('\t\t\tlg_hex("qfont=", (unsigned int)install_qfont(base));\n'
       '\t\t\tinstalled = 1;')
new = ('\t\t\t/* v71 dry run: do NOT patch call sites */\n'
       '\t\t\tlg_s("dry run: block only");\n'
       '\t\t\tinstalled = 1;')
assert old in src
src = src.replace(old, new)
io.open(BASE + r'\main_v71.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v71 written ok')
