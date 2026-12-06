# -*- coding: utf-8 -*-
"""Generate main_v15.c from main_v14.c: cache flush inside install_inline, no table patch."""
import re, io, os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v14.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 14);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 15);')
src = src.replace('=== P2CN patch v14 boot ===', '=== P2CN patch v15 boot ===')

old = '\temit_jump(t, (unsigned int)hook);\n\treturn 1;'
assert old in src, 'install_inline tail not found'
src = src.replace(old, '\temit_jump(t, (unsigned int)hook);\n'
                       '\tsceKernelDcacheWritebackAll();\n'
                       '\tsceKernelIcacheInvalidateAll();\n'
                       '\treturn 1;')

# drop the dispatch-table patch block
src = re.sub(r'\tslot = \(unsigned int \*\)SLOT_OPEN;.*?lg_hex\("slot_open_a new = ", \*slot\);\n\n',
             '', src, flags=re.S)
src = src.replace('\tunsigned int *slot;\n\n', '')

old2 = ('\tsceKernelDcacheWritebackAll();\n'
        '\tsceKernelIcacheInvalidateAll();\n'
        '\tlg_s("table patched, ready");')
assert old2 in src, 'tail block not found'
src = src.replace(old2, '\tlg_s("ready");')

open(os.path.join(base, 'main_v15.c'), 'w', encoding='utf-8').write(src)
print('written main_v15.c')
for i, line in enumerate(src.splitlines(), 1):
    if 'SLOT_OPEN' in line or 'IcacheInvalidateAll' in line or 'lg_s("' in line or 'v15' in line:
        print(i, line)
