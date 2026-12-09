# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v164.c', encoding='utf-8').read()

# v165: rodata fix only (remove the data_rem loop)
a = src.replace('1, 164', '1, 165').replace('v164 (+ remaining .rodata/.data diffs)',
                                            'v165 (rodata fix only)')
i = a.find('\t\t\t\tfor (kr = 0; kr < CN_DATA_REM_RUNS; kr++) {')
assert i > 0
j = a.find('\t\t\t\tlg_hex("datarem="', i)
assert j > 0
k = a.find('\n', j)
a = a[:i] + a[k + 1:]
io.open(BASE + r'\main_v165.c', 'w', encoding='utf-8', newline='\n').write(a)

# v166: data_rem only (remove the rodata loop)
b = src.replace('1, 164', '1, 166').replace('v164 (+ remaining .rodata/.data diffs)',
                                            'v166 (data rem only)')
i2 = b.find('\t\t\t\tfor (kr = 0; kr < CN_RODATA_FIX_RUNS; kr++) {')
assert i2 > 0
j2 = b.find('\t\t\t\tlg_hex("rofix="', i2)
assert j2 > 0
k2 = b.find('\n', j2)
b = b[:i2] + b[k2 + 1:]
io.open(BASE + r'\main_v166.c', 'w', encoding='utf-8', newline='\n').write(b)
print('v165/v166 written')
