# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v85.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 85);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 87);')
src = src.replace('=== P2CN patch v85 (p2linda port) ===',
                  '=== P2CN patch v87 (force CN text path) ===')

old = ('\tunsigned int *p;\n'
       '\tint i;\n'
       '\tif (!block) return 0;\n'
       '\tfor (i = 0; i < PL_BLOB_SIZE; i++) block[i] = pl_blob[i];\n'
       '\tfor (i = 0; i < PL_JUMP_COUNT; i++) {\n'
       '\t\tunsigned int off = pl_jumps[i][0];\n'
       '\t\tunsigned int tgt = pl_jumps[i][1];\n'
       '\t\tp = (unsigned int *)(block + off);\n'
       '\t\t*p = 0x08000000u | (((base + tgt) >> 2) & 0x03FFFFFFu);\n'
       '\t}\n'
       '\tp = (unsigned int *)(base + PATCH_VMA);\n')
new = ('\tvolatile unsigned int *stub = (volatile unsigned int *)(block + 0x3000);\n'
       '\tunsigned int *p;\n'
       '\tint i;\n'
       '\tif (!block) return 0;\n'
       '\tfor (i = 0; i < PL_BLOB_SIZE; i++) block[i] = pl_blob[i];\n'
       '\t/* force the CN layout path: a0=1539, v1=11, jump to 0xD4E2C */\n'
       '\tstub[0] = 0x24040603u;\n'
       '\tstub[1] = 0x2403000Bu;\n'
       '\tstub[2] = 0x08000000u | (((base + 0xD4E2Cu) >> 2) & 0x03FFFFFFu);\n'
       '\tstub[3] = 0x00000000u;\n'
       '\tlg_hex("stub=", (unsigned int)stub);\n'
       '\tblock += 0x3000;\n'
       '\tp = (unsigned int *)(base + PATCH_VMA);\n')
assert old in src
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v87.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v87 written ok')
