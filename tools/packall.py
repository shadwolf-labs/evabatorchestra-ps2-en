"""PACKALL.DAT reader (Battle Orchestra; same engine as Meitantei Evangelion's DATA0x.DAT, untested there).

Format (from SLPM_667.63, functions 0x2632a0 read block, 0x261f30 xor, 0x261d30 checksum, 0x262a30 LZSS,
0x263580 directory lookup):
  block = 12-byte header + payload
    w0 ^ 0x1F84C9AF = unpacked size
    w1 ^ 0x9ED835AB = packed size (0 = stored, payload is `unpacked size` bytes)
    w2 = checksum of the payload after the XOR, before LZSS (hash seeded 0x23456789); also the XOR key:
         payload ^= (sum of w2's four bytes) & 0xFF  (0 -> 0xAA)
    packed payload: Okumura LZSS (N 4096, F 18, threshold 2, ring start 4078, ring filled with 0)
  block at offset 0 = directory: entries {u16 name_len_padded, u16 ?, u32 ?, u32 offset, name\\0...},
    next entry at +len+12, end at len 0. offset is relative to the end of the directory block.

  python -X utf8 -I tools/packall.py list  PACKALL.DAT
  python -X utf8 -I tools/packall.py extract PACKALL.DAT OUTDIR [substring]
  python -X utf8 -I tools/packall.py build ORIGINAL.DAT OUT.DAT OVERLAYDIR
      OVERLAYDIR holds only changed files, at their archive paths (OVERLAYDIR/d/scr/adv/001/001.txt).
      Unchanged blocks are copied byte for byte; with an empty overlay the output equals the original.
      Changed files are packed again the way the original block was (LZSS if it was packed, else stored).
  Directory entry: u16 padded name length (name + at least one 0, to a multiple of 4), u16 0,
    u32 checksum(name), u32 offset. Blocks start 4-byte aligned (relative to the end of the directory).
"""
import os
import struct
import sys

K0, K1 = 0x1F84C9AF, 0x9ED835AB


def checksum(b):
    v = 0x23456789
    for i, c in enumerate(b):
        x = (c + v) & 0xFFFFFFFF
        r = (i + x) & 31
        v = (v + (((x << r) | (x >> (32 - r))) & 0xFFFFFFFF)) & 0xFFFFFFFF  # rotl(byte+v, (i+byte+v)&31)
    return v or 0xAAAAAAAA


def lzss(src, size):
    ring = bytearray(4096 + 18)
    r = 4078
    out = bytearray()
    i = 0
    flags = 0
    while len(out) < size:
        flags >>= 1
        if not flags & 0x100:
            flags = src[i] | 0xFF00
            i += 1
        if flags & 1:
            c = src[i]
            i += 1
            out.append(c)
            ring[r] = c
            r = (r + 1) & 0xFFF
        else:
            lo, hi = src[i], src[i + 1]
            i += 2
            off = lo | ((hi & 0xF0) << 4)
            for k in range((hi & 0x0F) + 3):
                c = ring[(off + k) & 0xFFF]
                out.append(c)
                ring[r] = c
                r = (r + 1) & 0xFFF
                if len(out) >= size:
                    break
    return bytes(out)


def lzss_pack(data):
    """Greedy LZSS for the game's decoder (ring 4096, start 4078, min match 3, max 18)."""
    out = bytearray()
    n = len(data)
    i = 0
    heads = {}
    while i < n:
        flagpos = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if i >= n:
                break
            best_len, best_pos = 0, 0
            if i + 2 < n:
                key = data[i:i + 3]
                cands = heads.get(key)
                if cands:
                    lim = min(18, n - i)
                    for j in reversed(cands[-64:]):
                        if i - j > 4096 - 18:
                            break
                        L = 3
                        while L < lim and data[j + L] == data[i + L]:
                            L += 1
                        if L > best_len:
                            best_len, best_pos = L, j
                            if L == lim:
                                break
            if best_len >= 3:
                off = (4078 + best_pos) & 0xFFF
                out.append(off & 0xFF)
                out.append(((off >> 4) & 0xF0) | (best_len - 3))
                step = best_len
            else:
                flags |= 1 << bit
                out.append(data[i])
                step = 1
            for k in range(i, i + step):
                if k + 2 < n:
                    heads.setdefault(data[k:k + 3], []).append(k)
            i += step
        out[flagpos] = flags
    return bytes(out)


