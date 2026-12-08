# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'

# 1) imports: add sctrlHENFindFunction
imp = io.open(BASE + r'\imports_v70.S', encoding='utf-8').read()
line = '\tIMPORT_FUNC  "SystemCtrlForKernel",0x5E2D50F9,sctrlHENFindFunction\n'
if 'sctrlHENFindFunction' not in imp:
    anchor = '\tIMPORT_FUNC  "SystemCtrlForKernel",0x1C90BECB,sctrlHENSetStartModuleHandler\n'
    assert anchor in imp
    imp = imp.replace(anchor, anchor + line, 1)
io.open(BASE + r'\imports_v132.S', 'w', encoding='utf-8', newline='\n').write(imp)

# 2) main source
src = io.open(BASE + r'\main_v122.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 122);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 132);')
src = src.replace('=== P2CN patch v122 (+ 0x4B0-0x4B5 runs) ===',
                  '=== P2CN patch v132 (savedata language hook) ===')

anchor = '\t\t\tlg_hex("extra5b=", (unsigned int)CN_EXTRA5B_RUNS);'
hook = anchor + '''
		{
			/* force SceUtilitySavedataParam.base.language = 11 (Simplified Chinese) */
			extern unsigned int sctrlHENFindFunction(const char *mod, const char *lib, unsigned int nid);
			static const char *mods[] = { "sceUtility_Driver", "sceUtility", "sceUtility_private", 0 };
			unsigned int orig = 0;
			int mi;
			for (mi = 0; mods[mi]; mi++) {
				orig = sctrlHENFindFunction(mods[mi], "sceUtility", 0x50C4CD57u);
				if (orig) break;
			}
			lg_hex("utility_orig=", orig);
			if (orig) {
				volatile unsigned int *hk = (volatile unsigned int *)((unsigned int)img + 0xE400u);
				unsigned int o0 = *(volatile unsigned int *)orig;
				hk[0] = 0x2408000Bu;   /* li t0, 11 */
				hk[1] = 0xAC880004u;   /* sw t0, 4(a0)  -> language = CHS */
				hk[2] = o0;            /* original first instruction */
				hk[3] = 0x08000000u | (((orig + 4u) >> 2) & 0x03FFFFFFu);
				hk[4] = 0x00000000u;
				sceKernelDcacheWritebackAll();
				sceKernelIcacheInvalidateAll();
				*(volatile unsigned int *)orig = 0x08000000u | (((unsigned int)hk >> 2) & 0x03FFFFFFu);
				sceKernelIcacheInvalidateAll();
				lg_hex("utility_hook=", (unsigned int)hk);
			}
		}'''
assert anchor in src
src = src.replace(anchor, hook, 1)
io.open(BASE + r'\main_v132.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v132 written ok')
