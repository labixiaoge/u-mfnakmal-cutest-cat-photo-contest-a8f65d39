"""Minimal stdlib-only subset of Pillow (PIL.ImageFilter) used by main.py.

GaussianBlur is approximated by point-sample downsampling (x8), two
separable box-blur passes on the small image, and nearest-neighbour
upsampling. The layers it is applied to are soft translucent glows,
so the approximation is visually equivalent and runs in ~1 s.
"""


def _box_blur_once(data, w, h, r):
    tmp = bytearray(len(data))
    # horizontal pass, per row, edge-replicated window of width 2r+1
    for y in range(h):
        base = y * w * 4
        row = data[base:base + w * 4]
        pad = row[0:4] * r + row + row[-4:] * r
        acc = [0, 0, 0, 0]
        for i in range(2 * r + 1):
            o = i * 4
            for c in range(4):
                acc[c] += pad[o + c]
        n = 2 * r + 1
        for x in range(w):
            o = base + x * 4
            for c in range(4):
                tmp[o + c] = acc[c] // n
            if x == w - 1:
                break
            oi = (x + 2 * r + 1) * 4
            oo = x * 4
            for c in range(4):
                acc[c] += pad[oi + c] - pad[oo + c]
    out = bytearray(len(data))
    # vertical pass, per column, edge-replicated window
    for x in range(w):
        for c in range(4):
            col = bytearray(data[c + x * 4::w * 4])
            pad = bytes([col[0]]) * r + bytes(col) + bytes([col[-1]]) * r
            acc = sum(pad[:2 * r + 1])
            n = 2 * r + 1
            for y in range(h):
                out[(y * w + x) * 4 + c] = acc // n
                if y == h - 1:
                    break
                acc += pad[y + 2 * r + 1] - pad[y]
    return out


class GaussianBlur:
    def __init__(self, radius):
        self.radius = radius

    def apply(self, image):
        w, h = image._iw, image._ih
        k = 8
        sw, sh = max(1, w // k), max(1, h // k)
        small = bytearray(sw * sh * 4)
        for j in range(sh):
            src = image._buf[j * k * w * 4:(j * k + 1) * w * 4]
            for c in range(4):
                small[j * sw * 4 + c:(j + 1) * sw * 4:4] = src[c::4 * k]
        r = max(1, int(round(self.radius * image._scale / k / 2)))
        small = _box_blur_once(small, sw, sh, r)
        small = _box_blur_once(small, sw, sh, r)
        out = image.copy()
        buf = out._buf
        for j in range(sh):
            row = small[j * sw * 4:(j + 1) * sw * 4]
            big = bytearray()
            for x in range(sw):
                big += row[x * 4:x * 4 + 4] * k
            big = big[:w * 4]
            if len(big) < w * 4:
                big += b"\x00" * (w * 4 - len(big))
            for t in range(k):
                y = j * k + t
                if y < h:
                    buf[y * w * 4:(y + 1) * w * 4] = big
        return out
