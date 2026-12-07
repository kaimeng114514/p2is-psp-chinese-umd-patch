# -*- coding: utf-8 -*-
"""Generate main_v57.c: v55 + embedded CN table + table locator scan."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v55.c'), encoding='utf-8').read()

src = src.replace('#include "trampoline.h"',
                  '#include "trampoline.h"\n#include "cn_table.h"', 1)
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 55);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 57);')
src = src.replace('=== P2CN patch v55 (layout fixed) ===',
                  '=== P2CN patch v56 (table locator) ===')

scan = (
    "\t/* locate the in-memory character table using the reference pattern */\n"
    "\t{\n"
    "\t\tunsigned int a;\n"
    "\t\tint hits = 0;\n"
    "\t\tunsigned int pat0 = ((const unsigned int *)cn_table)[0];\n"
    "\t\tunsigned int pat1 = ((const unsigned int *)cn_table)[1];\n"
    "\t\tlg_hex(\"cn_table_size=\", (unsigned int)CN_TABLE_SIZE);\n"
    "\t\tlg_hex(\"pat0=\", pat0);\n"
    "\t\tlg_hex(\"pat1=\", pat1);\n"
    "\t\tfor (a = 0x08804000u; a < 0x08EA0000u - 8u && hits < 8; a += 2) {\n"
    "\t\t\tunsigned int w0 = *(volatile unsigned int *)a;\n"
    "\t\t\tunsigned int w1 = *(volatile unsigned int *)(a + 4);\n"
    "\t\t\tif (w0 == pat0 && w1 == pat1) {\n"
    "\t\t\t\tlg_hex(\"TABLE HIT \", a);\n"
    "\t\t\t\thits++;\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t\tlg_hex(\"table_hits=\", (unsigned int)hits);\n"
    "\t}\n"
    "\n"
)
src = src.replace("\tprev_handler = sctrlHENSetStartModuleHandler(on_module_start);",
                  scan + "\tprev_handler = sctrlHENSetStartModuleHandler(on_module_start);", 1)

open(os.path.join(base, 'main_v57.c'), 'w', encoding='utf-8').write(src)
print('v56 regenerated OK')
