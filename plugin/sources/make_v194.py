# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v193.c', encoding='utf-8').read()
src = src.replace('1, 193', '1, 194').replace('v193 (read hook, seek movie offset)',
                                               'v194 (read hook + read records)')
src = src.replace('static unsigned int cn_cnt;',
                  'static unsigned int cn_cnt;\n'
                  'static volatile unsigned int r_rec_cnt;\n'
                  'static volatile unsigned int r_rec[64 * 5];\n'
                  '\n'
                  'static void r_log(int fd, int req, unsigned int psz, int idx, int ret)\n'
                  '{\n'
                  '\tunsigned int n = r_rec_cnt;\n'
                  '\tif (n >= 64) return;\n'
                  '\tr_rec[n * 5 + 0] = (unsigned int)fd;\n'
                  '\tr_rec[n * 5 + 1] = (unsigned int)req;\n'
                  '\tr_rec[n * 5 + 2] = psz;\n'
                  '\tr_rec[n * 5 + 3] = (unsigned int)idx;\n'
                  '\tr_rec[n * 5 + 4] = (unsigned int)ret;\n'
                  '\tr_rec_cnt = n + 1;\n'
                  '}\n')
src = src.replace('''	idx = cn_match_size(sz);
	if (idx >= 0 && cn_cnt < CN_TBL) {''','''	idx = cn_match_size(sz);
	r_log(fd, 0, sz, idx, 0);
	if (idx >= 0 && cn_cnt < CN_TBL) {''')
src = src.replace('''		if (got > 0) return got;''','''		if (got > 0) { r_log(fd, ret, 0, idx, got); return got; }''')
src = src.replace('''	return sceIoRead(fd, buf, size);
}''','''	{
		int rr = sceIoRead(fd, buf, size);
		r_log(fd, size, 0, idx, rr);
		return rr;
	}
}''')
src = src.replace('''					lg_hex("r_word=", w);''','''					lg_hex("r_word=", w);
					lg_hex("r_rec=", (unsigned int)r_rec);''')
io.open(BASE + r'\main_v194.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v194 written ok')
