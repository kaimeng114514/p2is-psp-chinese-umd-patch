# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 260').replace('v226 (keep driver ret; gallery fix)',
                                               'v260 (range WB+invalidate after write)')
extra = r'''
extern void sceKernelDcacheWritebackInvalidateRange(const void *p, unsigned int size);
'''
src = src.replace('static int cn_umd_devctl(', extra + 'static int cn_umd_devctl(', 1)
src = src.replace('''	int ret;
	unsigned int n;''','''	int ret;
	unsigned int n;
	int did_sub = 0;
	unsigned int sub_len = 0;''', 1)
old = '''					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) { did_sub = 1; sub_len = (unsigned int)got; }'''
assert old in src
src = src.replace(old, new, 1)
old2 = '''	return ret;
}

static int hook_umd_driver(void)'''
new2 = '''	if (did_sub) sceKernelDcacheWritebackInvalidateRange(outdata, sub_len);
	return ret;
}

static int hook_umd_driver(void)'''
assert old2 in src
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v260.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v260 ok')
