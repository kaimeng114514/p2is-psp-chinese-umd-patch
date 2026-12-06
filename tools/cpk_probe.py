# -*- coding: utf-8 -*-
"""Parse CRI CPK header/TOC at arbitrary ISO offsets, list files, compare two CPKs."""
import struct, sys, os
from io import BytesIO

ISO = r"C:\Users\凯梦\.dsh\attachments\v1\files\16\164fc979de23d3732b3eb594569c5f12dabe11db41b855a13f9b1ce9d3b4101e\女神异闻录2罪_完成版_20261116_11.iso"

UTF_HEADER = struct.Struct(">4sIIIIIHHI")

class UTF:
    def __init__(self, data):
        stream = BytesIO(data)
        (self.magic, self.table_size, self.rows_offset, self.string_offset,
         self.data_offset, self.table_name, self.num_columns, self.row_length,
         self.num_rows) = UTF_HEADER.unpack(stream.read(UTF_HEADER.size))
        if self.magic != b'@UTF':
            raise ValueError('not @UTF: %r' % self.magic)
        self.table = self._parse(stream)

    @staticmethod
    def _st(t):
        types = "BbHhIiQqfdI"
        if t != 0xB:
            return types[t]
        return "II"

    @staticmethod
    def _finder(pointer, strings):
        total = 0
        for i in range(len(strings)):
            if total < pointer:
                total += len(strings[i]) + 1
                continue
            return i
        raise Exception("Failed string lookup.")

    def _parse(self, stream):
        stream.seek(UTF_HEADER.size)
        ncols = self.num_columns
        cols = []
        for _ in range(ncols):
            flag = stream.read(1)[0]
            stflag = flag >> 4
            typeflag = flag & 0xF
            if stflag == 0x1:
                val = int.from_bytes(stream.read(4), 'big')
                cols.append(('const', typeflag, val))
            elif stflag == 0x3:
                off = int.from_bytes(stream.read(4), 'big')
                size = struct.calcsize('>' + self._st(typeflag))
                val = struct.unpack('>' + self._st(typeflag), stream.read(size))
                cols.append(('default', typeflag, (off, val)))
            elif stflag == 0x5:
                off = int.from_bytes(stream.read(4), 'big')
                cols.append(('row', typeflag, off))
            else:
                raise Exception('bad storage flag 0x%X' % stflag)
        # rows
        rows = []
        for _ in range(self.num_rows):
            r = []
            for kind, tflag, _v in cols:
                if kind != 'row':
                    r.append(_v)
                    continue
                size = struct.calcsize('>' + self._st(tflag))
                raw = stream.read(size)
                if tflag == 0xA:
                    r.append(int.from_bytes(raw, 'big'))
                else:
                    r.append(struct.unpack('>' + self._st(tflag), raw)[0])
            rows.append(r)
        strings_blob = stream.read()
        self.strings = strings_blob.split(b'\x00')

        def s(idx):
            if idx < 0 or idx >= len(self.strings):
                return '?'
            try:
                return self.strings[idx].decode('utf-8')
            except Exception:
                try:
                    return self.strings[idx].decode('shift-jis')
                except Exception:
                    return repr(self.strings[idx])

        names = []
        for kind, tflag, v in cols:
            if kind == 'const':
                names.append(s(v))
            elif kind == 'default':
                names.append(s(v[0]))
            else:
                names.append(s(v))
        table = {}
        for ci, nm in enumerate(names):
            vals = []
            for r in rows:
                val = r[ci]
                if cols[ci][1] == 0xA and isinstance(val, int):
                    val = s(val)
                vals.append(val)
            table[nm] = vals
        return table


def parse_cpk_at(off, label):
    with open(ISO, 'rb') as f:
        f.seek(off)
        head = f.read(16)
        magic, encflag, packet = struct.unpack('<4sII', head[:12])
        print(f'\n===== {label} @ 0x{off:X} =====')
        print('magic:', magic, 'encflag: 0x%X' % encflag, 'packet:', hex(packet))
        if magic != b'CPK ':
            return None
        f.seek(off + 16)
        info = UTF(f.read(0x800 - 16)).table
        for k, v in info.items():
            if v:
                print(f'  {k}: {v[0]}')
        toc_off = info.get('TocOffset', [None])[0]
        toc_size = info.get('TocSize', [None])[0]
        print('TocOffset', toc_off, 'TocSize', toc_size)
        if not toc_off:
            return info
        f.seek(off + toc_off)
        toc_raw = f.read(toc_size)
        if toc_raw[:4] == b'TOC ':
            toc_raw = toc_raw[16:]
        toc = UTF(toc_raw).table
        print('TOC cols:', list(toc.keys()))
        names = toc.get('FileName', [])
        print('files:', len(names))
        files = []
        for i, nm in enumerate(names):
            files.append(dict(
                name=nm,
                dir=toc.get('DirName', [''])[i],
                size=toc.get('FileSize', [0])[i],
                ext=toc.get('ExtractSize', [0])[i],
                off=toc.get('FileOffset', [0])[i],
            ))
        total = sum(x['size'] for x in files)
        print('sum size: %d (%.1f MB)' % (total, total / 1048576))
        for x in files[:40]:
            print('   %-28s %-24s size=%10d extract=%10d off=0x%X' % (
                x['dir'], x['name'], x['size'], x['ext'], x['off']))
        return files


if __name__ == '__main__':
    a = parse_cpk_at(0x21EE0000, 'CPK-A (JP-original?)')
    b = parse_cpk_at(0x42DB7800, 'CPK-B (ISO9660 ref)')
    if a and b:
        da = {(x['dir'], x['name']): x for x in a}
        db = {(x['dir'], x['name']): x for x in b}
        print('\n=== diff by (dir,name) ===')
        print('only in A:', sorted(set(da) - set(db))[:20])
        print('only in B:', sorted(set(db) - set(da))[:20])
        changed = [(k, da[k]['size'], db[k]['size']) for k in sorted(set(da) & set(db))
                   if da[k]['size'] != db[k]['size']]
        print('size-changed (%d):' % len(changed))
        for k, s1, s2 in changed[:60]:
            print('   %-40s %10d -> %10d (%+d)' % (str(k), s1, s2, s2 - s1))
