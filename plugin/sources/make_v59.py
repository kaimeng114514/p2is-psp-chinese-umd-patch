# -*- coding: utf-8 -*-
"""Generate main_v59.c: v58 + polling thread that patches pspsys's sceIoOpen
stub after module load (the load-time handler write gets overwritten by the
module loader), and only patch pspsys (single shared orig copy)."""
import io

BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v58.c', encoding='utf-8').read()

# version bump
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 58);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 59);')
src = src.replace('=== P2CN patch v58 (boot autopatch) ===',
                  '=== P2CN patch v59 (poll autopatch) ===')

# skip already-patched stubs (avoid saving our own j as orig)
needle = '\t\t\t\tstub = (unsigned int *)imp->stubtable + 2 * i;\n\t\t\t\torig = (unsigned int *)(block + OFF_STUB);\n\t\t\t\ttramp = (unsigned int)block;\n'
assert needle in src
src = src.replace(needle, needle +
    '\t\t\t\tif (stub[0] == (0x08000000u | ((tramp >> 2) & 0x03FFFFFFu)) && stub[1] == 0)\n'
    '\t\t\t\t\tcontinue;\n')

# only patch pspsys: handler
src = src.replace(
    'static int on_module_start(SceModule2 *mod)\n{\n\tpatch_module(mod);\n\treturn prev_handler ? prev_handler(mod) : 0;\n}',
    'static int on_module_start(SceModule2 *mod)\n{\n'
    '\tif (mod && k_streq(mod->modname, "pspsys")) patch_module(mod);\n'
    '\treturn prev_handler ? prev_handler(mod) : 0;\n}')

# only patch pspsys: startup loop
src = src.replace(
    '\t\t\tfor (k = 0; k < count && k < 128; k++)\n'
    '\t\t\t\tpatch_module((SceModule2 *)sceKernelFindModuleByUID(ids[k]));',
    '\t\t\tfor (k = 0; k < count && k < 128; k++) {\n'
    '\t\t\t\tSceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[k]);\n'
    '\t\t\t\tif (m && k_streq(m->modname, "pspsys")) patch_module(m);\n'
    '\t\t\t}')

# polling thread + creation
thread_fn = (
    'static int patch_thread(SceSize args, void *argp)\n'
    '{\n'
    '\tint i;\n'
    '\t(void)args; (void)argp;\n'
    '\tfor (i = 0; i < 2000; i++) {\n'
    '\t\tSceModule2 *m = (SceModule2 *)sceKernelFindModuleByName("pspsys");\n'
    '\t\tif (m && m->stub_top && m->stub_size && m->text_addr) {\n'
    '\t\t\tint before = patched_modules;\n'
    '\t\t\tpatch_module(m);\n'
    '\t\t\tif (patched_modules != before) lg_hex("poll patch iter=", (unsigned int)i);\n'
    '\t\t}\n'
    '\t\tsceKernelDelayThread(5000);\n'
    '\t}\n'
    '\tlg_hex("poll done patched=", (unsigned int)patched_modules);\n'
    '\treturn 0;\n'
    '}\n\n')

src = src.replace('int module_start(SceSize args, void *argp)', thread_fn + 'int module_start(SceSize args, void *argp)')

src = src.replace(
    '\tlg_hex("installed=", (unsigned int)installed);',
    '\t{\n'
    '\t\tSceUID thid = sceKernelCreateThread("p2cn_patch", patch_thread, 0x20, 0x1000, 0, 0);\n'
    '\t\tlg_hex("thread=", (unsigned int)thid);\n'
    '\t\tif (thid >= 0) sceKernelStartThread(thid, 0, 0);\n'
    '\t}\n'
    '\tlg_hex("installed=", (unsigned int)installed);')

io.open(BASE + r'\main_v59.c', 'w', encoding='utf-8', newline='\n').write(src)
print('wrote main_v59.c len', len(src))
print('has thread:', 'patch_thread' in src, 'poll:', 'findModuleByName' in src)
