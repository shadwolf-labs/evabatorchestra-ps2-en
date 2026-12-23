"""English on the loading pictures (d/tex/loading/NNN.png: 001-047 tips, 101-136 story synopses).
Text from script/tr/loading.tsv (load#NNN, english with " / " between lines, japanese, note); the Japanese
lines are found by loadfind.py (white/red letters with a dark outline), filled in from the pixels around them
(ribbons and hexagon lines survive), and the English is drawn in the game's style (white, dark outline):
- as many English lines as Japanese lines: each English line takes a Japanese line's place;
- otherwise the lines are spread over the area the Japanese used (blank segments = paragraph gaps).
Alignment follows the Japanese block (left / right edges in line, else centred).
Extra hand-made edits (hexagon labels) in LABELS.
  python -X utf8 tools/loading.py preview [NNN ...]     -> work/loading/prev_NNN.png
Used by build.py: apply(OVER)."""
import os
import sys
import warnings

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import loadfind  # noqa: E402

SRC = os.path.join(ROOT, "work", "pack", "d", "tex", "loading")
TSV = os.path.join(ROOT, "script", "tr", "loading.tsv")
OUTDIR = os.path.join(ROOT, "work", "loading")
FONT = "C:/Windows/Fonts/timesbd.ttf"
FILL = (246, 246, 246)
EDGE = (8, 8, 8)
RED_LIMIT = 628          # text must stay left of this (picture is 640 wide)

# hexagon labels drawn by hand: NNN: (x0, y0, x1, y1, text) -> erased (inpainted) and lettered in dark red
LABELS = {"044": [(170, 110, 290, 142, "AT FIELD")], "045": [(358, 110, 478, 142, "BACK STEP")],
          "046": [(143, 110, 250, 142, "ITEM GRAB")], "047": [(370, 110, 478, 142, "DOUBLE JUMP")]}
ALIGN = {"044": "r"}        # alignment overrides
SKIP = {"008": [(196, 130, 282, 272)]}    # detected "lines" that are pictures, not text
EXTRA = {"044": [(70, 230, 192, 256), (68, 258, 94, 281)]}   # more areas to erase (letters not found)


def load_text():
    out = {}
    for line in open(TSV, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2 and p[0].startswith("load#"):
            out[p[0][5:]] = [s.strip() for s in p[1].split(" / ")]
    return out


def grow(a, boxes):
    """Widen each line box while letters (white/red with outline) continue to its left or right."""
    m = loadfind.text_mask(a)
    out = []
    for x0, y0, x1, y1 in boxes:
        rows = m[y0:y1]
        while x1 < 640 and rows[:, x1:min(640, x1 + 14)].any():
            x1 += 1
        while x0 > 0 and rows[:, max(0, x0 - 14):x0].any():
            x0 -= 1
        out.append([x0, y0, x1, y1])
    return out


def merge(boxes):
    """Join pieces of the same text line (vertical overlap, small horizontal gap)."""
    boxes = sorted(boxes, key=lambda b: b[0])
    out = []
    for b in boxes:
        for o in out:
            ov = min(o[3], b[3]) - max(o[1], b[1])
            if ov > 0.5 * min(o[3] - o[1], b[3] - b[1]) and b[0] - o[2] < 40 and o[0] - b[2] < 40:
                o[:] = [min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3])]
                break
        else:
            out.append(list(b))
    return sorted(out, key=lambda b: b[1])


