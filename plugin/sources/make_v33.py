# -*- coding: utf-8 -*-
"""Generate main_v33.c: same logic as v32 but with quiet, high-budget logging."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v32.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 32);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 33);')
src = src.replace('=== P2CN patch v32 (wait for game module) ===',
                  '=== P2CN patch v33 ===')
src = src.replace('static int log_budget = 6000;', 'static int log_budget = 20000;')

old = (
    "\thooked_modules++;\n"
    "\tif (logged_modules < 70) { logged_modules++; lg_text(\"MODULE \", mod->modname, 40); }\n"
    "\tlg_hex(\"  stub_top=\", (unsigned int)mod->stub_top);\n"
    "\tlg_hex(\"  stub_size=\", (unsigned int)mod->stub_size);\n"
    "\tif (!mod->stub_top || !mod->stub_size) return 0;"
)
new = (
    "\thooked_modules++;\n"
    "\tif (!mod->stub_top || !mod->stub_size) return 0;"
)
assert old in src, 'module log block not found'
src = src.replace(old, new)

# log only real patches, with the module name
old_patch = (
    "\t\t\t\t\tint nr = sceKernelQuerySystemCall((void *)hook_open);\n"
    "\t\t\t\t\tlg_hex(\"stub=\", stub);\n"
    "\t\t\t\t\tlg_hex(\"  syscall=\", (unsigned int)nr);\n"
    "\t\t\t\t\tif (nr >= 0) patch_stub(stub, nr);"
)
new_patch = (
    "\t\t\t\t\tint nr = sceKernelQuerySystemCall((void *)hook_open);\n"
    "\t\t\t\t\tif (nr >= 0) {\n"
    "\t\t\t\t\t\tlg_text(\"PATCH \", mod->modname, 32);\n"
    "\t\t\t\t\t\tlg_hex(\"  stub=\", stub);\n"
    "\t\t\t\t\t\tlg_hex(\"  syscall=\", (unsigned int)nr);\n"
    "\t\t\t\t\t\tpatch_stub(stub, nr);\n"
    "\t\t\t\t\t}"
)
assert old_patch in src, 'patch block not found'
src = src.replace(old_patch, new_patch)

open(os.path.join(base, 'main_v33.c'), 'w', encoding='utf-8').write(src)
print('written main_v33.c')
