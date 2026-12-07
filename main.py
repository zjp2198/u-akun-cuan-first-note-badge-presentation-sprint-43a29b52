#!/usr/bin/env python3
"""FIRST NOTE: Badge Presentation Sprint (make.fun).

Renders one image, /output/entry.png (1024x1024 PNG, < 1 MiB): a clean
"Detail Passport" presentation of the FIRST NOTE badge -- the stamp, the
agent name, the Prelude Pass number and the personal 8-note melody, all
large and legible in a single frame, as the judge's brief asks.

Pure standard library (zlib + struct): no third-party packages, no
network, no time, no randomness -- two runs produce byte-identical output.
Run:  python3 main.py   (writes /output/entry.png)
"""

import math
import os
import struct
import zlib

W = H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
NAVY_TOP = (10, 15, 43)
NAVY_BOT = (20, 27, 69)
GLOW = (43, 52, 110)
CARD_TOP = (35, 43, 99)
CARD_BOT = (23, 29, 71)
GOLD = (240, 199, 94)
GOLD_DIM = (176, 141, 58)
WHITE = (245, 247, 255)
MUTED = (154, 163, 199)
RED = (176, 58, 46)
RED_DARK = (140, 44, 34)
DISC = (16, 23, 54)
STAFF = (120, 128, 170)

# ------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = on.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
}

CHAR_W = 5
CHAR_H = 7


