# -*- coding: utf-8 -*-
"""Parse H.264 SPS/PPS/slice headers and compare JP vs ours."""
import sys

class BR:
    def __init__(self, data):
        self.d = data
        self.pos = 0
        self.total = len(data) * 8
    def bit(self):
        if self.pos >= self.total:
            return 0
        byte = self.d[self.pos >> 3]
        bit = (byte >> (7 - (self.pos & 7))) & 1
        self.pos += 1
        return bit
    def bits(self, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | self.bit()
        return v
    def ue(self):
        zeros = 0
        while self.bit() == 0 and self.pos < self.total:
            zeros += 1
            if zeros > 32:
                return 0
        return (1 << zeros) - 1 + self.bits(zeros) if zeros else 0
    def se(self):
        k = self.ue()
        return (k + 1) // 2 if (k & 1) else -(k // 2)

def find_nals(data):
    nals = []
    i = 0
    n = len(data)
    starts = []
    while True:
        j = data.find(b'\x00\x00\x01', i)
        if j < 0:
            break
        starts.append(j + 3)
        i = j + 3
    for k, s in enumerate(starts):
        e = starts[k+1] - 3 if k + 1 < len(starts) else n
        nals.append(data[s:e])
    return nals

def parse_sps(nal):
    r = BR(nal[1:])
    f = {}
    f['profile_idc'] = r.bits(8)
    f['constraint_flags'] = r.bits(8)
    f['level_idc'] = r.bits(8)
    f['sps_id'] = r.ue()
    chroma = 1
    if f['profile_idc'] in (100, 110, 122, 244, 44, 83, 86, 118, 128):
        chroma = r.ue()
        f['chroma_format_idc'] = chroma
        if chroma == 3:
            f['separate_colour_plane'] = r.bit()
        f['bit_depth_luma_minus8'] = r.ue()
        f['bit_depth_chroma_minus8'] = r.ue()
        f['qpprime_y_zero_transform_bypass'] = r.bit()
        f['seq_scaling_matrix_present'] = r.bit()
    f['log2_max_frame_num_minus4'] = r.ue()
    f['pic_order_cnt_type'] = r.ue()
    if f['pic_order_cnt_type'] == 0:
        f['log2_max_pic_order_cnt_lsb_minus4'] = r.ue()
    elif f['pic_order_cnt_type'] == 1:
        f['delta_pic_order_always_zero_flag'] = r.bit()
        f['offset_for_non_ref_pic'] = r.se()
        f['offset_for_top_to_bottom_field'] = r.se()
        n = r.ue()
        f['num_ref_frames_in_pic_order_cnt_cycle'] = n
        for _ in range(n):
            r.se()
    f['max_num_ref_frames'] = r.ue()
    f['gaps_in_frame_num_allowed_flag'] = r.bit()
    f['pic_width_in_mbs_minus1'] = r.ue()
    f['pic_height_in_map_units_minus1'] = r.ue()
    f['frame_mbs_only_flag'] = r.bit()
    if not f['frame_mbs_only_flag']:
        f['mb_adaptive_frame_field_flag'] = r.bit()
    f['direct_8x8_inference_flag'] = r.bit()
    crop = r.bit()
    f['frame_cropping_flag'] = crop
    if crop:
        f['crop_left'] = r.ue()
        f['crop_right'] = r.ue()
        f['crop_top'] = r.ue()
        f['crop_bottom'] = r.ue()
    vui = r.bit()
    f['vui_present'] = vui
    if vui:
        f['aspect_ratio_info_present'] = r.bit()
        if f['aspect_ratio_info_present']:
            f['aspect_ratio_idc'] = r.bits(8)
            if f['aspect_ratio_idc'] == 255:
                r.bits(16); r.bits(16)
        f['overscan_info_present'] = r.bit()
        if f['overscan_info_present']:
            f['overscan_appropriate'] = r.bit()
        vs = r.bit()
        f['video_signal_type_present'] = vs
        if vs:
            f['video_format'] = r.bits(3)
            f['video_full_range'] = r.bit()
            if r.bit():
                f['colour_primaries'] = r.bits(8)
                f['transfer_characteristics'] = r.bits(8)
                f['matrix_coefficients'] = r.bits(8)
        f['chroma_loc_info_present'] = r.bit()
        if f['chroma_loc_info_present']:
            r.ue(); r.ue()
        f['timing_info_present'] = r.bit()
        if f['timing_info_present']:
            f['num_units_in_tick'] = r.bits(32)
            f['time_scale'] = r.bits(32)
            f['fixed_frame_rate_flag'] = r.bit()
        f['nal_hrd_present'] = r.bit()
        f['vcl_hrd_present'] = r.bit()
        f['low_delay_hrd_flag'] = 0
        if f['nal_hrd_present'] or f['vcl_hrd_present']:
            f['low_delay_hrd_flag'] = r.bit()
        f['pic_struct_present'] = r.bit()
        brf = r.bit()
        f['bitstream_restriction_flag'] = brf
        if brf:
            f['motion_vectors_over_pic_boundaries'] = r.bit()
            f['max_bytes_per_pic_denom'] = r.ue()
            f['max_bits_per_mb_denom'] = r.ue()
            f['log2_max_mv_length_horizontal'] = r.ue()
            f['log2_max_mv_length_vertical'] = r.ue()
            f['max_num_reorder_frames'] = r.ue()
            f['max_dec_frame_buffering'] = r.ue()
    return f

def parse_pps(nal):
    r = BR(nal[1:])
    f = {}
    f['pps_id'] = r.ue()
    f['sps_id'] = r.ue()
    f['entropy_coding_mode_flag'] = r.bit()
    f['bottom_field_pic_order_in_frame_present'] = r.bit()
    f['num_slice_groups_minus1'] = r.ue()
    if f['num_slice_groups_minus1'] > 0:
        f['slice_group_map_type'] = r.ue()
        # skip details
    f['num_ref_idx_l0_default_active_minus1'] = r.ue()
    f['num_ref_idx_l1_default_active_minus1'] = r.ue()
    f['weighted_pred_flag'] = r.bit()
    f['weighted_bipred_idc'] = r.bits(2)
    f['pic_init_qp_minus26'] = r.se()
    f['pic_init_qs_minus26'] = r.se()
    f['chroma_qp_index_offset'] = r.se()
    f['deblocking_filter_control_present'] = r.bit()
    f['constrained_intra_pred_flag'] = r.bit()
    f['redundant_pic_cnt_present'] = r.bit()
    return f

def first_of(path):
    data = open(path, 'rb').read()
    nals = find_nals(data)
    sps = pps = None
    for nal in nals:
        t = nal[0] & 0x1F
        if t == 7 and sps is None:
            sps = parse_sps(nal)
        elif t == 8 and pps is None:
            pps = parse_pps(nal)
        if sps and pps:
            break
    return sps, pps

for path, label in ((r'D:\ds工作区\p2umd\work\cavlc\F0141_jp_ff.h264', 'JP'),
                    (r'D:\ds工作区\p2umd\work\cavlc\F0141_aud.h264', 'OURS')):
    sps, pps = first_of(path)
    print('=====', label, 'SPS')
    for k, v in sps.items():
        print('  %-42s %s' % (k, v))
    print('=====', label, 'PPS')
    for k, v in pps.items():
        print('  %-42s %s' % (k, v))
