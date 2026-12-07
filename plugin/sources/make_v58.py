# -*- coding: utf-8 -*-
"""Generate main_v58.c: v57 minus the unaligned table-scan that crashed
module_start, so sctrlHENSetStartModuleHandler actually gets installed.
"""
import io

BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v57.c', encoding='utf-8').read()

start = src.find('\t/* locate the in-memory character table using the reference pattern */')
end = src.find('\tprev_handler = sctrlHENSetStartModuleHandler(on_module_start);')
assert start > 0 and end > start, (start, end)
src = src[:start] + src[end:]

src = src.replace('#include "cn_table.h"\n', '')
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 57);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 58);')
src = src.replace('=== P2CN patch v56 (table locator) ===',
                  '=== P2CN patch v58 (boot autopatch) ===')

if 'extern void *sceKernelFindModuleByUID' not in src:
    src = src.replace(
        'extern STMOD_HANDLER sctrlHENSetStartModuleHandler(STMOD_HANDLER new_handler);',
        'extern STMOD_HANDLER sctrlHENSetStartModuleHandler(STMOD_HANDLER new_handler);\n'
        'extern void *sceKernelFindModuleByUID(unsigned int uid);\n'
        'extern void sceKernelDcacheWritebackAll(void);\n'
        'extern void sceKernelIcacheInvalidateAll(void);')

out = BASE + r'\main_v58.c'
with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(src)
print('wrote', out, len(src))
print('scan removed:', 'a += 2' not in src)
print('cn_table include removed:', 'cn_table.h' not in src)
