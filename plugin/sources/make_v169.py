# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v167.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 167);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 169);')
src = src.replace('=== P2CN patch v167 (+ merged 0x49B800 legend block) ===',
                  '=== P2CN patch v169 (+ corrected legend strings) ===')
src = src.replace('#include "cn_fix49b800.h"',
                  '#include "cn_fix49b800.h"\n#include "cn_legend_fix.h"')
anchor = '\t\t\t\tlg_hex("fix49b=", (unsigned int)FIX49_SIZE);'
add = (anchor + '\n'
       '\t\t\t{\n'
       '\t\t\t\tint kl, jl;\n'
       '\t\t\t\tfor (kl = 0; kl < CN_LEGEND_FIX_RUNS; kl++) {\n'
       '\t\t\t\t\tunsigned char *d13 = (unsigned char *)(base + cn_legend_fix_run[kl][0]);\n'
       '\t\t\t\t\tconst unsigned char *s13 = cn_legend_fix_blob + cn_legend_fix_run[kl][2];\n'
       '\t\t\t\t\tfor (jl = 0; jl < (int)cn_legend_fix_run[kl][1]; jl++) d13[jl] = s13[jl];\n'
       '\t\t\t\t}\n'
       '\t\t\t\tlg_hex("legendfix=", (unsigned int)CN_LEGEND_FIX_RUNS);\n'
       '\t\t\t}')
assert anchor in src
src = src.replace(anchor, add, 1)
io.open(BASE + r'\main_v169.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v169 written ok')
