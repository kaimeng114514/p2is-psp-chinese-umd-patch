# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v149.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 149);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 158);')
src = src.replace('=== P2CN patch v149 (+ 0x416480 text table) ===',
                  '=== P2CN patch v158 (yes/no: first code only, keep FFFF) ===')

anchor = '\t\t\tsceKernelDcacheWritebackAll();'
idx = src.index(anchor)
hook = '''\t\t\t/* conservative: replace first code only, keep FFFF terminators */
\t\t\t{
\t\t\t\tvolatile unsigned char *no8 = (volatile unsigned char *)(base + 0x3F9EBCu);
\t\t\t\tvolatile unsigned char *yes8 = (volatile unsigned char *)(base + 0x3F9EC4u);
\t\t\t\tlg_hex("c_no_before=", *(volatile unsigned int *)(base + 0x3F9EBCu));
\t\t\t\tlg_hex("c_yes_before=", *(volatile unsigned int *)(base + 0x3F9EC4u));
\t\t\t\t/* いいえ: 0122 0122 0126 FFFF -> 0EDB FFFF FFFF FFFF */
\t\t\t\tno8[0] = 0x0E; no8[1] = 0xDB; no8[2] = 0xFF; no8[3] = 0xFF;
\t\t\t\tno8[4] = 0xFF; no8[5] = 0xFF; no8[6] = 0xFF; no8[7] = 0xFF;
\t\t\t\t/* はい: 014D 0122 FFFF -> 0BA5 FFFF FFFF */
\t\t\t\tyes8[0] = 0x0B; yes8[1] = 0xA5; yes8[2] = 0xFF; yes8[3] = 0xFF;
\t\t\t\tyes8[4] = 0xFF; yes8[5] = 0xFF;
\t\t\t\tlg_hex("c_no_after=", *(volatile unsigned int *)(base + 0x3F9EBCu));
\t\t\t\tlg_hex("c_yes_after=", *(volatile unsigned int *)(base + 0x3F9EC4u));
\t\t\t}
'''
src = src[:idx] + hook + src[idx:]
io.open(BASE + r'\main_v158.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v158 written ok')
