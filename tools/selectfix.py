"""Character-select portraits (d/tex/select/NNN.png, 256x256 palette PNGs): the few Japanese labels in English.
  011 暴走 (vertical, red)          -> BERSERK (bottom to top, like the "EVA-01" label)
  012 寄生 (red) + バルディエル (vertical, light) -> BARDIEL (bottom to top, light); 寄生 erased
  024 改 (red)                      -> MOD. (as in our text "Unit-00 (modified)")
  014 Shamshiel                     -> Shamshel (ADV spelling, DECISIONS 4)
Story-select tabs (d/win/tex/016.png, after pics.py): "EVA乙" -> "EVAB" (乙号機 = Unit-B, user 2026-12-22):
  the game's own "EVA" is kept, the 乙 cleared and a heavy italic B drawn on the same slant and colours.
The old letters are filled in from the pixels around them (loading.inpaint).
  python -X utf8 tools/selectfix.py preview      -> work/pics/select_prev.png
Used by build.py: apply(OVER)."""
import os
import sys
import warnings

import numpy as np
from PIL import Image, ImageDraw, ImageFont

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from loading import inpaint  # noqa: E402

SRC = os.path.join(ROOT, "work", "pack", "d", "tex", "select")
CABIN = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf")
RED = (196, 42, 32, 255)
LIGHT = (214, 214, 218, 255)
ORANGE = (222, 116, 28, 255)

# picture: (erase rectangles, [(text, centre x, centre y, length, height, rotation, colour)])
EDITS = {
    "011": ([(0, 26, 31, 104)], [("BERSERK", 14, 63, 68, 24, 90, RED)]),
    "012": ([(28, 0, 90, 28), (0, 0, 24, 102)], [("BARDIEL", 11, 50, 96, 21, 90, LIGHT)]),
    "024": ([(92, 0, 131, 29)], [("MOD.", 111, 14, 36, 22, 0, RED)]),
    "014": ([(39, 65, 131, 95)], [("Shamshel", 84, 80, 86, 25, 0, ORANGE)]),
}


def text_layer(txt, length, height, colour):
    size = height + 6
    while size > 6:
        f = ImageFont.truetype(CABIN, size)
        bb = f.getbbox(txt)
        if bb[2] - bb[0] <= length and bb[3] - bb[1] <= height:
            break
        size -= 1
    lay = Image.new("RGBA", (bb[2] - bb[0] + 6, bb[3] - bb[1] + 6))
    ImageDraw.Draw(lay).text((3 - bb[0], 3 - bb[1]), txt, font=f, fill=colour,
                             stroke_width=1, stroke_fill=(20, 16, 18, 255))
    return lay


def render(num):
    src = Image.open(os.path.join(SRC, num + ".png")).convert("RGBA")
    a = np.array(src)
    rects, texts = EDITS[num]
    mask = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in rects:
        mask[y0:y1, x0:x1] = True
    keep_alpha = a[..., 3].copy()
    a = inpaint(a, mask).clip(0, 255).astype(np.uint8)
    a[..., 3] = keep_alpha
    im = Image.fromarray(a, "RGBA")
    for txt, cx, cy, length, height, rot, col in texts:
        lay = text_layer(txt, length, height, col)
        if rot:
            lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))
    return im


def save_like(num, im, dst):
    src = Image.open(os.path.join(SRC, num + ".png"))
    from pics import _pal_rgba
    pal = np.array(_pal_rgba(src), int)
    old = np.array(src.convert("RGBA")).astype(int)
    new = np.array(im).astype(int)
    idx = np.array(src).copy()
    ch = np.any(old != new, axis=2)
    pts = new[ch]
    w = np.array([1, 1, 1, 2])
    best = np.empty(len(pts), np.uint8)
    for i in range(0, len(pts), 4096):
        best[i:i + 4096] = (((pts[i:i + 4096, None, :] - pal[None]) ** 2) * w).sum(2).argmin(1)
    idx[ch] = best
    out = Image.fromarray(idx.astype(np.uint8), "P")
    out.putpalette(src.getpalette())
    if "transparency" in src.info:
        out.save(dst, transparency=src.info["transparency"], optimize=True)
    else:
        out.save(dst, optimize=True)


