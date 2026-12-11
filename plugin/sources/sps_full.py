# -*- coding: utf-8 -*-
"""Parse SPS incl. HRD properly; compare JP vs ours."""
import sys

class BR:
    def __init__(self, data):
        self.d = data; self.pos = 0; self.total = len(data) * 8
    def bit(self):
        if self.pos >= self.total: return 0
        b = (self.d[self.pos >> 3] >> (7 - (self.pos & 7))) & 1
        self.pos += 1
        return b
    def bits(self, n):
        v = 0
        for _ in range(n): v = (v << 1) | self.bit()
        return v
    def ue(self):
        z = 0
        while self.bit() == 0:
            z += 1
            if z > 32: return 0
        return (1 << z) - 1 + self.bits(z)
    def se(self):
        k = self.ue()
        return (k + 1) // 2 if (k & 1) else -(k // 2)

def nals_of(data):
    out = []; i = 0; n = len(data); starts = []
    while True:
        j = data.find(b'\x00\x00\x01', i)
        if j < 0: break
        starts.append(j + 3); i = j + 3
    for k, s in enumerate(starts):
        e = starts[k+1] - 3 if k + 1 < len(starts) else n
        out.append(data[s:e])
    return out

def skip_hrd(r):
    cpb = r.ue()
    for _ in range(cpb + 1):
        r.bits(4); r.bits(4)
        r.ue(); r.ue()
        r.bit()
    r.bits(5); r.bits(5); r.bits(5); r.bits(5)

def parse_sps(nal):
    r = BR(nal[1:]); f = {}
    f['profile_idc'] = r.bits(8); f['constraint_flags'] = r.bits(8); f['level_idc'] = r.bits(8)
    f['sps_id'] = r.ue()
    if f['profile_idc'] in (100, 110, 122, 244, 44, 83, 86, 118, 128):
        c = r.ue(); f['chroma_format_idc'] = c
        if c == 3: r.bit()
        r.ue(); r.ue(); r.bit(); r.bit()
    f['log2_max_frame_num_minus4'] = r.ue()
    f['pic_order_cnt_type'] = r.ue()
    if f['pic_order_cnt_type'] == 0:
        r.ue()
    elif f['pic_order_cnt_type'] == 1:
        r.bit(); r.se(); r.se()
        for _ in range(r.ue()): r.se()
    f['max_num_ref_frames'] = r.ue()
    f['gaps_in_frame_num_allowed_flag'] = r.bit()
    f['pic_width_in_mbs_minus1'] = r.ue()
    f['pic_height_in_map_units_minus1'] = r.ue()
    f['frame_mbs_only_flag'] = r.bit()
    if not f['frame_mbs_only_flag']: r.bit()
    f['direct_8x8_inference_flag'] = r.bit()
    if r.bit():
        r.ue(); r.ue(); r.ue(); r.ue()
    if r.bit():
        if r.bit(): r.bits(8)
        if r.bit(): r.bit()
        if r.bit():
            r.bits(3); r.bit()
            if r.bit():
                r.bits(8); r.bits(8); r.bits(8)
        if r.bit():
            r.ue(); r.ue()
        if r.bit():
            r.bits(32); r.bits(32); f['fixed_frame_rate_flag'] = r.bit()
        nalhrd = r.bit(); vclhrd = r.bit()
        f['nal_hrd'] = nalhrd; f['vcl_hrd'] = vclhrd
        if nalhrd or vclhrd: r.bit()
        r.bit()  # pic_struct_present
        if r.bit():
            f['br_flag'] = 1
            f['mv_over_boundaries'] = r.bit()
            f['max_bytes_per_pic_denom'] = r.ue()
            f['max_bits_per_mb_denom'] = r.ue()
            f['log2_max_mv_h'] = r.ue()
            f['log2_max_mv_v'] = r.ue()
            f['max_num_reorder_frames'] = r.ue()
            f['max_dec_frame_buffering'] = r.ue()
        else:
            f['br_flag'] = 0
    return f

def first_sps(path):
    for nal in nals_of(open(path, 'rb').read()):
        if (nal[0] & 0x1F) == 7:
            return parse_sps(nal)
    return {}

for path, label in ((r'D:\ds工作区\p2umd\work\cavlc\F0141_jp_ff.h264', 'JP'),
                    (r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264', 'OURS-final')):
    f = first_sps(path)
    print('===', label)
    for k in ('log2_max_frame_num_minus4', 'direct_8x8_inference_flag', 'fixed_frame_rate_flag',
              'nal_hrd', 'vcl_hrd', 'br_flag', 'max_num_reorder_frames', 'max_dec_frame_buffering',
              'log2_max_mv_h', 'log2_max_mv_v', 'max_bytes_per_pic_denom'):
        print('   %-28s %s' % (k, f.get(k)))
