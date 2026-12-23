"""Battle voice subtitles: small English lines at the bottom of the screen while a battle voice clip plays.
(Adapted from D:\\claude\\Gatchaman PS2\\tools\\voicesubs.py; see NOTES.md "Battle voice subtitles".)

How it works:
- Every battle voice starts in FUN_0033ce10(voice object, path "1:d/snd/vce/NAME.vag", flag). Hook VOICE:
  its first two instructions jump to our code, which hashes the path, looks it up in our table and, if the
  clip has a subtitle, remembers the record and the start time (COP0 Count, the 294.912 MHz cycle counter;
  clips are at most ~11 s, the counter wraps after 14.5 s).
- Once per frame the game's swap routine FUN_00217228 appends the flip command (0x40/0x41) to its GS
  command list (0x217320..). Everything already in that list is the frame's drawing (in battle the list is
  also flushed part-way through the frame by FUN_00218a60, so hooking the submit routine would not work).
  Hook DRAW jumps to our code there: while a subtitle is due, it fills in a letters packet (two buffers,
  used alternately: the previous list may still be running) and appends two "GIF DMA, normal mode"
  commands (FUN_00216ee0(address, qwc << 12 | 2)), so the GS draws our text after the frame's drawing and
  before the flip, in the game's own order and timing. Then it does the replaced instructions and goes on.
- Drawing uses context 2 only (FRAME_2 = the buffer this frame is drawn into, taken from the display
  environment the flip will show), so the game's context-1 state is untouched. The font (4-bit, 256x256)
  and its palette are uploaded every time into the last pages of the Z buffer (pages 340-349), which hold
  nothing once the frame is drawn (the game rebuilds Z every frame).
- Our block is loaded at 0x4DB900 (the old end of the program) by the ELF's second, empty, program header;
  the heap start (SetupHeap), newlib's sbrk start and the game's memory-pool size move up past it.

  python -X utf8 tools/voicesubs.py preview OUT.png     picture of the subtitles as they will look
  python -X utf8 tools/voicesubs.py check               sizes
Used by build.py: apply(elf_path) after elfpatch.

Lines: script/battle_voices.tsv (clip, japanese, english[, note]; "|" forces a line break; empty english =
no subtitle). VS_TEST=names: every battle clip shows its own name (test of the mechanism).
"""
import csv
import os
import struct
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
from mipsasm import assemble  # noqa: E402

LINES = os.path.join(ROOT, "script", "battle_voices.tsv")
FONT = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf")
VCE_PREFIX = "1:d/snd/vce/"

VA0, FOFF = 0x100000, 0x80
BLOCK = 0x4DB900            # old end of the program (bss end)
BLOCK_MAX = 0x10000
NEW_END = BLOCK + BLOCK_MAX
VOICE_FN = 0x33CE10         # FUN_0033ce10 (addiu sp,-64 / sd ra,48(sp) / ...)
VOICE3_AT = 0x342BA8        # in FUN_00342b30: daddu a1,s1 / mov.s f12,f20 (kept in the jump's delay slot)
VOICE2_AT = 0x342CCC        # in FUN_00342c30 (Sound Library voices, 3 menu voices): daddu a1,s0 / jal 0x25f780
DRAW_AT = 0x217320          # andi v1, s1, 1 / beq v1, zero, 0x217340 / sb v0, -29416(gp) (flip append)
EVEN, ODD = 0x217340, 0x21732C
APPEND = 0x216EE0
CYCLES = 294912000          # EE clock (COP0 Count rate)

SCREEN_W, SCREEN_H = 640, 448
FONT_PX = 19                # letter size in screen pixels
OUTLINE = 2
CELL_H = 25
LINE_H = 21
BOTTOM = 384                # lowest text row: above the warning ticker and Practice counters (393-425)
MAX_W = 540
TEX_W, TEX_H = 256, 256
TBP = 344 * 32              # font: Z-buffer pages 344-347
CBP = 343 * 32              # palette: page 343
MAX_CHARS = 140


