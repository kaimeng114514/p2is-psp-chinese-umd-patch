# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v102.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 102);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 108);')
src = src.replace('=== P2CN patch v102 (ring buffer, fixed sw) ===',
                  '=== P2CN patch v108 (filtered text draw recorder) ===')

i0 = src.index('\t\tstub[0] =')
i1 = src.index('\t\tstub[13] = 0x00000000u;') + len('\t\tstub[13] = 0x00000000u;')
new = '''\t\t/* lw t0,0(a0) ; li t1,13 ; beq rec ; li t1,14 ; beq rec ; j hook */
\t\tstub[0] = 0x8C880000u;
\t\tstub[1] = 0x2409000Du;
\t\tstub[2] = 0x11090004u;
\t\tstub[3] = 0x2409000Eu;
\t\tstub[4] = 0x11090002u;
\t\tstub[5] = 0x08000000u | ((hook >> 2) & 0x03FFFFFFu);
\t\tstub[6] = 0x00000000u;
\t\t/* rec: lw t0,4(a0) ; lui/ori t1,scr ; lw t2,0(t1) ; andi ; sll ; addu */
\t\tstub[7] = 0x8C880004u;
\t\tstub[8] = 0x3C090000u | ((scratch >> 16) & 0xFFFFu);
\t\tstub[9] = 0x35290000u | (scratch & 0xFFFFu);
\t\tstub[10] = 0x8D2A0000u;
\t\tstub[11] = 0x314A003Fu;
\t\tstub[12] = 0x000A5880u;
\t\tstub[13] = 0x01695821u;
\t\t/* sw t0,0x10(t3) ; addiu t2,1 ; andi ; sw t2,0(t1) ; j hook ; nop */
\t\tstub[14] = 0xAD680010u;
\t\tstub[15] = 0x254A0001u;
\t\tstub[16] = 0x314A003Fu;
\t\tstub[17] = 0xAD2A0000u;
\t\tstub[18] = 0x08000000u | ((hook >> 2) & 0x03FFFFFFu);
\t\tstub[19] = 0x00000000u;'''
src = src[:i0] + new + src[i1:]
io.open(BASE + r'\main_v108.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v108 written ok')
