# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v135.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 135);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 136);')
src = src.replace('=== P2CN patch v135 (bne fixed) ===',
                  '=== P2CN patch v136 (memset recorder) ===')

old_start = src.index('\t\t\thk[0] = 0x3C080000u')
old_end = src.index('\t\t\tsceKernelDcacheWritebackAll();', old_start)
new = '''\t\t\tunsigned int scr = (unsigned int)img + 0xF000u;
\t\t\t/* record memset calls with length >= 0x100 into ring at scr */
\t\t\thk[0]  = 0x3C080000u | ((param >> 16) & 0xFFFFu);   /* lui t0,hi(param) */
\t\t\thk[1]  = 0x35080000u | (param & 0xFFFFu);           /* ori t0 */
\t\t\thk[2]  = 0x2CCA0100u;                               /* sltiu t2,a2,0x100 */
\t\t\thk[3]  = 0x1540000Cu;                               /* bnez t2,skip_rec */
\t\t\thk[4]  = 0x00000000u;
\t\t\thk[5]  = 0x3C0A0000u | ((scr >> 16) & 0xFFFFu);     /* lui t2,hi(scr) */
\t\t\thk[6]  = 0x354A0000u | (scr & 0xFFFFu);             /* ori t2 */
\t\t\thk[7]  = 0x8D4B0000u;                               /* lw t3,0(t2) */
\t\t\thk[8]  = 0x316B003Fu;                               /* andi t3,0x3F */
\t\t\thk[9]  = 0x000B60C0u;                               /* sll t4,t3,3 */
\t\t\thk[10] = 0x018A6021u;                               /* addu t4,t4,t2 */
\t\t\thk[11] = 0xAD840010u;                               /* sw a0,0x10(t4) */
\t\t\thk[12] = 0xAD860014u;                               /* sw a2,0x14(t4) */
\t\t\thk[13] = 0x256B0001u;                               /* addiu t3,t3,1 */
\t\t\thk[14] = 0x316B003Fu;                               /* andi t3,0x3F */
\t\t\thk[15] = 0xAD4B0000u;                               /* sw t3,0(t2) */
\t\t\t/* skip_rec: */
\t\t\thk[16] = 0x3C080000u | ((param >> 16) & 0xFFFFu);   /* lui t0,hi(param) */
\t\t\thk[17] = 0x35080000u | (param & 0xFFFFu);           /* ori t0 */
\t\t\thk[18] = 0x14880003u;                               /* bne a0,t0,jr_ra */
\t\t\thk[19] = 0x00000000u;
\t\t\thk[20] = 0x2409000Bu;                               /* li t1,11 */
\t\t\thk[21] = 0xAC890004u;                               /* sw t1,4(a0) */
\t\t\thk[22] = 0x03E00008u;                               /* jr ra */
\t\t\thk[23] = 0x00000000u;
\t\t\t*(volatile unsigned int *)(scr) = 0;
'''
src = src[:old_start] + new + src[old_end:]
io.open(BASE + r'\main_v136.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v136 written ok')
