"""Game font d/fnt/font.dat (Battle Orchestra).

Layout (from SLPM_667.63 FUN_00274710 lookup, FUN_002743c0 glyph decode, FUN_002748d0 / FUN_00274bc0 layout):
  u32 table[46]: offset of the glyph list for a Shift-JIS lead byte. Index = lead for lead < 0x81
    (single-byte characters have lead 0 -> table[0], which the original leaves 0 = none),
    lead-0x80 for 0x81-0x86, lead-0x82 for 0x87-0xDF, lead-0xC2 for 0xE0-0xEC, lead-0xC4 for 0xED-0xF9.
  glyph list: records {u8 trail byte (code & 0xFF), u8 ?, u16 record length, RLE bytes...}, ends with a 0 byte.
  RLE: each byte = shade (top 2 bits, 0-3; palette at 0x4a71c0) + run length (low 6 bits), row by row
    over a 32x32 cell.
  Layout: double-byte characters advance 32 units, single-byte ones and space (0x20) 16; 0x8140 is a blank.

  python -X utf8 tools/font.py dump font.dat OUT.png "ＡＢあ..."     (preview glyphs)
"""
import struct
import sys


def lead_index(lead):
    if lead < 0x81:
        return lead
    if lead < 0x87:
        return lead - 0x80
    if lead < 0xE0:
        return lead - 0x82
    if lead < 0xED:
        return lead - 0xC2
    if lead < 0xFA:
        return lead - 0xC4
    return lead - 0xCF


def find(d, code):
    lead, trail = code >> 8, code & 0xFF
    off = struct.unpack_from('<I', d, lead_index(lead) * 4)[0]
    if off == 0 and lead_index(lead) != 0:
        return None
    p = off
    while d[p] != 0:
        if d[p] == trail:
            return p
        p += struct.unpack_from('<H', d, p + 2)[0]
    return None


def decode(d, p):
    px = []
    q = p + 4
    while len(px) < 1024:
        b = d[q]
        q += 1
        px += [b >> 6] * (b & 0x3F)
    return px[:1024], d[p + 1]


def encode(px, trail, b1=0):
    out = bytearray()
    i = 0
    while i < 1024:
        c = px[i]
        n = 1
        while i + n < 1024 and px[i + n] == c and n < 63:
            n += 1
        out.append((c << 6) | n)
        i += n
    return bytes([trail, b1]) + struct.pack('<H', len(out) + 4) + bytes(out)


def dump(d, out, text):
    from PIL import Image
    codes = []
    for ch in text:
        b = ch.encode('cp932')
        codes.append(b[0] if len(b) == 1 else (b[0] << 8) | b[1])
    im = Image.new('L', (34 * len(codes), 32), 40)
    for i, c in enumerate(codes):
        p = find(d, c)
        if p is None:
            print('missing', hex(c))
            continue
        px, b1 = decode(d, p)
        print(hex(c), 'byte1', b1)
        g = Image.new('L', (32, 32))
        g.putdata([v * 85 for v in px])
        im.paste(g, (34 * i, 0))
    im.resize((im.width * 4, 128), Image.NEAREST).save(out)


if __name__ == '__main__':
    if sys.argv[1] == 'dump':
        dump(open(sys.argv[2], 'rb').read(), sys.argv[3], sys.argv[4])


ASCII = ''.join(chr(c) for c in range(0x21, 0x7F))


def render_ascii(ttf, size=30, base=28, cell=16, chars=ASCII, xoff=0, weight_levels=(40, 110, 180)):
    """Render chars with PIL into 32x32 cells (left `cell` columns), 4 shades. Returns {code: px}."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(ttf, size)
    out = {}
    for ch in chars:
        im = Image.new('L', (32 * 4, 32 * 4), 0)
        dr = ImageDraw.Draw(im)
        asc = f.getmetrics()[0]
        w = dr.textlength(ch, font=f)
        x = xoff + (cell - w) / 2
        dr.text((x * 4 / 4, base - asc), ch, font=f, fill=255)
        im = im.crop((0, 0, 32, 32))
        px = []
        for v in im.getdata():
            px.append(0 if v < weight_levels[0] else 1 if v < weight_levels[1] else 2 if v < weight_levels[2] else 3)
        out[ord(ch)] = px
    return out


def add_single_byte(d, glyphs, widths=None):
    """Append a table[0] glyph list (single-byte codes) to the font. Byte 1 of a record = advance width."""
    d = bytearray(d)
    if struct.unpack_from('<I', d, 0)[0]:
        raise SystemExit('font already has single-byte glyphs')
    while len(d) % 4:
        d.append(0)
    off = len(d)
    for code in sorted(glyphs):
        d += encode(glyphs[code], code, (widths or {}).get(code, 16))
    d += b'\0\0\0\0'
    struct.pack_into('<I', d, 0, off)
    return bytes(d)


def replace_glyphs(d, glyphs):
    """Replace double-byte glyphs: glyphs = {code: (px, byte1)}. Each changed lead byte's list is rewritten
    at the end of the file and its table entry repointed (records may change length)."""
    d = bytearray(d)
    for lead in sorted({c >> 8 for c in glyphs}):
        ti = lead_index(lead)
        p = struct.unpack_from('<I', d, ti * 4)[0]
        recs = []
        while d[p] != 0:
            n = struct.unpack_from('<H', d, p + 2)[0]
            code = (lead << 8) | d[p]
            if code in glyphs:
                px, b1 = glyphs[code]
                recs.append(encode(px, d[p], b1))
            else:
                recs.append(bytes(d[p:p + n]))
            p += n
        while len(d) % 4:
            d.append(0)
        struct.pack_into('<I', d, ti * 4, len(d))
        d += b''.join(recs) + b'\0\0\0\0'
    return bytes(d)


def add_list(d, lead, glyphs):
    """Add a glyph list for a lead byte the font has none for: glyphs = {code: (px, byte1)}."""
    d = bytearray(d)
    ti = lead_index(lead)
    if struct.unpack_from('<I', d, ti * 4)[0]:
        raise SystemExit('lead %02X already has glyphs' % lead)
    while len(d) % 4:
        d.append(0)
    struct.pack_into('<I', d, ti * 4, len(d))
    for code in sorted(glyphs):
        px, b1 = glyphs[code]
        d += encode(px, code & 0xFF, b1)
    d += b'\0\0\0\0'
    return bytes(d)


def build(src, dst, ttf, size):
    d = open(src, 'rb').read()
    g = render_ascii(ttf, size)
    open(dst, 'wb').write(add_single_byte(d, g))
