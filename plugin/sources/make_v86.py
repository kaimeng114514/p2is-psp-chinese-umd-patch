# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v85.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 85);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 86);')
src = src.replace('=== P2CN patch v85 (p2linda port) ===',
                  '=== P2CN patch v86 (p2linda + rodata) ===')
src = src.replace('#include "p2linda_blob.h"', '#include "p2linda_blob.h"\n#include "cn_rodata_blob.h"')

helper = '''
static void copy_cn_rodata(unsigned int base)
{
	unsigned char *dst = (unsigned char *)(base + CNROD_VMA);
	int i;
	for (i = 0; i < CNROD_SIZE; i++) dst[i] = cnrod_blob[i];
	lg_hex("cnrod=", (unsigned int)dst);
}
'''
anchor = 'static int install_p2linda(unsigned int base)'
src = src.replace(anchor, helper + '\n' + anchor, 1)
old = '\t\t\tlg_hex("p2linda=", (unsigned int)install_p2linda(base));'
new = ('\t\t\tcopy_cn_rodata(base);\n'
       '\t\t\tlg_hex("p2linda=", (unsigned int)install_p2linda(base));')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v86.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v86 written ok')
