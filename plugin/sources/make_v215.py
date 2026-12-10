# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v206.c', encoding='utf-8').read()
src = src.replace('1, 206', '1, 215').replace('v206 (sub fix: return bytes read)',
                                               'v215 (dump JP movie sectors to ms0)')
old = '''				if (d_fd >= 0) {
					int got;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) ret = got;'''
new = '''				if (d_fd >= 0) {
					int got;
					(void)want;
					sceIoLseek(d_fd, (SceOff)rel, 0);
					got = sceIoWrite(d_fd, outdata, ret > 0 ? ret : outlen);
					(void)got;'''
assert old in src
src = src.replace(old, new, 1)
src = src.replace('const char *pre = "ms0:/P2CN/movie/";', 'const char *pre = "ms0:/P2CN/jp/";')
src = src.replace('d_fd = sceIoOpen(path, 1, 0);', 'd_fd = sceIoOpen(path, 0x601, 0777);')
io.open(BASE + r'\main_v215.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v215 ok')
