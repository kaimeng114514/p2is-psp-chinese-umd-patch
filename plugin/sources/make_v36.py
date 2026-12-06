# -*- coding: utf-8 -*-
"""Generate main_v36.c: kernel export attribute, patch only sceIoRead."""
import os

base = r'D:\ds工作区\p2umd\plugin'
src = open(os.path.join(base, 'main_v35.c'), encoding='utf-8').read()

src = src.replace('PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 35);',
                  'PSP_MODULE_INFO("P2CNPatch", 0x1000, 1, 36);')
src = src.replace('=== P2CN patch v35 (read redirection) ===',
                  '=== P2CN patch v36 (read only, kernel export) ===')
src = src.replace(
    'if (nid == NID_sceIoOpen || nid == NID_sceIoOpenA || nid == NID_sceIoRead) {',
    'if (nid == NID_sceIoRead) {')

open(os.path.join(base, 'main_v36.c'), 'w', encoding='utf-8').write(src)
print('written main_v36.c')