def clip_seconds(clip):
    p = os.path.join(ROOT, "work", "audio", "battle", clip + ".wav")
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


def load_lines():
    if "names" in os.environ.get("VS_TEST", ""):
        lst = open(os.path.join(ROOT, "work", "audio", "battle_list.txt")).read().split()
        return [(c, c.replace("_", " ")) for c in lst]
    out = []
    if not os.path.exists(LINES):
        return out
    with open(LINES, encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="\t"):
            if len(row) >= 3 and row[0] and not row[0].startswith("#") and row[2].strip():
                out.append((row[0].strip(), row[2].strip()))
    return out


# ---------------------------------------------------------------- font
def render_glyphs(chars):
    """-> {char: (4-bit index array CELL_H x W, advance)}; index 0 transparent, 1-3 outline, 4-15 white ramp."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(FONT, FONT_PX * 2)
    asc, desc = f.getmetrics()
    out = {}
    for ch in chars:
        if ch == " ":
            out[ch] = (np.zeros((CELL_H, 1), np.uint8), int(f.getlength(" ") / 2) + 1)
            continue
        w = int(f.getlength(ch)) + 4 * OUTLINE + 4
        h = asc + desc + 4 * OUTLINE
        fill = Image.new("L", (w, h), 0)
        line = Image.new("L", (w, h), 0)
        o = 2 * OUTLINE
        ImageDraw.Draw(fill).text((o, o), ch, font=f, fill=255)
        ImageDraw.Draw(line).text((o, o), ch, font=f, fill=255, stroke_width=2 * OUTLINE, stroke_fill=255)
        size = (max(1, w // 2), max(1, h // 2))
        fa = np.asarray(fill.resize(size, Image.LANCZOS), np.float32) / 255
        la = np.asarray(line.resize(size, Image.LANCZOS), np.float32) / 255
        idx = np.zeros(fa.shape, np.uint8)
        idx[la > 0.15] = 1
        idx[la > 0.4] = 2
        idx[la > 0.7] = 3
        fi = np.clip(np.round(fa * 12), 0, 12).astype(np.uint8)
        idx[fi > 0] = 3 + fi[fi > 0]
        cols = np.nonzero(idx.any(0))[0]
        x0, x1 = (cols[0], cols[-1] + 1) if len(cols) else (0, 1)
        cell = np.zeros((CELL_H, x1 - x0), np.uint8)
        rows = min(CELL_H, idx.shape[0])
        cell[:rows] = idx[:rows, x0:x1]
        adv = int(round(f.getlength(ch) / 2))
        out[ch] = (cell, adv)
    return out


def palette():
    """16 CT32 colours (PS2 alpha 0..0x80)."""
    pal = [(0, 0, 0, 0), (0, 0, 0, 0x30), (0, 0, 0, 0x58), (0, 0, 0, 0x78)]
    for i in range(1, 13):
        v = int(255 * i / 12)
        pal.append((v, v, v, 0x80))
    return pal


def build_atlas(glyphs):
    atlas = np.zeros((TEX_H, TEX_W), np.uint8)
    place = {}
    x = y = 0
    for ch in sorted(glyphs):
        cell, adv = glyphs[ch]
        w = cell.shape[1]
        if x + w + 1 > TEX_W:
            x, y = 0, y + CELL_H + 1
        if y + CELL_H > TEX_H:
            raise SystemExit("voicesubs: font atlas full")
        atlas[y:y + CELL_H, x:x + w] = cell
        place[ch] = (x, y, w, adv)
        x += w + 1
    return atlas, place


# ---------------------------------------------------------------- layout
def width(s, place):
    return sum(place[c][3] for c in s) + 2 * OUTLINE


def wrap(text, place, maxw=MAX_W):
    lines = []
    for part in text.split("|"):
        cur = ""
        for wd in part.split(" "):
            t = (cur + " " + wd).strip()
            if cur and width(t, place) > maxw:
                lines.append(cur)
                cur = wd
            else:
                cur = t
        lines.append(cur)
    return lines


def layout(text, place):
    """-> [(x, y, chars)] in screen pixels (640x448 frame)."""
    lines = wrap(text, place)
    top = BOTTOM - len(lines) * LINE_H
    return [((SCREEN_W - width(s, place)) // 2 + OUTLINE, top + i * LINE_H, s) for i, s in enumerate(lines)]


# ---------------------------------------------------------------- GS packet pieces
def giftag(nloop, eop=0, pre=0, prim=0, flg=0, nreg=1, regs=0xE):
    lo = nloop | eop << 15 | pre << 46 | prim << 47 | flg << 58 | nreg << 60
    return struct.pack("<QQ", lo, regs)


def ad(*pairs, eop=0):
    return giftag(len(pairs), eop=eop) + b"".join(struct.pack("<QQ", v, r) for r, v in pairs)


def image(data, eop=0):
    return giftag(len(data) // 16, flg=2, eop=eop) + data


PRIM_TXT = 6 | 1 << 4 | 1 << 6 | 1 << 8 | 1 << 9    # sprite, texture, alpha blend, UV, context 2


def static_packet(atlas):
    """Font + palette upload and texture setup (context 2); the same every frame."""
    used = int(np.nonzero(atlas.any(axis=1))[0].max()) + 1 if atlas.any() else 2
    used = (used + 1) & ~1                                              # only the rows holding letters
    flat = atlas[:used].reshape(-1)
    tex = bytes((int(flat[i]) | int(flat[i + 1]) << 4) for i in range(0, len(flat), 2))
    pal = b"".join(struct.pack("<4B", *c) for c in palette())
    up = ad((0x50, (TBP << 32) | (TEX_W // 64) << 48 | 0x14 << 56), (0x51, 0), (0x52, TEX_W | used << 32),
            (0x53, 0))
    clut = ad((0x50, (CBP << 32) | 1 << 48 | 0 << 56), (0x51, 0), (0x52, 8 | 2 << 32), (0x53, 0))
    tw, th = TEX_W.bit_length() - 1, TEX_H.bit_length() - 1
    tex0 = TBP | (TEX_W // 64) << 14 | 0x14 << 20 | tw << 26 | th << 30 | 1 << 34 | 1 << 35 | CBP << 37 | 1 << 61
    setup = ad((0x3F, 0), (0x07, tex0), eop=1)                         # TEXFLUSH, TEX0_2 (loads the palette)
    return up + image(tex) + clut + image(pal) + setup


def dyn_template():
    """Per-frame part: context-2 environment (FRAME_2 / ZBUF_2 filled in), then the letters."""
    head = ad((0x4D, 0),                                                # FRAME_2 (patched each frame)
              (0x4F, 0x118 | 0xA << 24 | 1 << 32),                     # ZBUF_2: game's Z, never written
              (0x19, 0),                                                # XYOFFSET_2 = 0
              (0x41, 0 | (SCREEN_W - 1) << 16 | 0 << 32 | (SCREEN_H - 1) << 48),   # SCISSOR_2
              (0x48, 1 << 16 | 1 << 17),                                # TEST_2: Z test on, always pass
              (0x43, 0x44),                                             # ALPHA_2: (Cs-Cd)*As+Cd
              (0x15, 0),                                                # TEX1_2: nearest
              (0x09, 0),                                                # CLAMP_2
              (0x4B, 0),                                                # FBA_2
              (0x00, PRIM_TXT), (0x01, 0x80 | 0x80 << 8 | 0x80 << 16 | 0x80 << 24))  # PRIM, RGBAQ
    frame_off = 16 + 0                                                  # data of FRAME_2
    tag_off = len(head)
    head += giftag(0, eop=1, flg=1, nreg=4, regs=0x5353)               # REGLIST: UV XYZ2 UV XYZ2
    return head, frame_off, tag_off, len(head)


# ---------------------------------------------------------------- program
LOOKUP = """    li    t1, 5381
%(P)s_loop:
    lbu   t2, 0(t0)
    beq   t2, zero, %(P)s_look
    sll   t3, t1, 5
    addu  t1, t3, t1
    xor   t1, t1, t2
    b     %(P)s_loop
    addiu t0, t0, 1
