# -*- coding: utf-8 -*-
"""Generate main_v30.c from main_v29.c: log every module + stub sizes, no stub limit."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v29.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 29);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 30);')
src = src.replace('=== P2CN patch v29 (PRO import stub hook) ===',
                  '=== P2CN patch v30 (PRO import stub hook) ===')

old = (
    "\tif (!mod || !mod->stub_top || !mod->stub_size) return 0;\n"
    "\tbase = (unsigned char *)mod->stub_top;\n"
    "\n"
    "\thooked_modules++;\n"
    "\tlg_text(\"MODULE \", mod->modname, 40);\n"
    "\n"
    "\twhile (off + sizeof(SceLibStubTable) <= mod->stub_size && patched_stubs < 4) {"
)
new = (
    "\tif (!mod) return 0;\n"
    "\n"
    "\thooked_modules++;\n"
    "\tlg_text(\"MODULE \", mod->modname, 40);\n"
    "\tlg_hex(\"  stub_top=\", (unsigned int)mod->stub_top);\n"
    "\tlg_hex(\"  stub_size=\", (unsigned int)mod->stub_size);\n"
    "\tif (!mod->stub_top || !mod->stub_size) return 0;\n"
    "\tbase = (unsigned char *)mod->stub_top;\n"
    "\n"
    "\twhile (off + sizeof(SceLibStubTable) <= mod->stub_size) {"
)
assert old in src, 'hook_module body not found'
src = src.replace(old, new)

open(os.path.join(base, 'main_v30.c'), 'w', encoding='utf-8').write(src)
print('written main_v30.c')
