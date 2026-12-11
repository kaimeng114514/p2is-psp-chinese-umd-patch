# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r'D:\ds工作区\p2umd\work')
import importlib.util
spec = importlib.util.spec_from_file_location('ps', r'D:\ds工作区\p2umd\work\parse_sps.py')
mod = importlib.util.module_from_spec(spec)
m = {}
try:
    spec.loader.exec_module(mod)
except SystemExit:
    pass

path = r'D:\ds工作区\p2umd\work\cavlc\F0141_final.h264'
sps, pps = mod.first_of(path)
keys_sps = ['profile_idc', 'level_idc', 'log2_max_frame_num_minus4', 'direct_8x8_inference_flag',
            'overscan_info_present', 'fixed_frame_rate_flag', 'nal_hrd_present', 'vcl_hrd_present']
keys_pps = ['entropy_coding_mode_flag', 'chroma_qp_index_offset', 'deblocking_filter_control_present']
for k in keys_sps:
    print('%-32s %s' % (k, sps.get(k)))
for k in keys_pps:
    print('%-32s %s' % (k, pps.get(k)))
