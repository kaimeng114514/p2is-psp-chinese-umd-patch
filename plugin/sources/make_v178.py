# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v177.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 177);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 178);')
src = src.replace('=== P2CN patch v177 (kernel hook, fixed order) ===',
                  '=== P2CN patch v178 (probe own io stub) ===')
old = '''		if (base && !kopen_done) {
			lg_hex("kopenres=", (unsigned int)install_kopen_hook());
			kopen_done = 1;
		}'''
new = '''		if (base && !kopen_done) {
			unsigned int st = (unsigned int)&sceIoOpen;
			lg_hex("iostub=", st);
			lg_hex("iostub0=", *(volatile unsigned int *)st);
			lg_hex("iostub1=", *(volatile unsigned int *)(st + 4));
			lg_hex("iostub2=", *(volatile unsigned int *)(st + 8));
			lg_hex("iostub3=", *(volatile unsigned int *)(st + 12));
			kopen_done = 1;
		}'''
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v178.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v178 written ok')
