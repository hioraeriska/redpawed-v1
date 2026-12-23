#!/usr/bin/env python3
"""Caught Red-Pawed: a guilty dog beside a ruined Christmas dinner.

Pure standard library. Draws one deterministic 1024x1024 PNG with a small
span-fill rasteriser: warm dining room, wrecked table, turkey skeleton,
cranberry paw-print trail, and a very innocent dog holding up one red paw
while hiding a drumstick behind its back.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, color, alpha=255):
        y = int(round(y))
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            inv = 255 - alpha
            r, g, b = color
            for i in range(base, base + n * 3, 3):
                self.px[i] = (r * alpha + self.px[i] * inv) // 255
                self.px[i + 1] = (g * alpha + self.px[i + 1] * inv) // 255
                self.px[i + 2] = (b * alpha + self.px[i + 2] * inv) // 255

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, color, alpha)

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        span_y = max(1, y1 - y0)
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, mix(top, bottom, (y - y0) / span_y))

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, rot=0.0):
        if rot == 0.0:
            for dy in range(-int(ry), int(ry) + 1):
                t = dy / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self.span(cy + dy, cx - dx, cx + dx, color, alpha)
            return
        cr, sr = math.cos(rot), math.sin(rot)
        reach = int(math.hypot(rx, ry)) + 1
        for dy in range(-reach, reach + 1):
            lo = None; hi = None
            for dx in range(-reach, reach + 1):
                u = (dx * cr + dy * sr) / rx
                v = (-dx * sr + dy * cr) / ry
                if u * u + v * v <= 1:
                    if lo is None:
                        lo = dx
                    hi = dx
            if lo is not None:
                self.span(cy + dy, cx + lo, cx + hi, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color, alpha)

    def curve(self, p0, p1, p2, width, color, alpha=255):
        prev = p0
        for i in range(1, 41):
            t = i / 40
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            self.line(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)

    def ring(self, cx, cy, rx, ry, width, color, alpha=255):
        self.ellipse(cx, cy, rx, ry, color, alpha)
        # caller paints the interior afterwards when a hollow ring is needed

    def save_png(self, path):
        raw = bytearray()
        stride = W * 3
        for y in range(H):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(kind, data):
            body = kind + data
            return (struct.pack(">I", len(data)) + body +
                    struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)
        return len(png)


INK = (58, 34, 24)
CREAM = (255, 243, 214)
RED = (178, 34, 44)
DARKRED = (128, 22, 34)
GREEN = (34, 92, 58)
GOLD = (238, 178, 64)

FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def draw_text(c, text, cx, cy, scale, color):
    width = len(text) * 6 * scale - scale
    x = cx - width / 2
    y = cy - 7 * scale / 2
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    c.rect(x + col_i * scale, y + row_i * scale,
                           x + (col_i + 1) * scale - 2,
                           y + (row_i + 1) * scale - 2, color)
        x += 6 * scale


def paw_print(c, cx, cy, size, color, alpha=235, rot=0.0):
    c.ellipse(cx, cy + size * 0.28, size * 0.62, size * 0.48, color, alpha, rot)
    for dx, dy in [(-0.72, -0.34), (-0.25, -0.58), (0.25, -0.58), (0.72, -0.34)]:
        c.ellipse(cx + dx * size, cy + dy * size, size * 0.24, size * 0.32,
                  color, alpha, rot)


def room(c, rng):
    c.vgrad(0, 0, W - 1, 700, (24, 66, 62), (46, 96, 78))
    c.rect(0, 690, W - 1, 724, (222, 190, 138))
    c.vgrad(0, 724, W - 1, H - 1, (122, 76, 42), (82, 48, 28))
    for i in range(9):
        y = 748 + i * 34
        c.line(0, y, W, y - 18, 3, (66, 38, 22), 120)
    # wallpaper diamonds, faint
    for gx in range(40, W, 92):
        for gy in range(44, 680, 92):
            c.poly([(gx, gy - 13), (gx + 13, gy), (gx, gy + 13), (gx - 13, gy)],
                   (255, 226, 160), 26)
    # arched snowy window, upper left
    c.ellipse(178, 196, 128, 150, (238, 204, 140))
    c.ellipse(178, 196, 112, 134, (22, 42, 78))
    c.ellipse(178, 302, 108, 34, (214, 230, 244))
    c.circle(238, 118, 27, (250, 238, 196))
    c.circle(226, 110, 24, (22, 42, 78))
    for _ in range(90):
        c.circle(rng.uniform(84, 274), rng.uniform(82, 300),
                 rng.uniform(1.6, 3.6), (245, 250, 255), 220)
    c.line(178, 66, 178, 326, 9, (238, 204, 140))
    c.line(70, 206, 288, 206, 9, (238, 204, 140))
    # garland with lights across the top
    for i in range(17):
        x = 20 + i * 62
        y = 34 + 26 * math.sin(i * 0.85)
        c.circle(x, y, 17, GREEN)
        c.circle(x + 14, y + 9, 13, (44, 118, 72))
    bulb_cols = [RED, GOLD, (84, 170, 230), (245, 120, 170)]
    for i in range(25):
        x = 34 + i * 41
        y = 52 + 26 * math.sin((x / 62) * 0.85)
        c.circle(x, y, 15, bulb_cols[i % 4], 70)
        c.circle(x, y, 7, bulb_cols[i % 4])
        c.circle(x - 2, y - 2, 2, (255, 255, 255))


def tree(c, rng):
    cx = 888
    c.rect(cx - 16, 612, cx + 16, 676, (96, 58, 34))
    layers = [(150, 560), (128, 452), (104, 348), (76, 252), (46, 168)]
    for half, base_y in layers:
        c.poly([(cx - half, base_y), (cx + half, base_y), (cx, base_y - 190)],
               (26, 84, 52))
        c.poly([(cx - half * 0.72, base_y - 8), (cx + half * 0.3, base_y - 8),
                (cx, base_y - 168)], (36, 108, 66))
    # star
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = 34 if i % 2 == 0 else 15
        pts.append((cx + rad * math.cos(ang), 96 + rad * math.sin(ang)))
    c.poly(pts, GOLD)
    c.circle(cx, 96, 30, GOLD, 55)
    cols = [RED, GOLD, (96, 180, 240), (245, 130, 180), (250, 240, 210)]
    for i in range(46):
        t = rng.random()
        y = 170 + t * 430
        half = 34 + t * 118
        x = cx + rng.uniform(-half, half) * 0.88
        col = cols[i % len(cols)]
        c.circle(x, y, 11, col, 80)
        c.circle(x, y, 6.5, col)
        c.circle(x - 2, y - 2, 2, (255, 255, 255))
    # presents under tree
    for x, y, w, h, col in [(788, 668, 74, 52, RED), (884, 682, 62, 42, (52, 110, 170)),
                            (842, 632, 54, 40, (120, 70, 160))]:
        c.rect(x, y, x + w, y + h, col)
        c.rect(x + w // 2 - 5, y, x + w // 2 + 5, y + h, GOLD)
        c.rect(x, y + h // 2 - 4, x + w, y + h // 2 + 4, GOLD)


def table_and_wreck(c, rng):
    # shadow + tablecloth
    c.ellipse(500, 930, 500, 66, (40, 22, 14), 110)
    c.poly([(36, 646), (988, 646), (948, 916), (76, 916)], (250, 244, 228))
    c.poly([(36, 646), (988, 646), (972, 726), (52, 726)], (255, 250, 238))
    for i in range(9):  # cloth folds
        x = 120 + i * 98
        c.line(x, 726, x - 12, 910, 7, (226, 214, 192), 150)
    c.rect(52, 700, 972, 724, RED)
    c.rect(52, 700, 972, 708, DARKRED)
    # red paw-print trail across the cloth toward the dog
    trail = [(150, 812, 30), (238, 852, 34), (338, 820, 38), (438, 862, 42)]
    for x, y, s in trail:
        paw_print(c, x, y, s, (196, 40, 52), 225)
    # turkey platter with a picked-clean skeleton, left of the dog
    c.ellipse(272, 668, 196, 46, (176, 188, 198))
    c.ellipse(272, 658, 182, 40, (232, 238, 242))
    c.ellipse(272, 664, 150, 30, (196, 120, 58), 160)  # gravy slick
    bone = (246, 236, 214)
    c.ellipse(272, 618, 104, 40, bone)                  # ribcage body
    for i in range(6):                                  # ribs
        x = 206 + i * 27
        c.curve((x, 646), (x - 8, 592), (x + 16, 580), 9, (214, 198, 168))
        c.curve((x, 646), (x - 8, 592), (x + 16, 580), 5, bone)
    c.line(176, 626, 128, 596, 15, bone)                 # drumstick bones
    c.circle(122, 592, 15, bone); c.circle(140, 584, 13, bone)
    c.line(368, 626, 420, 600, 15, bone)
    c.circle(426, 596, 15, bone); c.circle(410, 586, 13, bone)
    c.ellipse(272, 600, 46, 22, (226, 210, 182))         # breastbone
    # overturned gravy boat + spill
    c.ellipse(508, 700, 66, 20, (120, 74, 36), 190)
    c.ellipse(548, 672, 52, 30, (240, 244, 246), 255, -0.5)
    c.ellipse(548, 672, 40, 21, (196, 208, 216), 255, -0.5)
    c.ellipse(548, 674, 30, 14, (150, 92, 44), 255, -0.5)
    # spilled cranberry bowl, berries everywhere
    c.poly([(96, 716), (196, 716), (176, 756), (116, 756)], (52, 110, 170))
    c.ellipse(146, 716, 52, 13, (84, 150, 205))
    for _ in range(34):
        x = rng.uniform(70, 560); y = rng.uniform(668, 900)
        if 430 < x < 560 and y > 760:
            continue
        c.circle(x, y, rng.uniform(5, 9), (176, 30, 48))
        c.circle(x - 2, y - 2, 2, (255, 190, 190))
    # scattered peas, carrots, a fallen candle, tilted plates
    for _ in range(40):
        x = rng.uniform(90, 940); y = rng.uniform(660, 896)
        c.circle(x, y, rng.uniform(4, 7), (86, 160, 74))
    for x, y, a in [(660, 852, 0.6), (806, 788, -0.4), (214, 884, 0.2)]:
        c.poly([(x, y), (x + 58 * math.cos(a), y + 58 * math.sin(a)),
                (x + 10, y + 16)], (238, 128, 44))
        c.circle(x + 4, y + 4, 8, GREEN)
    c.line(742, 700, 830, 664, 20, (250, 244, 226))     # fallen candle
    c.ellipse(842, 660, 20, 12, GOLD, 255, -0.4)
    c.circle(856, 646, 13, (255, 190, 80), 90)
    c.ellipse(856, 646, 7, 11, (255, 214, 110))
    for x, y, rx in [(648, 716, 58), (884, 724, 52), (120, 806, 46)]:
        c.ellipse(x, y, rx, rx * 0.34, (206, 216, 224))
        c.ellipse(x, y - 4, rx * 0.78, rx * 0.26, (246, 249, 250))
    # empty pie tin worn like evidence, right side
    c.ellipse(856, 838, 66, 24, (188, 196, 204))
    c.ellipse(856, 830, 58, 20, (226, 232, 238))
    c.ellipse(856, 832, 42, 13, (210, 150, 84), 170)


def dog(c, rng):
    fur = (206, 142, 78)
    fur_dark = (164, 102, 52)
    fur_light = (238, 186, 116)
    cream = (252, 232, 196)
    cx = 618
    # tail thumping guiltily behind, right side
    c.curve((742, 800), (872, 792), (896, 700), 44, fur_dark)
    c.curve((742, 800), (872, 792), (896, 700), 30, fur)
    c.circle(896, 696, 26, cream)
    # body sitting on the table
    c.ellipse(cx, 742, 176, 168, fur_dark)
    c.ellipse(cx, 730, 166, 160, fur)
    # drumstick "hidden" behind the back, plainly peeking out on the left
    c.ellipse(452, 664, 42, 60, (168, 92, 44), 255, 0.55)
    c.ellipse(440, 646, 25, 40, (202, 128, 64), 255, 0.55)
    c.line(446, 618, 402, 574, 16, (246, 236, 214))
    c.circle(396, 566, 17, (246, 236, 214))
    c.circle(416, 556, 15, (246, 236, 214))
    c.ellipse(cx - 6, 772, 104, 122, cream)             # belly
    c.ellipse(cx - 6, 756, 88, 104, (255, 242, 214))
    # haunches + hind paws with red toes
    for sx in (-1, 1):
        c.ellipse(cx + sx * 152, 836, 76, 58, fur, 255, sx * 0.35)
        c.ellipse(cx + sx * 168, 884, 62, 30, fur_light)
        for t in range(3):
            c.circle(cx + sx * 168 + (t - 1) * 30, 874, 11, (196, 40, 52))
    # left front leg planted, paw in the cranberry
    c.curve((528, 700), (498, 796), (506, 876), 56, fur)
    c.ellipse(508, 886, 44, 26, fur_light)
    paw_print(c, 508, 884, 30, (196, 40, 52), 240)
    # ears first (behind head), long and droopy, hanging to the shoulders
    for sx in (-1, 1):
        c.ellipse(cx + sx * 172, 478, 58, 178, fur_dark, 255, sx * 0.16)
        c.ellipse(cx + sx * 166, 486, 40, 152, (132, 78, 40), 255, sx * 0.16)
        c.ellipse(cx + sx * 160, 520, 24, 104, (108, 62, 32), 255, sx * 0.16)
    # head, big and close
    c.ellipse(cx, 452, 196, 176, fur_dark)
    c.ellipse(cx, 442, 188, 168, fur)
    c.ellipse(cx - 52, 382, 118, 92, fur_light, 150)    # forehead light
    # cheek fluff
    for sx in (-1, 1):
        for i in range(4):
            c.circle(cx + sx * (168 - i * 8), 520 + i * 34, 34 - i * 3, fur)
    # muzzle
    c.ellipse(cx, 540, 112, 80, cream)
    c.ellipse(cx, 526, 96, 64, (255, 244, 220))
    # gravy smear + drip on chin (the evidence)
    c.ellipse(cx + 34, 584, 52, 20, (150, 92, 44), 215)
    c.ellipse(cx + 58, 610, 13, 30, (150, 92, 44), 235)
    c.circle(cx + 58, 644, 12, (150, 92, 44), 235)
    c.ellipse(cx - 84, 548, 20, 11, (196, 40, 52), 190)  # cranberry cheek
    # nose
    c.ellipse(cx, 492, 44, 32, (52, 36, 34))
    c.ellipse(cx - 14, 480, 16, 9, (140, 110, 104))
    c.line(cx, 522, cx, 544, 7, INK)
    # guilty little smile, one side higher
    c.curve((cx - 52, 552), (cx - 8, 578), (cx + 40, 548), 8, INK)
    c.curve((cx + 40, 548), (cx + 62, 540), (cx + 74, 528), 8, INK)
    # one tooth peeking out
    c.poly([(cx + 18, 566), (cx + 40, 564), (cx + 30, 592)], (255, 255, 255))
    # huge wide eyes glancing sideways at the skeleton (left)
    for sx in (-1, 1):
        ex = cx + sx * 84
        c.ellipse(ex, 410, 52, 60, (255, 252, 246))
        c.ellipse(ex, 410, 52, 60, INK, 0)  # no-op keeps shape order clear
        c.circle(ex - 26, 398, 25, (84, 52, 30))        # iris, glancing left
        c.circle(ex - 26, 398, 14, (30, 20, 16))        # pupil
        c.circle(ex - 35, 385, 8, (255, 255, 255))      # highlights
        c.circle(ex - 16, 412, 4, (255, 255, 255))
        # eyelid line + high, arched guilty brow (inner ends up)
        c.curve((ex - 50, 394), (ex, 350), (ex + 50, 394), 8, INK)
        inner = ex - sx * 44
        c.curve((inner, 318), (ex, 300), (ex + sx * 48, 330), 13, fur_dark)
    # forehead worry wrinkles
    c.curve((cx - 44, 344), (cx, 330), (cx + 44, 344), 6, fur_dark, 170)
    c.curve((cx - 34, 366), (cx, 354), (cx + 34, 366), 6, fur_dark, 140)
    # Santa hat slipped sideways: cone flops to the left, pompom by the ear
    c.poly([(cx - 138, 322), (cx + 118, 286), (cx - 196, 168), (cx - 96, 300)],
           RED)
    c.poly([(cx - 138, 322), (cx + 40, 300), (cx - 196, 168), (cx - 96, 300)],
           (206, 52, 60))
    c.curve((cx - 196, 168), (cx - 252, 226), (cx - 238, 318), 54, RED)
    c.curve((cx - 196, 168), (cx - 252, 226), (cx - 238, 318), 34, (206, 52, 60))
    c.circle(cx - 236, 336, 36, (255, 250, 240))        # pompom
    c.circle(cx - 250, 322, 21, (255, 255, 255))
    c.line(cx - 150, 332, cx + 132, 292, 46, (255, 250, 240))  # brim
    c.line(cx - 150, 322, cx + 132, 282, 16, (255, 255, 255))
    # holly sprig on the brim
    c.ellipse(cx - 128, 300, 26, 13, GREEN, 255, -0.6)
    c.ellipse(cx - 104, 292, 26, 13, (44, 118, 72), 255, 0.5)
    for dx, dy in [(0, 0), (16, 8), (6, 18)]:
        c.circle(cx - 116 + dx, 308 + dy, 9, RED)
    # raised right paw, palm to camera, dripping cranberry: RED-PAWED
    c.curve((726, 690), (806, 640), (838, 556), 58, fur)
    c.ellipse(846, 512, 66, 78, fur_dark)
    c.ellipse(846, 506, 60, 72, fur_light)
    paw_print(c, 846, 512, 52, (206, 36, 50), 255)
    c.ellipse(846, 596, 10, 26, (206, 36, 50), 230)     # drip
    c.circle(846, 628, 10, (206, 36, 50), 230)
    # fur strokes, seeded and deterministic
    for _ in range(120):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(0.82, 0.99)
        x = cx + 180 * rad * math.cos(ang)
        y = 442 + 160 * rad * math.sin(ang)
        if y > 470 and abs(x - cx) < 150:
            continue
        c.line(x, y, x + rng.uniform(-5, 5), y + rng.uniform(6, 11), 3,
               fur_dark, 70)
    for _ in range(90):
        x = rng.uniform(cx - 160, cx + 160)
        y = rng.uniform(620, 880)
        if abs(x - cx) < 96 and y > 680:
            continue
        c.line(x, y, x + rng.uniform(-6, 6), y + rng.uniform(8, 15), 3,
               fur_dark, 80)


def finish(c):
    # warm vignette corners
    for x, y in [(0, 0), (W, 0), (0, H), (W, H)]:
        c.circle(x, y, 330, (30, 16, 10), 52)
    # caption ribbon: the alibi
    c.poly([(150, 936), (874, 936), (898, 976), (874, 1012), (150, 1012),
            (126, 976)], (128, 22, 34))
    c.poly([(162, 944), (862, 944), (882, 976), (862, 1004), (162, 1004),
            (142, 976)], (255, 243, 214))
    draw_text(c, "IT WAS LIKE THAT WHEN I GOT HERE.", 512, 975, 3.4, (128, 22, 34))


def main():
    rng = random.Random(20261223)
    c = Canvas()
    room(c, rng)
    tree(c, rng)
    table_and_wreck(c, rng)
    dog(c, rng)
    finish(c)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = c.save_png(path)
    print(f"wrote {path} {size} bytes")


if __name__ == "__main__":
    main()
