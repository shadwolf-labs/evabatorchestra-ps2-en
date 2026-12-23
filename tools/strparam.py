"""d/prm/strparam.hpd: the game's system/help strings (memory card, options, rules, character descriptions).

hpd header: 'hpd0' magic(0x68706430 LE), u32 2, u32 3, u32 0, u32 count, u32 0, u32 12 (record size),
u32 -1, u32 table offset (0x24). Records {u32 index, u32 0, u32 string offset}; Shift-JIS strings, 0-ended,
packed one after another right after the table up to the end of the file.

  python -X utf8 -I tools/strparam.py export strparam.hpd OUT.tsv
  (import is done by build.py via load()/save())
"""
import struct
import sys


def load(path):
    d = open(path, 'rb').read()
    hdr = list(struct.unpack_from('<9I', d, 0))
    n, to = hdr[4], hdr[8]
    recs = [list(struct.unpack_from('<3I', d, to + 12 * i)) for i in range(n)]
    strs = [d[r[2]:d.index(b'\0', r[2])] for r in recs]
    return hdr, recs, strs


def save(path, hdr, recs, strs):
    to = hdr[8]
    pool = bytearray()
    base = to + 12 * len(recs)
    for r, s in zip(recs, strs):
        r[2] = base + len(pool)
        pool += s + b'\0'
    out = struct.pack('<9I', *hdr) + b''.join(struct.pack('<3I', *r) for r in recs) + pool
    open(path, 'wb').write(out)


if __name__ == '__main__' and sys.argv[1] == 'export':
    hdr, recs, strs = load(sys.argv[2])
    with open(sys.argv[3], 'w', encoding='utf-8') as f:
        for r, s in zip(recs, strs):
            f.write('%d\t%s\n' % (r[0], s.decode('cp932').replace('\n', '\\n')))
