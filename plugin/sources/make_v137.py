# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v135.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 135);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 137);')
src = src.replace('=== P2CN patch v135 (bne fixed) ===',
                  '=== P2CN patch v137 (+ low data runs) ===')
src = src.replace('#include "cn_data_extra5b.h"',
                  '#include "cn_data_extra5b.h"\n#include "cn_data_extra6.h"')
anchor = '\t\t\tlg_hex("extra5b=", (unsigned int)CN_EXTRA5B_RUNS);'
add = anchor + '''
		{
			int k2, j2;
			for (k2 = 0; k2 < CN_EXTRA6_RUNS; k2++) {
				unsigned char *d6 = (unsigned char *)(base + cn_extra6_run[k2][0]);
				const unsigned char *s6 = cn_extra6_blob + cn_extra6_run[k2][2];
				for (j2 = 0; j2 < (int)cn_extra6_run[k2][1]; j2++) d6[j2] = s6[j2];
			}
			lg_hex("extra6=", (unsigned int)CN_EXTRA6_RUNS);
		}'''
assert anchor in src
src = src.replace(anchor, add, 1)
io.open(BASE + r'\main_v137.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v137 written ok')
