# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v138.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 138);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 142);')
src = src.replace('=== P2CN patch v138 (full 16KB rodata block) ===',
                  '=== P2CN patch v142 (force p2linda CN path) ===')

anchor = '\t\t\tsceKernelDcacheWritebackAll();'
idx = src.index(anchor)
hook = '''\t\t\t/* force .p2linda CN layout path at VMA 0xD4DF8 */
\t\t\t{
\t\t\t\tvolatile unsigned int *ps = (volatile unsigned int *)((unsigned int)img + 0xE700u);
\t\t\t\tunsigned int resume = base + 0xD4E2Cu;
\t\t\t\tps[0] = 0x24040603u;   /* li a0,0x603 */
\t\t\t\tps[1] = 0x2403000Bu;   /* li v1,11 */
\t\t\t\tps[2] = 0x08000000u | ((resume >> 2) & 0x03FFFFFFu);
\t\t\t\tps[3] = 0x00000000u;
\t\t\t\t*(volatile unsigned int *)(base + 0xD4DF8u) =
\t\t\t\t\t0x08000000u | (((unsigned int)ps >> 2) & 0x03FFFFFFu);
\t\t\t\tlg_hex("p2linda_stub=", (unsigned int)ps);
\t\t\t}
'''
src = src[:idx] + hook + src[idx:]
io.open(BASE + r'\main_v142.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v142 written ok')
