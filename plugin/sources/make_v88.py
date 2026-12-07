# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v86.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 86);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 88);')
src = src.replace('=== P2CN patch v86 (p2linda + rodata) ===',
                  '=== P2CN patch v88 (rodata + codetable + p2linda) ===')
src = src.replace('#include "cn_rodata_blob.h"', '#include "cn_rodata_blob.h"\n#include "cn_table.h"')

helper = '''
#define CODETABLE_VMA 0x0041CD20u
static void apply_cn_table(unsigned int base)
{
	volatile unsigned short *dst = (volatile unsigned short *)(base + CODETABLE_VMA);
	int i;
	for (i = 0; i < CN_TABLE_SIZE / 2; i++) dst[i] = cn_table[i];
	lg_hex("cntable=", (unsigned int)dst);
}
'''
anchor = 'static void copy_cn_rodata(unsigned int base)'
src = src.replace(anchor, helper + '\n' + anchor, 1)
old = '\t\t\tcopy_cn_rodata(base);'
new = ('\t\t\tapply_cn_table(base);\n'
       '\t\t\tcopy_cn_rodata(base);')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v88.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v88 written ok')
