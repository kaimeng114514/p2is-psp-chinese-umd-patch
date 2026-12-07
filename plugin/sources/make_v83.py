# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v82.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 82);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 83);')
src = src.replace('=== P2CN patch v82 (menu translations) ===',
                  '=== P2CN patch v83 (datapack path) ===')

helper = '''
/* the EBOOT holds this standalone path for the config/UI data file */
#define DATAPACK_PATH_VMA 0x0040FA10u
static void patch_datapack_path(unsigned int base)
{
	char *p = (char *)(base + DATAPACK_PATH_VMA);
	const char *n = "ms0:/P2CN/datapack.bin";
	int i;
	for (i = 0; n[i]; i++) p[i] = n[i];
	p[i] = 0;
	lg_hex("datapack_str=", (unsigned int)p);
}
'''
anchor = 'static int apply_menu_patches(unsigned int base)'
assert anchor in src
src = src.replace(anchor, helper + '\n' + anchor, 1)

old = '\t\tif (base) {\n\t\t\tlg_hex("menu=", (unsigned int)apply_menu_patches(base));\n\t\t\tinstalled = 1;\n\t\t}'
new = ('\t\tif (base) {\n'
       '\t\t\tpatch_datapack_path(base);\n'
       '\t\t\tlg_hex("menu=", (unsigned int)apply_menu_patches(base));\n'
       '\t\t\tinstalled = 1;\n'
       '\t\t}')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v83.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v83 written ok')
