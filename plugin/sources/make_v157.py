# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v149.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 149);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 157);')
src = src.replace('=== P2CN patch v149 (+ 0x416480 text table) ===',
                  '=== P2CN patch v157 (real rodata yes/no -> CN) ===')

anchor = '\t\t\tsceKernelDcacheWritebackAll();'
idx = src.index(anchor)
hook = '''\t\t\t/* rewrite the real .rodata yes/no strings: 0x3F9EBC / 0x3F9EC4 */
\t\t\t{
\t\t\t\tvolatile unsigned char *s1p = (volatile unsigned char *)(base + 0x3F9EBCu);
\t\t\t\tvolatile unsigned char *s2p = (volatile unsigned char *)(base + 0x3F9EC4u);
\t\t\t\tlg_hex("no_before=", *(volatile unsigned int *)(base + 0x3F9EBCu));
\t\t\t\tlg_hex("yes_before=", *(volatile unsigned int *)(base + 0x3F9EC4u));
\t\t\t\t/* いいえ (8 bytes) -> 否 + FF03 + FFFF */
\t\t\t\ts1p[0] = 0x0E; s1p[1] = 0xDB; s1p[2] = 0xFF; s1p[3] = 0x03;
\t\t\t\ts1p[4] = 0xFF; s1p[5] = 0xFF;
\t\t\t\t/* はい (6 bytes) -> 是 + FF03 + FFFF */
\t\t\t\ts2p[0] = 0x0B; s2p[1] = 0xA5; s2p[2] = 0xFF; s2p[3] = 0x03;
\t\t\t\ts2p[4] = 0xFF; s2p[5] = 0xFF;
\t\t\t\tlg_hex("no_after=", *(volatile unsigned int *)(base + 0x3F9EBCu));
\t\t\t\tlg_hex("yes_after=", *(volatile unsigned int *)(base + 0x3F9EC4u));
\t\t\t}
'''
src = src[:idx] + hook + src[idx:]
io.open(BASE + r'\main_v157.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v157 written ok')