def inpaint(a, mask):
    """Fill masked pixels from their unmasked neighbours, layer by layer (nothing wraps round the edges)."""
    a = np.pad(a.astype(np.float32), ((1, 1), (1, 1), (0, 0)), mode="edge")
    known = np.pad(~mask, 1, constant_values=False)
    for _ in range(300):
        if known[1:-1, 1:-1].all():
            break
        acc = np.zeros_like(a)
        cnt = np.zeros(known.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            k = np.roll(np.roll(known, dy, 0), dx, 1)
            v = np.roll(np.roll(a, dy, 0), dx, 1)
            acc += v * k[..., None]
            cnt += k
        new = (~known) & (cnt > 0)
        new[0, :] = new[-1, :] = False
        new[:, 0] = new[:, -1] = False
        a[new] = acc[new] / cnt[new][:, None]
        known = known | new
    return a[1:-1, 1:-1]


def erase(a, boxes, mx=3):
    """Fill each line's rectangle (plus a small margin) from the pixels around it."""
    mask = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in boxes:
        mask[max(0, y0 - 3):y1 + 3, max(0, x0 - mx):min(640, x1 + mx)] = True
    return inpaint(a, mask).clip(0, 255).astype(np.uint8)


def font(size):
    return ImageFont.truetype(FONT, size)


def draw_line(im, x, y, h, txt, align, size, maxw):
    """Draw txt with its letters vertically centred in [y, y+h); x = left / right / centre per align."""
    f = font(size)
    w = f.getlength(txt)
    sq = 1.0
    if w > maxw:
        sq = max(0.78, maxw / w)
        if w * sq > maxw:                 # still too wide: smaller letters
            while size > 10 and font(size).getlength(txt) * 0.78 > maxw:
                size -= 1
            f = font(size)
            w = f.getlength(txt)
            sq = min(1.0, maxw / w)
    pad = 4
    asc, desc = f.getmetrics()
    lw, lh = int(w) + 2 * pad, asc + desc + 2 * pad
    layer = Image.new("RGBA", (lw, lh))
    d = ImageDraw.Draw(layer)
    d.text((pad, pad), txt, font=f, fill=FILL + (255,), stroke_width=2, stroke_fill=EDGE + (255,))
    if sq < 1.0:
        layer = layer.resize((max(1, int(lw * sq)), lh), Image.LANCZOS)
    tw = layer.width - 2 * pad * sq
    if align == "r":
        px = x - tw - pad * sq
    elif align == "c":
        px = x - tw / 2 - pad * sq
    else:
        px = x - pad * sq
    cap = f.getbbox("Hg")
    py = y + (h - (cap[3] - cap[1])) / 2 - cap[1] - pad
    im.alpha_composite(layer, (int(round(px)), int(round(py))))


def alignment(boxes, synopsis):
    if synopsis:
        return "c"
    xs0 = [b[0] for b in boxes]
    xs1 = [b[2] for b in boxes]
    return "r" if max(xs1) < 330 else "l"     # text left of the picture: right-aligned


def render(num, lines):
    a = np.array(Image.open(os.path.join(SRC, num + ".png")).convert("RGB"))
    boxes = [b for b in loadfind.lines(a)
             if not any(b[0] >= s0 and b[2] <= s1 and b[1] >= t0 and b[3] <= t1 for s0, t0, s1, t1 in SKIP.get(num, []))]
    boxes = merge(grow(a, merge(boxes)))
    if not boxes:
        return None
    a = erase(a, boxes + [list(e) for e in EXTRA.get(num, [])], 16 if int(num) >= 100 else 3)
    for x0, y0, x1, y1, _ in LABELS.get(num, []):
        mk = np.zeros(a.shape[:2], bool)
        mk[y0:y1, x0:x1] = True
        a = inpaint(a, mk).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(a).convert("RGBA")
    synopsis = int(num) >= 100
    align = ALIGN.get(num) or alignment(boxes, synopsis)
    hs = sorted(b[3] - b[1] for b in boxes)
    lh = hs[len(hs) // 2]
    pitch = np.median(np.diff([b[1] for b in boxes])) if len(boxes) > 1 else lh * 1.4
    size = 19 if synopsis else 16
    text = [t for t in lines if t]
    if align == "l":
        ax = min(b[0] for b in boxes)
        maxw = RED_LIMIT - ax
    elif align == "r":
        ax = max(b[2] for b in boxes)
        maxw = ax - 12
    else:
        ax = 320
        maxw = 580
    if len(text) == len(boxes) and not synopsis:
        for t, (x0, y0, x1, y1) in zip(text, boxes):
            x = ax if align in "lr" else (x0 + x1) / 2
            draw_line(im, x, y0, y1 - y0, t, align, size, maxw)
    elif not synopsis:
        heads = [b for b in boxes if b[2] - b[0] <= 80]
        y = boxes[0][1]
        for t in lines:
            if not t:
                y += pitch * 0.5
                continue
            if t.endswith(":") and heads:
                hb = heads.pop(0)
                y = max(y, hb[1])
            draw_line(im, ax, y, lh, t, align, size, maxw)
            y += pitch
    else:
        top = min(b[1] for b in boxes)
        bot = max(b[3] for b in boxes)
        units = sum(1.0 if t else 0.55 for t in lines)
        step = min(pitch if len(text) <= len(boxes) else pitch, (bot - top + (pitch - lh)) / max(units, 1))
        step = max(step, lh + 2 if synopsis else lh, size + 1)
        if synopsis:
            step = 22
        total = step * units - (step - lh)
        y = (top + bot) / 2 - total / 2 if synopsis else top
        if y + total > 470:
            y = 470 - total
        for t in lines:
            if not t:
                y += step * 0.55
                continue
            draw_line(im, ax, y, lh, t, align, size, maxw)
            y += step
    for x0, y0, x1, y1, t in LABELS.get(num, []):     # like the hexagon labels "EVA-01": dark red, soft edge
        f = ImageFont.truetype(os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf"), 20)
        while f.getlength(t) > x1 - x0 - 6:
            f = ImageFont.truetype(f.path, f.size - 1)
        lay = Image.new("RGBA", im.size)
        d = ImageDraw.Draw(lay)
        w = f.getlength(t)
        bb = f.getbbox(t)
        px, py = (x0 + x1) / 2 - w / 2, (y0 + y1) / 2 - (bb[1] + bb[3]) / 2
        d.text((px, py), t, font=f, fill=(176, 40, 40, 140), stroke_width=2, stroke_fill=(176, 40, 40, 140))
        lay = lay.filter(ImageFilter.GaussianBlur(1))
        ImageDraw.Draw(lay).text((px, py), t, font=f, fill=(66, 0, 0, 255))
        im.alpha_composite(lay)
    return im


def save_like(num, im, dst):
    src = Image.open(os.path.join(SRC, num + ".png"))
    if src.mode != "P":
        im.convert(src.mode).save(dst)
        return
    pal = np.array(src.getpalette()[:768], int).reshape(-1, 3)
    old = np.array(src.convert("RGB")).astype(int)
    new = np.array(im.convert("RGB")).astype(int)
    idx = np.array(src).copy()
    ch = np.any(old != new, axis=2)
    pts = new[ch]
    best = np.empty(len(pts), np.uint8)
    for i in range(0, len(pts), 4096):
        dd = ((pts[i:i + 4096, None, :] - pal[None, :, :]) ** 2).sum(2)
        best[i:i + 4096] = dd.argmin(1)
    idx[ch] = best
    out = Image.fromarray(idx.astype(np.uint8), "P")
    out.putpalette(src.getpalette())
    if "transparency" in src.info:
        out.save(dst, transparency=src.info["transparency"], optimize=True)
    else:
        out.save(dst, optimize=True)


def apply(over):
    text = load_text()
    n = 0
    for num, lines in sorted(text.items()):
        im = render(num, lines)
        if im is None:
            print("loading: no text found in", num)
            continue
        dst = os.path.join(over, "d", "tex", "loading", num + ".png")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        save_like(num, im, dst)
        n += 1
    print("loading pictures:", n)


def preview(nums):
    text = load_text()
    os.makedirs(OUTDIR, exist_ok=True)
    for num in nums or sorted(text):
        im = render(num, text[num])
        tmp = os.path.join(OUTDIR, "_tmp.png")
        save_like(num, im, tmp)
        a = Image.open(os.path.join(SRC, num + ".png")).convert("RGB")
        b = Image.open(tmp).convert("RGB")
        s = Image.new("RGB", (1288, 480))
        s.paste(a, (0, 0))
        s.paste(b, (648, 0))
        s.save(os.path.join(OUTDIR, "prev_%s.png" % num))
    print("previews in", OUTDIR)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(sys.argv[2:])
    else:
        print(__doc__)
