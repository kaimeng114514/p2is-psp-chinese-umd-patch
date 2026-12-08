# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v151.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 151);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 152);')
src = src.replace('=== P2CN patch v151 (content-checked box rewrite) ===',
                  '=== P2CN patch v152 (+ draw page recorder) ===')

anchor = '\t\t\tsceKernelDcacheWritebackAll();'
idx = src.index(anchor)
hook = '''\t\t\t/* record draw page values at 0x8F6C */
\t\t\t{
\t\t\t\tunsigned int hookv = (unsigned int)img + 0x3BC0u;   /* .qfont hook entry */
\t\t\t\tunsigned int scr4 = (unsigned int)img + 0xFD00u;
\t\t\t\tvolatile unsigned int *hr = (volatile unsigned int *)((unsigned int)img + 0xEE00u);
\t\t\t\thr[0] = 0x8C880000u;                              /* lw t0,0(a0) page */
\t\t\t\thr[1] = 0x8C890004u;                              /* lw t1,4(a0) index */
\t\t\t\thr[2] = 0x3C0A0000u | ((scr4 >> 16) & 0xFFFFu);   /* lui t2 */
\t\t\t\thr[3] = 0x354A0000u | (scr4 & 0xFFFFu);           /* ori t2 */
\t\t\t\thr[4] = 0x8D4B0000u;                              /* lw t3,0(t2) */
\t\t\t\thr[5] = 0x316B003Fu;                              /* andi t3,0x3F */
\t\t\t\thr[6] = 0x000B6100u;                              /* sll t4,t3,4 */
\t\t\t\thr[7] = 0x018A6021u;                              /* addu t4,t4,t2 */
\t\t\t\thr[8] = 0xAD880010u;                              /* sw t0,0x10(t4) */
\t\t\t\thr[9] = 0xAD890014u;                              /* sw t1,0x14(t4) */
\t\t\t\thr[10] = 0x256B0001u;                             /* addiu t3,1 */
\t\t\t\thr[11] = 0x316B003Fu;                             /* andi t3,0x3F */
\t\t\t\thr[12] = 0xAD4B0000u;                             /* sw t3,0(t2) */
\t\t\t\thr[13] = 0x3C0F0000u | ((hookv >> 16) & 0xFFFFu); /* lui t7,hi(hook) */
\t\t\t\thr[14] = 0x35EF0000u | (hookv & 0xFFFFu);         /* ori t7 */
\t\t\t\thr[15] = 0x01E00008u;                             /* jr t7 */
\t\t\t\thr[16] = 0x00000000u;
\t\t\t\t*(volatile unsigned int *)(scr4) = 0;
\t\t\t\t*(volatile unsigned int *)(base + 0x8F6Cu) =
\t\t\t\t\t0x08000000u | (((unsigned int)hr >> 2) & 0x03FFFFFFu);
\t\t\t\tlg_hex("pagerec=", (unsigned int)hr);
\t\t\t}
'''
src = src[:idx] + hook + src[idx:]
io.open(BASE + r'\main_v152.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v152 written ok')
