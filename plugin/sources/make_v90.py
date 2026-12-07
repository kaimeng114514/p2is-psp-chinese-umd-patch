# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v70.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 70);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 90);')
src = src.replace('=== P2CN patch v70 (qfont port) ===',
                  '=== P2CN patch v90 (all mechanisms) ===')
src = src.replace('#include "qfont_blob.h"',
                  '#include "qfont_blob.h"\n#include "p2linda_blob.h"\n#include "cn_rodata_blob.h"\n#include "cn_table.h"')

extra = '''
static unsigned char *block2;

#define PATCH_VMA 0x000D4DF8u
#define CODETABLE_VMA 0x0041CD20u

static void apply_cn_table(unsigned int base)
{
	volatile unsigned short *dst = (volatile unsigned short *)(base + CODETABLE_VMA);
	int i;
	for (i = 0; i < CN_TABLE_SIZE / 2; i++) dst[i] = cn_table[i];
}
static void copy_cn_rodata(unsigned int base)
{
	unsigned char *dst = (unsigned char *)(base + CNROD_VMA);
	int i;
	for (i = 0; i < CNROD_SIZE; i++) dst[i] = cnrod_blob[i];
}
static int install_p2linda(unsigned int base)
{
	unsigned int *p;
	int i;
	if (!block2) return 0;
	for (i = 0; i < PL_BLOB_SIZE; i++) block2[i] = pl_blob[i];
	for (i = 0; i < PL_JUMP_COUNT; i++) {
		unsigned int off = pl_jumps[i][0];
		unsigned int tgt = pl_jumps[i][1];
		p = (unsigned int *)(block2 + off);
		*p = 0x08000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);
	}
	p = (unsigned int *)(base + PATCH_VMA);
	*p = 0x08000000u | (((unsigned int)block2 >> 2) & 0x03FFFFFFu);
	return 1;
}
'''
anchor = 'static int install_qfont(unsigned int base)'
assert anchor in src
src = src.replace(anchor, extra + '\n' + anchor, 1)

old = '\t\t\tlg_hex("qfont=", (unsigned int)install_qfont(base));\n\t\t\tinstalled = 1;'
new = ('\t\t\tlg_hex("qfont=", (unsigned int)install_qfont(base));\n'
       '\t\t\tapply_cn_table(base);\n'
       '\t\t\tcopy_cn_rodata(base);\n'
       '\t\t\tlg_hex("p2linda=", (unsigned int)install_p2linda(base));\n'
       '\t\t\tinstalled = 1;')
assert old in src
src = src.replace(old, new, 1)

old2 = ('\t\t\tfor (i = 0; i < QFONT_BLOB_SIZE; i++) block[i] = qfont_blob[i];')
new2 = ('\t\t\tfor (i = 0; i < QFONT_BLOB_SIZE; i++) block[i] = qfont_blob[i];\n'
        '\t\t\t{\n'
        '\t\t\t\tSceUID u2 = sceKernelAllocPartitionMemory(2, "p2pl", 0, 0x4000, (void *)0x08EB0000);\n'
        '\t\t\t\tlg_hex("uid2=", (unsigned int)u2);\n'
        '\t\t\t\tif (u2 >= 0) {\n'
        '\t\t\t\t\tblock2 = (unsigned char *)sceKernelGetBlockHeadAddr(u2);\n'
        '\t\t\t\t\tlg_hex("block2=", (unsigned int)block2);\n'
        '\t\t\t\t}\n'
        '\t\t\t}')
assert old2 in src
src = src.replace(old2, new2, 1)
io.open(BASE + r'\main_v90.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v90 written ok')
