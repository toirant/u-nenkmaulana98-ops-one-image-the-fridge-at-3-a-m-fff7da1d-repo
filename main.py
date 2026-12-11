#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure-stdlib procedural illustration.  The leftovers hold their nightly
meeting around a bottle-cap table under the fridge bulb, the milk carton
stands guard with a flashlight beam, and the cake (one slice missing,
frosting on its face) pretends nothing happened.  A wall clock reads 3:00.

Rendered at 2x and box-downsampled for smooth edges, then encoded as PNG
with zlib/struct only -- no third-party libraries, no network, fully
deterministic.
"""
import math
import os
import struct
import sys
import zlib

SS = 2                      # supersampling factor
W = H = 1024                # final image size
CW, CH = W * SS, H * SS     # canvas size

# palette (r, g, b)
NIGHT = (10, 16, 38)
NIGHT2 = (18, 28, 58)
FRIDGE_OUT = (168, 188, 205)
FRIDGE_EDGE = (92, 116, 140)
INSIDE_TOP = (38, 74, 96)
INSIDE_BOT = (16, 38, 62)
SHELF = (150, 196, 214)
SHELF_EDGE = (70, 110, 134)
GLOW = (255, 214, 130)
BULB = (255, 240, 190)
INK = (24, 26, 40)
WHITE = (250, 250, 246)
CREAM = (255, 244, 214)
PINK = (244, 130, 170)
PINK_D = (214, 84, 130)
RED = (214, 52, 52)
ORANGE = (244, 138, 44)
YELLOW = (250, 196, 64)
CHEESE = (250, 178, 44)
GREEN = (84, 176, 84)
GREEN_D = (44, 128, 62)
PICKLE = (110, 190, 96)
BROWN = (146, 88, 48)
TAN = (222, 172, 110)
BLUE = (70, 130, 210)
PURPLE = (138, 96, 196)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def blend(self, x, y, c, a):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            ia = 1.0 - a
            self.px[i] = int(self.px[i] * ia + c[0] * a)
            self.px[i + 1] = int(self.px[i + 1] * ia + c[1] * a)
            self.px[i + 2] = int(self.px[i + 2] * ia + c[2] * a)

    def rect(self, x0, y0, x1, y1, c):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        row = bytes(c) * max(0, x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def vgrad(self, x0, y0, x1, y1, top, bot):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        span = max(1, y1 - y0)
        for y in range(y0, y1):
            t = (y - y0) / span
            c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self.rect(x0, y, x1, y + 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.rect(cx - dx, y, cx + dx, y + 1, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def ring(self, cx, cy, r, width, c):
        steps = max(24, int(r * SS * 2))
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, c)

    def poly(self, pts, c):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.rect(nodes[i], y, nodes[i + 1], y + 1, c)

    def line(self, x0, y0, x1, y1, width, c):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * SS))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, c)

    def rrect(self, x0, y0, x1, y1, r, c):
        self.rect((x0 + r) * SS, y0 * SS, (x1 - r) * SS, y1 * SS, c)
        self.rect(x0 * SS, (y0 + r) * SS, x1 * SS, (y1 - r) * SS, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, c)

    def glow(self, cx, cy, r, c, strength):
        cx, cy, r = cx * SS, cy * SS, r * SS
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                d = math.hypot(x - cx, y - cy) / r
                if d < 1:
                    self.blend(x, y, c, strength * (1 - d) ** 2)

    def beam(self, pts, c, a):
        # translucent polygon, scanline blend
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[i]), int(nodes[i + 1])):
                    self.blend(x, y, c, a)


def eyes(cv, cx, cy, gap, r=7, look=(0, 0), sleepy=False):
    for s in (-1, 1):
        ex = cx + s * gap
        if sleepy:
            # closed, curved eyelid
            for i in range(17):
                a = math.pi * i / 16
                cv.circle(ex - r - 2 + (2 * r + 4) * i / 16,
                          cy + math.sin(a) * (r * 0.7), 3, INK)
            continue
        cv.circle(ex, cy, r + 3, WHITE)
        cv.circle(ex + look[0], cy + look[1], r, INK)
        cv.circle(ex + look[0] + 2, cy + look[1] - 2, max(2, r // 3), WHITE)


def smile(cv, cx, cy, w, c=INK, flip=False):
    steps = 24
    for i in range(steps + 1):
        a = math.pi * i / steps
        x = cx - w + 2 * w * i / steps
        y = cy + (math.sin(a) * w * 0.55) * (-1 if flip else 1)
        cv.circle(x, y, 3.2, c)


def cheeks(cv, cx, cy, gap):
    for s in (-1, 1):
        cv.ellipse(cx + s * gap, cy, 13, 8, (248, 160, 160))


def draw():
    cv = Canvas(CW, CH)

    # ---- dark kitchen ----
    cv.vgrad(0, 0, CW, CH, NIGHT2, NIGHT)
    # moon window, top-left corner peeking past the fridge
    cv.rrect(18, 26, 150, 168, 10, (24, 38, 78))
    cv.rrect(28, 36, 140, 158, 8, (16, 28, 64))
    cv.circle(104, 74, 24, (244, 240, 200))
    cv.circle(92, 66, 21, (16, 28, 64))
    for sx, sy in ((48, 58), (66, 118), (122, 128), (44, 140)):
        cv.circle(sx, sy, 3, (220, 228, 255))
    cv.rect(80 * SS, 36 * SS, 86 * SS, 158 * SS, (24, 38, 78))
    cv.rect(28 * SS, 92 * SS, 140 * SS, 98 * SS, (24, 38, 78))

    # wall clock reading 3:00, top-right, clear of the fridge
    cv.circle(948, 60, 50, INK)
    cv.circle(948, 60, 43, CREAM)
    for i in range(12):
        a = 2 * math.pi * i / 12
        cv.circle(948 + 34 * math.sin(a), 60 - 34 * math.cos(a), 3.5, INK)
    cv.line(948, 60, 948, 30, 7, INK)          # minute hand up
    cv.line(948, 60, 976, 60, 9, RED)         # hour hand at 3
    cv.circle(948, 60, 6, INK)

    # floor shadow
    cv.ellipse(512, 982, 430, 34, (6, 10, 26))

    # ---- fridge body (open, door swung to the right edge) ----
    cv.rrect(118, 58, 906, 972, 34, FRIDGE_EDGE)
    cv.rrect(130, 70, 894, 960, 28, FRIDGE_OUT)
    # interior cavity
    cv.rrect(162, 102, 862, 928, 20, INSIDE_BOT)
    cv.vgrad(162 * SS, 102 * SS, 862 * SS, 928 * SS, INSIDE_TOP, INSIDE_BOT)
    # door hint on the right: pale slab with jars
    cv.rrect(884, 120, 1006, 930, 18, (140, 166, 188))
    cv.rrect(896, 140, 994, 910, 14, (120, 148, 172))
    for jy, jc in ((300, RED), (470, ORANGE), (640, GREEN)):
        cv.rrect(912, jy - 62, 978, jy + 62, 12, (196, 222, 234))
        cv.rrect(920, jy - 34, 970, jy + 54, 9, jc)
        cv.rect(912 * SS, (jy - 62) * SS, 978 * SS, (jy - 44) * SS, (90, 110, 130))
        eyes(cv, 945, jy + 8, 13, 5, look=(-2, 0))

    # bulb + glow at top centre of the cavity
    cv.glow(512, 210, 430, GLOW, 0.34)
    cv.rect(492 * SS, 102 * SS, 532 * SS, 128 * SS, (90, 110, 130))
    cv.circle(512, 152, 30, (255, 224, 150))
    cv.circle(512, 152, 21, BULB)
    cv.circle(504, 144, 7, WHITE)
    # light cone down to the meeting table
    cv.beam([(486, 168), (538, 168), (700, 640), (324, 640)], GLOW, 0.13)

    # shelves
    for sy in (352, 664, 884):
        cv.rect(162 * SS, sy * SS, 862 * SS, (sy + 14) * SS, SHELF)
        cv.rect(162 * SS, (sy + 14) * SS, 862 * SS, (sy + 22) * SS, SHELF_EDGE)

    # ================= top shelf: cake + milk guard =================
    # --- cake, one slice gone, frosting moustache, looking innocent ---
    # plate
    cv.ellipse(330, 344, 150, 20, (210, 226, 238))
    cv.ellipse(330, 338, 138, 17, WHITE)
    # cake body; the pale cut face on the right is where a slice was taken
    cv.rrect(212, 238, 448, 338, 14, (250, 226, 196))
    cv.poly([(448, 252), (448, 338), (366, 338)], (232, 184, 128))
    cv.poly([(448, 252), (448, 338), (366, 338)], (232, 184, 128))
    cv.line(448, 252, 366, 338, 5, (196, 140, 96))
    # pink frosting top + drips, ending short where the slice is missing
    cv.rrect(206, 214, 420, 262, 16, PINK)
    for dx, dl in ((238, 34), (292, 22), (346, 40)):
        cv.rrect(dx, 248, dx + 26, 248 + dl, 12, PINK)
    cv.poly([(420, 214), (448, 252), (420, 262)], PINK)
    # cherries (one spot conspicuously empty)
    for cx in (252, 322):
        cv.circle(cx, 208, 17, RED)
        cv.circle(cx - 5, 201, 5, (255, 180, 180))
        cv.line(cx, 194, cx + 10, 178, 4, GREEN_D)
    cv.circle(392, 210, 15, PINK_D)  # empty cherry dent
    # face: wide innocent eyes looking away from the missing slice
    eyes(cv, 300, 292, 30, 9, look=(-4, -3))
    smile(cv, 300, 316, 18)
    cheeks(cv, 300, 312, 58)
    # frosting moustache -- the giveaway
    cv.ellipse(282, 310, 20, 9, PINK)
    cv.ellipse(318, 310, 20, 9, PINK)
    # tiny arms shrugging
    cv.line(216, 300, 176, 268, 11, (232, 184, 128))
    cv.circle(172, 264, 11, (232, 184, 128))
    # the stolen slice on a tiny plate beside it, caught mid-escape
    cv.ellipse(528, 346, 64, 11, WHITE)
    cv.poly([(478, 340), (572, 282), (572, 340)], (250, 226, 196))
    cv.poly([(478, 340), (572, 282), (572, 300), (496, 340)], PINK)
    cv.circle(556, 276, 14, RED)
    cv.circle(551, 270, 4, (255, 180, 180))
    eyes(cv, 540, 322, 13, 5.5, look=(3, -2))
    smile(cv, 540, 336, 9)

    # --- milk carton standing guard, flashlight beam sweeping left ---
    mx, my = 726, 352  # base centre on top shelf
    cv.beam([(mx - 58, my - 118), (mx - 70, my - 88), (470, my - 30),
             (470, my - 150)], (255, 236, 170), 0.20)
    # carton body
    cv.rrect(mx - 56, my - 150, mx + 56, my, 8, WHITE)
    cv.poly([(mx - 56, my - 150), (mx + 56, my - 150), (mx + 30, my - 196),
             (mx - 30, my - 196)], (226, 236, 246))
    cv.rect((mx - 30) * SS, (my - 208) * SS, (mx + 30) * SS, (my - 194) * SS, BLUE)
    # blue label band with a cow spot
    cv.rect((mx - 56) * SS, (my - 66) * SS, (mx + 56) * SS, my * SS, BLUE)
    cv.ellipse(mx + 18, my - 34, 24, 15, WHITE)
    cv.ellipse(mx - 30, my - 18, 15, 10, WHITE)
    # stern guard face
    eyes(cv, mx, my - 112, 22, 8, look=(-3, 1))
    cv.line(mx - 40, my - 134, mx - 8, my - 124, 7, INK)   # angry brows
    cv.line(mx + 40, my - 134, mx + 8, my - 124, 7, INK)
    cv.line(mx - 14, my - 84, mx + 14, my - 84, 6, INK)    # flat mouth
    # arm holding flashlight toward the cake
    cv.line(mx - 52, my - 96, mx - 92, my - 104, 13, WHITE)
    cv.rrect(mx - 118, my - 122, mx - 82, my - 86, 6, RED)
    cv.circle(mx - 116, my - 104, 13, BULB)
    # other arm akimbo, little feet
    cv.line(mx + 52, my - 96, mx + 88, my - 62, 13, WHITE)
    cv.ellipse(mx - 30, my + 4, 24, 9, INK)
    cv.ellipse(mx + 30, my + 4, 24, 9, INK)
    # guard cap
    cv.poly([(mx - 44, my - 196), (mx + 44, my - 196), (mx + 30, my - 228),
             (mx - 30, my - 228)], BLUE)
    cv.ellipse(mx - 46, my - 194, 30, 8, (44, 92, 170))
    cv.circle(mx, my - 214, 8, YELLOW)  # guard badge

    # ================= middle shelf: the leftovers' meeting =================
    # rug of light on the shelf
    cv.ellipse(512, 656, 300, 26, (255, 226, 160))

    # --- attendees behind the table (drawn first) ---
    # cheese wedge, chairing, tiny pointer
    cv.poly([(330, 560), (470, 470), (470, 560)], CHEESE)
    cv.poly([(330, 560), (470, 470), (470, 560)], CHEESE)
    for hx, hy, hr in ((420, 520, 15), (448, 492, 10), (392, 544, 9)):
        cv.circle(hx, hy, hr, (214, 138, 26))
    eyes(cv, 428, 512, 17, 7, look=(2, 2))
    smile(cv, 428, 534, 13)
    cv.line(462, 528, 512, 496, 9, CHEESE)          # pointer arm
    cv.line(512, 496, 552, 470, 5, BROWN)
    # broccoli with glasses, taking notes
    cv.rrect(576, 512, 606, 566, 10, (168, 216, 140))
    for bx, by, br in ((556, 486, 34), (596, 462, 40), (634, 488, 33),
                       (576, 500, 30), (618, 502, 28)):
        cv.circle(bx, by, br, GREEN)
    for bx, by in ((570, 470), (610, 448), (632, 478)):
        cv.circle(bx, by, 9, GREEN_D)
    eyes(cv, 594, 488, 19, 7, look=(0, 3))
    cv.ring(575, 488, 17, 4.5, INK)
    cv.ring(613, 488, 17, 4.5, INK)
    cv.line(592, 488, 596, 488, 4, INK)
    smile(cv, 594, 512, 11)
    cv.rrect(622, 520, 676, 566, 5, WHITE)          # notebook
    for i in range(3):
        cv.line(632, 534 + i * 11, 666, 534 + i * 11, 3.5, (150, 170, 200))
    cv.line(606, 540, 636, 548, 9, (168, 216, 140))

    # --- the bottle-cap table ---
    cv.ellipse(512, 642, 196, 40, (120, 84, 40))
    cv.ellipse(512, 628, 196, 40, (168, 116, 62))
    cv.ellipse(512, 622, 178, 34, (196, 142, 82))
    # meeting papers / escape map spread across the table
    cv.poly([(404, 606), (512, 586), (512, 646), (404, 646)], WHITE)
    cv.poly([(512, 586), (622, 606), (622, 646), (512, 646)], (238, 242, 248))
    cv.line(512, 586, 512, 646, 3.5, (170, 186, 205))
    # dashed escape route ending in a red X
    for i in range(6):
        cv.circle(428 + i * 13, 634 - i * 4, 3.5, (120, 150, 190))
    cv.line(492, 596, 508, 612, 5, RED)
    cv.line(508, 596, 492, 612, 5, RED)
    for i in range(3):
        cv.line(532, 604 + i * 13, 600, 604 + i * 13, 4, (150, 170, 200))
    # tiny mugs
    for gx, gc in ((368, RED), (660, BLUE)):
        cv.rrect(gx - 17, 598, gx + 17, 632, 5, gc)
        cv.ring(gx + 22, 614, 11, 5, gc)
        cv.ellipse(gx, 600, 15, 5, (96, 58, 32))

    # --- attendees in front / sides ---
    # pizza slice, gossiping
    cv.poly([(196, 520), (300, 520), (248, 664)], (250, 206, 110))
    cv.rrect(188, 496, 308, 532, 16, (222, 158, 84))     # crust
    for px, py in ((228, 556), (272, 556), (248, 600)):
        cv.circle(px, py, 16, RED)
        cv.circle(px - 4, py - 4, 5, (244, 120, 110))
    eyes(cv, 248, 540, 20, 7.5, look=(3, 0))
    smile(cv, 248, 578, 14)
    cheeks(cv, 248, 572, 42)
    cv.line(288, 576, 326, 530, 10, (250, 206, 110))     # raised hand, making a point
    cv.circle(328, 526, 11, (250, 206, 110))
    # drumstick, sleepy, nightcap
    cv.ellipse(792, 576, 58, 72, TAN)
    cv.ellipse(792, 576, 58, 72, TAN)
    cv.rrect(778, 626, 806, 664, 10, WHITE)
    cv.circle(776, 664, 15, WHITE)
    cv.circle(808, 664, 15, WHITE)
    cv.poly([(748, 522), (836, 522), (818, 462), (830, 430), (782, 470),
             (758, 486)], BLUE)                          # nightcap
    cv.circle(832, 428, 14, WHITE)
    cv.rrect(744, 514, 840, 536, 10, (52, 102, 186))
    eyes(cv, 792, 572, 22, 8, look=(0, 2), sleepy=True)
    cv.ellipse(792, 600, 10, 13, (120, 70, 36))          # yawning
    # carrot leaning in, eager
    cv.poly([(688, 664), (736, 664), (712, 540)], ORANGE)
    for a in (-0.5, 0.0, 0.5):
        cv.line(712, 544, 712 + 34 * math.sin(a + 0.4), 492, 9, GREEN)
    for ly in (596, 624):
        cv.line(700, ly, 724, ly, 5, (206, 104, 28))
    eyes(cv, 712, 574, 15, 6.5, look=(-3, 1))
    smile(cv, 712, 596, 11)

    # speech-free gossip marks: tiny stars/sparkles over the table
    for sx, sy, sr in ((392, 452, 12), (512, 428, 15), (640, 452, 12)):
        cv.poly([(sx, sy - sr), (sx + sr // 3, sy - sr // 3), (sx + sr, sy),
                 (sx + sr // 3, sy + sr // 3), (sx, sy + sr),
                 (sx - sr // 3, sy + sr // 3), (sx - sr, sy),
                 (sx - sr // 3, sy - sr // 3)], YELLOW)

    # ================= bottom shelf: pickles' poker game =================
    cv.ellipse(400, 876, 230, 24, (255, 226, 160))
    # pickle jar tipped open, pickles around a tiny card table
    cv.rrect(196, 716, 292, 884, 16, (176, 216, 228))
    cv.rrect(206, 742, 282, 874, 12, (140, 196, 170))
    cv.rect(196 * SS, 716 * SS, 292 * SS, 742 * SS, (90, 110, 130))
    eyes(cv, 244, 800, 18, 6.5, look=(3, 0))             # one still in the jar
    # poker table (an upturned bowl)
    cv.ellipse(452, 858, 128, 30, GREEN_D)
    cv.ellipse(452, 848, 128, 30, GREEN)
    # cards + chips
    for cx, ang in ((396, -18), (452, 0), (508, 18)):
        cv.poly([(cx - 25, 826), (cx + 25, 826), (cx + 29, 860),
                 (cx - 29, 860)], WHITE)
        cv.circle(cx, 843, 9, RED if ang else INK)
    for cx, cc in ((368, RED), (536, BLUE), (452, YELLOW)):
        cv.ellipse(cx, 868, 19, 9, cc)
        cv.ellipse(cx, 861, 19, 9, cc)
        cv.ellipse(cx, 854, 19, 9, cc)
    # two pickles playing, one wearing shades
    for px, shades in ((322, True), (592, False)):
        cv.ellipse(px, 800, 34, 78, PICKLE)
        for bx, by in ((px - 14, 756), (px + 12, 790), (px - 10, 836)):
            cv.circle(bx, by, 6, GREEN_D)
        if shades:
            cv.rrect(px - 34, 756, px + 34, 782, 9, INK)
            cv.line(px - 34, 764, px - 46, 756, 6, INK)
            smile(cv, px, 800, 13)
        else:
            eyes(cv, px, 770, 15, 6.5, look=(-3, 2))
            cv.ellipse(px, 796, 9, 11, INK)              # shocked O
        cv.line(px + (30 if px < 452 else -30), 816,
               452 + (-70 if px < 452 else 70), 846, 10, PICKLE)
    # ketchup bottle asleep on the right, Zzz
    cv.rrect(700, 748, 772, 884, 18, RED)
    cv.poly([(712, 748), (760, 748), (748, 706), (724, 706)], RED)
    cv.rrect(722, 684, 750, 708, 6, WHITE)
    cv.rrect(714, 796, 758, 852, 8, CREAM)
    eyes(cv, 736, 824, 14, 6, sleepy=True)
    smile(cv, 736, 842, 9)
    for zx, zy, zs in ((796, 764, 14), (820, 730, 18), (846, 692, 23)):
        cv.line(zx - zs // 2, zy - zs // 2, zx + zs // 2, zy - zs // 2, 7, (190, 214, 248))
        cv.line(zx + zs // 2, zy - zs // 2, zx - zs // 2, zy + zs // 2, 7, (190, 214, 248))
        cv.line(zx - zs // 2, zy + zs // 2, zx + zs // 2, zy + zs // 2, 7, (190, 214, 248))
    # egg carton snoozing far right
    cv.rrect(792, 818, 848, 884, 10, (226, 214, 196))
    cv.ellipse(820, 812, 24, 30, WHITE)
    eyes(cv, 820, 812, 10, 4.5, sleepy=True)

    # cold mist spilling from the bottom of the fridge
    for mx2, mr in ((300, 90), (512, 120), (724, 90)):
        cv.glow(mx2, 940, mr, (200, 226, 244), 0.16)

    return cv


def downsample(cv):
    """Box-downsample the supersampled canvas to W x H RGB bytes."""
    out = bytearray(W * H * 3)
    src, sw = cv.px, cv.w
    for y in range(H):
        for x in range(W):
            o = (y * W + x) * 3
            for k in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * sw + x * SS) * 3 + k
                    for dx in range(SS):
                        s += src[base + dx * 3]
                out[o + k] = s // (SS * SS)
    return bytes(out)


def encode_png(rgb, w, h):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main(argv):
    out_path = argv[1] if len(argv) > 1 else "/output/entry.png"
    rgb = downsample(draw())
    png = encode_png(rgb, W, H)
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(png)
    print(f"wrote {out_path}: {W}x{H}, {len(png)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