%(P)s_look:
    la    t3, HASHES
    li    t4, %(NREC)d
%(P)s_next:
    beq   t4, zero, %(P)s_out
    lw    t5, 0(t3)
    beq   t5, t1, %(P)s_hit
    addiu t4, t4, -1
    b     %(P)s_next
    addiu t3, t3, 8
%(P)s_hit:
    lw    t6, 4(t3)
    la    t7, STATE
    .word 0x40084800                # mfc0 t0, Count
    sw    t0, 4(t7)
    sw    t6, 0(t7)
"""


def code(L):
    L = dict(L)
    return ("""
voice:                              # from FUN_0033ce10: a1 = path; t-registers, v0, v1 free
    move  t0, a1
""" + LOOKUP % dict(P="vh", NREC=L["NREC"]) + """vh_out:
    addiu sp, sp, -64
    sd    ra, 48(sp)
    j     %(VOICE_BACK)d
    nop

voice2:                             # from FUN_00342c30 (Sound Library, menu voices): s0 = path, file exists
    move  t0, s0
""" + LOOKUP % dict(P="v2", NREC=L["NREC"]) + """v2_out:
    move  a1, s0                    # the instructions we replaced, then back after them
    jal   %(PLAY2)d
    addiu a2, zero, 1
    j     %(VOICE2_BACK)d
    nop

