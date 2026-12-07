# -*- coding: utf-8 -*-
"""Generate main_v67.c: v66 + retry the pspsys stub patch on every module start
(the module-start handler fires before the loader finalizes the stub, so the
patch is overwritten; retrying on later module starts catches the final stub)."""
import io

BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v66.c', encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 66);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 67);')
src = src.replace('=== P2CN patch v66 (boot stub patch) ===',
                  '=== P2CN patch v67 (retry stub patch) ===')

anchor = 'static int k_streq(const char *a, const char *b)'
helper = (
    'static void lg_text(const char *k, const char *v, int maxlen)\n'
    '{\n'
    '\tchar b[80];\n'
    '\tint i, n = 0;\n'
    '\tif (!v) return;\n'
    '\twhile (k && k[n]) n++;\n'
    '\traw_write(k, n);\n'
    '\tfor (i = 0; i < maxlen - 1 && v[i]; i++) { char c = v[i]; b[i] = (c >= 32 && c < 127) ? c : \'.\'; }\n'
    '\tb[i] = 0;\n'
    '\traw_write(b, i);\n'
    '\traw_write("\\r\\n", 2);\n'
    '}\n')
assert anchor in src
src = src.replace(anchor, helper + anchor, 1)

src = src.replace('extern SceUID sceKernelAllocPartitionMemory',
                  'extern void *sceKernelFindModuleByName(const char *name);\n'
                  'extern SceUID sceKernelAllocPartitionMemory')

old_handler = (
    'static int on_module_start(SceModule2 *mod)\n'
    '{\n'
    '\tif (mod && k_streq(mod->modname, "pspsys") && !patched) {\n'
    '\t\tlg_s("handler pspsys");\n'
    '\t\tlg_hex("h_text=", mod->text_addr);\n'
    '\t\tlg_hex("h_entry=", mod->entry_addr);\n'
    '\t\tlg_hex("h_stubtop=", (unsigned int)mod->stub_top);\n'
    '\t\tlg_hex("h_stubsize=", mod->stub_size);\n'
    '\t\tpatch_stub(mod, "boot patch");\n'
    '\t}\n'
    '\treturn prev_handler ? prev_handler(mod) : 0;\n'
    '}')
new_handler = (
    'static int on_module_start(SceModule2 *mod)\n'
    '{\n'
    '\tif (mod) {\n'
    '\t\tchar nm[28];\n'
    '\t\tint i;\n'
    '\t\tfor (i = 0; i < 27 && mod->modname[i]; i++) nm[i] = mod->modname[i];\n'
    '\t\tnm[i] = 0;\n'
    '\t\tlg_text("mod ", nm, 28);\n'
    '\t}\n'
    '\tif (!patched) {\n'
    '\t\tSceModule2 *pm = (SceModule2 *)sceKernelFindModuleByName("pspsys");\n'
    '\t\tif (pm) {\n'
    '\t\t\tlg_text("try patch ", pm->modname, 27);\n'
    '\t\t\tlg_hex("tp_text=", pm->text_addr);\n'
    '\t\t\tpatch_stub(pm, "retry patch");\n'
    '\t\t}\n'
    '\t}\n'
    '\treturn prev_handler ? prev_handler(mod) : 0;\n'
    '}')
assert old_handler in src, 'old handler not found'
src = src.replace(old_handler, new_handler)

io.open(BASE + r'\main_v67.c', 'w', encoding='utf-8', newline='\n').write(src)
print('wrote main_v67.c', len(src))