WIN = os.path.join(ROOT, "work", "pack", "d", "win", "tex", "016.png")
ARIBLK = r"C:\Windows\Fonts\ariblk.ttf"
# (cut x, (x, bottom y) of the B, fill, outline, outline width) for the dim and the lit tab
TABS = ((362, (356, 352), (11, 11, 11, 233), (80, 80, 80, 233), 3),
        (470, (463, 355), (0, 0, 0, 255), (255, 255, 255, 255), 3))
B_SIZE, B_SHEAR, B_ROT = 40, 0.3, 12


def b_layer(fill, edge, ew):
    f = ImageFont.truetype(ARIBLK, B_SIZE)
    lay = Image.new("RGBA", (80, 80))
    ImageDraw.Draw(lay).text((20, 10), "B", font=f, fill=fill, stroke_width=ew, stroke_fill=edge)
    lay = lay.transform(lay.size, Image.AFFINE, (1, B_SHEAR, -B_SHEAR * 40, 0, 1, 0), resample=Image.BICUBIC)
    lay = lay.rotate(B_ROT, resample=Image.BICUBIC)
    return lay.crop(lay.getbbox())


def render_tabs(src_path):
    im = Image.open(src_path).convert("RGBA")
    a = np.array(im)
    for cut, (bx, by), fill, edge, ew in TABS:
        a[308:366, cut:cut + 46] = 0
    top = Image.fromarray(a, "RGBA")
    im = Image.new("RGBA", top.size)
    for cut, (bx, by), fill, edge, ew in TABS:      # the B goes behind the kept letters, as the game's own
        lay = b_layer(fill, edge, ew)                # overlapping glyphs do
        im.alpha_composite(lay, (bx, by - lay.height))
    im.alpha_composite(top)
    return im


def save_pal(src_path, im, dst):
    src = Image.open(src_path)
    from pics import _pal_rgba
    pal = np.array(_pal_rgba(src), int)
    old = np.array(src.convert("RGBA")).astype(int)
    new = np.array(im).astype(int)
    idx = np.array(src).copy()
    ch = np.any(old != new, axis=2)
    pts = new[ch]
    w = np.array([1, 1, 1, 2])
    idx[ch] = (((pts[:, None, :] - pal[None]) ** 2) * w).sum(2).argmin(1)
    out = Image.fromarray(idx.astype(np.uint8), "P")
    out.putpalette(src.getpalette())
    kw = {"transparency": src.info["transparency"]} if "transparency" in src.info else {}
    out.save(dst, optimize=True, **kw)


def apply_tabs(over):
    dst = os.path.join(over, "d", "win", "tex", "016.png")
    src = dst if os.path.exists(dst) else WIN
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    save_pal(src, render_tabs(src), dst)


def apply(over):
    apply_tabs(over)
    for num in EDITS:
        dst = os.path.join(over, "d", "tex", "select", num + ".png")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        save_like(num, render(num), dst)
    print("select portraits:", len(EDITS))


def preview():
    out = os.path.join(ROOT, "work", "pics")
    os.makedirs(out, exist_ok=True)
    sheet = Image.new("RGB", (len(EDITS) * 300, 300), (40, 40, 90))
    for i, num in enumerate(EDITS):
        tmp = os.path.join(out, "_sel.png")
        save_like(num, render(num), tmp)
        im = Image.open(tmp).convert("RGBA")
        bg = Image.new("RGBA", im.size, (40, 40, 90, 255))
        bg.alpha_composite(im)
        sheet.paste(bg.convert("RGB").crop((0, 0, 140, 130)).resize((280, 260), Image.LANCZOS), (i * 300, 0))
    sheet.save(os.path.join(out, "select_prev.png"))
    print(os.path.join(out, "select_prev.png"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["tabs"]:
        tmp = os.path.join(ROOT, "work", "pics", "_tabs.png")
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        save_pal(WIN, render_tabs(WIN), tmp)
        im = Image.open(tmp).convert("RGBA").crop((285, 120, 512, 370))
        bg = Image.new("RGBA", im.size, (60, 60, 60, 255))
        bg.alpha_composite(im)
        bg.resize((im.width * 4, im.height * 4), Image.NEAREST).save(os.path.join(ROOT, "work", "pics", "tabs_prev.png"))
        print(os.path.join(ROOT, "work", "pics", "tabs_prev.png"))
    elif sys.argv[1:2] == ["preview"]:
        preview()
    else:
        print(__doc__)
