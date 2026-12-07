# -*- coding: utf-8 -*-
"""Generate main_v60.c: v59 + direct offset patch (text_addr + 0x391CD4),
verified by the jr ra / syscall signature, because the generic import-stub
walk patched a wrong location on 6.60/6.61."""
import io

BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v59.c', encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 59);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 60);')
src = src.replace('=== P2CN patch v59 (poll autopatch) ===',
                  '=== P2CN patch v60 (offset autopatch) ===')

func = (
    'static int patch_by_offset(SceModule2 *mod)\n'
    '{\n'
    '\tunsigned int target;\n'
    '\tunsigned int *stub, *orig;\n'
    '\tunsigned int tramp;\n'
    '\tif (!mod || !mod->text_addr) return 0;\n'
    '\ttarget = mod->text_addr + 0x391CD4u;\n'
    '\tstub = (unsigned int *)target;\n'
    '\torig = (unsigned int *)(block + OFF_STUB);\n'
    '\ttramp = (unsigned int)block;\n'
    '\tif (stub[0] != 0x03E00008u) return 0;\n'
    '\tif ((stub[1] & 0x3Fu) != 0x0Cu) return 0;\n'
    '\torig[0] = stub[0];\n'
    '\torig[1] = stub[1];\n'
    '\tpatch_addr(block, TRAMP_OFF_PATH_HI, TRAMP_OFF_PATH_LO, (unsigned int)(block + OFF_PATH), 0x3C080000u, 0x35080000u);\n'
    '\tpatch_addr(block, TRAMP_OFF_STUB_HI, TRAMP_OFF_STUB_LO, (unsigned int)orig, 0x3C190000u, 0x37390000u);\n'
    '\tpatch_addr(block, TRAMP_OFF_CALLS_HI, TRAMP_OFF_CALLS_LO, (unsigned int)(block + OFF_CALLS), 0x3C0C0000u, 0x358C0000u);\n'
    '\tpatch_addr(block, TRAMP_OFF_LPATH_HI, TRAMP_OFF_LPATH_LO, (unsigned int)(block + OFF_LPATH), 0x3C0E0000u, 0x35CE0000u);\n'
    '\tpatch_addr(block, TRAMP_OFF_REDIR_HI, TRAMP_OFF_REDIR_LO, (unsigned int)(block + OFF_REDIR), 0x3C180000u, 0x37180000u);\n'
    '\tstub[0] = 0x08000000u | ((tramp >> 2) & 0x03FFFFFFu);\n'
    '\tstub[1] = 0;\n'
    '\tsceKernelDcacheWritebackAll();\n'
    '\tsceKernelIcacheInvalidateAll();\n'
    '\tpatched_modules++;\n'
    '\tlg_hex("offset patch at ", target);\n'
    '\treturn 1;\n'
    '}\n\n')

src = src.replace('static int patch_thread(SceSize args, void *argp)', func + 'static int patch_thread(SceSize args, void *argp)')

src = src.replace(
    '\t\t\tpatch_module(m);\n'
    '\t\t\tif (patched_modules != before) lg_hex("poll patch iter=", (unsigned int)i);',
    '\t\t\tpatch_module(m);\n'
    '\t\t\tpatch_by_offset(m);\n'
    '\t\t\tif (patched_modules != before) lg_hex("poll patch iter=", (unsigned int)i);')

src = src.replace(
    '\tif (mod && k_streq(mod->modname, "pspsys")) patch_module(mod);',
    '\tif (mod && k_streq(mod->modname, "pspsys")) { patch_module(mod); patch_by_offset(mod); }')

io.open(BASE + r'\main_v60.c', 'w', encoding='utf-8', newline='\n').write(src)
print('wrote main_v60.c len', len(src), 'offset fn:', 'patch_by_offset' in src)
