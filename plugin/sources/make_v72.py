# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v71.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 71);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 72);')
src = src.replace('=== P2CN patch v71 (dry run: block only) ===',
                  '=== P2CN patch v72 (single site) ===')
old = ('\t\t\t/* v71 dry run: do NOT patch call sites */\n'
       '\t\t\tlg_s("dry run: block only");\n'
       '\t\t\tinstalled = 1;')
new = ('\t\t\t/* v72: patch only the first call site */\n'
       '\t\t\t{\n'
       '\t\t\t\tunsigned int *slots = (unsigned int *)(block + QFONT_TABLE_OFF);\n'
       '\t\t\t\tunsigned int site = base + qfont_slots[0] - 8u;\n'
       '\t\t\t\tunsigned int *p = (unsigned int *)site;\n'
       '\t\t\t\t/* fill slots/rebase so the hook is consistent */\n'
       '\t\t\t\tint i;\n'
       '\t\t\t\tfor (i = 0; i < 13; i++) slots[i] = base + qfont_slots[i];\n'
       '\t\t\t\tfor (i = 0; i < QFONT_REBASE_COUNT; i++) {\n'
       '\t\t\t\t\tunsigned int off = qfont_rebase[2 * i];\n'
       '\t\t\t\t\tunsigned int tgt = qfont_rebase[2 * i + 1];\n'
       '\t\t\t\t\tunsigned int w = *(volatile unsigned int *)(block + off);\n'
       '\t\t\t\t\tunsigned int op = w >> 26;\n'
       '\t\t\t\t\tunsigned int nw;\n'
       '\t\t\t\t\tif (op == 3) nw = 0x0C000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);\n'
       '\t\t\t\t\telse if (op == 2) nw = 0x08000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);\n'
       '\t\t\t\t\telse continue;\n'
       '\t\t\t\t\t*(volatile unsigned int *)(block + off) = nw;\n'
       '\t\t\t\t}\n'
       '\t\t\t\tlg_hex("one_site_old=", *p);\n'
       '\t\t\t\t*p = 0x0C000000u | (((unsigned int)block >> 2) & 0x03FFFFFFu);\n'
       '\t\t\t\tlg_hex("one_site_new=", *p);\n'
       '\t\t\t\tsceKernelDcacheWritebackAll();\n'
       '\t\t\t\tsceKernelIcacheInvalidateAll();\n'
       '\t\t\t}\n'
       '\t\t\tinstalled = 1;')
assert old in src
src = src.replace(old, new)
io.open(BASE + r'\main_v72.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v72 written ok')
