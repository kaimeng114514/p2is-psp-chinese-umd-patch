# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v105.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 105);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 106);')
src = src.replace('=== P2CN patch v105 (map handles 13/14 to 45) ===',
                  '=== P2CN patch v106 (force p2linda CN path) ===')
old = '\t\tlg_hex("stub=", (unsigned int)stub);'
new = ('\t\t{\n'
       '\t\t\t/* force the .p2linda CN layout path at VMA 0xD4DF8 */\n'
       '\t\t\tvolatile unsigned int *pstub = (volatile unsigned int *)((unsigned int)img + 0xE200u);\n'
       '\t\t\tunsigned int resume = base + 0xD4E2Cu;\n'
       '\t\t\tpstub[0] = 0x24040603u;   /* li a0,0x603 */\n'
       '\t\t\tpstub[1] = 0x2403000Bu;   /* li v1,11 */\n'
       '\t\t\tpstub[2] = 0x08000000u | ((resume >> 2) & 0x03FFFFFFu);\n'
       '\t\t\tpstub[3] = 0x00000000u;\n'
       '\t\t\t*(volatile unsigned int *)(base + 0xD4DF8u) =\n'
       '\t\t\t\t0x08000000u | (((unsigned int)pstub >> 2) & 0x03FFFFFFu);\n'
       '\t\t\tlg_hex("pstub=", (unsigned int)pstub);\n'
       '\t\t}\n'
       '\t\tlg_hex("stub=", (unsigned int)stub);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v106.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v106 written ok')
