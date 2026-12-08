# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v102.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 102);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 105);')
src = src.replace('=== P2CN patch v102 (ring buffer, fixed sw) ===',
                  '=== P2CN patch v105 (map handles 13/14 to 45) ===')

old_start = '\t\tstub[0] = 0x8C880000u;'
old_end = '\t\tstub[13] = 0x00000000u;'
i0 = src.index(old_start)
i1 = src.index(old_end) + len(old_end)
new = ('\t\t/* lw t0,0(a0) ; li t1,13 ; beq ->do45 */\n'
       '\t\tstub[0] = 0x8C880000u;\n'
       '\t\tstub[1] = 0x2409000Du;\n'
       '\t\tstub[2] = 0x11090004u;\n'
       '\t\t/* li t1,14 ; beq ->do45 */\n'
       '\t\tstub[3] = 0x2409000Eu;\n'
       '\t\tstub[4] = 0x11090002u;\n'
       '\t\t/* j hook ; nop */\n'
       '\t\tstub[5] = 0x08000000u | ((hook >> 2) & 0x03FFFFFFu);\n'
       '\t\tstub[6] = 0x00000000u;\n'
       '\t\t/* do45: li t0,45 ; sw t0,0(a0) ; j hook ; nop */\n'
       '\t\tstub[7] = 0x2408002Du;\n'
       '\t\tstub[8] = 0xAC880000u;\n'
       '\t\tstub[9] = 0x08000000u | ((hook >> 2) & 0x03FFFFFFu);\n'
       '\t\tstub[10] = 0x00000000u;')
src = src[:i0] + new + src[i1:]
io.open(BASE + r'\main_v105.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v105 written ok')
