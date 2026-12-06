"""Minimal stdlib-only subset of Pillow (PIL.ImageDraw) used by main.py.

Implements Draw with ellipse / arc / polygon / line. Coordinates are
given in the image's logical space and scaled by the image's internal
scale. Fills replace pixels (as Pillow's ImageDraw does); alpha
blending happens only in Image.alpha_composite, not here.
"""

import math


def _rgba(color):
    if color is None:
        return None
    if len(color) == 3:
        return (color[0], color[1], color[2], 255)
    return (color[0], color[1], color[2], color[3])


class Draw:
    def __init__(self, image):
        self.im = image
        self._buf = image._buf
        self._w = image._iw
        self._h = image._ih
        self._s = image._scale

    def _px(self, v):
        return int(v * self._s)

    def _wd(self, width):
        return max(1, int(round(width * self._s)))

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self._h:
            return
        x0 = max(0, x0)
        x1 = min(self._w - 1, x1)
        if x1 < x0:
            return
        n = x1 - x0 + 1
        o = (y * self._w + x0) * 4
        self._buf[o:o + 4 * n] = bytes(color) * n

    def _espans(self, cx, cy, rx, ry):
        rx = max(0.5, rx)
        ry = max(0.5, ry)
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self._h - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) > 1.0:
                continue
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            yield y, int(math.ceil(cx - dx)), int(math.floor(cx + dx))

    def _disc(self, cx, cy, r, color):
        for y, x0, x1 in self._espans(cx, cy, r, r):
            self._span(y, x0, x1, color)

    def _thick_line(self, x0, y0, x1, y1, r, color):
        length = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(length / max(1, r)) + 1)
        for i in range(n + 1):
            t = i / n
            self._disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def _line_px(self, pts, color, width):
        if width <= 1:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                if y0 == y1:
                    self._span(y0, min(x0, x1), max(x0, x1), color)
                elif x0 == x1:
                    for y in range(min(y0, y1), max(y0, y1) + 1):
                        self._span(y, x0, x0, color)
                else:
                    self._thick_line(x0, y0, x1, y1, 1, color)
            return
        r = max(1, width // 2)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self._thick_line(x0, y0, x1, y1, r, color)

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (self._px(v) for v in box)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        if fill is not None:
            c = _rgba(fill)
            for y, a, b in self._espans(cx, cy, rx, ry):
                self._span(y, a, b, c)
        if outline is not None:
            c = _rgba(outline)
            w = self._wd(width)
            r = max(1, w // 2)
            n = max(24, int(2 * math.pi * max(rx, ry) / 2))
            for i in range(n + 1):
                t = 2 * math.pi * i / n
                self._disc(cx + rx * math.cos(t), cy + ry * math.sin(t),
                           r, c)

    def arc(self, box, start, end, fill, width=1):
        x0, y0, x1, y1 = (self._px(v) for v in box)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        c = _rgba(fill)
        w = self._wd(width)
        r = max(1, w // 2)
        e = end
        while e < start:
            e += 360
        span = e - start
        n = max(8, int(abs(span) / 360.0 * 2 * math.pi * max(rx, ry) / 2))
        for i in range(n + 1):
            t = math.radians(start + span * i / n)
            self._disc(cx + rx * math.cos(t), cy + ry * math.sin(t), r, c)

    def polygon(self, points, fill=None, outline=None):
        pts = [(self._px(x), self._px(y)) for x, y in points]
        if fill is not None:
            c = _rgba(fill)
            ys = [p[1] for p in pts]
            n = len(pts)
            for y in range(min(ys), max(ys) + 1):
                xs = []
                for i in range(n):
                    x0, y0 = pts[i]
                    x1, y1 = pts[(i + 1) % n]
                    if y0 == y1:
                        continue
                    if (y0 <= y < y1) or (y1 <= y < y0):
                        xs.append(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0))
                xs.sort()
                for j in range(0, len(xs) - 1, 2):
                    self._span(y, int(math.ceil(xs[j])),
                               int(math.floor(xs[j + 1])), c)
        if outline is not None:
            c = _rgba(outline)
            n = len(pts)
            for i in range(n):
                self._line_px([pts[i], pts[(i + 1) % n]], c, 1)

    def line(self, points, fill=None, width=1):
        c = _rgba(fill)
        pts = [(self._px(x), self._px(y)) for x, y in points]
        self._line_px(pts, c, self._wd(width))
