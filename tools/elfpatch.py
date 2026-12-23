"""Patches to the game program SLPM_667.63 (all checked against the original words before writing).

1. Proportional English letters. The two text layout routines (FUN_002748d0 / FUN_00274bc0) advance 32 units for
   a double-byte character and 16 for a single-byte one. The "16" (0x274a28 `addiu s1,zero,16` and 0x274cd0
   `addiu s6,zero,16`) becomes a jump to a few instructions in the code cave that read the advance from a
   256-byte width table (index = the character byte). Space (0x2749b8 / 0x274c60, also 16) gets SPACE_W.
   The story message box (FUN_00379790) draws each character as its own 20x20 sprite and moves 20.0 left
   per character. Its entry (0x37979c) jumps to the cave, which sets CURADV (a float) to 20.0, or for
   0x20-0x7E to width*20/32 from a float table; a space only moves (no glyph). The advance at 0x379854
   reads CURADV instead of the constant 20.0.
   The script reader skips spaces/tabs, so script text writes a space as SPACE_SUB ('`'): every routine above
   treats it as a blank of SPACE_W (no glyph exists for it).
   The story box wraps by itself after 23-25 characters (FUN_00347040, constants 23/24/25): raised to
   997-999 so our own line breaks decide (English lines are wrapped by width in tools/script.py).
2. Code cave: FUN_001f0170 (libtiff LogLuvDecode32, 1060 bytes). Only libtiff's SGILog TIFF set-up
   (0x1f204c) builds its address; the game only loads PNG files, so it never runs. Unused rest = `break`.

  python -X utf8 tools/elfpatch.py ORIG OUT
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'ps2'))
from mipsasm import assemble  # noqa: E402

VA0, FOFF = 0x100000, 0x80
CAVE, CAVE_END = 0x1F0170, 0x1F0170 + 1060
SPACE_W = 8
SPACE_SUB = 0x60   # '`'
# speaker name table ids used by the story scripts (others keep their Japanese names)
NAMES = {1: 'Shinji', 2: 'Rei', 3: 'Asuka', 4: 'Kaworu', 5: 'Misato', 13: 'Kensuke', 15: 'Toji', 17: 'Keel'}


SPEAKER_NAMES = ['Shinji', 'Rei', 'Asuka', 'Kaworu', 'Misato', 'Kensuke', 'Toji', 'Keel', 'Gendo']


def nameplate(ttf=None):
    """The speaker plate draws every character at a fixed 32-unit pitch, so each English name is drawn
    proportionally as a whole and cut into 32-wide slices, stored as glyphs in the user-defined Shift-JIS
    area (0xF040.., = Unicode U+E000.. in cp932); the name is then the string of those slices.
    Returns ({name: string}, {code: (px, byte1)})."""
    glyphs, widths = english_glyphs(ttf or DEFAULT_TTF)
    names, out = {}, {}
    n = 0
    for name in SPEAKER_NAMES:
        total = sum(widths[ord(c)] for c in name) - GAP + 1
        cells = (total + 31) // 32
        W = cells * 32
        line = [0] * (32 * W)
        x = (W - total) // 2
        for c in name:
            g = glyphs[ord(c)]
            for yy in range(32):
                for xx in range(32):
                    v = g[yy * 32 + xx]
                    if v and 0 <= x + xx < W:
                        line[yy * W + x + xx] = max(line[yy * W + x + xx], v)
            x += widths[ord(c)]
        st = ''
        for k in range(cells):
            ch = chr(0xE000 + n)
            n += 1
            code = int.from_bytes(ch.encode('cp932'), 'big')
            out[code] = ([line[yy * W + k * 32 + xx] for yy in range(32) for xx in range(32)], 2)
            st += ch
        names[name] = st
    return names, out


def fullwidth(s):
    return ''.join('\u3000' if c == ' ' else chr(ord(c) + 0xFEE0) if 0x21 <= ord(c) < 0x7F else c for c in s)


DEFAULT_TTF = os.path.join(HERE, 'fonts', 'CabinCondensed-Bold.ttf')
FONT_SIZE, BASELINE, GAP = 30, 27, 2   # Cabin Condensed Bold; cap height ~20 px of the 32 px cell


def english_glyphs(ttf):
    """Glyphs for 0x21-0x7E, drawn from the left edge of the cell; widths = ink width + GAP."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(ttf, FONT_SIZE)
    asc = f.getmetrics()[0]
    glyphs, widths = {}, {}
    for c in range(0x21, 0x7F):
        if c == SPACE_SUB:     # blank glyph: the staff roll's renderer draws it instead of treating it as space
            glyphs[c], widths[c] = [0] * 1024, SPACE_W
            continue
        ch = chr(c)
        im = Image.new('L', (64, 32), 0)
        ImageDraw.Draw(im).text((8, BASELINE - asc), ch, font=f, fill=255)
        box = im.getbbox()
        x0, x1 = (box[0], box[2]) if box else (8, 12)
        cell = Image.new('L', (32, 32), 0)
        cell.paste(im.crop((x0, 0, min(x1, x0 + 31), 32)), (1, 0))
        glyphs[c] = [0 if v < 40 else 1 if v < 110 else 2 if v < 180 else 3 for v in cell.tobytes()]
        widths[c] = min(31, (x1 - x0) + 1 + GAP)
    return glyphs, widths


