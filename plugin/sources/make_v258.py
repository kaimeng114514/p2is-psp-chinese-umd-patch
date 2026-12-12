# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 258').replace('v226 (keep driver ret; gallery fix)',
                                               'v258 (dcache flush after substitution)')
# add did_sub flag
src = src.replace('''	int ret;
	unsigned int n;''','''	int ret;
	unsigned int n;
	int did_sub = 0;''', 1)
# set flag when we read ms0 data into outdata
old = '''					got = sceIoRead(d_fd, outdata, (int)want);'''
new = '''					got = sceIoRead(d_fd, outdata, (int)want);
					if (got > 0) did_sub = 1;'''
assert old in src
src = src.replace(old, new, 1)
# flush before return
old2 = '''	return ret;
}

static int hook_umd_driver(void)'''
new2 = '''	if (did_sub) sceKernelDcacheWritebackAll();
	return ret;
}

static int hook_umd_driver(void)'''
assert old2 in src, 'anchor2 not found'
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v258.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v258 ok')
