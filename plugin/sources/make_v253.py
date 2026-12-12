# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 253').replace('v226 (keep driver ret; gallery fix)',
                                               'v253 (skip disc read on full substitution)')
# Find the function start and insert fast-path before d_orig call
old = '''	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);'''
new = '''	/* fast path: if this read lies fully inside a movie we can serve, skip the
	   disc read entirely (avoids double I/O latency on cold-start paths) */
	if (indata && outdata && outlen > 0 &&
	    (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u)) {
		unsigned int off0 = d_offset((unsigned int)indata);
		int i0;
		for (i0 = 0; i0 < CN_MOVIE_LBA_N; i0++) {
			unsigned int s0 = cn_lba_top[i0] * 2048u;
			unsigned int e0 = s0 + cn_lba_size[i0];
			if (off0 >= s0 && off0 < e0) {
				unsigned int rel0 = off0 - s0;
				if (rel0 + (unsigned int)outlen <= cn_lba_size[i0]) {
					if (d_fi != i0 || d_fd < 0) {
						char path0[40];
						const char *pre0 = "ms0:/P2CN/movie/";
						const char *nm0 = cn_lba_name[i0];
						int k0 = 0, j0, fd0;
						for (j0 = 0; pre0[j0]; j0++) path0[k0++] = pre0[j0];
						for (j0 = 0; nm0[j0] && k0 < 38; j0++) path0[k0++] = nm0[j0];
						path0[k0] = 0;
						fd0 = sceIoOpen(path0, 1, 0);
						if (fd0 >= 0) { d_fi = i0; d_fd = fd0; }
					}
					if (d_fd >= 0 && d_fi == i0) {
						int got0;
						sceIoLseek(d_fd, (SceOff)rel0, 0);
						got0 = sceIoRead(d_fd, outdata, (int)outlen);
						if (got0 == outlen) return 0;
					}
				}
				break;
			}
		}
	}
	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);'''
assert old in src, 'anchor not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v253.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v253 ok')
