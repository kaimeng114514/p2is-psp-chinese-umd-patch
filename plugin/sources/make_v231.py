# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v230.c', encoding='utf-8').read()
src = src.replace('1, 230', '1, 231').replace('v230 (sceMpeg API trampoline logger)',
                                               'v231 (hook sceMpeg on its module start)')
old = '''	if (mod && k_streq(mod->modname, "pspsys") && !installed) {'''
new = '''	if (mod && k_streq(mod->modname, "sceMpeg")) {
		lg_s("sceMpeg module start");
		install_mp_hooks();
		return 0;
	}
	if (mod && k_streq(mod->modname, "pspsys") && !installed) {'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v231.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v231 ok')
