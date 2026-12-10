# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v202.c', encoding='utf-8').read()
src = src.replace('1, 202', '1, 204').replace('v202 (substitution diagnostics)',
                                               'v204 (sub diagnostics, flush after record)')
src = src.replace('static volatile unsigned int d_sub_n;',
                  'static volatile unsigned int d_sub_n;\nstatic volatile unsigned int d_match_n;')
src = src.replace('''			if (off >= s && off < e) {''',
                  '''			if (off >= s && off < e) {
				d_match_n++;''')
src = src.replace('''					d_sub[d_sub_n * 4 + 3] = 0;
					d_sub_n++;
				}
				break;''',
                  '''					d_sub[d_sub_n * 4 + 3] = 0;
					d_sub_n++;
				}
				sceKernelDcacheWritebackAll();
				break;''')
src = src.replace('''	lg_hex("u_sub=", (unsigned int)d_sub);''',
                  '''	lg_hex("u_sub=", (unsigned int)d_sub);
	lg_hex("u_match=", (unsigned int)&d_match_n);''')
io.open(BASE + r'\main_v204.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v204 ok')
