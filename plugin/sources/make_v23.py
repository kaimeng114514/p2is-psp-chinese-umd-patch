# -*- coding: utf-8 -*-
"""Generate main_v23.c: use the fatms driver and give it a cwd."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v22.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 22);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 23);')
src = src.replace('=== P2CN patch v22 (direct ms driver) ===',
                  '=== P2CN patch v23 (fatms driver) ===')

src = src.replace('static PspIoDrvArg ms_arg;',
                  'static PspIoDrvArg ms_arg;\nstatic SceIoCwd ms_cwd;')

old_cwd = ('\tms_file.cwd = 0;\n'
           '\tms_file.file_pos = 0;')
new_cwd = ('\tms_cwd.next = 0;\n'
           '\tms_cwd.path_name = "/";\n'
           '\tms_cwd.drv = &ms_arg;\n'
           '\tms_cwd.cwd_private = 0;\n'
           '\tms_cwd.ref_count = 1;\n'
           '\tms_file.cwd = &ms_cwd;\n'
           '\tms_file.file_pos = 0;')
assert old_cwd in src, 'cwd block not found'
src = src.replace(old_cwd, new_cwd)

old_drv = ('\tms_drv = sctrlHENFindDriver("ms");\n'
           '\tif (!ms_drv) ms_drv = sctrlHENFindDriver("fatms");\n'
           '\tif (!ms_drv) ms_drv = sctrlHENFindDriver("msstor");')
new_drv = ('\tms_drv = sctrlHENFindDriver("fatms");\n'
           '\tif (ms_drv)\n'
           '\t\tlg_s("found fatms driver");\n'
           '\telse {\n'
           '\t\tms_drv = sctrlHENFindDriver("ms");\n'
           '\t\tif (ms_drv)\n'
           '\t\t\tlg_s("found ms driver (block device)");\n'
           '\t}')
assert old_drv in src, 'driver block not found'
src = src.replace(old_drv, new_drv)

open(os.path.join(base, 'main_v23.c'), 'w', encoding='utf-8').write(src)
print('written main_v23.c')
for i, line in enumerate(src.splitlines(), 1):
    if 'fatms' in line or 'ms_cwd' in line or 'v23' in line:
        print(i, line)
