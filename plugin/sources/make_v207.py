# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v206.c', encoding='utf-8').read()
src = src.replace('1, 206', '1, 207').replace('v206 (sub fix: return bytes read)',
                                               'v207 (serve movie data without calling driver)')

old_head = '''	int ret;
	unsigned int n;
	if (!d_orig) return -1;
	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);'''
new_head = '''	int ret;
	unsigned int n;
	if (!d_orig) return -1;

	if (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u) {
		if (indata && outdata && outlen > 0) {
			unsigned int off2 = d_offset((unsigned int)indata);
			int i2;
			for (i2 = 0; i2 < CN_MOVIE_LBA_N; i2++) {
				unsigned int s2 = cn_lba_top[i2] * 2048u;
				unsigned int e2 = s2 + cn_lba_size[i2];
				if (off2 >= s2 && off2 < e2) {
					unsigned int rel2 = off2 - s2, want2 = (unsigned int)outlen;
					int got2 = -1;
					if (rel2 + want2 > cn_lba_size[i2]) want2 = cn_lba_size[i2] - rel2;
					if (d_fi != i2 || d_fd < 0) {
						char path[40];
						const char *pre = "ms0:/P2CN/movie/";
						const char *nm = cn_lba_name[i2];
						int k = 0, j;
						for (j = 0; pre[j]; j++) path[k++] = pre[j];
						for (j = 0; nm[j]; j++) path[k++] = nm[j];
						path[k] = 0;
						if (d_fd >= 0) sceIoClose(d_fd);
						d_fd = sceIoOpen(path, 1, 0);
						d_fi = i2;
					}
					if (d_fd >= 0) {
						sceIoLseek(d_fd, (SceOff)rel2, 0);
						got2 = sceIoRead(d_fd, outdata, (int)want2);
					}
					d_match_n++;
					if (d_sub_n < 16) {
						d_sub[d_sub_n * 4 + 0] = (unsigned int)i2;
						d_sub[d_sub_n * 4 + 1] = rel2;
						d_sub[d_sub_n * 4 + 2] = (unsigned int)got2;
						d_sub[d_sub_n * 4 + 3] = (unsigned int)d_fd;
						d_sub_n++;
					}
					sceKernelDcacheWritebackAll();
					if (got2 > 0) return got2;
					return 0;
				}
			}
		}
	}

	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);'''
assert old_head in src
src = src.replace(old_head, new_head, 1)

# remove the old substitution block (from the old ret record onward) to keep only passthrough
start = src.find('\tif (ret >= 0 && indata && outdata && outlen > 0 &&')
end = src.find('\treturn ret;\n}', start)
assert start > 0 and end > start
src = src[:start] + src[end:]
io.open(BASE + r'\main_v207.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v207 ok')
