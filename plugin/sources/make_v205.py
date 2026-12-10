# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v204.c', encoding='utf-8').read()
src = src.replace('1, 204', '1, 205').replace('v204 (sub diagnostics, flush after record)',
                                               'v205 (sub fix: ret>=0, keep return value)')
src = src.replace('''	if (ret > 0 && indata && outdata && outlen > 0 &&''',
                  '''	if (ret >= 0 && indata && outdata && outlen > 0 &&''')
src = src.replace('''					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) ret = got;''',
                  '''					got = sceIoRead(d_fd, outdata, (int)want);
					(void)got;''')
io.open(BASE + r'\main_v205.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v205 ok')
