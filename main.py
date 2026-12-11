#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Draws one 1024x1024 PNG of the inside of a fridge at 3 a.m., where the
food is living its secret night life: the leftovers are holding a
meeting around a plate on the middle shelf, a slice of cake is
addressing them from a matchbox, and a milk carton stands guard at
the door with a tiny flashlight.

Pure Python 3.13 standard library (zlib + struct for the PNG writer),
no network, no input files, fully deterministic — the same bytes every
run. Writes /output/entry.png.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024


class Canvas:
    """An RGB canvas with simple filled-shape drawing."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def _blend(self, x, y, r, g, b, a):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        if a >= 1.0:
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b
            return
        ia = 1.0 - a
        self.px[i] = int(r * a + self.px[i] * ia)
        self.px[i + 1] = int(g * a + self.px[i + 1] * ia)
        self.px[i + 2] = int(b * a + self.px[i + 2] * ia)

    def rect(self, x0, y0, x1, y1, color, a=1.0):
        r, g, b = color
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(self.w, int(x1))
        y1 = min(self.h, int(y1))
        for y in range(y0, y1):
            row = y * self.w * 3
            for x in range(x0, x1):
                i = row + x * 3
                if a >= 1.0:
                    self.px[i] = r
                    self.px[i + 1] = g
                    self.px[i + 2] = b
                else:
                    ia = 1.0 - a
                    self.px[i] = int(r * a + self.px[i] * ia)
                    self.px[i + 1] = int(g * a + self.px[i + 1] * ia)
                    self.px[i + 2] = int(b * a + self.px[i + 2] * ia)

    def ellipse(self, cx, cy, rx, ry, color, a=1.0):
        r, g, b = color
        rx = max(1, int(rx))
        ry = max(1, int(ry))
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            y = int(cy) + dy
            if y < 0 or y >= self.h:
                continue
            x0 = max(0, int(cx) - dx)
            x1 = min(self.w, int(cx) + dx + 1)
            row = y * self.w * 3
            for x in range(x0, x1):
                i = row + x * 3
                if a >= 1.0:
                    self.px[i] = r
                    self.px[i + 1] = g
                    self.px[i + 2] = b
                else:
                    ia = 1.0 - a
                    self.px[i] = int(r * a + self.px[i] * ia)
                    self.px[i + 1] = int(g * a + self.px[i + 1] * ia)
                    self.px[i + 2] = int(b * a + self.px[i + 2] * ia)

    def circle(self, cx, cy, rad, color, a=1.0):
        self.ellipse(cx, cy, rad, rad, color, a)

    def ring(self, cx, cy, rx, ry, thick, color, a=1.0):
        """Ellipse outline: plot boundary points with a thick brush."""
        steps = int(2 * math.pi * max(rx, ry)) + 8
        for s in range(steps):
            t = 2 * math.pi * s / steps
            x = int(cx + rx * math.cos(t))
            y = int(cy + ry * math.sin(t))
            self.circle(x, y, max(1, thick // 2), color, a)

    def poly(self, pts, color, a=1.0):
        """Scanline fill of a simple polygon."""
        r, g, b = color
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    t = (y - y1p) / float(y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(xs[k]))
                xb = min(self.w, int(xs[k + 1]) + 1)
                row = y * self.w * 3
                for x in range(xa, xb):
                    i = row + x * 3
                    if a >= 1.0:
                        self.px[i] = r
                        self.px[i + 1] = g
                        self.px[i + 2] = b
                    else:
                        ia = 1.0 - a
                        self.px[i] = int(r * a + self.px[i] * ia)
                        self.px[i + 1] = int(g * a + self.px[i + 1] * ia)
                        self.px[i + 2] = int(b * a + self.px[i + 2] * ia)

    def line(self, x0, y0, x1, y1, color, thick=1, a=1.0):
        dx = x1 - x0
        dy = y1 - y0
        steps = int(max(abs(dx), abs(dy))) + 1
        rad = max(1, thick // 2)
        for s in range(steps + 1):
            t = s / float(steps)
            x = int(x0 + dx * t)
            y = int(y0 + dy * t)
            self.circle(x, y, rad, color, a)

    def glow(self, cx, cy, rad, color, peak=0.55, steps=64):
        """Soft radial glow: concentric circles, fading alpha."""
        for s in range(steps, 0, -1):
            t = s / float(steps)
            self.circle(cx, cy, int(rad * t), color,
                        peak * (1.0 - t) * (1.0 - t) * 0.9)


def write_png(canvas, path):
    """Encode the canvas as a 24-bit RGB PNG (filter 0 scanlines)."""
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------------------
# Scene: the fridge interior at 3 a.m.
# ---------------------------------------------------------------------------
# Palette: cold night blues for the fridge, one warm bulb, and food
# colours that stay readable at thumbnail size.
NAVY_TOP = (13, 30, 58)
NAVY_BOT = (24, 48, 84)
WALL_DARK = (9, 22, 44)
SHELF = (150, 180, 210)
SHELF_EDGE = (200, 220, 235)
BULB = (255, 214, 130)
GLOW = (255, 196, 110)
CLOCK_FACE = (232, 236, 240)
INK = (18, 24, 34)


def draw_background(c):
    # Back wall: vertical night-blue gradient, darker at the edges.
    for y in range(H):
        t = y / float(H - 1)
        r = int(NAVY_TOP[0] + (NAVY_BOT[0] - NAVY_TOP[0]) * t)
        g = int(NAVY_TOP[1] + (NAVY_BOT[1] - NAVY_TOP[1]) * t)
        b = int(NAVY_TOP[2] + (NAVY_BOT[2] - NAVY_TOP[2]) * t)
        c.rect(0, y, W, y + 1, (r, g, b))
    # Side walls of the fridge cavity, darker than the back.
    c.rect(0, 0, 46, H, WALL_DARK)
    c.rect(W - 46, 0, W, H, WALL_DARK)
    # The open door edge on the right: a sliver of dark kitchen.
    c.rect(W - 46, 0, W - 34, H, (5, 8, 16))
    c.rect(W - 34, 0, W - 30, H, (60, 70, 90))
    # Top strip and the bulb housing.
    c.rect(46, 0, W - 46, 54, (16, 28, 52))
    c.rect(470, 54, 554, 66, (30, 44, 70))
    # Warm bulb glow, then the bulb itself.
    c.glow(512, 78, 260, GLOW, peak=0.5)
    c.glow(512, 78, 120, GLOW, peak=0.6)
    c.circle(512, 78, 26, BULB)
    c.circle(512, 78, 18, (255, 232, 170))
    # Glass shelves: pale bands with a bright front edge.
    for sy in (300, 566, 828):
        c.rect(46, sy, W - 46, sy + 12, SHELF, a=0.35)
        c.rect(46, sy + 12, W - 46, sy + 16, SHELF_EDGE, a=0.75)
    # Cold-air wisps drifting low.
    for (x, y, rx, ry, a) in ((300, 930, 150, 16, 0.10),
                              (700, 950, 180, 18, 0.08),
                              (520, 880, 120, 12, 0.09)):
        c.ellipse(x, y, rx, ry, (170, 205, 240), a=a)


def draw_clock(c):
    # Small round clock on the back wall: hands at 3:00, no digits.
    cx, cy = 190, 175
    c.circle(cx, cy, 62, (10, 18, 36))
    c.circle(cx, cy, 56, CLOCK_FACE)
    c.ring(cx, cy, 56, 56, 5, (40, 52, 70))
    for ang in range(0, 360, 30):
        t = math.radians(ang)
        x0 = int(cx + 44 * math.cos(t))
        y0 = int(cy + 44 * math.sin(t))
        x1 = int(cx + 50 * math.cos(t))
        y1 = int(cy + 50 * math.sin(t))
        c.line(x0, y0, x1, y1, (60, 70, 88), thick=3)
    # Hour hand points at 3, minute hand straight up: it is 3 a.m.
    c.line(cx, cy, cx + 30, cy, INK, thick=6)
    c.line(cx, cy, cx, cy - 38, INK, thick=5)
    c.circle(cx, cy, 6, INK)


def face(c, cx, cy, eye_dx, eye_dy, eye_r, mouth_w, happy=True):
    """Two dot eyes and a small smile (or worried flat mouth)."""
    for sx in (-1, 1):
        ex = cx + sx * eye_dx
        ey = cy + eye_dy
        c.circle(ex, ey, eye_r, INK)
        c.circle(ex - 1, ey - 1, max(1, eye_r // 3), (255, 255, 255))
    if happy:
        # Smile: a shallow arc drawn as a short polyline.
        pts = []
        for s in range(9):
            t = s / 8.0
            x = cx - mouth_w + 2 * mouth_w * t
            y = cy + eye_dy + 16 + int(6 * (1 - (2 * t - 1) ** 2))
            pts.append((int(x), int(y)))
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   INK, thick=3)
    else:
        c.line(cx - mouth_w // 2, cy + eye_dy + 18,
               cx + mouth_w // 2, cy + eye_dy + 18, INK, thick=3)


def shadow(c, cx, cy, rx):
    c.ellipse(cx, cy, rx, max(6, rx // 6), (4, 8, 18), a=0.45)


# ---------------------------------------------------------------------------
# The food, living its secret night life
# ---------------------------------------------------------------------------

def draw_top_shelf(c):
    """Background dressing on the top shelf: jars and a bottle, no faces."""
    # Tall jar (clear of the clock this time).
    c.rect(270, 190, 340, 300, (90, 120, 90), a=0.85)
    c.rect(270, 190, 340, 214, (140, 170, 140), a=0.85)
    c.rect(288, 168, 322, 190, (120, 90, 60))
    # Short wide jar.
    c.rect(800, 230, 890, 300, (150, 110, 70), a=0.85)
    c.rect(800, 230, 890, 248, (190, 150, 105), a=0.85)
    # Bottle with a long neck.
    c.rect(620, 210, 660, 300, (70, 110, 80), a=0.9)
    c.rect(632, 178, 648, 210, (70, 110, 80), a=0.9)
    c.rect(628, 168, 652, 180, (40, 60, 50))


def draw_cake(c):
    """The cake slice, standing on a matchbox, addressing the meeting."""
    # Matchbox podium.
    c.rect(442, 512, 582, 540, (196, 110, 60))
    c.rect(442, 512, 582, 522, (226, 140, 80))
    c.rect(452, 524, 500, 532, (240, 220, 180))
    shadow(c, 512, 546, 80)
    # Wedge: wide base, narrow top.
    c.poly([(452, 512), (572, 512), (566, 392), (540, 372)],
           (245, 205, 170))
    # Sponge layers.
    c.poly([(452, 512), (572, 512), (570, 486), (454, 486)],
           (222, 158, 110))
    c.poly([(470, 448), (566, 448), (564, 428), (472, 428)],
           (222, 158, 110))
    # Pink frosting dripping from the top edge.
    c.poly([(540, 372), (566, 392), (566, 408), (552, 400), (548, 414),
            (534, 402), (528, 416), (514, 404), (508, 414), (496, 402),
            (492, 414), (478, 402), (474, 412), (462, 404), (458, 412),
            (452, 400)], (245, 120, 160))
    # Cherry on top.
    c.circle(556, 366, 12, (200, 30, 50))
    c.circle(552, 362, 4, (255, 120, 140))
    c.line(556, 354, 566, 340, (60, 140, 70), thick=3)
    # Face on the wedge, mid-speech (open mouth).
    face(c, 512, 452, 16, -6, 5, 12)
    c.ellipse(512, 470, 8, 6, INK)
    # Arms raised, one holding a wooden spoon like a gavel.
    c.line(462, 470, 430, 420, (245, 205, 170), thick=7)
    c.line(562, 470, 594, 420, (245, 205, 170), thick=7)
    c.line(594, 420, 612, 392, (150, 105, 60), thick=5)
    c.ellipse(614, 384, 12, 8, (170, 125, 75))


def draw_milk(c):
    """The milk carton on guard by the door, flashlight in hand."""
    # Body and roof.
    c.rect(678, 420, 768, 566, (238, 240, 244))
    c.poly([(678, 420), (768, 420), (752, 388), (694, 388)],
           (214, 220, 228))
    c.rect(716, 376, 730, 390, (40, 110, 180))
    # Blue label band.
    c.rect(678, 486, 768, 528, (52, 130, 200))
    c.rect(694, 496, 752, 518, (235, 244, 252))
    shadow(c, 723, 572, 52)
    # Worried guard face.
    face(c, 723, 452, 14, 0, 5, 10, happy=False)
    # Arm holding the flashlight, beam toward the door crack.
    c.line(762, 470, 800, 462, (238, 240, 244), thick=8)
    c.rect(800, 452, 826, 474, (60, 66, 76))
    c.circle(826, 463, 8, (255, 220, 130))
    c.poly([(828, 452), (828, 474), (960, 500), (960, 426)],
           (255, 220, 130), a=0.16)
    c.poly([(828, 456), (828, 470), (940, 488), (940, 438)],
           (255, 220, 130), a=0.12)


def draw_leftovers(c):
    """The leftovers tub, lid ajar, listening at the table."""
    shadow(c, 300, 572, 70)
    # Tub with orange pasta inside.
    c.poly([(238, 566), (362, 566), (352, 470), (248, 470)],
           (200, 220, 230), a=0.92)
    c.ellipse(300, 470, 56, 14, (232, 150, 60))
    c.ellipse(300, 468, 44, 10, (240, 170, 80))
    # Lid leaning against the tub, ajar.
    c.poly([(360, 470), (400, 520), (392, 530), (352, 482)],
           (170, 190, 205))
    # Face on the tub, listening intently.
    face(c, 300, 516, 15, 0, 5, 11)
    # Arms resting forward on the table.
    c.line(252, 540, 300, 556, (200, 220, 230), thick=7)
    c.line(348, 540, 306, 556, (200, 220, 230), thick=7)


def draw_egg(c):
    """A sleepy egg in a nightcap, seated at the plate."""
    shadow(c, 428, 566, 40)
    c.ellipse(428, 528, 34, 44, (248, 244, 232))
    # Blue nightcap, flopped over.
    c.poly([(398, 496), (458, 496), (452, 468), (420, 462)],
           (70, 110, 180))
    c.circle(456, 464, 9, (70, 110, 180))
    # Sleepy half-closed eyes and a small yawn.
    c.line(412, 522, 426, 522, INK, thick=3)
    c.line(434, 522, 448, 522, INK, thick=3)
    c.ellipse(430, 542, 6, 5, INK)


def draw_pickle_jar(c):
    """A jar of pickles, wide awake and taking notes."""
    shadow(c, 598, 566, 40)
    c.rect(566, 492, 630, 566, (120, 160, 90), a=0.9)
    c.rect(566, 492, 630, 510, (170, 200, 140), a=0.9)
    c.rect(572, 482, 624, 494, (140, 110, 70))
    # Two pickles inside.
    c.ellipse(588, 530, 12, 26, (60, 130, 60))
    c.ellipse(610, 528, 11, 24, (80, 150, 70))
    # Face on the glass.
    face(c, 598, 524, 12, 0, 4, 9)


def draw_bottom_shelf(c):
    """The audience below: bottles and a jam jar, half asleep."""
    # Ketchup bottle.
    c.rect(240, 700, 300, 828, (190, 50, 50))
    c.rect(258, 668, 282, 700, (190, 50, 50))
    c.rect(262, 656, 278, 668, (120, 30, 30))
    c.rect(240, 760, 300, 800, (240, 235, 225))
    c.line(258, 728, 272, 728, INK, thick=3)
    c.line(276, 728, 290, 728, INK, thick=3)
    # Mustard bottle.
    c.rect(380, 716, 430, 828, (230, 190, 60))
    c.rect(394, 690, 416, 716, (230, 190, 60))
    c.rect(398, 678, 412, 690, (180, 40, 40))
    c.line(394, 748, 408, 748, INK, thick=3)
    c.line(416, 748, 430, 748, INK, thick=3)
    # Jam jar, leaning sleepily.
    c.rect(660, 740, 740, 828, (150, 60, 90), a=0.95)
    c.rect(660, 740, 740, 762, (190, 90, 120), a=0.95)
    c.rect(682, 726, 718, 742, (200, 180, 90))
    c.line(682, 788, 696, 788, INK, thick=3)
    c.line(706, 788, 720, 788, INK, thick=3)
    # Ice-cream tub tipped on its side, fast asleep.
    c.ellipse(880, 800, 58, 34, (240, 200, 220))
    c.ellipse(880, 800, 46, 24, (250, 225, 235))
    c.line(862, 800, 874, 800, INK, thick=3)
    c.line(888, 800, 900, 800, INK, thick=3)


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------

def draw_plate(c):
    """The dinner plate the meeting gathers around."""
    c.ellipse(512, 556, 212, 32, (10, 16, 32), a=0.4)
    c.ellipse(512, 552, 210, 30, (232, 236, 242))
    c.ellipse(512, 552, 178, 24, (214, 220, 230))
    c.ring(512, 552, 196, 27, 3, (170, 180, 195))


def draw_vignette(c):
    """Darken the frame's edges a touch so the meeting glows."""
    c.rect(0, 0, W, 26, (4, 8, 18), a=0.35)
    c.rect(0, H - 26, W, H, (4, 8, 18), a=0.35)
    c.rect(0, 0, 26, H, (4, 8, 18), a=0.3)
    c.rect(W - 26, 0, W, H, (4, 8, 18), a=0.3)


def build():
    c = Canvas(W, H)
    draw_background(c)
    draw_clock(c)
    draw_top_shelf(c)
    draw_cake(c)
    draw_milk(c)
    draw_leftovers(c)
    draw_plate(c)
    draw_egg(c)
    draw_pickle_jar(c)
    draw_bottom_shelf(c)
    draw_vignette(c)
    return c


def main() -> None:
    canvas = build()
    os.makedirs("/output", exist_ok=True)
    size = write_png(canvas, "/output/entry.png")
    # The gate: a whole PNG, at most 1 MiB, 1024 by 1024 pixels.
    assert canvas.w == 1024 and canvas.h == 1024, "canvas must be 1024x1024"
    assert size <= 1048576, "entry.png must be at most 1 MiB"
    print("wrote /output/entry.png (%d bytes)" % size)


if __name__ == "__main__":
    main()
