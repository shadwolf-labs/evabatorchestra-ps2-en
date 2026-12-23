"""Readable money on the picture-digit displays (user, 2026-12-22: "Money format, should change to make more
readable").

The game shows money in Japanese 4-digit groups: [4 digits]兆[4 digits]億[4 digits]万円. Two layouts do this:
  d/win/069  the Funds bar of the Shop & Gallery (one amount, tags 107-122)
  d/win/051  the Battle Results screen (five amounts, tags 107-122, 123-138, 139-154, 156-171, 176-191)
Each amount = three 4-slot digit objects (tags b..b+3, b+5..b+8, b+10..b+13) and four unit pictures
(b+4 兆, b+9 億, b+14 万, b+15 円).

English version: the amount in millions with thousands commas, "4,112,990M yen". The program side
(elfpatch.py, "money groups") splits the amount into three 3-digit groups and runs each digit object
with 3 digits (its 4th slot is hidden). Here the slots are moved so the groups sit next to each other,
with the 兆/億 pictures (now commas, pictures.json sheet 015) between them. The positions are kept in
the layout (mod/NNN.rp2: a node table, 56 bytes a node, translation at +36) and again as keys in its
animations (a01/NNN_00k.rp2): every copy of a slot's (x, y) pair is changed. Node order = order of the
"tag=" user properties (+1 in 069, +2 in 051, checked against the on-screen slots).

Run alone: python -X utf8 -I tools/moneyfix.py  (prints the old and new positions, writes nothing)
"""
import glob
import os
import re
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, 'work', 'pack')
COMMA_K = 7.0        # extra room for a comma between two groups (screen pixels)
WINDOWS = {'069': (1, (107,)),
           '051': (2, (107, 123, 139, 156, 176))}


def _nodes(d):
    r = d.find(b'RootBox')
    m = re.compile(rb'\x0e\x00\x00\x00....U\x00\x02\x1c\x01\x00\x00\x00....U\x00\x02\x1c', re.S).search(d, r)
    o = m.end()
    n = struct.unpack_from('<I', d, o)[0]
    return [struct.unpack_from('<2f', d, o + 4 + 56 * i + 36) for i in range(n)]


def plan(win):
    """{old (x, y) bytes: new (x, y) bytes} for one window."""
    off, bases = WINDOWS[win]
    d = open(os.path.join(PACK, 'd', 'win', win, 'mod', win + '.rp2'), 'rb').read()
    nodes = _nodes(d)
    seq = [int(m.group(1)) for m in re.finditer(rb'tag=(\d+)', d)]
    pos = {}
    for t in set(seq):
        x, y = nodes[seq.index(t) + off]
        pos[t] = (x, y)
    moves = {}
    for b in bases:
        s = {t: -pos[t][0] for t in range(b, b + 16)}            # screen x (the file stores -x)
        y = pos[b][1]
        assert all(abs(pos[t][1] - y) < 0.01 for t in range(b, b + 16)), (win, b)
        assert all(s[t] < s[t + 1] for t in range(b, b + 15)), (win, b, s)
        last = s[b + 13]
        p = (s[b + 13] - s[b + 10]) / 3
        k = COMMA_K
        new = {b + 12: last, b + 11: last - p, b + 10: last - 2 * p,
               b + 9: last - 2 * p - (p + k) / 2,
               b + 7: last - 3 * p - k, b + 6: last - 4 * p - k, b + 5: last - 5 * p - k,
               b + 4: last - 5 * p - k - (p + k) / 2,
               b + 2: last - 6 * p - 2 * k, b + 1: last - 7 * p - 2 * k, b: last - 8 * p - 2 * k}
        for t, nx in new.items():
            moves[struct.pack('<2f', *pos[t])] = struct.pack('<2f', -nx, pos[t][1])
    return moves


def _apply(data, moves, expect):
    pat = re.compile(b'|'.join(re.escape(k) for k in moves))
    counts = {}

    def sub(m):
        counts[m.group()] = counts.get(m.group(), 0) + 1
        return moves[m.group()]
    out = pat.sub(sub, data)
    assert all(counts.get(k, 0) == expect[k] and expect[k] for k in moves), (sorted(expect.values()), counts)
    return out


def apply(over):
    for win in WINDOWS:
        moves = plan(win)
        files = [os.path.join('d', 'win', win, 'mod', win + '.rp2')]
        files += sorted(os.path.relpath(f, PACK) for f in glob.glob(os.path.join(PACK, 'd', 'win', win, 'a01', '*.rp2')))
        for rel in files:
            src = os.path.join(over, rel) if os.path.isfile(os.path.join(over, rel)) else os.path.join(PACK, rel)
            d = open(src, 'rb').read()
            orig = open(os.path.join(PACK, rel), 'rb').read()
            d = _apply(d, moves, {k: orig.count(k) for k in moves})
            dst = os.path.join(over, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(d)
    print('moneyfix: Funds bar and Battle Results money slots moved for "1,234,567M yen"')


if __name__ == '__main__':
    for win in WINDOWS:
        for o, n in plan(win).items():
            ox, oy = struct.unpack('<2f', o)
            nx, _ = struct.unpack('<2f', n)
            print(win, round(-ox, 1), '->', round(-nx, 1), 'y', round(-oy, 1))
