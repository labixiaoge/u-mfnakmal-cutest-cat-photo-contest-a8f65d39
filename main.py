#!/usr/bin/env python3
"""Cutest Cat Photo Contest — original cute kitten illustration.

Draws an original ginger kitten illustration with Pillow and writes it to
/output/entry.png (the path the make.fun program/v1 harness grades), falling
back to ./output/entry.png when /output is not writable.

The picture is 100% procedural: no photo, no copied image, no network, no
randomness. Every run produces byte-identical output (fixed geometry, fixed
palette, deterministic PNG encoding).

Scene: a ginger kitten sitting on a warm rug in soft morning light, one paw
raised in a little wave, a yarn ball beside it, a butterfly overhead.
"""

import hashlib
import math
import os
import sys

# The grader runs `python3 -P -s /bot/main.py` in the pinned python:3.13
# image, which ships no Pillow: prefer the vendored stdlib-only PIL shim
# in ./PIL/ (pure stdlib, same API subset) over any installed Pillow.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFilter

S = 2                      # supersample factor (draw at 2048, ship 1024)
W = 1024 * S
H = 1024 * S

# ---- palette -------------------------------------------------------------
CREAM_TOP = (255, 248, 236)
CREAM_BOT = (255, 223, 176)
RUG = (239, 167, 111)
RUG_RING = (224, 140, 84)
FUR = (244, 164, 96)       # ginger
FUR_DARK = (224, 132, 62)   # ginger shadow / stripes
FUR_LIGHT = (255, 214, 163)  # belly / muzzle
OUTLINE = (176, 96, 44)
PINK = (245, 130, 145)
PINK_SOFT = (252, 176, 186)
EYE_DARK = (74, 46, 30)
NOSE = (240, 110, 130)
WHISKER = (120, 74, 44)
YARN = (226, 92, 102)
YARN_DARK = (190, 60, 72)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ellipse(d, cx, cy, rx, ry, fill=None, outline=None, width=1):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
              fill=fill, outline=outline, width=width)


def thick_curve(d, pts, radius, fill):
    """A smooth thick curve through pts, drawn as overlapping circles."""
    # Catmull-Rom-ish sampling: just subdivide linearly, circles hide joints.
    dense = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 6))
        for s in range(steps):
            t = s / steps
            dense.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    dense.append(pts[-1])
    for (x, y) in dense:
        ellipse(d, x, y, radius, radius, fill=fill)


def arc_stripe(d, cx, cy, rx, ry, start, end, color, width):
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], start, end,
          fill=color, width=width)