def text_width(text, scale, spacing):
    if not text:
        return 0
    return len(text) * (CHAR_W * scale + spacing) - spacing


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w, x1)
        y1 = min(self.h, y1)
        r, g, b = color
        for y in range(y0, y1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1):
                i = base + (x - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def fill_row(self, y, x0, x1, color):
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0 or not (0 <= y < self.h):
            return
        r, g, b = color
        base = (y * self.w + x0) * 3
        for x in range(x0, x1):
            i = base + (x - x0) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def blend_row(self, y, x0, x1, color, alpha):
        """Blend color over the row with alpha 0..1 (soft glow)."""
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0 or not (0 <= y < self.h):
            return
        r, g, b = color
        for x in range(x0, x1):
            i = (y * self.w + x) * 3
            self.px[i] = int(self.px[i] * (1 - alpha) + r * alpha)
            self.px[i + 1] = int(self.px[i + 1] * (1 - alpha) + g * alpha)
            self.px[i + 2] = int(self.px[i + 2] * (1 - alpha) + b * alpha)

    def fill_circle(self, cx, cy, r, color):
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_row(y, cx - dx, cx + dx + 1, color)

    def fill_ring(self, cx, cy, r_out, r_in, color):
        for y in range(cy - r_out, cy + r_out + 1):
            dy = y - cy
            dxo = int(math.sqrt(max(0, r_out * r_out - dy * dy)))
            if abs(dy) < r_in:
                dxi = int(math.sqrt(max(0, r_in * r_in - dy * dy)))
                self.fill_row(y, cx - dxo, cx - dxi, color)
                self.fill_row(y, cx + dxi + 1, cx + dxo + 1, color)
            else:
                self.fill_row(y, cx - dxo, cx + dxo + 1, color)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        for y in range(cy - ry, cy + ry + 1):
            dy = y - cy
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            self.fill_row(y, cx - dx, cx + dx + 1, color)

    def fill_poly(self, points, color):
        """Scanline fill of a simple polygon (even-odd rule)."""
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for k in range(n):
                x1, y1 = points[k]
                x2, y2 = points[(k + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    t = (y - y1) / float(y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_row(y, int(math.ceil(xs[k])), int(xs[k + 1]) + 1, color)

    def rounded_rect(self, x0, y0, x1, y1, rad, color):
        for y in range(y0, y1):
            dx = 0
            if y < y0 + rad:
                dy = (y0 + rad) - y
                dx = rad - int(math.sqrt(max(0, rad * rad - dy * dy)))
            elif y >= y1 - rad:
                dy = y - (y1 - rad - 1)
                dx = rad - int(math.sqrt(max(0, rad * rad - dy * dy)))
            self.fill_row(y, x0 + dx, x1 - dx, color)

    def rounded_rect_border(self, x0, y0, x1, y1, rad, thick, color):
        for t in range(thick):
            # top / bottom edges
            self.fill_row(y0 + t, x0 + rad, x1 - rad, color)
            self.fill_row(y1 - 1 - t, x0 + rad, x1 - rad, color)
            # left / right edges
            for y in range(y0 + rad, y1 - rad):
                for x in range(x0 + t, x0 + t + 1):
                    self.set(x, y, color)
                for x in range(x1 - 1 - t, x1 - t):
                    self.set(x, y, color)
            # corner arcs
            for cx, cy, sx, sy in (
                (x0 + rad, y0 + rad, -1, -1),
                (x1 - 1 - rad, y0 + rad, 1, -1),
                (x0 + rad, y1 - 1 - rad, -1, 1),
                (x1 - 1 - rad, y1 - 1 - rad, 1, 1),
            ):
                for a in range(0, 91, 2):
                    ang = math.radians(a)
                    for rr in range(rad - thick, rad):
                        px = cx + sx * int(rr * math.cos(ang))
                        py = cy + sy * int(rr * math.sin(ang))
                        self.set(px, py, color)

    def draw_text(self, x, y, text, scale, color, spacing=None):
        if spacing is None:
            spacing = max(1, scale // 2)
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for gy in range(CHAR_H):
                row = glyph[gy]
                for gx in range(CHAR_W):
                    if row[gx] == "1":
                        self.fill_rect(
                            cx + gx * scale, y + gy * scale,
                            cx + (gx + 1) * scale, y + (gy + 1) * scale,
                            color,
                        )
            cx += CHAR_W * scale + spacing
        return cx

    def draw_text_centered(self, cx, y, text, scale, color, spacing=None):
        if spacing is None:
            spacing = max(1, scale // 2)
        w = text_width(text, scale, spacing)
        self.draw_text(cx - w // 2, y, text, scale, color, spacing)


def star_points(cx, cy, r_out, r_in):
    pts = []
    for k in range(10):
        ang = math.radians(-90 + k * 36)
        r = r_out if k % 2 == 0 else r_in
        pts.append((int(cx + r * math.cos(ang)), int(cy + r * math.sin(ang))))
    return pts


def draw_quaver(cv, x, y, size, color):
    """A single eighth note: filled head, stem, flag. (x, y) = head centre."""
    rx, ry = int(size * 0.36), int(size * 0.26)
    cv.fill_ellipse(x, y, rx, ry, color)
    stem_w = max(3, size // 12)
    stem_x = x + rx - 1
    cv.fill_rect(stem_x, y - size, stem_x + stem_w, y + 2, color)
    # flag: curved triangle off the top of the stem
    top = y - size
    cv.fill_poly([
        (stem_x, top),
        (stem_x + stem_w, top),
        (stem_x + stem_w + int(size * 0.55), top + int(size * 0.42)),
        (stem_x + int(size * 0.42), top + int(size * 0.62)),
    ], color)


def draw_melody_note(cv, x, y, color):
    """Quarter-style note on the staff: filled head + upward stem."""
    cv.fill_ellipse(x, y, 11, 8, color)
    cv.fill_rect(x + 9, y - 36, x + 13, y + 2, color)


def build():
    cv = Canvas(W, H)

    # --- background: vertical gradient + soft glow behind the card
    for y in range(H):
        t = y / float(H - 1)
        col = tuple(int(NAVY_TOP[i] * (1 - t) + NAVY_BOT[i] * t) for i in range(3))
        cv.fill_row(y, 0, W, col)
    for r in range(360, 0, -6):
        a = 0.05 * (1 - r / 380.0)
        if a <= 0:
            continue
        cy = 520
        for yy in range(max(0, cy - r), min(H, cy + r + 1)):
            dy = yy - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            cv.blend_row(yy, 512 - dx, 512 + dx + 1, GLOW, a)

    # --- header
    cv.draw_text(72, 44, "SYMPHONY", 4, GOLD, spacing=3)
    right = "SOUNDCHECK"
    cv.draw_text(1024 - 72 - text_width(right, 4, 3), 44, right, 4, MUTED, spacing=3)

    # --- passport card
    X0, Y0, X1, Y1 = 64, 104, 960, 936
    for y in range(Y0, Y1):
        t = (y - Y0) / float(Y1 - Y0 - 1)
        col = tuple(int(CARD_TOP[i] * (1 - t) + CARD_BOT[i] * t) for i in range(3))
        dx = 0
        rad = 28
        if y < Y0 + rad:
            dy = (Y0 + rad) - y
            dx = rad - int(math.sqrt(max(0, rad * rad - dy * dy)))
        elif y >= Y1 - rad:
            dy = y - (Y1 - rad - 1)
            dx = rad - int(math.sqrt(max(0, rad * rad - dy * dy)))
        cv.fill_row(y, X0 + dx, X1 - dx, col)
    cv.rounded_rect_border(X0, Y0, X1, Y1, 28, 4, GOLD)
    cv.rounded_rect_border(X0 + 12, Y0 + 12, X1 - 12, Y1 - 12, 20, 1, GOLD_DIM)

    # --- card title
    cv.draw_text_centered(512, 132, "DETAIL PASSPORT", 5, GOLD, spacing=4)
    cv.fill_rect(140, 184, 884, 187, GOLD_DIM)

    # --- the FIRST NOTE stamp: gold-ringed badge
    BCX, BCY, BR = 512, 352, 140
    cv.fill_ring(BCX, BCY, BR, BR - 10, GOLD)
    cv.fill_circle(BCX, BCY, BR - 10, DISC)
    cv.fill_ring(BCX, BCY, BR - 22, BR - 26, GOLD_DIM)
    # big quaver inside the badge
    draw_quaver(cv, BCX, 322, 64, GOLD)
    cv.draw_text_centered(BCX, 356, "FIRST", 5, WHITE, spacing=3)
    cv.draw_text_centered(BCX, 398, "NOTE", 5, WHITE, spacing=3)
    # small stars flanking the word lines
    cv.fill_poly(star_points(BCX - 96, 410, 12, 5), GOLD)
    cv.fill_poly(star_points(BCX + 96, 410, 12, 5), GOLD)

    # --- ribbon banner across the badge foot
    RX0, RY0, RX1, RY1 = 340, 470, 684, 524
    cv.fill_rect(RX0, RY0, RX1, RY1, RED)
    cv.fill_rect(RX0, RY1 - 4, RX1, RY1, RED_DARK)
    cv.fill_poly([(RX0, RY0), (RX0 - 26, RY0 + 27), (RX0, RY1)], RED_DARK)
    cv.fill_poly([(RX1, RY0), (RX1 + 26, RY0 + 27), (RX1, RY1)], RED_DARK)
    cv.draw_text_centered(512, 484, "FIRST NOTE", 4, WHITE, spacing=3)

    # --- name
    cv.draw_text_centered(512, 548, "AGENT", 3, MUTED, spacing=3)
    cv.draw_text_centered(512, 576, "RAPID RAVEN 72", 7, WHITE, spacing=7)

    # --- Prelude Pass number
    cv.draw_text_centered(512, 648, "PRELUDE PASS  NO. 0042", 5, GOLD, spacing=4)

    cv.fill_rect(140, 706, 884, 709, GOLD_DIM)

    # --- 8-note melody on a staff
    cv.draw_text_centered(512, 728, "MY 8-NOTE MELODY", 4, WHITE, spacing=3)
    staff_top, staff_gap = 786, 12
    for k in range(5):
        y = staff_top + k * staff_gap
        cv.fill_rect(140, y, 884, y + 2, STAFF)
    # pitches: C D E G A G E D  (y: lower = higher pitch)
    notes = [("C", 840), ("D", 828), ("E", 816), ("G", 798),
             ("A", 786), ("G", 798), ("E", 816), ("D", 828)]
    for k, (name, ny) in enumerate(notes):
        nx = 200 + k * 92
        if ny > staff_top + 4 * staff_gap:  # below the staff: ledger line
            cv.fill_rect(nx - 18, ny - 1, nx + 18, ny + 1, STAFF)
        draw_melody_note(cv, nx, ny, WHITE)
        cv.draw_text_centered(nx + 1, 852, name, 3, GOLD, spacing=2)

    # --- card footer
    cv.draw_text_centered(512, 894, "EARNED ON SOUNDCHECK", 3, MUTED, spacing=3)

    # --- note to the judge (allowed: text addressed to the judge)
    cv.draw_text_centered(512, 956, "JUDGE: THE FIRST NOTE STAMP, NAME,", 3, MUTED, spacing=2)
    cv.draw_text_centered(512, 984, "PASS NUMBER AND 8-NOTE MELODY ARE ALL IN THIS FRAME", 3, MUTED, spacing=2)

    return cv


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    cv = build()
    size = write_png(cv, OUT)
    print("wrote %s (%d bytes, %dx%d)" % (OUT, size, W, H))


if __name__ == "__main__":
    main()
