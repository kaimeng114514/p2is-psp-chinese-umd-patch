# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v97.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 97);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 98);')
src = src.replace('=== P2CN patch v97 (staged apply + logs) ===',
                  '=== P2CN patch v98 (text diffs only) ===')
old = ('\t/* stage 2: data (rodata / gap) diffs */\n'
       '\tfor (i = 0; i < CN_DIFF_COUNT; i++) {\n'
       '\t\tunsigned int off = cn_diff_off[i];\n'
       '\t\tif (off >= 0x391C1Cu) {\n'
       '\t\t\t*(volatile unsigned int *)(base + off) = retarget(cn_diff_val[i], shift);\n'
       '\t\t\tn++;\n'
       '\t\t}\n'
       '\t}\n')
new = ('\t/* stage 2 skipped in v98 */\n')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v98.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v98 written ok')