def width_table(widths):
    t = bytearray([16] * 256)
    t[0x20] = SPACE_W
    t[SPACE_SUB] = SPACE_W
    for c, w in widths.items():
        t[c] = w
    return bytes(t)


def patch(d, va, old, new):
    o = va - VA0 + FOFF
    cur = struct.unpack_from('<I', d, o)[0]
    if cur != old:
        raise SystemExit('unexpected word at %x: %08x (expected %08x)' % (va, cur, old))
    struct.pack_into('<I', d, o, new)


MONEY_SPLITS = (            # (split code, vtable offset, digit-count offset) - see tools/moneyfix.py
    (0x3892C8, 36, 16),     # Shop & Gallery Funds bar (d/win/069)
    (0x38C254, 20, 12),     # Battle Results, five amounts (d/win/051)
    (0x38C520, 20, 12),
    (0x38C990, 20, 12),
    (0x38CE34, 20, 12),
    (0x38D134, 20, 12))


def money_groups(d, cave):
    """Money in millions with commas on the picture-digit displays (Funds bar, Battle Results).
    Each display splits the amount (in units of 10,000 yen) into Japanese 4-digit groups (兆/億/万) for three
    digit objects. Now: millions = amount / 100, split into three 3-digit groups; each set call goes through a
    helper that runs the digit object with 3 digits (count field 3 for the call, 4 again after, so freeing it is
    unchanged) and hides its 4th slot. The game's own show/hide of the 兆/億 pictures (now commas) already
    matches: first comma if the top group is not 0, second if the top or middle group is not 0."""
    helper = """
    helperF:
        addiu t8, zero, 16
        b common
        addiu t7, zero, 36
    helperR:
        addiu t8, zero, 12
        addiu t7, zero, 20
    common:
        addiu sp, sp, -48
        sd ra, 0(sp)
        sd s0, 8(sp)
        sd s1, 16(sp)
        addu s0, a0, zero
        addu s1, a0, t8
        addiu t0, zero, 3
        sw t0, 0(s1)
        addu t9, a0, t7
        lw t9, 0(t9)
        lw t9, 16(t9)
        jalr t9
        nop
        addiu t0, zero, 4
        sw t0, 0(s1)
        lw v0, 0(s0)
        lw v0, 12(v0)
        lbu v1, 100(v0)
        ori v1, v1, 1
        sb v1, 100(v0)
        lw a0, 0(v0)
        lbu v1, 2(a0)
        andi v1, v1, 0xfb
        sb v1, 2(a0)
        ld s1, 16(sp)
        ld s0, 8(sp)
        ld ra, 0(sp)
        jr ra
        addiu sp, sp, 48
    """
    cave = (cave + 15) & ~15
    code, lab = assemble(helper, origin=cave, ee=True)
    assert cave + len(code) <= 0x3890BC
    o = cave - VA0 + FOFF
    d[o:o + len(code)] = code
    names = 'zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9'.split()
    for start, vt, cnt in MONEY_SPLITS:
        w = lambda va: struct.unpack_from('<I', d, va - VA0 + FOFF)[0]     # noqa: E731
        assert w(start) == 0x24052710 and w(start + 4) == 0x0C04B4A6 and w(start + 0x30) & 0xFFFF07FF == 0x10
        x = names[w(start + 8) >> 21 & 31]                 # daddu a0, X, zero
        low = names[w(start + 0x0C) >> 11 & 31]            # dsll32 LOW, v0, 0
        mid = names[w(start + 0x30) >> 11 & 31]            # mfhi MID
        last = w(start + 0x64)
        assert last & 0xFFFF07FF == 0x00430021              # addu HIGH, v0, v1
        high = names[last >> 11 & 31]
        split = f"""
            addiu t0, zero, 100
            divu {x}, t0
            nop
            nop
            mflo t1
            addiu t0, zero, 1000
            divu t1, t0
            nop
            nop
            mfhi {low}
            mflo t1
            divu t1, t0
            nop
            nop
            mfhi {mid}
            mflo {high}
        """ + "nop\n" * 10
        sc, _ = assemble(split, origin=start, ee=True)
        assert len(sc) == 0x68
        d[start - VA0 + FOFF:start - VA0 + FOFF + 0x68] = sc
        calls = [va for va in range(start + 0x68, start + 0x68 + 0x200, 4)
                 if w(va) == 0x8C990000 | vt and w(va + 4) == 0x8F390010 and w(va + 8) == 0x0320F809][:3]
        assert len(calls) == 3 and calls[2] - calls[0] < 0x60, [hex(c) for c in calls]
        target = lab['helperF' if vt == 36 else 'helperR']
        for va in calls:
            jal, _ = assemble('nop\nnop\njal %d' % target, origin=va, ee=True)
            d[va - VA0 + FOFF:va - VA0 + FOFF + 12] = jal


