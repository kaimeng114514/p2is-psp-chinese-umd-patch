# -*- coding: utf-8 -*-
"""Generate main_v51.c from main_v50.c: diagnostic "always fail open" build.

Only the call counter is patched (the fail trampoline needs no path/stub
addresses), and the module stub is redirected as before.
"""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v50.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 50);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 51);')
src = src.replace('=== P2CN patch v50 (instrumented trampoline) ===',
                  '=== P2CN patch v51 (fail-open diagnostic) ===')

old = '''				patch_addr(block, TRAMP_OFF_PATH_HI, TRAMP_OFF_PATH_LO, (unsigned int)(block + OFF_PATH), 0x3C080000u, 0x35080000u);
				patch_addr(block, TRAMP_OFF_STUB_HI, TRAMP_OFF_STUB_LO, (unsigned int)orig, 0x3C190000u, 0x37390000u);
				patch_addr(block, TRAMP_OFF_CALLS_HI, TRAMP_OFF_CALLS_LO, (unsigned int)(block + OFF_CALLS), 0x3C0C0000u, 0x358C0000u);
				patch_addr(block, TRAMP_OFF_LPATH_HI, TRAMP_OFF_LPATH_LO, (unsigned int)(block + OFF_LPATH), 0x3C0E0000u, 0x35CE0000u);
				patch_addr(block, TRAMP_OFF_REDIR_HI, TRAMP_OFF_REDIR_LO, (unsigned int)(block + OFF_REDIR), 0x3C180000u, 0x37180000u);
'''
new = '''				/* fail trampoline: only the counter address is patched */
				patch_addr(block, TRAMP_OFF_CALLS_HI, TRAMP_OFF_CALLS_LO, (unsigned int)(block + OFF_CALLS), 0x3C0C0000u, 0x358C0000u);
'''
assert old in src, 'patch block not found'
src = src.replace(old, new)

open(os.path.join(base, 'main_v51.c'), 'w', encoding='utf-8').write(src)
print('written main_v51.c')
