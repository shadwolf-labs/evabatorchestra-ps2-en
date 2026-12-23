"""Pictures with Japanese lettering -> English (script/pictures.json).

pictures.json: {"d/win/tex/007.png": [[x0, y0, x1, y1, "English", "style", {options}], ...], ...}
  The box (x1, y1 exclusive) is cleared to transparent (option "erase": "clear" | "none" | [r,g,b,a] fill |
  "smear": fill from the column of pixels just left/right of the box) and the English is lettered in it in
  the style, centred (option "align": "l"/"c"/"r", "size": fixed pixel size, "pad": inner margin).
  Text that is too wide is squeezed horizontally down to 75%, then made smaller. "\\n" = new line.
  Styles copy the look of the game's own English on the same sheets (bold serif, white, dark edge).

  python -X utf8 tools/pics.py preview [NAME-filter]    -> work/pics/*.png (before | after, 2x, on blue)
build.py calls apply(OVER).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACK = os.path.join(ROOT, 'work', 'pack')
TABLE = os.path.join(ROOT, 'script', 'pictures.json')
F = 'C:/Windows/Fonts/'
STYLES = {
    # white serif, dark edge (menu words: "None", "CPU", "Story Mode")
    'menu': dict(font=F + 'timesbd.ttf', fill=(255, 255, 255, 255), edge=(16, 16, 24, 255), edgew=2),
    'menuo': dict(font=F + 'timesbd.ttf', fill=(255, 160, 0, 255), edge=(16, 16, 24, 255), edgew=2),
    # dark serif with a light edge (words on the silver option buttons)
    'btn': dict(font=F + 'timesbd.ttf', fill=(14, 14, 22, 255), edge=(235, 235, 245, 255), edgew=1,
                outer=(20, 20, 30, 230)),
    'btngrey': dict(font=F + 'timesbd.ttf', fill=(105, 105, 125, 255), edge=(215, 215, 228, 255), edgew=1,
                    outer=(20, 20, 30, 200)),
    'btnorange': dict(font=F + 'timesbd.ttf', fill=(255, 165, 0, 255), edge=(14, 14, 22, 255), edgew=2),
    'silver': dict(font=F + 'timesbd.ttf', fill=(212, 212, 216, 255), edge=(3, 3, 3, 230), edgew=2),
    'red': dict(font=F + 'timesbd.ttf', fill=(186, 67, 51, 255), edge=None, edgew=0),
    'redmetal': dict(font=F + 'timesbd.ttf', fill=None, grad=((255, 90, 80, 255), (110, 0, 0, 255)),
                     edge=(20, 10, 10, 255), edgew=2),
    'silvermetal': dict(font=F + 'timesbd.ttf', fill=None, grad=((255, 255, 255, 255), (105, 105, 120, 255)),
                        edge=(20, 20, 28, 255), edgew=2),
    'impact': dict(font=F + 'impact.ttf', fill=(255, 255, 255, 255), edge=None, edgew=0),
    # thin dark-edged sans (info text, small labels)
    'sans': dict(font=F + 'seguisb.ttf', fill=(255, 255, 255, 255), edge=(16, 16, 24, 255), edgew=2),
    'plain': dict(font=F + 'seguisb.ttf', fill=(255, 255, 255, 255), edge=None, edgew=0),
    'dark': dict(font=F + 'seguisb.ttf', fill=(30, 30, 40, 255), edge=None, edgew=0),
    # plain black serif, no edge: glyph rows the game tints itself (014 CPU State values, like the digits)
    'mask': dict(font=F + 'timesbd.ttf', fill=(0, 0, 0, 255), edge=None, edgew=0),
}


def load():
    return json.load(open(TABLE, encoding='utf-8')) if os.path.exists(TABLE) else {}


def font(path, size):
    return ImageFont.truetype(path, size)


def text_mask(txt, path, size, squeeze):
    """Antialiased mask of (multi-line) text, squeezed horizontally by `squeeze`."""
    f = font(path, size * 4)
    lines = txt.split('\n')
    asc, desc = f.getmetrics()
    lh = asc + desc
    ws = [f.getlength(l) for l in lines]
    W = int(max(ws)) + 8
    H = lh * len(lines)
    m = Image.new('L', (W, H))
    d = ImageDraw.Draw(m)
    for i, l in enumerate(lines):
        d.text(((W - ws[i]) / 2, i * lh), l, font=f, fill=255)
    bb = m.getbbox() or (0, 0, 1, 1)
    # keep the full line height (so glyphs sit on a common baseline), crop width to ink
    m = m.crop((bb[0], 0, bb[2], H))
    w = max(1, round(m.width * squeeze / 4))
    h = max(1, round(m.height / 4))
    m = m.resize((w, h), Image.LANCZOS)
    bb = m.getbbox() or (0, 0, 1, 1)
    return m.crop((0, bb[1], w, bb[3]))


def fit(txt, st, bw, bh, opt):
    path = st['font']
    if not os.path.isabs(path):                    # relative = from the project folder
        path = os.path.join(ROOT, path)
    ew = st['edgew'] + (1 if st.get('outer') else 0)
    top = min(int(bh * 1.4), opt.get('maxsize', 999))
    sizes = [opt['size']] if 'size' in opt else range(max(8, top), 6, -1)
    for size in sizes:
        for sq in (1.0, 0.95, 0.9, 0.85, 0.8, 0.75):
            m = text_mask(txt, path, size, sq)
            if m.width + 2 * ew <= bw and m.height + 2 * ew <= bh:
                return m
    return m


def letter(im, box):
    x0, y0, x1, y1, txt, style = box[:6]
    opt = box[6] if len(box) > 6 else {}
    st = dict(STYLES[style])
    st.update({k: tuple(v) if isinstance(v, list) and k != 'grad' else v for k, v in opt.items()
               if k in ('fill', 'edge', 'edgew', 'grad', 'outer', 'font')})
    if st.get('grad'):
        st['grad'] = [tuple(c) for c in st['grad']]
    er = opt.get('erase', 'clear')
    a = np.array(im)
    gaps = []
    if opt.get('joingaps'):         # blank gaps the game closes up on screen (line drawn as 2 sprites)
        col = (a[y0:y1, x0:x1, 3] > 24).any(0)
        ink = np.nonzero(col)[0]
        if len(ink):
            run = 0
            for i in range(ink[0], ink[-1] + 1):
                if not col[i]:
                    run += 1
                else:
                    if run >= opt['joingaps']:
                        gaps.append((x0 + i - run, x0 + i))
                    run = 0
    if er == 'clear':
        a[y0:y1, x0:x1] = 0
    elif er == 'smear':
        left = a[y0:y1, max(0, x0 - 1):x0].copy()
        a[y0:y1, x0:x1] = left if left.size else 0
    elif isinstance(er, list):
        a[y0:y1, x0:x1] = er
    elif isinstance(er, dict) and 'interior' in er:    # fill the inside of a shape (stamps), keep its border
        sub = Image.fromarray(((a[y0:y1, x0:x1, 3] > 150) * 255).astype(np.uint8))
        inner = np.array(sub.filter(ImageFilter.MinFilter(2 * er['interior'] + 1))) > 0
        reg = a[y0:y1, x0:x1]
        reg[inner] = er['color']
    elif isinstance(er, dict) and 'copycol' in er:     # rebuild rows from one clean column (bars, frames)
        cx = er['copycol']
        a[y0:y1, x0:x1] = a[y0:y1, cx:cx + 1]
    im = Image.fromarray(a)
    if not txt:
        return im
    pad = opt.get('pad', 0)
    bw, bh = x1 - x0 - 2 * pad, y1 - y0 - 2 * pad
    m = fit(txt, st, bw, bh, opt)
    ew = st['edgew'] + (1 if st.get('outer') else 0)
    al = opt.get('align', 'c')
    tw, th = m.width + 2 * ew, m.height + 2 * ew
    px = x0 + pad + {'l': 0, 'c': (bw - tw) // 2, 'r': bw - tw}[al]
    py = y0 + pad + (bh - th) // 2 + opt.get('dy', 0)
    layer = Image.new('RGBA', (tw, th))
    big = Image.new('L', (tw, th))
    big.paste(m, (ew, ew))
    if st.get('outer'):
        o = big.filter(ImageFilter.MaxFilter(2 * ew + 1))
        layer.paste(Image.new('RGBA', (tw, th), st['outer']), (0, 0), o)
    if st['edgew'] and st['edge']:
        edge = big.filter(ImageFilter.MaxFilter(2 * st['edgew'] + 1))
        layer.paste(Image.new('RGBA', (tw, th), st['edge']), (0, 0), edge)
    if st.get('grad'):                      # vertical gradient fill (metallic banners)
        t, b = st['grad']
        g = Image.new('RGBA', (tw, th))
        gd = ImageDraw.Draw(g)
        for yy in range(th):
            f = yy / max(1, th - 1)
            gd.line([(0, yy), (tw, yy)], fill=tuple(int(t[i] + (b[i] - t[i]) * f) for i in range(4)))
        layer.paste(g, (0, 0), big)
    else:
        layer.paste(Image.new('RGBA', (tw, th), st['fill']), (0, 0), big)
    if gaps:                        # draw on a strip without the gaps, then cut it at the gaps
        strip = Image.new('RGBA', (x1 - x0, y1 - y0))
        strip.alpha_composite(layer, (px - x0, py - y0))
        out = Image.new('RGBA', strip.size)
        sx = 0
        dx = 0
        for gs, ge in gaps + [(x1, x1)]:
            w = gs - x0 - dx
            out.alpha_composite(strip.crop((sx, 0, sx + w, strip.height)), (dx, 0))
            sx += w
            dx = ge - x0
        im.alpha_composite(out, (x0, y0))
        return im
    if opt.get('rot'):
        cx, cy = px + tw / 2, py + th / 2
        layer = layer.rotate(opt['rot'], resample=Image.BICUBIC, expand=True)
        px, py = int(cx - layer.width / 2), int(cy - layer.height / 2)
    im.alpha_composite(layer, (px, py))
    return im


def render(name, boxes):
    im = Image.open(os.path.join(PACK, name)).convert('RGBA')
    dflt = {}
    for b in boxes:
        if isinstance(b, dict):          # {"maxsize": 24, ...}: defaults for the boxes after it
            dflt = b
            continue
        b = list(b)
        opt = dict(dflt)
        opt.update(b[6] if len(b) > 6 else {})
        im = letter(im, b[:6] + [opt])
    return im


def save_like(name, im, dst):
    """Save in the original's format: palette pictures keep their palette (changed pixels get the nearest
    palette colour, alpha weighted), RGBA ones stay RGBA."""
    src = Image.open(os.path.join(PACK, name))
    if src.mode != 'P':
        im.convert(src.mode).save(dst)
        return
    pal = np.array(_pal_rgba(src), dtype=int)
    idx = np.array(src)
    old = np.array(src.convert('RGBA')).astype(int)
    new = np.array(im).astype(int)
    ch = np.any(old != new, axis=2)
    pts = new[ch]
    if len(pts):
        w = np.array([1, 1, 1, 2])
        best = np.empty(len(pts), dtype=np.uint8)
        for i in range(0, len(pts), 4096):
            dd = ((pts[i:i + 4096, None, :] - pal[None, :, :]) ** 2 * w).sum(2)
            best[i:i + 4096] = dd.argmin(1)
        idx = idx.copy()
        idx[ch] = best
    out = Image.fromarray(idx.astype(np.uint8), 'P')
    out.putpalette(src.getpalette())
    if 'transparency' in src.info:
        out.info['transparency'] = src.info['transparency']
    out.save(dst, transparency=src.info.get('transparency'))


def _pal_rgba(src):
    p = src.getpalette() or []
    n = len(p) // 3
    t = src.info.get('transparency', b'')
    if isinstance(t, int):
        al = [0 if i == t else 255 for i in range(n)]
    else:
        al = list(t) + [255] * (n - len(t))
    return [[p[3 * i], p[3 * i + 1], p[3 * i + 2], al[i]] for i in range(n)]


def apply(over):
    n = 0
    for name, boxes in load().items():
        if not [b for b in boxes if not isinstance(b, dict)]:
            continue
        im = render(name, boxes)
        dst = os.path.join(over, name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        save_like(name, im, dst)
        n += 1
    print('pictures:', n)


def preview(flt=''):
    out = os.path.join(ROOT, 'work', 'pics')
    os.makedirs(out, exist_ok=True)
    for name, boxes in load().items():
        if flt not in name:
            continue
        a = Image.open(os.path.join(PACK, name)).convert('RGBA')
        tmp = os.path.join(out, '_tmp.png')
        save_like(name, render(name, boxes), tmp)
        b = Image.open(tmp).convert('RGBA')
        W, H = a.size
        sheet = Image.new('RGBA', (W * 2 + 8, H), (40, 40, 90, 255))
        sheet.alpha_composite(a, (0, 0))
        sheet.alpha_composite(b, (W + 8, 0))
        sheet = sheet.convert('RGB')
        s = 2 if W <= 512 else 1
        sheet.resize((sheet.width * s, sheet.height * s), Image.NEAREST).save(
            os.path.join(out, 'prev_' + name.replace('/', '_')))
        print(name)


if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        preview(sys.argv[2] if len(sys.argv) > 2 else '')
