# -*- coding: utf-8 -*-
"""
fix_credit_crilayla.py — 修复汉化版 P2PT_ALL.cpk 里 credit.bin 的 CRILAYLA 压缩流。

背景：汉化版 credit.bin 的压缩流不被游戏内 CRI 解码器接受，片尾/制作名单加载得到
      status=3（ERROR）→ 黑屏。用 cricodecs 的编码器把同一内容重新压缩成合规流，
      替换 CPK 条目数据并更新 TOC 的 FileSize 即可通过（status=2，画面正常）。

用法：
    py -3 fix_credit_crilayla.py <in.cpk> <out.cpk>
依赖：pip install cricodecs
"""
import struct
import sys

from cricodecs import cpk as cc


def fix(in_path, out_path):
    c = cc.load(in_path)
    idx = None
    for i, e in enumerate(c.file_infos()):
        if e.filename == 'credit.bin' and e.id == 3000:
            idx = i
            break
    if idx is None:
        raise SystemExit('credit.bin(id 3000) not found')
    content = c.file_bytes(idx)          # 正确解出的内容（528,960B）
    print('credit content', len(content), content[:8].hex())

    # 用 cricodecs 压缩器生成合规 CRILAYLA 流（含 16B 头 + payload + 256B prefix）
    t = cc.create()
    t.add_bytes(content, 'credit.bin', compress=True, id=3000)
    tiny = t.save_bytes()
    # tiny.cpk 中 credit 数据位置：TOC FileOffset + 0x800（见文档 §83 续106）
    # 直接在 tiny 里搜索 'CRILAYLA' 头
    pos = tiny.find(b'CRILAYLA')
    if pos < 0:
        raise SystemExit('CRILAYLA not found in tiny cpk')
    # FileSize（条目）= 16 + comp + 256；读取头里的 comp
    comp = struct.unpack_from('<I', tiny, pos + 12)[0]
    stream = tiny[pos:pos + 16 + comp + 256]
    print('new stream', len(stream), 'at tiny', hex(pos))

    data = bytearray(open(in_path, 'rb').read())
    # 读 TOC 中 credit 行的 FileOffset / ExtractSize（绝对偏移 0xA30 / 0xA28）
    file_off = struct.unpack_from('>I', data, 0xA30)[0]
    extract = struct.unpack_from('>I', data, 0xA28)[0]
    assert extract == len(content), (extract, len(content))
    at = file_off + 0x800
    print('write at', hex(at), 'file_off', hex(file_off))
    data[at:at + len(stream)] = stream
    struct.pack_into('>I', data, 0xA24, len(stream))   # FileSize
    open(out_path, 'wb').write(data)
    print('written', out_path)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(1)
    fix(sys.argv[1], sys.argv[2])
