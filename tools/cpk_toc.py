# -*- coding: utf-8 -*-
"""
cpk_toc.py - CRI CPK (@UTF) 解析器（修正版）

关键点（旧工具全错在这里）：
  * @UTF 块 = 8 字节 chunk 头（magic + table_size）+ 24 字节表头
  * 所有 offset 相对 **@UTF+8**
  * 列 flags：高 4 位存储方式（0x30 常量 / 0x50 行 / 0x10 零），低 4 位类型
  * 字符串名 offset 相对字符串区基址（@UTF+8+strings_offset）
  * CPK 内的压缩文件是“无头 CRILAYLA”：FileSize = 压缩流 + 256B trailer，
    补一个 16 字节假头即可用标准 CRILAYLA 解压

用法：
  py -3 cpk_toc.py <cpk>                    列出 TOC
  py -3 cpk_toc.py <cpk> --extract <name>   提取某文件（自动解 CRILAYLA）
  py -3 cpk_toc.py <a.cpk> --diff <b.cpk>   对比两份 CPK 的文件表
"""
import struct
import sys
import zlib

TYPE_SIZE = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 9: 8, 0xA: 4, 0xB: 8}
TYPE_FMT = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'Q', 7: 'q', 8: 'f', 9: 'd'}


class UTF:
    def __init__(self, data):
        if data[:4] != b'@UTF':
            raise ValueError('not @UTF: %r' % data[:4])
        self.data = data
        self.table_size = struct.unpack('>I', data[4:8])[0]
        (self.rows_offset, self.strings_offset, self.blob_offset,
         self.table_name_off, self.num_columns, self.row_length,
         self.num_rows) = struct.unpack('>IIIIHHI', data[8:32])
        self.base = 8
        self.strings_base = self.base + self.strings_offset
        self.columns = []
        p = 32
        for _ in range(self.num_columns):
            flags = data[p]; p += 1
            name_off = struct.unpack('>I', data[p:p + 4])[0]; p += 4
            storage = flags & 0xF0
            typ = flags & 0x0F
            col = dict(name=self._string(name_off), storage=storage, type=typ, value=None)
            if storage == 0x30:
                col['value'] = self._read(data, p, typ)
                p += TYPE_SIZE[typ]
            elif storage == 0x10:
                col['value'] = 0
            elif storage != 0x50:
                raise ValueError('bad storage 0x%02X at %d' % (storage, p))
            self.columns.append(col)
        p = self.base + self.rows_offset
        self.rows = []
        for _ in range(self.num_rows):
            row = {}
            for c in self.columns:
                if c['storage'] == 0x50:
                    row[c['name']] = self._read(data, p, c['type'])
                    p += TYPE_SIZE[c['type']]
                else:
                    row[c['name']] = c['value']
            self.rows.append(row)

    def _string(self, off):
        pos = self.strings_base + off
        if pos >= len(self.data):
            return '?'
        return self.data[pos:].split(b'\x00')[0].decode('utf-8', 'replace')

    def _read(self, data, p, typ):
        if typ == 0xA:
            return self._string(struct.unpack('>I', data[p:p + 4])[0])
        if typ == 0xB:
            return data[p:p + 8]
        return struct.unpack('>' + TYPE_FMT[typ], data[p:p + TYPE_SIZE[typ]])[0]

    def as_dict(self):
        return {c['name']: [r[c['name']] for r in self.rows] for c in self.columns}


class CPK:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'rb')
        head = self.f.read(0x1000)
        if head[:4] != b'CPK ':
            raise ValueError('not CPK: %r' % head[:4])
        self.encflag, self.packet_size = struct.unpack('<II', head[4:12])
        tsize = struct.unpack('>I', head[0x14:0x18])[0]
        info = UTF(head[0x10:0x10 + tsize])
        self.info = info.as_dict()
        self.content_offset = self.info['ContentOffset'][0]
        # TOC 块：toc_off 处是 "TOC "(4B) + 4B + u32 size + 4B，随后 @UTF 从 toc_off+16 开始
        toc_off = self.info['TocOffset'][0]
        self.f.seek(toc_off)
        blob = self.f.read(32)
        if blob[:4] != b'TOC ':
            raise ValueError('bad TOC chunk: %r' % blob[:4])
        tsize = struct.unpack('>I', blob[0x14:0x18])[0]
        self.f.seek(toc_off + 16)
        toc = UTF(self.f.read(tsize))
        self.files = []
        for i, r in enumerate(toc.rows):
            self.files.append(dict(idx=i, name=r.get('FileName'), size=r.get('FileSize'),
                                   extract=r.get('ExtractSize'), offset=r.get('FileOffset'),
                                   file_id=r.get('ID')))

    def read(self, name, index=0):
        cands = [f for f in self.files if f['name'] == name]
        if not cands:
            raise KeyError(name)
        f = cands[index]
        self.f.seek(self.content_offset + f['offset'])
        raw = self.f.read(f['size'])
        return raw, f

    @staticmethod
    def crilayla(raw, extract_size):
        """CPK 无头 CRILAYLA：FileSize = 压缩流 + 256B trailer。"""
        if len(raw) == extract_size:
            return raw
        comp = len(raw) - 256
        buf = b'CRILAYLA' + struct.pack('<I', extract_size) + struct.pack('<I', comp) + raw
        return crilayla_decompress(buf)

    def extract(self, name, index=0):
        raw, f = self.read(name, index)
        return self.crilayla(raw, f['extract'])


