#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Draws one 1024x1024 PNG of the inside of a fridge at 3 a.m., where the
food is living its secret night life: the cake slice has been caught
mid-party on the middle shelf, arms up, while the milk carton on guard
holds it in the flashlight beam. The leftovers watch from the left,
the egg dozes in a nightcap, and everyone below sleeps through it.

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
# Scene: the fridge interior at 3 a.m. One gag, big: the milk carton on
# guard has caught the cake slice mid-party in its flashlight beam.
# ---------------------------------------------------------------------------
NAVY_TOP = (13, 30, 58)
NAVY_BOT = (24, 48, 84)
WALL_DARK = (9, 22, 44)
SHELF = (150, 180, 210)
SHELF_EDGE = (200, 220, 235)
BULB = (255, 214, 130)
GLOW = (255, 196, 110)
CLOCK_FACE = (232, 236, 240)
INK = (18, 24, 34)
BITE_BG = (17, 37, 68)


def draw_background(c):
    # Back wall: vertical night-blue gradient.
    for y in range(H):
        t = y / float(H - 1)
        r = int(NAVY_TOP[0] + (NAVY_BOT[0] - NAVY_TOP[0]) * t)
        g = int(NAVY_TOP[1] + (NAVY_BOT[1] - NAVY_TOP[1]) * t)
        b = int(NAVY_TOP[2] + (NAVY_BOT[2] - NAVY_TOP[2]) * t)
        c.rect(0, y, W, y + 1, (r, g, b))
    # Side walls and the open door's dark sliver on the right.
    c.rect(0, 0, 46, H, WALL_DARK)
    c.rect(W - 46, 0, W, H, WALL_DARK)
    c.rect(W - 46, 0, W - 34, H, (5, 8, 16))
    c.rect(W - 34, 0, W - 30, H, (60, 70, 90))
    # Pale cone of light from the bulb down over the middle shelf.
    c.poly([(484, 72), (540, 72), (830, 760), (194, 760)], GLOW, a=0.07)
    c.poly([(496, 72), (528, 72), (700, 760), (324, 760)], GLOW, a=0.06)
    # Glass shelves with bright front edges.
    for sy in (280, 760, 940):
        c.rect(46, sy, W - 46, sy + 12, SHELF, a=0.35)
        c.rect(46, sy + 12, W - 46, sy + 16, SHELF_EDGE, a=0.75)
    # Bulb fixture at the top: housing, then the bulb, then its glow.
    c.rect(46, 0, W - 46, 40, (16, 28, 52))
    c.rect(472, 40, 552, 56, (44, 56, 78))
    c.glow(512, 72, 150, GLOW, peak=0.45)
    c.circle(512, 72, 20, BULB)
    c.circle(512, 72, 13, (255, 232, 170))
    # Cold-air wisps low in the fridge.
    for (x, y, rx, ry, a) in ((340, 990, 170, 15, 0.10),
                              (720, 1000, 190, 16, 0.08)):
        c.ellipse(x, y, rx, ry, (170, 205, 240), a=a)


def draw_clock(c):
    # Small round clock on the back wall: hands at 3:00, no digits.
    cx, cy = 170, 170
    c.circle(cx, cy, 58, (10, 18, 36))
    c.circle(cx, cy, 52, CLOCK_FACE)
    c.ring(cx, cy, 52, 52, 5, (40, 52, 70))
    for ang in range(0, 360, 30):
        t = math.radians(ang)
        x0 = int(cx + 41 * math.cos(t))
        y0 = int(cy + 41 * math.sin(t))
        x1 = int(cx + 47 * math.cos(t))
        y1 = int(cy + 47 * math.sin(t))
        c.line(x0, y0, x1, y1, (60, 70, 88), thick=3)
    c.line(cx, cy, cx + 28, cy, INK, thick=6)
    c.line(cx, cy, cx, cy - 36, INK, thick=5)
    c.circle(cx, cy, 6, INK)


