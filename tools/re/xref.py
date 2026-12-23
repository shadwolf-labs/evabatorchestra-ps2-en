"""Find code that builds the address of a given data address (lui/addiu|ori pairs, simple).
  python -X utf8 -I tools/re/xref.py ELF FILEOFFSET_HEX ...   (prints segment map + referencing code addresses)"""
import struct, sys
d = open(sys.argv[1], 'rb').read()
phoff, = struct.unpack_from('<I', d, 0x1c); phnum, = struct.unpack_from('<H', d, 0x2c)
segs = []
for i in range(phnum):
    t, off, va, pa, fs, ms = struct.unpack_from('<6I', d, phoff + 32 * i)
    if t == 1: segs.append((off, va, fs)); print('LOAD off %x va %x size %x' % (off, va, fs))
def f2v(o):
    for off, va, fs in segs:
        if off <= o < off + fs: return va + o - off
def v2f(v):
    for off, va, fs in segs:
        if va <= v < va + fs: return off + v - va
targets = {f2v(int(x, 16)): x for x in sys.argv[2:]}
off, va, fs = segs[0]
words = struct.unpack_from('<%dI' % (fs // 4), d, off)
hi = {}
for i, w in enumerate(words):
    op = w >> 26; rt = (w >> 16) & 31; rs = (w >> 21) & 31
    if op == 0x0F: hi[rt] = (w & 0xFFFF) << 16, i
    elif op in (0x09, 0x0D) and rs in hi and i - hi[rs][1] < 12:
        imm = w & 0xFFFF
        v = hi[rs][0] + (imm - 0x10000 if (op == 9 and imm & 0x8000) else imm)
        if v in targets: print('ref to %s (va %x) at %x' % (targets[v], v, va + 4 * i))