def apply(src, dst, ttf=os.path.join(HERE, 'fonts', 'CabinCondensed-Bold.ttf')):
    d = bytearray(open(src, 'rb').read())
    _, widths = english_glyphs(ttf)
    asm = """
    wa:                         # FUN_002748d0: char in s0, advance -> s1
        la at, WIDTHS
        addu at, at, s0
        lbu s1, 0(at)
        j 0x274a30
        nop
    wb:                         # FUN_00274bc0: char in s2, advance -> s6
        la at, WIDTHS
        addu at, at, s2
        lbu s6, 0(at)
        j 0x274cd8
        nop
    fa:                         # FUN_002748d0 after reading a 2-byte char (s0): full-width 0-9 A-Z a-z
        addiu v1, s0, -0x824F   #   get the width of the ASCII character
        sltiu v0, v1, 10
        bne v0, zero, fa_hit
        addiu v1, v1, 0x30
        addiu v1, s0, -0x8260
        sltiu v0, v1, 26
        bne v0, zero, fa_hit
        addiu v1, v1, 0x41
        addiu v1, s0, -0x8281
        sltiu v0, v1, 26
        beq v0, zero, fa_out
        addiu v1, v1, 0x61
    fa_hit:
        la v0, WIDTHS
        addu v0, v0, v1
        lbu s1, 0(v0)
    fa_out:
        j 0x274a30
        nop
    fb:                         # same for FUN_00274bc0 (char s2, advance s6)
        addiu v1, s2, -0x824F
        sltiu v0, v1, 10
        bne v0, zero, fb_hit
        addiu v1, v1, 0x30
        addiu v1, s2, -0x8260
        sltiu v0, v1, 26
        bne v0, zero, fb_hit
        addiu v1, v1, 0x41
        addiu v1, s2, -0x8281
        sltiu v0, v1, 26
        beq v0, zero, fb_out
        addiu v1, v1, 0x61
    fb_hit:
        la v0, WIDTHS
        addu v0, v0, v1
        lbu s6, 0(v0)
    fb_out:
        j 0x274cd8
        nop
    cc:                         # FUN_00379790 entry; delay slot (sq s0) already done
        sq s1, 16(sp)
        move s0, a0
        andi a0, a1, 0xffff
        la t0, CURADV
        addiu at, a0, -32
        sltiu at, at, 96
        beq at, zero, cc_dbl
        nop
        sll at, a0, 2
        la v1, ADVF
        addu at, at, v1
        lw v1, -128(at)
        sw v1, 0(t0)
        addiu at, zero, 32
        beq a0, at, cc_space
        addiu at, zero, 96
        bne a0, at, cc_go
        nop
    cc_space:
        lwc1 f1, 120(s0)        # space: move only
        lwc1 f0, 0(t0)
        .word 0x46000801        # sub.s f0, f1, f0
        j 0x379868
        swc1 f0, 120(s0)
    cc_dbl:                     # 2-byte: full-width 0-9 A-Z a-z get the ASCII character's advance
        addiu v1, a0, -0x824F
        sltiu at, v1, 10
        bne at, zero, cc_fw
        addiu v1, v1, 0x10      # (digit - 0x20)
        addiu v1, a0, -0x8260
        sltiu at, v1, 26
        bne at, zero, cc_fw
        addiu v1, v1, 0x21      # (letter - 0x20)
        addiu v1, a0, -0x8281
        sltiu at, v1, 26
        bne at, zero, cc_fw
        addiu v1, v1, 0x41
        lui v1, 0x41a0          # 20.0
        j cc_go
        sw v1, 0(t0)
    cc_fw:
        sll v1, v1, 2
        la at, ADVF
        addu at, at, v1
        lw v1, 0(at)
        sw v1, 0(t0)
    cc_go:
        j 0x3797ac
        addiu v1, zero, 10      # as the original code left it
    .align 4
    CURADV:
        .word 0x41a00000
    ADVF:
    """
    advf = b''.join(struct.pack('<f', (SPACE_W if c in (0x20, SPACE_SUB) else widths.get(c, 16)) * 20.0 / 32)
                    for c in range(0x20, 0x80))
    code, labels = assemble(asm, origin=CAVE, ee=True, extern={'WIDTHS': 0})      # pass 1: sizes
    widths_va = labels['ADVF'] + len(advf)
    code, labels = assemble(asm, origin=CAVE, ee=True, extern={'WIDTHS': widths_va})
    assert labels['ADVF'] == CAVE + len(code)
    code = bytes(code) + advf + width_table(widths)
    # speaker names (name table at 0x4aa300, pointers at 0x4804c0 + 4*id): the script's speaker tags must
    # match them, so both use full-width English (tools/script.py SPEAKERS)
    name_ptrs = {}
    for cid, name in NAMES.items():
        b = nameplate()[0][name].encode('cp932') + b'\0'
        old = struct.unpack_from('<I', d, 0x4804C0 + 4 * cid - VA0 + FOFF)[0]
        room = {0x4aa360: 16, 0x4aa390: 16}.get(old, 8)
        if len(b) <= room:
            name_ptrs[cid] = (old, b)
        else:
            name_ptrs[cid] = (CAVE + len(code), b)
            code += b
    assert CAVE + len(code) <= CAVE_END, hex(CAVE + len(code))
    o = CAVE - VA0 + FOFF
    blob = code + b'\x0d\x00\x00\x00' * ((CAVE_END - CAVE - len(code)) // 4)   # break
    d[o:o + len(blob)] = blob
    j = lambda t: 0x08000000 | (t >> 2)  # noqa: E731
    patch(d, 0x274A28, 0x24110010, j(labels['wa']))
    patch(d, 0x274CD0, 0x24160010, j(labels['wb']))
    patch(d, 0x2749B8, 0x24110010, 0x24110000 | SPACE_W)
    patch(d, 0x274C60, 0x24160010, 0x24160000 | SPACE_W)
    patch(d, 0x37979C, 0x7FB10010, j(labels['cc']))
    patch(d, 0x274A1C, 0x10000004, j(labels['fa']))
    patch(d, 0x274CC4, 0x10000004, j(labels['fb']))
    for cid, (va, b) in name_ptrs.items():
        o = va - VA0 + FOFF
        if va < CAVE_END:
            pass                                   # already inside the cave blob
        else:
            d[o:o + len(b)] = b
        struct.pack_into('<I', d, 0x4804C0 + 4 * cid - VA0 + FOFF, va)
    for va, old in ((0x3474B8, 0x24030017), (0x347530, 0x24030018), (0x347524, 0x24030019),
                    (0x347564, 0x24030019), (0x347570, 0x2C630019)):
        patch(d, va, old, (old & 0xFFFF0000) | (old & 0xFFFF) + 974)          # 23/24/25 -> 997/998/999
    # story typing speed: after each letter FUN_00347040 waits 8 frames (258(obj) = 8, counted down per frame).
    # English lines have ~3x the letters of the Japanese, so 2 (3 frames per letter, ~20 a second).
    patch(d, 0x347644, 0x24040008, 0x24040000 | int(os.environ.get('TYPE_DELAY', '2')))
    cur = labels['CURADV']
    patch(d, 0x379854, 0x3C0341A0, 0x3C030000 | ((cur + 0x8000) >> 16))      # lui v1, %hi(CURADV)
    patch(d, 0x379858, 0x44830000, 0xC4600000 | (cur & 0xFFFF))              # lwc1 f0, %lo(CURADV)(v1)
    # shop prices: unit strings appended after the number (FUN_00388f..): English
    for va, old, new in ((0x4AB7B0, '兆', 'T '), (0x4AB7B8, '億', '00M'), (0x4AB7C0, '千万', '0M'),
                         (0x4AB7C8, '円', ' yen'), (0x4AB7D0, '未購入', 'Locked')):
        o = va - VA0 + FOFF
        ob = old.encode('cp932') + b'\0'
        assert bytes(d[o:o + len(ob)]) == ob, old
        nb = new.encode('ascii') + b'\0'
        assert len(nb) <= 8
        d[o:o + 8] = nb.ljust(8, b'\0')
    # memory card slot names put in for %m in the save messages (FUN_0033bc.., copied into a 20-byte buffer)
    for va, old, new, room in ((0x4AA028, '差込口１', 'slot 1', 16), (0x4AA038, '差込口１―Ａ', 'slot 1-A', 24)):
        o = va - VA0 + FOFF
        ob = old.encode('cp932') + b'\0'
        assert bytes(d[o:o + len(ob)]) == ob, old
        d[o:o + room] = (new.encode('ascii') + b'\0').ljust(room, b'\0')
    # unlock pop-ups (FUN_0033ac..-0033b2..) and the delete-data card message (FUN_0033bc..), fixed-size fields
    for va, old, new, room in (
            (0x4A9F40, '参号機が使用可能になりました', 'Unit-03 can now be used.', 32),
            (0x4A9F60, '新商品入荷\n\n%s', 'New item!\n\n%s', 16),
            (0x4A9F70, '四号機が使用可能になりました', 'Unit-04 can now be used.', 32),
            (0x4A9F90, 'ストーリーに新たな機体が追加されました', 'A new unit has been added\nto Story Mode.', 64),
            (0x4A9FE0, '%mにメモリーカード（ＰＳ２）が\n差されていません\n\n削除処理を終了します',
             'There is no memory card (PS2)\ninserted in %m.\n\nDeletion cancelled.', 72)):
        o = va - VA0 + FOFF; ob = old.encode('cp932') + b'\0'
        assert bytes(d[o:o + len(ob)]) == ob, old
        nb = new.encode('ascii') + b'\0'
        assert len(nb) <= room, new
        d[o:o + room] = nb.ljust(room, b'\0')
    # shop money (FUN_00388cd0(obj, value, slot)): the game writes value (in 10-million-yen units) as
    # 兆/億/千万/円 groups. Rewritten in place: value*10 = millions, with thousands commas: "20,050M yen"
    # (0 -> "0 yen"), then the same text call as before (FUN_0036fe30(obj->[84][slot+6], text)).
    shop = """
        addiu sp, sp, -96
        sd ra, 80(sp)
        addiu t2, sp, 32
        addiu t4, zero, 48
        bne a1, zero, nz
        nop
        sb t4, 0(t2)
        addiu t2, t2, 1
        b rev_done
        addiu t9, zero, 0
    nz:
        sb t4, 0(t2)
        addiu t2, t2, 1
        addiu t7, zero, 1
        addiu t5, zero, 10
        addu t0, a1, zero
        addiu t9, zero, 1
    loop:
        beq t0, zero, rev_done
        nop
        divu t0, t5
        mfhi t6
        mflo t0
        addiu at, zero, 3
        bne t7, at, nocomma
        nop
        addiu t4, zero, 44
        sb t4, 0(t2)
        addiu t2, t2, 1
        addu t7, zero, zero
    nocomma:
        addiu t6, t6, 48
        sb t6, 0(t2)
        addiu t2, t2, 1
        b loop
        addiu t7, t7, 1
    rev_done:
        addu t1, sp, zero
        addiu t3, sp, 32
    copy:
        addiu t2, t2, -1
        lb t4, 0(t2)
        sb t4, 0(t1)
        bne t2, t3, copy
        addiu t1, t1, 1
        beq t9, zero, noM
        addiu t4, zero, 77
        sb t4, 0(t1)
        addiu t1, t1, 1
    noM:
        addiu t4, zero, 32
        sb t4, 0(t1)
        addiu t4, zero, 121
        sb t4, 1(t1)
        addiu t4, zero, 101
        sb t4, 2(t1)
        addiu t4, zero, 110
        sb t4, 3(t1)
        sb zero, 4(t1)
        lw v1, 84(a0)
        beq v1, zero, nullp
        addu t8, zero, zero
        addiu v0, a2, 6
        sll v0, v0, 2
        addu v0, v1, v0
        lw t8, 0(v0)
    nullp:
        addu a0, t8, zero
        jal 0x36fe30
        addu a1, sp, zero
        ld ra, 80(sp)
        jr ra
        addiu sp, sp, 96
    """
    code, _ = assemble(shop, origin=0x388CD0, ee=True)
    assert len(code) <= 0x3890BC - 0x388CD0
    o = 0x388CD0 - VA0 + FOFF
    assert struct.unpack_from('<I', d, o)[0] == 0x27BDFF30 and struct.unpack_from('<I', d, 0x38908C - VA0 + FOFF)[0] == 0x0C0DBF8C
    d[o:o + len(code)] = code
    money_groups(d, 0x388CD0 + len(code))
    # save title for the PS2 browser, built by FUN_0033f0d0: it sprintf's line 1 (0x4AA1C0, 32-byte field) and
    # line 2 (0x4AA1E0, 24) into 32-byte stack buffers, then "%s%s" (0x4AA1F8) into icon.sys+0xC0 and stores
    # strlen(line 1) as the line break. English line 2 is too long for that, so: the whole title goes in the
    # 56 bytes at 0x4AA1C0 (used only here), the two line copies are skipped, the final sprintf uses the title
    # itself as its format (no '%' in it) and the line break is a constant.
    fw = lambda t: ''.join('\u3000' if c == ' ' else chr(ord(c) + 0xFEE0) for c in t).encode('cp932')
    l1, l2 = fw('Evangelion'), fw('Battle Orchestra')
    o = 0x4AA1C0 - VA0 + FOFF
    assert bytes(d[o:o + 6]) == '新世紀'.encode('cp932') and bytes(d[o + 0x38:o + 0x3D]) == b'%s%s\0'
    t = l1 + l2 + b'\0'
    assert len(t) <= 0x38 and b'%' not in t
    d[o:o + 0x38] = t.ljust(0x38, b'\0')
    patch(d, 0x33F0EC, 0x0C049E72, 0)                     # sprintf(line 1) -> nop
    patch(d, 0x33F0FC, 0x0C049E72, 0)                     # sprintf(line 2) -> nop
    patch(d, 0x33F110, 0x24A5A1F8, 0x24A5A1C0)            # format = our title
    patch(d, 0x33F13C, 0x0C04A09C, 0x00628824)            # (strlen call) -> and s1, v1, v0
    patch(d, 0x33F140, 0x00628824, 0x24020000 | len(l1))  # li v0, line-break offset
    open(dst, 'wb').write(d)


if __name__ == '__main__':
    apply(sys.argv[1], sys.argv[2])
