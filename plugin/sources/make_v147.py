# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v146.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 146);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 147);')
src = src.replace('=== P2CN patch v146 (in-place YES text -> Chinese) ===',
                  '=== P2CN patch v147 (patches moved out of else) ===')

old = ('\t\t} else {\n'
       '\t\t\tfor (i = 0; i < CN_TABLE_RT_SIZE; i++) dst[i] = cn_table_rt[i];\n'
       '\t\t\t{\n'
       '\t\t\t\tint k3, j3;\n'
       '\t\t\t\tfor (k3 = 0; k3 < CN_EXTRA5D_RUNS; k3++) {\n'
       '\t\t\t\t\tunsigned char *d8 = (unsigned char *)(base + cn_extra5d_run[k3][0]);\n'
       '\t\t\t\t\tconst unsigned char *s8 = cn_extra5d_blob + cn_extra5d_run[k3][2];\n'
       '\t\t\t\t\tfor (j3 = 0; j3 < (int)cn_extra5d_run[k3][1]; j3++) d8[j3] = s8[j3];\n'
       '\t\t\t\t}\n'
       '\t\t\t\tlg_hex("extra5d=", (unsigned int)CN_EXTRA5D_RUNS);\n'
       '\t\t\t{\n'
       '\t\t\t\tvolatile unsigned int *d9 = (volatile unsigned int *)(base + 0x41608Cu);\n'
       '\t\t\t\tlg_hex("v41608C_old=", *d9);\n'
       '\t\t\t\t*d9 = 0x00003C00u;\n'
       '\t\t\t\tlg_hex("v41608C_new=", *d9);\n'
       '\t\t\t\t/* in-place: replace JP はい (0x4AB10C) with CN 是 code */\n'
       '\t\t\t\t{\n'
       '\t\t\t\t\tvolatile unsigned char *t9 = (volatile unsigned char *)(base + 0x4AB10Cu);\n'
       '\t\t\t\t\tt9[0] = 0x0B; t9[1] = 0xA5; t9[2] = 0xFF; t9[3] = 0x03;\n'
       '\t\t\t\t\tlg_hex("yes_old=", 0);\n'
       '\t\t\t\t}\n'
       '\t\t\t}\n'
       '\t\t\t}\n'
       '\t\t}\n')
new = ('\t\t} else {\n'
       '\t\t\tfor (i = 0; i < CN_TABLE_RT_SIZE; i++) dst[i] = cn_table_rt[i];\n'
       '\t\t}\n'
       '\t\t{\n'
       '\t\t\tint k3, j3;\n'
       '\t\t\tfor (k3 = 0; k3 < CN_EXTRA5D_RUNS; k3++) {\n'
       '\t\t\t\tunsigned char *d8 = (unsigned char *)(base + cn_extra5d_run[k3][0]);\n'
       '\t\t\t\tconst unsigned char *s8 = cn_extra5d_blob + cn_extra5d_run[k3][2];\n'
       '\t\t\t\tfor (j3 = 0; j3 < (int)cn_extra5d_run[k3][1]; j3++) d8[j3] = s8[j3];\n'
       '\t\t\t}\n'
       '\t\t\tlg_hex("extra5d=", (unsigned int)CN_EXTRA5D_RUNS);\n'
       '\t\t}\n'
       '\t\t{\n'
       '\t\t\tvolatile unsigned int *d9 = (volatile unsigned int *)(base + 0x41608Cu);\n'
       '\t\t\tlg_hex("v41608C_old=", *d9);\n'
       '\t\t\t*d9 = 0x00003C00u;\n'
       '\t\t\tlg_hex("v41608C_new=", *d9);\n'
       '\t\t\t/* in-place: replace JP はい (0x4AB10C) with CN 是 code */\n'
       '\t\t\t{\n'
       '\t\t\t\tvolatile unsigned char *t9 = (volatile unsigned char *)(base + 0x4AB10Cu);\n'
       '\t\t\t\tt9[0] = 0x0B; t9[1] = 0xA5; t9[2] = 0xFF; t9[3] = 0x03;\n'
       '\t\t\t\tlg_hex("yes_old=", 0);\n'
       '\t\t\t}\n'
       '\t\t}\n')
assert old in src, 'block not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v147.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v147 written ok')