def face(c, cx, cy, eye_dx, eye_r, mouth_w, happy=True):
    """Two dot eyes and a small smile (or a worried flat mouth)."""
    for sx in (-1, 1):
        ex = cx + sx * eye_dx
        c.circle(ex, cy, eye_r, INK)
        c.circle(ex - 1, cy - 1, max(1, eye_r // 3), (255, 255, 255))
    if happy:
        pts = []
        for s in range(9):
            t = s / 8.0
            x = cx - mouth_w + 2 * mouth_w * t
            y = cy + 20 + int(7 * (1 - (2 * t - 1) ** 2))
            pts.append((int(x), int(y)))
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   INK, thick=4)
    else:
        c.line(cx - mouth_w // 2, cy + 22, cx + mouth_w // 2, cy + 22,
               INK, thick=4)


def sleepy_eyes(c, cx, cy, dx, half=8):
    c.line(cx - dx - half, cy, cx - dx + half, cy, INK, thick=4)
    c.line(cx + dx - half, cy, cx + dx + half, cy, INK, thick=4)


def shadow(c, cx, cy, rx):
    c.ellipse(cx, cy, rx, max(7, rx // 6), (4, 8, 18), a=0.45)


def draw_top_shelf(c):
    """Two sleepy regulars on the top shelf."""
    # Wide jar, half asleep.
    c.rect(300, 190, 384, 280, (96, 128, 96))
    c.rect(300, 190, 384, 216, (146, 176, 146))
    c.rect(320, 168, 364, 190, (120, 90, 60))
    sleepy_eyes(c, 342, 244, 20)
    # Bottle, half asleep.
    c.rect(640, 196, 692, 280, (74, 116, 84))
    c.rect(656, 166, 676, 196, (74, 116, 84))
    c.rect(652, 156, 680, 168, (40, 60, 50))
    sleepy_eyes(c, 666, 238, 13, half=6)
    # Brown box on the right.
    c.rect(806, 220, 896, 280, (150, 110, 70))
    c.rect(806, 220, 896, 238, (190, 150, 105))


def draw_cake(c):
    """The cake slice, caught mid-party: arms up, bite already taken."""
    # Matchbox podium it was dancing on.
    c.rect(422, 668, 602, 700, (196, 110, 60))
    c.rect(422, 668, 602, 680, (226, 140, 80))
    c.rect(436, 684, 496, 692, (240, 220, 180))
    shadow(c, 512, 706, 96)
    # Wedge: wide base, narrower top.
    c.poly([(430, 668), (594, 668), (576, 492), (452, 492)],
           (245, 205, 170))
    # One sponge layer low on the wedge, below the face.
    c.poly([(436, 668), (588, 668), (586, 640), (438, 640)],
           (222, 158, 110))
    # Pink frosting dripping from the top edge.
    c.poly([(452, 492), (576, 492), (576, 516), (560, 508), (552, 528),
            (538, 512), (528, 532), (514, 514), (504, 530), (490, 512),
            (482, 528), (468, 512), (460, 524), (452, 512)],
           (245, 120, 160))
    # Cherry on top.
    c.circle(514, 474, 16, (200, 30, 50))
    c.circle(508, 468, 5, (255, 120, 140))
    c.line(514, 458, 526, 440, (60, 140, 70), thick=4)
    # A bite already taken out of the right edge.
    c.circle(588, 542, 20, BITE_BG)
    c.circle(596, 570, 16, BITE_BG)
    c.circle(580, 518, 14, BITE_BG)
    # Guilty face: wide eyes, small round mouth.
    for sx in (-1, 1):
        c.circle(512 + sx * 20, 584, 6, INK)
        c.circle(512 + sx * 20 - 1, 583, 2, (255, 255, 255))
    c.ellipse(512, 608, 9, 11, INK)
    # Arms thrown up in surrender.
    c.line(442, 586, 388, 500, (245, 205, 170), thick=10)
    c.line(582, 586, 636, 500, (245, 205, 170), thick=10)
    c.circle(386, 496, 11, (245, 205, 170))
    c.circle(638, 496, 11, (245, 205, 170))
    # Crumbs on the plate: the evidence.
    for (x, y, r) in ((470, 730, 5), (522, 744, 6), (568, 730, 5),
                      (604, 742, 4), (446, 742, 4)):
        c.circle(x, y, r, (196, 140, 90))


def draw_milk(c):
    """The milk carton on guard, flashlight trained on the cake."""
    shadow(c, 780, 768, 70)
    # Body, roof, cap, label.
    c.rect(716, 520, 844, 760, (238, 240, 244))
    c.poly([(716, 520), (844, 520), (822, 478), (738, 478)],
           (214, 220, 228))
    c.rect(772, 462, 788, 480, (40, 110, 180))
    c.rect(716, 616, 844, 674, (52, 130, 200))
    c.rect(738, 630, 822, 660, (235, 244, 252))
    # Stern guard face, brows down.
    face(c, 780, 568, 18, 6, 12, happy=False)
    c.line(750, 548, 770, 556, INK, thick=4)
    c.line(810, 548, 790, 556, INK, thick=4)
    # Arm reaching left with the flashlight.
    c.line(724, 600, 668, 588, (238, 240, 244), thick=11)
    c.rect(636, 572, 668, 602, (60, 66, 76))
    c.circle(636, 587, 11, (255, 220, 130))


def draw_beam(c):
    """The flashlight beam, freezing the cake in its spotlight."""
    c.poly([(634, 572), (634, 602), (420, 700), (420, 470)],
           (255, 220, 130), a=0.30)
    c.poly([(634, 578), (634, 596), (452, 662), (452, 512)],
           (255, 224, 150), a=0.22)


def draw_leftovers(c):
    """The leftovers tub, lid ajar, watching from the left."""
    shadow(c, 252, 768, 88)
    c.poly([(172, 760), (332, 760), (318, 580), (186, 580)],
           (200, 220, 230), a=0.94)
    c.ellipse(252, 580, 70, 17, (232, 150, 60))
    c.ellipse(252, 578, 56, 12, (240, 170, 80))
    # Lid leaning against the tub.
    c.poly([(330, 580), (380, 648), (368, 660), (318, 596)],
           (170, 190, 205))
    face(c, 252, 652, 19, 6, 14)
    # Arms forward on the table.
    c.line(196, 700, 282, 736, (200, 220, 230), thick=9)
    c.line(312, 700, 362, 736, (200, 220, 230), thick=9)


def draw_egg(c):
    """A sleepy egg in a nightcap, dozing at the plate."""
    shadow(c, 400, 766, 50)
    c.ellipse(400, 706, 46, 60, (248, 244, 232))
    c.poly([(360, 668), (440, 668), (432, 632), (392, 626)],
           (70, 110, 180))
    c.circle(438, 630, 11, (70, 110, 180))
    sleepy_eyes(c, 400, 702, 16, half=9)
    c.ellipse(400, 728, 7, 6, INK)


def draw_pickle_jar(c):
    """A jar of pickles, wide awake beside the plate."""
    shadow(c, 624, 768, 52)
    c.rect(578, 622, 670, 760, (120, 160, 90), a=0.92)
    c.rect(578, 622, 670, 644, (170, 200, 140), a=0.92)
    c.rect(586, 606, 662, 624, (140, 110, 70))
    c.ellipse(606, 700, 15, 34, (60, 130, 60))
    c.ellipse(640, 696, 14, 32, (80, 150, 70))
    face(c, 624, 688, 15, 5, 11)


def draw_bottom_shelf(c):
    """The audience below: bottles and a jam jar, fast asleep."""
    # Ketchup bottle.
    c.rect(240, 838, 298, 940, (190, 50, 50))
    c.rect(258, 812, 280, 838, (190, 50, 50))
    c.rect(262, 800, 276, 812, (120, 30, 30))
    c.rect(240, 884, 298, 918, (240, 235, 225))
    sleepy_eyes(c, 269, 862, 11, half=6)
    # Mustard bottle.
    c.rect(384, 850, 434, 940, (230, 190, 60))
    c.rect(398, 826, 420, 850, (230, 190, 60))
    c.rect(402, 814, 416, 826, (180, 40, 40))
    sleepy_eyes(c, 409, 876, 10, half=6)
    # Jam jar.
    c.rect(660, 862, 738, 940, (150, 60, 90), a=0.95)
    c.rect(660, 862, 738, 884, (190, 90, 120), a=0.95)
    c.rect(684, 846, 714, 862, (200, 180, 90))
    sleepy_eyes(c, 699, 904, 13, half=7)
    # Ice-cream tub tipped on its side, fast asleep.
    c.ellipse(880, 914, 58, 34, (240, 200, 220))
    c.ellipse(880, 914, 46, 24, (250, 225, 235))
    sleepy_eyes(c, 880, 914, 14, half=6)


def draw_plate(c):
    """The dinner plate the meeting gathers around."""
    c.ellipse(512, 756, 272, 40, (10, 16, 32), a=0.4)
    c.ellipse(512, 750, 270, 38, (232, 236, 242))
    c.ellipse(512, 750, 228, 30, (214, 220, 230))
    c.ring(512, 750, 250, 34, 4, (170, 180, 195))


def draw_vignette(c):
    c.rect(0, 0, W, 24, (4, 8, 18), a=0.3)
    c.rect(0, H - 24, W, H, (4, 8, 18), a=0.3)
    c.rect(0, 0, 24, H, (4, 8, 18), a=0.28)
    c.rect(W - 24, 0, W, H, (4, 8, 18), a=0.28)


def build():
    c = Canvas(W, H)
    draw_background(c)
    draw_clock(c)
    draw_top_shelf(c)
    draw_leftovers(c)
    draw_plate(c)
    draw_cake(c)
    draw_beam(c)
    draw_milk(c)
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
