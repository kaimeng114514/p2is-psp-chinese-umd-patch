# -*- coding: utf-8 -*-
"""Generate main_v31.c from main_v30.c: patch already-loaded modules too."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v30.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 30);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 31);')
src = src.replace('=== P2CN patch v30 (PRO import stub hook) ===',
                  '=== P2CN patch v31 (retroactive stub hook) ===')

# extra declarations
src = src.replace(
    'extern int sceKernelQuerySystemCall(void *function);',
    'extern int sceKernelQuerySystemCall(void *function);\n'
    'extern int sceKernelGetModuleIdList(SceUID *readbuf, int readbufsize, int *idcount);\n'
    'extern SceModule2 *sceKernelFindModuleByUID(SceUID uid);')

# patch both open and openAsync NIDs
src = src.replace('#define NID_sceIoOpen  0x109F50BC',
                  '#define NID_sceIoOpen  0x109F50BC\n#define NID_sceIoOpenA 0x89AA9906')

old_scan = '''			for (i = 0; i < imp->stubcount; i++) {
				if (imp->nidtable[i] == NID_sceIoOpen) {'''
new_scan = '''			for (i = 0; i < imp->stubcount; i++) {
				if (imp->nidtable[i] == NID_sceIoOpen || imp->nidtable[i] == NID_sceIoOpenA) {'''
assert old_scan in src
src = src.replace(old_scan, new_scan)

# add a retroactive sweep in module_start, before registering the handler
old_reg = '\tprev_handler = sctrlHENSetStartModuleHandler(on_module_start);'
new_reg = (
    '\t/* the game module was started before this plugin: sweep what is loaded */\n'
    '\t{\n'
    '\t\tSceUID ids[96];\n'
    '\t\tint count = 0, i;\n'
    '\t\tint r = sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count);\n'
    '\t\tlg_hex("idlist ret=", (unsigned int)r);\n'
    '\t\tlg_hex("idlist count=", (unsigned int)count);\n'
    '\t\tfor (i = 0; i < count && i < 96; i++) {\n'
    '\t\t\tSceModule2 *m = sceKernelFindModuleByUID(ids[i]);\n'
    '\t\t\tif (m) hook_module(m);\n'
    '\t\t}\n'
    '\t}\n'
    '\n'
    '\tprev_handler = sctrlHENSetStartModuleHandler(on_module_start);'
)
assert old_reg in src
src = src.replace(old_reg, new_reg)

open(os.path.join(base, 'main_v31.c'), 'w', encoding='utf-8').write(src)
print('written main_v31.c')