def crilayla_decompress(data):
    if data[:8] != b'CRILAYLA':
        raise ValueError('not CRILAYLA')
    decomp_size = struct.unpack_from('<I', data, 8)[0]
    comp_size = struct.unpack_from('<I', data, 12)[0]
    src = bytearray(data[16:16 + comp_size + 256])
    dst = bytearray(decomp_size + 256 + 8191 + 3 + 256)
    dst[:256] = src[comp_size:comp_size + 256]
    sbuf_pos = comp_size - 1
    dbuf_pos = decomp_size + 255
    bitcnt = bitdat = 0

    def get_bits(n):
        nonlocal bitcnt, bitdat, sbuf_pos
        if bitcnt < n:
            nb = ((24 - bitcnt) >> 3) + 1
            bitcnt += nb * 8
            while nb:
                bitdat = (bitdat << 8) | src[sbuf_pos]
                sbuf_pos -= 1
                nb -= 1
        r = (bitdat >> (bitcnt - n)) & ((1 << n) - 1)
        bitcnt -= n
        return r

    while True:
        if get_bits(1) == 0:
            dst[dbuf_pos] = get_bits(8)
            dbuf_pos -= 1
            if dbuf_pos < 0:
                break
        else:
            poff = get_bits(13)
            plen = get_bits(2)
            if plen == 3:
                plen += get_bits(3)
                if plen == 10:
                    plen += get_bits(5)
                    if plen == 41:
                        while True:
                            b = get_bits(8)
                            plen += b
                            if b != 255:
                                break
            pbuf = dbuf_pos + poff + 3
            plen += 3
            while plen:
                dst[dbuf_pos] = dst[pbuf]
                dbuf_pos -= 1; pbuf -= 1; plen -= 1
                if dbuf_pos < 0:
                    break
    return bytes(dst[256:256 + decomp_size])


def cmd_list(path):
    cpk = CPK(path)
    print('%s: encflag=0x%X packet=0x%X files=%d content@0x%X' % (
        path, cpk.encflag, cpk.packet_size, len(cpk.files), cpk.content_offset))
    for f in cpk.files:
        print('  [%3d] id=%-6s %-20s size=%9d ext=%9d off=0x%X' % (
            f['idx'], f['file_id'], f['name'], f['size'], f['extract'], f['offset']))


def cmd_extract(path, name, out):
    cpk = CPK(path)
    data = cpk.extract(name)
    open(out, 'wb').write(data)
    print('%s -> %s (%d bytes)' % (name, out, len(data)))


def cmd_diff(a_path, b_path):
    a, b = CPK(a_path), CPK(b_path)
    an = [(f['idx'], f['name'], f['file_id']) for f in a.files]
    bn = [(f['idx'], f['name'], f['file_id']) for f in b.files]
    print('files: %d vs %d, same order+id: %s' % (len(an), len(bn), an == bn))
    ad = {f['name']: f for f in a.files}
    bd = {f['name']: f for f in b.files}
    print('only A:', sorted(set(ad) - set(bd)))
    print('only B:', sorted(set(bd) - set(ad)))
    changed = [(n, ad[n]['size'], bd[n]['size'], ad[n]['extract'], bd[n]['extract'])
               for n in sorted(set(ad) & set(bd))
               if ad[n]['size'] != bd[n]['size'] or ad[n]['extract'] != bd[n]['extract']]
    print('changed: %d' % len(changed))
    for n, s1, s2, e1, e2 in changed:
        print('  %-20s size %9d -> %9d (%+d)  ext %9d -> %9d (%+d)' % (
            n, s1, s2, s2 - s1, e1, e2, e2 - e1))


if __name__ == '__main__':
    argv = sys.argv[1:]
    if not argv:
        print(__doc__)
        sys.exit(1)
    if '--diff' in argv:
        i = argv.index('--diff')
        cmd_diff(argv[0], argv[i + 1])
    elif '--extract' in argv:
        i = argv.index('--extract')
        name = argv[i + 1]
        out = argv[i + 2] if len(argv) > i + 2 else name
        cmd_extract(argv[0], name, out)
    else:
        cmd_list(argv[0])
