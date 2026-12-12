# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v251.c', encoding='utf-8').read()
src = src.replace('1, 251', '1, 252').replace('v251 (thread id logging, 1500 reads)',
                                               'v252 (log devname/arg per movie read)')
old = '''					lg_hex("td_th=", (unsigned int)sceKernelGetThreadId());'''
new = '''					lg_hex("td_th=", (unsigned int)sceKernelGetThreadId());
					lg_hex("td_arg=", (unsigned int)arg);
					{
						const char *dn = devname;
						unsigned int c0 = 0, c1 = 0, c2 = 0, c3 = 0;
						if (dn) {
							c0 = (unsigned char)dn[0];
							c1 = (unsigned char)dn[1];
							c2 = (unsigned char)dn[2];
							c3 = (unsigned char)dn[3];
						}
						lg_hex("td_dn=", c0 | (c1 << 8) | (c2 << 16) | (c3 << 24));
					}'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v252.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v252 ok')
