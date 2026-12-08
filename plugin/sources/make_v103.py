# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v102.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 102);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 103);')
src = src.replace('=== P2CN patch v102 (ring buffer, fixed sw) ===',
                  '=== P2CN patch v103 (hook check -> handle 14) ===')
old = '\t\tlg_hex("stub=", (unsigned int)stub);'
new = ('\t\t/* patch the hook texture check: 45 -> 14 */\n'
       '\t\t*(volatile unsigned int *)((unsigned int)img + 0x3BD4u) = 0x2409000Eu;\n'
       '\t\tlg_hex("hook_check=", *(volatile unsigned int *)((unsigned int)img + 0x3BD4u));\n'
       '\t\tlg_hex("stub=", (unsigned int)stub);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v103.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v103 written ok')