def make_block(data, pack):
    raw = lzss_pack(data) if pack else data
    if pack and len(raw) >= len(data):
        raw, pack = data, False
    ck = checksum(raw)
    key = sum(ck.to_bytes(4, 'little')) & 0xFF or 0xAA
    hdr = struct.pack('<3I', len(data) ^ K0, (len(raw) if pack else 0) ^ K1, ck)
    return hdr + bytes(c ^ key for c in raw)


def read_block(f, pos):
    f.seek(pos)
    w0, w1, w2 = struct.unpack('<3I', f.read(12))
    usize, psize = w0 ^ K0, w1 ^ K1
    key = sum(w2.to_bytes(4, 'little')) & 0xFF or 0xAA
    raw = f.read(psize or usize)
    raw = bytes(c ^ key for c in raw)
    data = lzss(raw, usize) if psize else raw
    return data, w2, 12 + (psize or usize), raw


def directory(f):
    d, _, blen, _ = read_block(f, 0)
    ents, p = [], 0
    while p + 12 <= len(d):
        n, u2, u4, off = struct.unpack_from('<HHII', d, p)
        if n == 0:
            break
        name = d[p + 12:p + 12 + n].split(b'\0')[0].decode('cp932', 'replace')
        ents.append((name, blen + off, u2, u4))
        p += n + 12
    return ents


def build(orig, outp, overlay):
    f = open(orig, 'rb')
    d, _, blen, _ = read_block(f, 0)
    ents, p = [], 0
    while p + 12 <= len(d):
        n, u2, u4, off = struct.unpack_from('<HHII', d, p)
        if n == 0:
            break
        ents.append([d[p + 12:p + 12 + n], u2, u4, off])
        p += n + 12
    tail = d[p:]
    blocks, changed = [], 0
    for e in ents:
        name = e[0].split(b'\0')[0].decode('cp932')
        pos = blen + e[3]
        f.seek(pos)
        w0, w1, _ = struct.unpack('<3I', f.read(12))
        psize = w1 ^ K1
        f.seek(pos)
        blk = f.read(12 + (psize or (w0 ^ K0)))
        src = os.path.join(overlay, name)
        if os.path.isfile(src):
            new = open(src, 'rb').read()
            old = read_block(f, pos)[0]
            if new != old:
                blk = make_block(new, psize != 0)
                changed += 1
        blocks.append(blk)
    # lay out: 4-byte aligned relative offsets
    off = 0
    for e, blk in zip(ents, blocks):
        e[3] = off
        off += len(blk)
        off += (-off) & 3
    nd = b''.join(struct.pack('<HHII', len(e[0]), e[1], e[2], e[3]) + e[0] for e in ents) + tail
    if nd == d:
        f.seek(0)
        dblk = f.read(blen)
    else:
        dblk = make_block(nd, True)
    with open(outp, 'wb') as o:
        o.write(dblk)
        base = len(dblk)
        for e, blk in zip(ents, blocks):
            o.seek(base + e[3])
            o.write(blk)
    print('entries', len(ents), 'changed', changed, 'size', os.path.getsize(outp))


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    f = open(path, 'rb')
    ents = directory(f) if cmd != 'build' else []
    if cmd == 'list':
        for name, pos, u2, u4 in ents:
            f.seek(pos)
            w0, w1, w2 = struct.unpack('<3I', f.read(12))
            print('%10d %10d %10d %04x %08x %s' % (pos, w0 ^ K0, (w1 ^ K1), u2, u4, name))
        print(len(ents), 'entries')
    elif cmd == 'build':
        f.close()
        build(path, sys.argv[3], sys.argv[4])
    elif cmd == 'extract':
        out, sub = sys.argv[3], (sys.argv[4] if len(sys.argv) > 4 else '')
        bad = 0
        for name, pos, *_ in ents:
            if sub not in name:
                continue
            data, ck, _, raw = read_block(f, pos)
            if checksum(raw) != ck:
                bad += 1
                print('checksum mismatch', name)
            dst = os.path.join(out, name.replace('1:', '').lstrip('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
        print('done, checksum errors:', bad)


if __name__ == '__main__':
    main()
