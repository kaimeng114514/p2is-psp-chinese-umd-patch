# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v175.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 175);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 176);')
src = src.replace('=== P2CN patch v175 (kernel sceIoOpen hook) ===',
                  '=== P2CN patch v176 (kernel hook installed at pspsys start) ===')
# remove install call from module_start
old_ms = '''	lg_s("handler set");
	lg_hex("kopenres=", (unsigned int)install_kopen_hook());'''
new_ms = '''	lg_s("handler set");'''
assert old_ms in src
src = src.replace(old_ms, new_ms, 1)
# add install call inside on_module_start after base is known
old_h = '''		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
new_h = '''		if (base && !kopen_done) {
			lg_hex("kopenres=", (unsigned int)install_kopen_hook());
			kopen_done = 1;
		}
		if (base) {
			lg_hex("port=", (unsigned int)port_cn_runtime(base));'''
assert old_h in src
src = src.replace(old_h, new_h, 1)
# declare kopen_done
src = src.replace('static int install_kopen_hook(void)',
                  'static int kopen_done = 0;\nstatic int install_kopen_hook(void)', 1)
io.open(BASE + r'\main_v176.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v176 written ok')
