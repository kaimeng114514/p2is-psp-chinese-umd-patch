# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v82.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 82);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 84);')
src = src.replace('=== P2CN patch v82 (menu translations) ===',
                  '=== P2CN patch v84 (CN codetable) ===')
src = src.replace('#include "menu_patch.h"', '#include "menu_patch.h"\n#include "cn_table.h"')

helper = '''
/* the CN patch replaces the codetable (text code -> glyph id) */
#define CODETABLE_VMA 0x0041CD20u
static void apply_cn_table(unsigned int base)
{
	volatile unsigned short *dst = (volatile unsigned short *)(base + CODETABLE_VMA);
	int i;
	for (i = 0; i < CN_TABLE_SIZE / 2; i++) dst[i] = cn_table[i];
	lg_hex("cntable=", (unsigned int)dst);
	lg_hex("cntable_old0=", (unsigned int)cn_table[0]);
}
'''
anchor = 'static int apply_menu_patches(unsigned int base)'
src = src.replace(anchor, helper + '\n' + anchor, 1)
old = '\t\tif (base) {\n\t\t\tlg_hex("menu=", (unsigned int)apply_menu_patches(base));\n\t\t\tinstalled = 1;\n\t\t}'
new = ('\t\tif (base) {\n'
       '\t\t\tapply_cn_table(base);\n'
       '\t\t\tlg_hex("menu=", (unsigned int)apply_menu_patches(base));\n'
       '\t\t\tinstalled = 1;\n'
       '\t\t}')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v84.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v84 written ok')
