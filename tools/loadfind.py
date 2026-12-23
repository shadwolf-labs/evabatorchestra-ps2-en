"""Find the Japanese text lines in the loading pictures (d/tex/loading/*.png): white or red letters with a
dark outline, grouped into line-shaped boxes. Writes work/loading/boxes.json and a contact sheet.
  python -X utf8 tools/loadfind.py"""
import json
import os
import warnings

import numpy as np
from PIL import Image, ImageDraw

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "pack", "d", "tex", "loading")
OUT = os.path.join(ROOT, "work", "loading")


def text_mask(a):
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    white = (r > 185) & (g > 185) & (b > 185)
    red = (r > 170) & (g < 120) & (b < 120) & (r - g > 90)
    dark = (r + g + b) < 90
    # near a dark pixel (outline) within 2 px
    dk = np.zeros_like(dark)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            dk |= np.roll(np.roll(dark, dy, 0), dx, 1)
    return (white | red) & dk


def components(m, cw=4, ch=3):
    H, W = m.shape
    gh, gw = H // ch, W // cw
    g = m[:gh * ch, :gw * cw].reshape(gh, ch, gw, cw).sum((1, 3)) >= 2
    # join letters of a line: close horizontal gaps of up to 3 cells
    gg = g.copy()
    for k in range(1, 4):
        gg |= np.roll(g, k, 1) & np.roll(g, -k, 1)
    seen = np.zeros_like(gg)
    boxes = []
    for y in range(gh):
        for x in range(gw):
            if gg[y, x] and not seen[y, x]:
                st = [(y, x)]
                seen[y, x] = True
                ys, xs = [], []
                while st:
                    cy, cx = st.pop()
                    ys.append(cy)
                    xs.append(cx)
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < gh and 0 <= nx < gw and gg[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            st.append((ny, nx))
                boxes.append([min(xs) * cw, min(ys) * ch, (max(xs) + 1) * cw, (max(ys) + 1) * ch, len(ys)])
    return boxes


def lines(a):
    m = text_mask(a)
    out = []
    for x0, y0, x1, y1, n in components(m):
        h, w = y1 - y0, x1 - x0
        if 9 <= h <= 24 and w >= 24:
            sub = m[y0:y1, x0:x1]
            if sub.mean() > 0.12:
                out.append([x0, y0, x1, y1])
    return sorted(out, key=lambda b: (b[1], b[0]))


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    names = sorted(f for f in os.listdir(SRC) if f.endswith(".png"))
    sheets = []
    for f in names:
        a = np.array(Image.open(os.path.join(SRC, f)).convert("RGB"))
        bx = lines(a)
        res[f[:3]] = bx
        im = Image.fromarray(a)
        d = ImageDraw.Draw(im)
        for b in bx:
            d.rectangle(b, outline=(0, 255, 0))
        d.text((4, 4), f[:3], fill=(0, 255, 255))
        sheets.append(im.resize((320, 240)))
    json.dump(res, open(os.path.join(OUT, "boxes.json"), "w"), indent=0)
    for k in range(0, len(sheets), 12):
        s = Image.new("RGB", (4 * 320, 3 * 240))
        for i, im in enumerate(sheets[k:k + 12]):
            s.paste(im, ((i % 4) * 320, (i // 4) * 240))
        s.save(os.path.join(OUT, "sheet_%02d.png" % (k // 12)))
    print(len(res), "pictures")


if __name__ == "__main__":
    main()
