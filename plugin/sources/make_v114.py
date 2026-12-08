# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v113.c', encoding='utf-8').read()
src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 113);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 114);')
src = src.replace('=== P2CN patch v113 (full CN data transplant) ===',
                  '=== P2CN patch v114 (text-region data transplant) ===')
src = src.replace('#include "cn_data_full.h"', '#include "cn_data_text.h"')
io.open(BASE + r'\main_v114.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v114 written ok')
