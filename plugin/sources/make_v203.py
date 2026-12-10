# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v202.c', encoding='utf-8').read()
src = src.replace('1, 202', '1, 203').replace('v202 (substitution diagnostics)',
                                               'v203 (sub diagnostics + dcache flush)')
src = src.replace('static volatile unsigned int d_sub_n;',
                  'static volatile unsigned int d_sub_n;\nstatic volatile unsigned int d_match_n;')
src = src.replace('''			if (off >= s && off < e) {''',
                  '''			if (off >= s && off < e) {
				d_match_n++;''')
src = src.replace('''					if (got > 0) ret = got;''',
                  '''					if (got > 0) ret = got;
					sceKernelDcacheWritebackAll();''')
src = src.replace('''	lg_hex("u_sub=", (unsigned int)d_sub);''',
                  '''	lg_hex("u_sub=", (unsigned int)d_sub);
	lg_hex("u_match=", (unsigned int)&d_match_n);''')
io.open(BASE + r'\main_v203.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v203 ok')