voice3:                             # from FUN_00342b30 (the same player's delayed start): s1 = path
    move  t0, s1
""" + LOOKUP % dict(P="v3", NREC=L["NREC"]) + """v3_out:
    move  a1, s1                    # the instruction we replaced (the one after it ran in our jump's slot)
    j     %(VOICE3_BACK)d
    nop

draw:                               # from the swap routine just before it appends the flip; s0 = env, s1 = flip no.
    la    t0, STATE
    lw    t1, 0(t0)
    beq   t1, zero, dr_go
    nop
    .word 0x40024800                # mfc0 v0, Count
    lw    t3, 4(t0)
    subu  v0, v0, t3
    lw    t4, 0(t1)                 # duration in cycles
    sltu  t5, v0, t4
    %(HOLD)s
    bne   t5, zero, dr_draw
    nop
    sw    zero, 0(t0)
dr_go:                              # the instructions we replaced: v0 = 1 on both paths
    li    v0, 1
    sb    v0, -29416(gp)
    andi  v1, s1, 1
    beq   v1, zero, dr_even
    nop
    j     %(ODD)d
    nop
dr_even:
    j     %(EVEN)d
    nop
dr_draw:
    addiu sp, sp, -64
    sd    ra, 0(sp)
    sd    s2, 8(sp)
    sd    s3, 16(sp)
    sd    s4, 24(sp)
    move  s4, t1                    # record
    # which letters buffer
    lw    t2, 8(t0)
    xori  t2, t2, 1
    sw    t2, 8(t0)
    la    s2, DYN0
    beq   t2, zero, dr_buf
    nop
    la    s2, DYN1
dr_buf:
    # FRAME_2 from the display environment this frame will be shown with (DISPFB at +0x10 of env n&1)
    andi  t3, s1, 1
    sll   t4, t3, 5
    sll   t3, t3, 3
    addu  t3, t3, t4                # * 0x28
    addu  t3, t3, s0
    lw    t3, 0x10(t3)              # DISPFB: FBP 0-8, FBW 9-14, PSM 15-19
    andi  t4, t3, 0x1ff
    srl   t5, t3, 9
    andi  t5, t5, 0x3f
    sll   t5, t5, 16
    or    t4, t4, t5
    srl   t5, t3, 15
    andi  t5, t5, 0x1f
    sll   t5, t5, 24
    or    t4, t4, t5
    sw    t4, %(FRAMEOFF)d(s2)
    # letters
    addiu t9, s2, %(LETTERS)d
    move  t8, zero
    lhu   t7, 4(s4)                 # lines
    addiu s3, s4, 8
