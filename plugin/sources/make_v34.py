# -*- coding: utf-8 -*-
"""Generate main_v34.c: dump the original stub words before patching."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v33.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 33);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 34);')
src = src.replace('=== P2CN patch v33 ===', '=== P2CN patch v34 ===')

old = (
    "\t\t\t\t\t\tlg_text(\"PATCH \", mod->modname, 32);\n"
    "\t\t\t\t\t\tlg_hex(\"  stub=\", stub);\n"
    "\t\t\t\t\t\tlg_hex(\"  syscall=\", (unsigned int)nr);\n"
    "\t\t\t\t\t\tpatch_stub(stub, nr);"
)
new = (
    "\t\t\t\t\t\tlg_text(\"PATCH \", mod->modname, 32);\n"
    "\t\t\t\t\t\tlg_hex(\"  stub=\", stub);\n"
    "\t\t\t\t\t\tlg_hex(\"  syscall=\", (unsigned int)nr);\n"
    "\t\t\t\t\t\tlg_hex(\"  orig0=\", ((volatile unsigned int *)stub)[0]);\n"
    "\t\t\t\t\t\tlg_hex(\"  orig1=\", ((volatile unsigned int *)stub)[1]);\n"
    "\t\t\t\t\t\tpatch_stub(stub, nr);\n"
    "\t\t\t\t\t\tlg_hex(\"  new0=\", ((volatile unsigned int *)stub)[0]);\n"
    "\t\t\t\t\t\tlg_hex(\"  new1=\", ((volatile unsigned int *)stub)[1]);"
)
assert old in src, 'patch block not found'
src = src.replace(old, new)

open(os.path.join(base, 'main_v34.c'), 'w', encoding='utf-8').write(src)
print('written main_v34.c')
