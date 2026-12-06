# -*- coding: utf-8 -*-
"""Correct CRI CPK/@UTF parser: parse CPK at an offset inside a container file, list TOC."""
import struct, sys

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"

TYPE_SIZE = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 9: 8, 0xA: 4, 0xB: 8}
TYPE_FMT = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i', 6: 'Q', 7: 'q', 8: 'f', 9: 'd'}


class UTF:
    def __init__(self, data):
        self.data = data
        (self.magic, self.table_size, self.rows_offset, self.strings_offset,
         self.data_offset, self.table_name_offset, self.num_columns,
         self.row_length, self.num_rows) = struct.unpack('>4sIIIIIHHI', data[:32])
        if self.magic != b'@UTF':
            raise ValueError('not @UTF: %r' % self.magic)
        self.strings = []
        start = self.strings_offset
        end = self.data_offset if self.data_offset > start else len(data)
        blob = data[start:end]
        self.strings = blob.split(b'\x00')
        self.columns = []
        p = 32
        for _ in range(self.num_columns):
            flags = data[p]
            p += 1
            name_off = struct.unpack('>I', data[p:p+4])[0]
            p += 4
            storage = flags >> 4
            typ = flags & 0xF
            name = self.string(name_off)
            const = None
            default = None
            if storage == 0x1:
                const = self.read_value(data, p, typ)
                p += TYPE_SIZE[typ]
            elif storage == 0x3:
                default = self.read_value(data, p, typ)
                p += TYPE_SIZE[typ]
            elif storage != 0x5:
                raise ValueError('bad storage 0x%X' % storage)
            self.columns.append(dict(name=name, storage=storage, type=typ,
                                     const=const, default=default))
        self.rows = []
        p = self.rows_offset
        for _ in range(self.num_rows):
            row = {}
            for c in self.columns:
                if c['storage'] == 0x5:
                    row[c['name']] = self.read_value(data, p, c['type'])
                    p += TYPE_SIZE[c['type']]
                else:
                    row[c['name']] = c['const'] if c['storage'] == 0x1 else c['default']
            self.rows.append(row)

    def string(self, off):
        if off >= len(self.data):
            return '?'
        blob = self.data[off:]
        s = blob.split(b'\x00')[0]
        for enc in ('utf-8', 'shift-jis', 'latin1'):
            try:
                return s.decode(enc)
            except Exception:
                continue
        return repr(s)

    def read_value(self, data, p, typ):
        if typ == 0xA:
            off = struct.unpack('>I', data[p:p+4])[0]
            return self.string(off)
        if typ == 0xB:
            return data[p:p+8].hex()
        fmt = '>' + TYPE_FMT[typ]
        return struct.unpack(fmt, data[p:p+TYPE_SIZE[typ]])[0]

    def as_columns(self):
        out = {}
        for c in self.columns:
            out[c['name']] = [r[c['name']] for r in self.rows]
        return out


def read_at(f, off, n):
    f.seek(off)
    return f.read(n)


def parse_cpk_at(f, off, label):
    head = read_at(f, off, 16)
    magic, encflag, packet = struct.unpack('<4sII', head[:12])
    print(f'\n===== {label} @ 0x{off:X} =====')
    if magic != b'CPK ':
        print('  not CPK:', magic)
        return None
    print(f'  magic={magic} encflag=0x{encflag:X} packet=0x{packet:X}')
    tbl_hdr = read_at(f, off + 16, 32)
    tsize = struct.unpack('>I', tbl_hdr[4:8])[0]
    info = UTF(read_at(f, off + 16, tsize))
    cols = info.as_columns()
    for k, v in cols.items():
        print(f'  {k} = {v[0]}')
    toc_off = cols.get('TocOffset', [0])[0]
    toc_size = cols.get('TocSize', [0])[0]
    if not toc_off:
        return None
    raw = read_at(f, off + toc_off, toc_size)
    if raw[:4] == b'TOC ':
        raw = raw[16:]
    toc = UTF(raw).as_columns()
    print('  TOC cols:', list(toc.keys()))
    n = len(toc.get('FileName', []))
    print('  files:', n)
    files = []
    for i in range(n):
        files.append(dict(dir=toc.get('DirName', [''])[i], name=toc['FileName'][i],
                          size=toc.get('FileSize', [0])[i], ext=toc.get('ExtractSize', [0])[i],
                          foff=toc.get('FileOffset', [0])[i]))
    total = max((x['foff'] + x['size']) for x in files) if files else 0
    print('  content end offset: 0x%X (%d bytes, %.2f MB)' % (total, total, total / 1048576))
    content_off = cols.get('ContentOffset', [0])[0]
    print('  ContentOffset 0x%X -> file end at 0x%X' % (content_off, off + content_off + total))
    for x in files[:45]:
        print('    %-16s %-26s size=%9d ext=%9d off=0x%X' % (x['dir'], x['name'], x['size'], x['ext'], x['foff']))
    return dict(off=off, info=cols, files=files, content_off=content_off,
                end=off + content_off + total)


if __name__ == '__main__':
    with open(ISO, 'rb') as f:
        a = parse_cpk_at(f, 0x21EE0000, 'CPK-A')
        b = parse_cpk_at(f, 0x42DB7800, 'CPK-B')
    if a and b:
        da = {(x['dir'], x['name']): x for x in a['files']}
        db = {(x['dir'], x['name']): x for x in b['files']}
        print('\n=== compare ===')
        print('A end 0x%X  B end 0x%X' % (a['end'], b['end']))
        print('only A:', sorted(set(da) - set(db))[:10])
        print('only B:', sorted(set(db) - set(da))[:10])
        diffs = [(k, da[k]['size'], db[k]['size']) for k in sorted(set(da) & set(db)) if da[k]['size'] != db[k]['size']]
        print('size diffs (%d):' % len(diffs))
        for k, s1, s2 in diffs:
            print('   %-34s %10d -> %10d  (%+d)' % ('%s/%s' % k, s1, s2, s2 - s1))
