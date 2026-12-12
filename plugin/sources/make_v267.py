# -*- coding: utf-8 -*-
import io
BASE = r'D:\ds工作区\p2umd\plugin'
src = io.open(BASE + r'\main_v226.c', encoding='utf-8').read()
src = src.replace('1, 226', '1, 267').replace('v226 (keep driver ret; gallery fix)',
                                               'v267 (staging read before d_orig)')
extra = r'''
/* staging buffer for reordered reads (v267) */
static unsigned char *stg;
static volatile int stg_ok;
'''
marker = 'static int cn_umd_devctl('
assert marker in src
src = src.replace(marker, extra + '\n' + marker, 1)
# allocate staging at pspsys start
old0 = '''		if (base) {
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
new0 = '''		if (base) {
			{
				SceUID su = sceKernelAllocPartitionMemory(2, "stg", 0, 0x10000 + 0x100, 0);
				if (su >= 0) { stg = (unsigned char *)sceKernelGetBlockHeadAddr(su); stg_ok = 1; }
				lg_hex("stg_uid=", (unsigned int)su);
			}
			lg_hex("uhook=", (unsigned int)hook_umd_driver());'''
assert old0 in src
src = src.replace(old0, new0, 1)
# reorder: pre-read into staging before d_orig, then copy after
old = '''	ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);'''
new = '''	{
		unsigned int offq = 0, relq = 0, wantq = 0;
		int stg_hit = 0;
		if (stg_ok && indata && outdata && outlen > 0 &&
		    (cmd == 0x01E380C0u || cmd == 0x01F200A1u || cmd == 0x01F200A2u)) {
			offq = d_offset((unsigned int)indata);
			{
				int iq;
				for (iq = 0; iq < CN_MOVIE_LBA_N; iq++) {
					unsigned int sq = cn_lba_top[iq] * 2048u;
					unsigned int eq = sq + cn_lba_size[iq];
					if (offq >= sq && offq < eq) {
						relq = offq - sq;
						wantq = (unsigned int)outlen;
						if ((unsigned long long)relq + wantq <= cn_lba_size[iq] && wantq <= 0x10000) {
							if (d_fi != iq || d_fd < 0) {
								char pq[40];
								const char *preq = "ms0:/P2CN/movie/";
								const char *nmq = cn_lba_name[iq];
								int kq = 0, jq, fdq;
								for (jq = 0; preq[jq]; jq++) pq[kq++] = preq[jq];
								for (jq = 0; nmq[jq] && kq < 38; jq++) pq[kq++] = nmq[jq];
								pq[kq] = 0;
								fdq = sceIoOpen(pq, 1, 0);
								if (fdq >= 0) { d_fi = iq; d_fd = fdq; }
							}
							if (d_fd >= 0) {
								sceIoLseek(d_fd, (SceOff)relq, 0);
								if (sceIoRead(d_fd, stg, (int)wantq) == (int)wantq) stg_hit = 1;
							}
						}
						break;
					}
				}
			}
		}
		ret = d_orig(arg, devname, cmd, indata, inlen, outdata, outlen);
		if (stg_hit) {
			unsigned int q;
			for (q = 0; q < wantq; q++) ((unsigned char *)outdata)[q] = stg[q];
		}
	}'''
assert old in src, 'anchor d_orig not found'
src = src.replace(old, new, 1)
io.open(BASE + r'\main_v267.c', 'w', encoding='utf-8', newline='\n').write(src)
print('v267 ok')