dr_line:
    beq   t7, zero, dr_lines_done
    lhu   t4, 0(s3)                 # x
    lhu   t5, 2(s3)                 # y
    lhu   t6, 4(s3)                 # n
    addiu s3, s3, 6
dr_chr:
    beq   t6, zero, dr_chr_done
    lbu   t1, 0(s3)                 # glyph number (one byte)
    sll   t1, t1, 3
    la    t2, GLYPHS
    addu  t2, t2, t1
    lhu   a0, 0(t2)                 # u
    lhu   a1, 2(t2)                 # v
    lhu   a2, 4(t2)                 # w
    lhu   a3, 6(t2)                 # advance
    sltiu t1, a2, 2
    bne   t1, zero, dr_chr_next
    sll   t1, a0, 4
    sll   t2, a1, 4
    sll   t2, t2, 16
    or    t1, t1, t2
    sw    t1, 0(t9)                 # UV0
    sw    zero, 4(t9)
    sll   t1, t4, 4
    sll   t2, t5, 4
    sll   t2, t2, 16
    or    t1, t1, t2
    sw    t1, 8(t9)                 # XYZ2 0
    sw    zero, 12(t9)
    addu  t1, a0, a2
    sll   t1, t1, 4
    addiu t2, a1, %(CELL_H)d
    sll   t2, t2, 4
    sll   t2, t2, 16
    or    t1, t1, t2
    sw    t1, 16(t9)                # UV1
    sw    zero, 20(t9)
    addu  t1, t4, a2
    sll   t1, t1, 4
    addiu t2, t5, %(CELL_H)d
    sll   t2, t2, 4
    sll   t2, t2, 16
    or    t1, t1, t2
    sw    t1, 24(t9)                # XYZ2 1
    sw    zero, 28(t9)
    addiu t9, t9, 32
    addiu t8, t8, 1
dr_chr_next:
    addu  t4, t4, a3
    addiu s3, s3, 1
    b     dr_chr
    addiu t6, t6, -1
dr_chr_done:
    addiu s3, s3, 1                 # next line header starts on an even address
    srl   s3, s3, 1
    sll   s3, s3, 1
    b     dr_line
    addiu t7, t7, -1
dr_lines_done:
    lui   t1, 0x4400                # REGLIST tag: NLOOP letters, EOP, FLG 1, NREG 4
    sw    t1, %(TAGHI)d(s2)
    ori   t1, t8, 0x8000
    sw    t1, %(TAGLO)d(s2)
    subu  s3, t9, s2
    srl   s3, s3, 4                 # quadwords of this buffer
    # write our data back to memory before the DMA reads it
    move  a0, zero
    li    v1, 0x64
    .word 0x0000000C                # syscall FlushCache(0)
    la    a0, STATIC
    li    a1, %(STATIC_CMD)d
    jal   %(APPEND)d
    nop
    move  a0, s2
    sll   a1, s3, 12
    jal   %(APPEND)d
    ori   a1, a1, 2
    ld    ra, 0(sp)
    ld    s2, 8(sp)
    ld    s3, 16(sp)
    ld    s4, 24(sp)
    b     dr_go
    addiu sp, sp, 64
