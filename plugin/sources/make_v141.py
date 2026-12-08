# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v138.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 138);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 141);')
src = src.replace('=== P2CN patch v138 (full 16KB rodata block) ===',
                  '=== P2CN patch v141 (sprintf-return path logger) ===')

anchor = '\t\t\tsceKernelDcacheWritebackAll();'
idx = src.index(anchor)
hook = '''\t\t\t/* log formatted strings (path builder 0x36DCBC return) */
\t\t\t{
\t\t\t\tunsigned int sret = base + 0x36DD3Cu;   /* jr ra */
\t\t\t\tunsigned int scr2 = (unsigned int)img + 0xF800u;
\t\t\t\tvolatile unsigned int *hk2 = (volatile unsigned int *)((unsigned int)img + 0xE800u);
\t\t\t\thk2[0] = 0x3C0A0000u | ((scr2 >> 16) & 0xFFFFu);  /* lui t2,hi(scr) */
\t\t\t\thk2[1] = 0x354A0000u | (scr2 & 0xFFFFu);          /* ori t2 */
\t\t\t\thk2[2] = 0x8D4B0000u;                             /* lw t3,0(t2) */
\t\t\t\thk2[3] = 0x316B001Fu;                             /* andi t3,0x1F */
\t\t\t\thk2[4] = 0x000B6100u;                             /* sll t4,t3,4 */
\t\t\t\thk2[5] = 0x018A6021u;                             /* addu t4,t4,t2 */
\t\t\t\thk2[6] = 0xAD840010u;                             /* sw a0,0x10(t4) */
\t\t\t\thk2[7] = 0xAD870014u;                             /* sw a3,0x14(t4) */
\t\t\t\thk2[8] = 0xAD880018u;                             /* sw t0,0x18(t4) */
\t\t\t\thk2[9] = 0xAD89001Cu;                             /* sw t1,0x1C(t4) */
\t\t\t\thk2[10] = 0x256B0001u;                            /* addiu t3,t3,1 */
\t\t\t\thk2[11] = 0x316B001Fu;                            /* andi t3,0x1F */
\t\t\t\thk2[12] = 0xAD4B0000u;                            /* sw t3,0(t2) */
\t\t\t\thk2[13] = 0x03E00008u;                            /* jr ra */
\t\t\t\thk2[14] = 0x00000000u;
\t\t\t\t*(volatile unsigned int *)(scr2) = 0;
\t\t\t\t*(volatile unsigned int *)sret = 0x08000000u | (((unsigned int)hk2 >> 2) & 0x03FFFFFFu);
\t\t\t\tlg_hex("sprintf_hook=", (unsigned int)hk2);
\t\t\t}
'''
src = src[:idx] + hook + src[idx:]
io.open(BASE + r'\main_v141.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v141 written ok')
