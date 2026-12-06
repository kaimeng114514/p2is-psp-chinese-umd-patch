# -*- coding: utf-8 -*-
"""Generate main_v52.c: patch sceIoOpen stubs in EVERY module, not just the first."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v50.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 50);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 52);')
src = src.replace('=== P2CN patch v50 (instrumented trampoline) ===',
                  '=== P2CN patch v52 (patch every module) ===')

# do not stop after the first module
src = src.replace('\t\t\t\tif (installed) return 0;\n', '')
src = src.replace('\t\t\t\tif (imp->nidtable[i] != NID_sceIoOpen) continue;\n',
                  '\t\t\t\tif (imp->nidtable[i] != NID_sceIoOpen) continue;\n')
src = src.replace('\t\t\t\tinstalled = 1;\n\t\t\t\tlg_text("STUB PATCHED ", mod->modname, 32);\n\t\t\t\treturn 1;',
                  '\t\t\t\tif (!installed) { installed = 1; lg_text("FIRST PATCH ", mod->modname, 32); }\n'
                  '\t\t\t\tpatched_modules++;\n'
                  '\t\t\t\tlg_text("STUB PATCHED ", mod->modname, 32);')

src = src.replace('static int installed;', 'static int installed;\nstatic int patched_modules;')

# the sweep should visit every module
src = src.replace('\t\t\tfor (k = 0; k < count && k < 128 && !installed; k++)',
                  '\t\t\tfor (k = 0; k < count && k < 128; k++)')

# the start handler should keep patching later modules too
src = src.replace('\tif (!installed) patch_module(mod);', '\tpatch_module(mod);')

src = src.replace('\tlg_hex("installed=", (unsigned int)installed);',
                  '\tlg_hex("installed=", (unsigned int)installed);\n\tlg_hex("patched_modules=", (unsigned int)patched_modules);')

open(os.path.join(base, 'main_v52.c'), 'w', encoding='utf-8').write(src)
print('written main_v52.c')