def draw() -> Image.Image:
    img = Image.new("RGB", (W, H), CREAM_TOP)
    d = ImageDraw.Draw(img)

    # ---- warm vertical gradient background ------------------------------
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(CREAM_TOP, CREAM_BOT, y / H))

    # ---- soft bokeh light dots -------------------------------------------
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for (cx, cy, r, a) in [(300, 260, 90, 26), (1750, 330, 120, 22),
                           (1600, 130, 60, 26), (420, 700, 70, 18),
                           (1900, 900, 80, 16), (150, 1150, 60, 16)]:
        ellipse(gd, cx, cy, r, r, fill=(255, 240, 200, a))
    glow = glow.filter(ImageFilter.GaussianBlur(30 * S))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    d = ImageDraw.Draw(img)

    # ---- halo of light behind the kitten's head --------------------------
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    ellipse(hd, W // 2, 880, 560, 560, fill=(255, 244, 214, 70))
    halo = halo.filter(ImageFilter.GaussianBlur(60 * S))
    img = Image.alpha_composite(img, halo)
    d = ImageDraw.Draw(img)

    # ---- rug --------------------------------------------------------------
    ellipse(d, W // 2, 1760, 760, 210, fill=RUG)
    ellipse(d, W // 2, 1760, 660, 165, outline=RUG_RING, width=10 * S)
    ellipse(d, W // 2, 1760, 520, 120, outline=RUG_RING, width=6 * S)

    # ---- soft shadow under the kitten -------------------------------------
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    ellipse(sd, W // 2, 1830, 480, 110, fill=(150, 80, 40, 70))
    sh = sh.filter(ImageFilter.GaussianBlur(24 * S))
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)

    # ---- tail: slim, curled along the rug on the right --------------------
    tail_pts = [(1360, 1790), (1520, 1860), (1660, 1840), (1740, 1720),
                (1750, 1600), (1690, 1520)]
    thick_curve(d, tail_pts, 78, FUR_DARK)
    thick_curve(d, tail_pts, 62, FUR)
    # tail stripes: short arcs across the tail
    d.arc([1560, 1720, 1700, 1860], 300, 60, fill=FUR_DARK, width=12 * S)
    d.arc([1660, 1600, 1800, 1740], 300, 60, fill=FUR_DARK, width=12 * S)

    # ---- body: sitting kitten ---------------------------------------------
    ellipse(d, W // 2, 1470, 440, 430, fill=FUR, outline=OUTLINE, width=8 * S)
    # belly patch
    ellipse(d, W // 2, 1540, 270, 300, fill=FUR_LIGHT)
    # body stripes
    arc_stripe(d, W // 2, 1470, 430, 420, 200, 250, FUR_DARK, 16 * S)
    arc_stripe(d, W // 2, 1470, 430, 420, 290, 340, FUR_DARK, 16 * S)

    # ---- ears (behind head) -----------------------------------------------
    def ear(side):
        # side: -1 left, +1 right
        bx = W // 2 + side * 330
        tip = (W // 2 + side * 360, 330)
        outer = [(bx - side * 190, 640), tip, (bx + side * 150, 560)]
        d.polygon(outer, fill=FUR, outline=OUTLINE)
        inner = [(bx - side * 105, 560),
                 (W // 2 + side * 345, 400),
                 (bx + side * 80, 520)]
        d.polygon(inner, fill=PINK_SOFT)
    ear(-1)
    ear(1)

    # ---- head ---------------------------------------------------------------
    ellipse(d, W // 2, 900, 440, 420, fill=FUR, outline=OUTLINE, width=8 * S)
    # forehead stripes
    arc_stripe(d, W // 2, 880, 190, 210, 250, 290, FUR_DARK, 14 * S)
    arc_stripe(d, W // 2, 880, 260, 280, 250, 290, FUR_DARK, 14 * S)
    arc_stripe(d, W // 2, 880, 330, 350, 250, 290, FUR_DARK, 14 * S)
    # cheek fur tufts
    for side in (-1, 1):
        cx = W // 2 + side * 400
        d.polygon([(cx - side * 40, 1000), (cx + side * 70, 1080),
                   (cx - side * 20, 1130)], fill=FUR)

    # ---- muzzle area ---------------------------------------------------------
    ellipse(d, W // 2, 1080, 210, 150, fill=FUR_LIGHT)

    # ---- eyes: big, round, sparkling ---------------------------------------
    for side in (-1, 1):
        ex = W // 2 + side * 185
        ey = 860
        ellipse(d, ex, ey, 105, 115, fill=(255, 255, 255),
                outline=OUTLINE, width=6 * S)
        ellipse(d, ex, ey + 8, 72, 80, fill=EYE_DARK)
        ellipse(d, ex - 26, ey - 28, 26, 26, fill=(255, 255, 255))
        ellipse(d, ex + 30, ey + 34, 11, 11, fill=(255, 255, 255))
        # happy upper lash curve
        d.arc([ex - 105, ey - 115, ex + 105, ey + 115], 200, 340,
              fill=OUTLINE, width=10 * S)

    # ---- nose + mouth ---------------------------------------------------------
    d.polygon([(W // 2 - 52, 1020), (W // 2 + 52, 1020), (W // 2, 1075)],
              fill=NOSE, outline=OUTLINE)
    d.arc([W // 2 - 90, 1060, W // 2, 1160], 20, 160, fill=OUTLINE,
          width=8 * S)
    d.arc([W // 2, 1060, W // 2 + 90, 1160], 20, 160, fill=OUTLINE,
          width=8 * S)

    # ---- blush -----------------------------------------------------------------
    bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bl)
    for side in (-1, 1):
        ellipse(bd, W // 2 + side * 300, 1060, 85, 58,
                fill=(245, 130, 145, 150))
    bl = bl.filter(ImageFilter.GaussianBlur(18 * S))
    img = Image.alpha_composite(img, bl)
    d = ImageDraw.Draw(img)

    # ---- whiskers ---------------------------------------------------------------
    for side in (-1, 1):
        for k, (dy, tilt) in enumerate([(-30, -14), (10, 0), (50, 14)]):
            x0 = W // 2 + side * 240
            y0 = 1060 + dy
            x1 = W // 2 + side * 470
            y1 = y0 + tilt
            d.line([(x0, y0), (x1, y1)], fill=WHISKER, width=7 * S)

    # ---- front paws ---------------------------------------------------------------
    # left paw resting on the rug
    ellipse(d, 830, 1800, 120, 95, fill=FUR, outline=OUTLINE, width=7 * S)
    ellipse(d, 830, 1815, 60, 42, fill=FUR_LIGHT)
    # right paw raised in a wave, with pink toe beans
    paw_cx, paw_cy = 1360, 1420
    ellipse(d, paw_cx, paw_cy, 105, 120, fill=FUR, outline=OUTLINE,
            width=7 * S)
    # toe beans: three small toes on top, one big pad below
    for dx in (-52, 0, 52):
        ellipse(d, paw_cx + dx, paw_cy - 70, 24, 31, fill=PINK)
    ellipse(d, paw_cx, paw_cy + 28, 48, 35, fill=PINK)
    # little motion arcs beside the waving paw
    d.arc([paw_cx + 120, paw_cy - 160, paw_cx + 230, paw_cy - 50], 300, 60,
          fill=FUR_DARK, width=10 * S)
    d.arc([paw_cx + 150, paw_cy - 130, paw_cx + 245, paw_cy - 40], 300, 60,
          fill=FUR_DARK, width=10 * S)

    # ---- yarn ball ---------------------------------------------------------------
    yx, yy, yr = 1640, 1840, 128
    ellipse(d, yx, yy, yr, yr, fill=YARN, outline=OUTLINE, width=7 * S)
    for r, a0, a1 in [(96, 200, 340), (66, 20, 160), (104, 40, 140)]:
        d.arc([yx - r, yy - r, yx + r, yy + r], a0, a1, fill=YARN_DARK,
              width=10 * S)
    # loose string curling from the ball toward the kitten
    thick_curve(d, [(1530, 1880), (1420, 1920), (1330, 1890), (1270, 1820)],
                10, YARN_DARK)

    # ---- tiny butterfly overhead ---------------------------------------------------
    bx, by = 1560, 560
    for side in (-1, 1):
        ellipse(d, bx + side * 52, by - 18, 46, 62, fill=(255, 183, 197),
                outline=OUTLINE, width=5 * S)
        ellipse(d, bx + side * 34, by + 52, 30, 38, fill=(255, 205, 140),
                outline=OUTLINE, width=5 * S)
    ellipse(d, bx, by, 12, 48, fill=(90, 60, 40))
    d.line([(bx - 8, by - 44), (bx - 26, by - 78)], fill=WHISKER, width=5 * S)
    d.line([(bx + 8, by - 44), (bx + 26, by - 78)], fill=WHISKER, width=5 * S)

    # ---- downscale to the shipped 1024x1024 --------------------------------------
    img = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    return img


def main() -> int:
    img = draw()
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        probe = os.path.join(out_dir, ".write-test")
        with open(probe, "wb") as f:
            f.write(b"")
        os.remove(probe)
    except OSError:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "output")
        os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, format="PNG", compress_level=6)
    data = open(path, "rb").read()
    print(f"wrote {path}")
    print(f"size: {len(data)} bytes ({len(data) / 1024:.1f} KiB), "
          f"limit 1048576")
    print(f"dimensions: {img.size[0]}x{img.size[1]}, limit 1024x1024")
    print(f"sha256: {hashlib.sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
