# -*- coding: utf-8 -*-
"""Generate main_v32.c: block in module_start until the game module appears, patching its stubs."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v31.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 31);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 32);')
src = src.replace('=== P2CN patch v31 (retroactive stub hook) ===',
                  '=== P2CN patch v32 (wait for game module) ===')

# helper: is this a system module (skip) or the game (stop waiting)?
helper = '''
static int is_system_module(const char *name)
{
	static const char *prefixes[] = { "sce", "SystemControl", "InfinityControl",
		"P2CNPatch", "stargate", "opnssmp", "pspsys", "sceKernelLibrary", 0 };
	int i, j;
	if (!name) return 1;
	for (i = 0; prefixes[i]; i++) {
		const char *p = prefixes[i];
		for (j = 0; p[j] && name[j] == p[j]; j++) ;
		if (!p[j]) return 1;
	}
	return 0;
}
'''
src = src.replace('/* ---------- module entry ---------- */', helper + '\n/* ---------- module entry ---------- */')

old_sweep = '''	/* the game module was started before this plugin: sweep what is loaded */
	{
		SceUID ids[96];
		int count = 0, i;
		int r = sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count);
		lg_hex("idlist ret=", (unsigned int)r);
		lg_hex("idlist count=", (unsigned int)count);
		for (i = 0; i < count && i < 96; i++) {
			SceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[i]);
			if (m) hook_module(m);
		}
	}
'''

new_sweep = '''	/* wait for the game module to be loaded, patching every module we see */
	{
		SceUID ids[128];
		int round;
		for (round = 0; round < 400; round++) {
			int count = 0, i, game_seen = 0;
			if (sceKernelGetModuleIdList(ids, (int)sizeof(ids), &count) >= 0) {
				for (i = 0; i < count && i < 128; i++) {
					SceModule2 *m = (SceModule2 *)sceKernelFindModuleByUID(ids[i]);
					if (!m) continue;
					hook_module(m);
					if (!is_system_module(m->modname)) {
						game_seen = 1;
						lg_text("GAME ", m->modname, 40);
					}
				}
			}
			if (game_seen) break;
			sceKernelDelayThread(10000);
		}
		lg_hex("rounds=", (unsigned int)round);
	}
'''

assert old_sweep in src, 'sweep block not found'
src = src.replace(old_sweep, new_sweep)

# avoid logging the same module 400 times
src = src.replace(
    "\thooked_modules++;\n\tlg_text(\"MODULE \", mod->modname, 40);",
    "\thooked_modules++;\n\tif (logged_modules < 70) { logged_modules++; lg_text(\"MODULE \", mod->modname, 40); }")
src = src.replace('static int log_budget = 4000;',
                  'static int log_budget = 6000;\nstatic int logged_modules;')

open(os.path.join(base, 'main_v32.c'), 'w', encoding='utf-8').write(src)
print('written main_v32.c')
