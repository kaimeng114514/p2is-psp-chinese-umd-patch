# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v138.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 138);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 139);')
src = src.replace('=== P2CN patch v138 (full 16KB rodata block) ===',
                  '=== P2CN patch v139 (text renderer recorder) ===')

anchor = '\t\t\tsceKernelDcacheWritebackAll();'
idx = src.index(anchor)
hook = '''\t\t\t/* text renderer recorder: entry at VMA 0x20630 */
\t\t\t{
\t\t\t\tunsigned int orig = base + 0x20630u;
\t\t\t\tunsigned int scr = (unsigned int)img + 0xF000u;
\t\t\t\tvolatile unsigned int *hk = (volatile unsigned int *)((unsigned int)img + 0xE600u);
\t\t\t\thk[0]  = 0x3C080000u | ((scr >> 16) & 0xFFFFu);
\t\t\t\thk[1]  = 0x35080000u | (scr & 0xFFFFu);
\t\t\t\thk[2]  = 0x8D090000u;
\t\t\t\thk[3]  = 0x3129003Fu;
\t\t\t\thk[4]  = 0x00095100u;                    /* sll t2,t1,4 */
\t\t\t\thk[5]  = 0x01485021u;                    /* addu t2,t2,t0 */
\t\t\t\thk[6]  = 0xAD440010u;                    /* sw a0,0x10(t2) */
\t\t\t\thk[7]  = 0xAD450014u;                    /* sw a1,0x14(t2) */
\t\t\t\thk[8]  = 0xAD460018u;                    /* sw a2,0x18(t2) */
\t\t\t\thk[9]  = 0xAD47001Cu;                    /* sw a3,0x1C(t2) */
\t\t\t\thk[10] = 0x8C8B0000u;                    /* lw t3,0(a0) */
\t\t\t\thk[11] = 0xAD4B0020u;                    /* sw t3,0x20(t2) */
\t\t\t\thk[12] = 0x25290001u;                    /* addiu t1,t1,1 */
\t\t\t\thk[13] = 0x3129003Fu;                    /* andi t1,0x3F */
\t\t\t\thk[14] = 0xAD090000u;                    /* sw t1,0(t0) */
\t\t\t\thk[15] = *(volatile unsigned int *)orig; /* original first insn */
\t\t\t\thk[16] = 0x08000000u | (((orig + 4u) >> 2) & 0x03FFFFFFu);
\t\t\t\thk[17] = 0x00000000u;
\t\t\t\t*(volatile unsigned int *)orig = 0x08000000u | (((unsigned int)hk >> 2) & 0x03FFFFFFu);
\t\t\t\t*(volatile unsigned int *)(scr) = 0;
\t\t\t\tlg_hex("txtrec=", (unsigned int)hk);
\t\t\t\tlg_hex("txtsrc=", orig);
\t\t\t}
'''
src = src[:idx] + hook + src[idx:]
io.open(BASE + r'\main_v139.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v139 written ok')