""") % L


def build_block(log=print):
    from mipsasm import assemble as asm
    lines = load_lines()
    chars = sorted({c for _, t in lines for c in t if c != "|"} | {" "})
    bad = [c for c in chars if not (" " <= c <= "~")]
    if bad:
        raise SystemExit("voicesubs: letters outside ASCII: %r" % bad)
    glyphs = render_glyphs(chars)
    atlas, place = build_atlas(glyphs)
    gindex = {c: i for i, c in enumerate(chars)}

    recs, hashes = [], []
    for clip, text in lines:
        ls = layout(text, place)
        sec = min(13.5, max(clip_seconds(clip) + 0.6, 1.5 + 0.045 * len(text)))
        r = struct.pack("<IHH", int(sec * CYCLES), len(ls), 0)
        for x, y, s in ls:
            g = bytes(gindex[c] for c in s)
            r += struct.pack("<3H", x, y, len(s)) + g + bytes(len(g) & 1)
        recs.append(r)
        h = 5381
        for b in (VCE_PREFIX + clip + ".vag").encode():
            h = ((h << 5) + h ^ b) & 0xFFFFFFFF
        hashes.append(h)
    if len(set(hashes)) != len(hashes):
        raise SystemExit("voicesubs: hash collision")
    nchars = max([sum(len(s) for _, _, s in layout(t, place)) for _, t in lines] or [0])
    if nchars > MAX_CHARS:
        raise SystemExit("voicesubs: a subtitle has too many letters (%d)" % nchars)
    gl = b"".join(struct.pack("<4H", *place[c]) for c in chars)
    stat = static_packet(atlas)
    dyn, frame_off, tag_off, letters = dyn_template()
    dyn_size = (letters + 32 * MAX_CHARS + 15) & ~15

    def addrs(code_len):
        a = BLOCK + ((code_len + 15) & ~15)
        L = {"STATE": a}
        a += 16
        L["HASHES"] = a
        a += 8 * len(recs)
        L["RECS"] = a
        a += sum((len(r) + 3) & ~3 for r in recs)
        L["GLYPHS"] = a
        a += len(gl)
        a = (a + 15) & ~15
        L["STATIC"] = a
        a += len(stat)
        L["DYN0"] = a
        a += dyn_size
        L["DYN1"] = a
        L["END"] = a + dyn_size
        L.update(LETTERS=letters, TAGLO=tag_off, TAGHI=tag_off + 4, FRAMEOFF=frame_off, NREC=len(recs),
                 VOICE_BACK=VOICE_FN + 8, PLAY2=0x25F780, VOICE2_BACK=VOICE2_AT + 12, VOICE3_BACK=VOICE3_AT + 8, EVEN=EVEN, ODD=ODD, APPEND=APPEND, CELL_H=CELL_H,
                 STATIC_CMD=(len(stat) // 16) << 12 | 2,
                 HOLD="li t5, 1" if "hold" in os.environ.get("VS_TEST", "") else "nop")
        return L

    L = addrs(0)
    c, _ = asm(code(L), origin=BLOCK, extern=L, ee=True)
    L = addrs(len(c))
    c, sym = asm(code(L), origin=BLOCK, extern=L, ee=True)
    if L["END"] - BLOCK > BLOCK_MAX:
        raise SystemExit("voicesubs: block too big (%d bytes)" % (L["END"] - BLOCK))
    if len(stat) // 16 > 0xFFFF:
        raise SystemExit("voicesubs: static packet too big")
    blob = bytearray(c + bytes(L["STATE"] - BLOCK - len(c)))
    blob += bytes(16)
    a = L["RECS"]
    body = bytearray()
    for h, r in zip(hashes, recs):
        blob += struct.pack("<II", h, a + len(body))
        body += r + bytes(((len(r) + 3) & ~3) - len(r))
    blob += body + gl
    blob += bytes(L["STATIC"] - BLOCK - len(blob))
    blob += stat
    for _ in range(2):
        blob += dyn + bytes(dyn_size - len(dyn))
    assert len(blob) == L["END"] - BLOCK
    info = {"state": L["STATE"], "rec0": L["RECS"], "subs": len(recs), "block": len(blob), "code": len(c), "voice": sym["voice"], "voice2": sym["voice2"], "voice3": sym["voice3"], "draw": sym["draw"],
            "chars": len(chars)}
    return bytes(blob), info


def apply(elf_path, log=print):
    """Add the subtitle block and hooks to the (already patched) program file, in place."""
    blob, info = build_block(log)
    if not info["subs"]:
        log("voicesubs: no subtitles, program left as it is")
        return
    elf = bytearray(open(elf_path, "rb").read())
    log("voicesubs: %(subs)d subtitles, %(chars)d letters, block %(block)d bytes" % info)

    def put(addr, w, expect=None):
        o = addr - VA0 + FOFF
        if expect is not None:
            assert struct.unpack_from("<I", elf, o)[0] == expect, hex(addr)
        struct.pack_into("<I", elf, o, w)

    def j(op, target):
        return op << 26 | (target >> 2) & 0x3FFFFFF

    put(VOICE_FN, j(2, info["voice"]), 0x27BDFFC0)       # addiu sp, sp, -64
    put(VOICE_FN + 4, 0, 0xFFBF0030)                     # sd ra, 48(sp)
    put(VOICE2_AT, j(2, info["voice2"]), 0x0200282D)     # daddu a1, s0, zero
    put(VOICE2_AT + 4, 0, 0x0C097DE0)                    # jal 0x25f780 (now done in voice2)
    put(VOICE3_AT, j(2, info["voice3"]), 0x0220282D)     # daddu a1, s1, zero
    put(DRAW_AT, j(2, info["draw"]), 0x32230001)        # andi v1, s1, 1
    put(DRAW_AT + 4, 0, 0x10600006)                      # beq v1, zero, 0x217340
    hi, lo = (NEW_END + 0x8000) >> 16, NEW_END & 0xFFFF
    lo_s = lo  # addiu takes a signed 16-bit value; hi already rounded
    put(0x1001D0, 0x0F << 26 | 4 << 16 | hi, 0x3C04004E)                 # SetupHeap: lui a0, hi
    put(0x1001D8, 0x09 << 26 | 4 << 21 | 4 << 16 | lo_s, 0x2484B900)    # addiu a0, a0, lo
    for at in (0x271BC8, 0x271C14):                                       # pool size: end of program
        put(at, 0x0F << 26 | 4 << 16 | hi, 0x3C04004E)
        put(at + 8, 0x09 << 26 | 4 << 21 | 4 << 16 | lo_s, 0x2484B900)
    put(0x3BAF7C, NEW_END, BLOCK)                                         # newlib sbrk start
    phoff = struct.unpack_from("<I", elf, 0x1C)[0]
    ph = phoff + 32
    typ, off, va, pa, fsz, msz, flg, al = struct.unpack_from("<8I", elf, ph)
    assert typ == 1 and va == BLOCK and fsz == 0, "unexpected second program header"
    foff = (len(elf) + 15) & ~15
    struct.pack_into("<8I", elf, ph, 1, foff, BLOCK, BLOCK, len(blob), BLOCK_MAX, 7, 16)
    struct.pack_into("<I", elf, 0x20, 0)                     # no section headers
    struct.pack_into("<3H", elf, 0x2E, 0, 0, 0)
    elf += bytes(foff - len(elf)) + blob
    open(elf_path, "wb").write(elf)


def preview(out):
    from PIL import Image
    lines = load_lines()
    chars = sorted({c for _, t in lines for c in t if c != "|"} | {" "})
    atlas, place = build_atlas(render_glyphs(chars))
    pal = np.array([(r, g, b, min(255, a * 2)) for r, g, b, a in palette()], np.uint8)
    rows = []
    for clip, text in lines[:40]:
        img = np.zeros((SCREEN_H, SCREEN_W, 3), np.float32) + (90, 120, 150)
        ls = layout(text, place)
        for x, y, s in ls:
            for ch in s:
                u, v, w, adv = place[ch]
                t = pal[atlas[v:v + CELL_H, u:u + w]].astype(np.float32)
                a = t[..., 3:] / 255
                img[y:y + CELL_H, x:x + w] = img[y:y + CELL_H, x:x + w] * (1 - a) + t[..., :3] * a
                x += adv
        rows.append(img[ls[0][1] - 6:BOTTOM + 10])
    Image.fromarray(np.concatenate(rows, 0).clip(0, 255).astype(np.uint8)).save(out)
    print(len(rows), "subtitles ->", out)


def main(argv):
    if argv and argv[0] == "preview":
        preview(argv[1])
    elif argv and argv[0] == "check":
        blob, info = build_block()
        print(info)
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
