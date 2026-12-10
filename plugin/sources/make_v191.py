# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v190.c', encoding='utf-8').read()
src = src.replace('1, 190', '1, 191').replace('v190 (openAsync hook -> ms0 movie)',
                                               'v191 (openAsync hook, kernel lib, movie paths only)')
# remove the _size0x branch entirely
i = src.find('\tp = m_find2(path, "_size0x");')
j = src.find('\tp = m_find2(path, "/movie/F0");')
assert i > 0 and j > i
src = src[:i] + src[j:]
io.open(BASE + r'\main_v191.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v191 written ok')

imp = io.open(BASE + r'\imports_v188.S', encoding='utf-8').read()
imp = imp.replace('\tIMPORT_FUNC  "IoFileMgrForKernel",0x810C4BC3,sceIoClose',
                  '\tIMPORT_FUNC  "IoFileMgrForKernel",0x810C4BC3,sceIoClose\n'
                  '\tIMPORT_FUNC  "IoFileMgrForKernel",0x63632449,sceIoOpenAsync')
io.open(BASE + r'\imports_v191.S', 'w', encoding='utf-8', newline='\n').write(imp)
print('imports_v191.S written')
