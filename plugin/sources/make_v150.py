# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v149.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 149);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 150);')
src = src.replace('=== P2CN patch v149 (+ 0x416480 text table) ===',
                  '=== P2CN patch v150 (rewrite box text at renderer entry) ===')

anchor = '\t\t\tsceKernelDcacheWritebackAll();'
idx = src.index(anchor)
hook = '''\t\t\t/* rewrite the two name-confirm strings to Chinese at text-renderer entry */
\t\t\t{
\t\t\t\tunsigned int orig2 = base + 0x20630u;
\t\t\t\tunsigned int cn1 = base + 0x654464u;
\t\t\t\tunsigned int cn2 = base + 0x6544E4u;
\t\t\t\tvolatile unsigned int *hh = (volatile unsigned int *)((unsigned int)img + 0xEC00u);
\t\t\t\thh[0]  = 0x3C080000u | ((cn1 >> 16) & 0xFFFFu);
\t\t\t\thh[1]  = 0x35080000u | (cn1 & 0xFFFFu);
\t\t\t\thh[2]  = 0x14880006u;                  /* bne a0,t0,back */
\t\t\t\thh[3]  = 0x00000000u;
\t\t\t\thh[4]  = 0x3C0903FFu;                  /* lui t1,0x03FF */
\t\t\t\thh[5]  = 0x3529A50Bu;                  /* ori t1,0xA50B  -> 0x03FFA50B */
\t\t\t\thh[6]  = 0xAC890000u;                  /* sw t1,0(a0) */
\t\t\t\thh[7]  = 0x08000000u | (((orig2 + 36u) >> 2) & 0x03FFFFFFu);
\t\t\t\thh[8]  = 0x00000000u;
\t\t\t\t/* back: check cn2 */
\t\t\t\thh[9]  = 0x3C080000u | ((cn2 >> 16) & 0xFFFFu);
\t\t\t\thh[10] = 0x35080000u | (cn2 & 0xFFFFu);
\t\t\t\thh[11] = 0x14880006u;                  /* bne a0,t0,back2 */
\t\t\t\thh[12] = 0x00000000u;
\t\t\t\thh[13] = 0x3C0903FFu;
\t\t\t\thh[14] = 0x3529DB0Eu;                  /* ori t1,0xDB0E -> 0x03FFDB0E */
\t\t\t\thh[15] = 0xAC890000u;
\t\t\t\thh[16] = 0x08000000u | (((orig2 + 72u) >> 2) & 0x03FFFFFFu);
\t\t\t\thh[17] = 0x00000000u;
\t\t\t\t/* back2: original first instruction + return to orig+4 */
\t\t\t\thh[18] = *(volatile unsigned int *)orig2;
\t\t\t\thh[19] = 0x08000000u | (((orig2 + 4u) >> 2) & 0x03FFFFFFu);
\t\t\t\thh[20] = 0x00000000u;
\t\t\t\t*(volatile unsigned int *)orig2 = 0x08000000u | (((unsigned int)hh >> 2) & 0x03FFFFFFu);
\t\t\t\tlg_hex("txtfix=", (unsigned int)hh);
\t\t\t}
'''
src = src[:idx] + hook + src[idx:]
io.open(BASE + r'\main_v150.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v150 written ok')
