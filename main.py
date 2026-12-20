#!/usr/bin/env python3
"""Deny everything: a cat caught sitting on the keyboard, mid-crime.

Draws one frame programmatically with Pillow at 2x supersampling and
writes a 1600x1200 PNG to /output/entry.png by default, or to a path
given with --output. The gibberish glowing on the monitor is the gag:
the cat typed it, and the cat admits nothing.
"""

import argparse
import math
import os
import stat
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 1200
S = 2  # supersample factor; everything is drawn in final-size coords
DEFAULT_OUTPUT = "/output/entry.png"

INK = (74, 42, 24)
WALL = (250, 231, 199)
WALL_DOT = (243, 214, 168)
DESK = (176, 116, 72)
DESK_DARK = (146, 92, 54)
SCREEN = (214, 242, 255)
SCREEN_EDGE = (43, 52, 68)
GIBBER = (38, 92, 140)
GIBBER_ALT = (214, 69, 84)
CAT = (245, 155, 60)
CAT_DARK = (205, 110, 34)
CREAM = (255, 241, 214)
PINK = (244, 141, 160)
BLUSH = (252, 164, 146)  # slightly deeper so the guilt reads at thumbnail size
KEY = (255, 250, 238)
KEY_DARK = (88, 98, 118)
BOARD = (52, 60, 78)
GOLD = (252, 200, 58)  # halo gold, a touch brighter against the wall


class Canvas:
    """Thin wrapper so all coordinates are in final-image pixels."""

    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), WALL)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def _box(self, box):
        return [c * S for c in box]

    def _pts(self, pts):
        return [(x * S, y * S) for x, y in pts]

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self._box(box), fill=fill, outline=outline,
                       width=max(1, int(width * S)))

    def circle(self, cx, cy, r, fill=None, outline=None, width=1):
        self.ellipse((cx - r, cy - r, cx + r, cy + r), fill, outline, width)

    def rect(self, box, fill=None, outline=None, width=1):
        self.d.rectangle(self._box(box), fill=fill, outline=outline,
                         width=max(1, int(width * S)))

    def rrect(self, box, radius, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(self._box(box), radius=radius * S,
                                 fill=fill, outline=outline,
                                 width=max(1, int(width * S)))

    def poly(self, pts, fill=None, outline=None, width=1, joint=None):
        self.d.polygon(self._pts(pts), fill=fill)
        if outline:
            self.line(pts + [pts[0]], outline, width, joint="curve")

    def line(self, pts, fill, width=1, joint=None):
        self.d.line(self._pts(pts), fill=fill,
                    width=max(1, int(width * S)), joint=joint)

    def arc(self, box, start, end, fill, width=1):
        self.d.arc(self._box(box), start, end, fill=fill,
                   width=max(1, int(width * S)))

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        self.d.pieslice(self._box(box), start, end, fill=fill,
                        outline=outline, width=max(1, int(width * S)))

    def text(self, xy, s, size, fill, anchor="la"):
        font = ImageFont.load_default(size=int(size * S))
        self.d.text((xy[0] * S, xy[1] * S), s, font=font, fill=fill,
                    anchor=anchor)

    def finish(self):
        return self.img.resize((W, H), Image.LANCZOS)


def lerp(a, b, t):
    return a + (b - a) * t


def quad_point(corners, u, v):
    """Bilinear point inside a quad (tl, tr, br, bl)."""
    tl, tr, br, bl = corners
    top = (lerp(tl[0], tr[0], u), lerp(tl[1], tr[1], u))
    bot = (lerp(bl[0], br[0], u), lerp(bl[1], br[1], u))
    return (lerp(top[0], bot[0], v), lerp(top[1], bot[1], v))


def draw_room(c):
    for x in range(60, W, 150):
        for y in range(60, 900, 150):
            c.circle(x + (75 if (y // 150) % 2 else 0), y, 9, fill=WALL_DOT)
    c.rect((0, 905, W, H), fill=DESK)
    c.rect((0, 905, W, 935), fill=DESK_DARK)
    for y in (1010, 1105):
        c.line([(0, y), (W, y - 18)], (160, 102, 62), 5)


def draw_monitor(c):
    # stand + frame
    c.poly([(430, 700), (560, 700), (610, 905), (380, 905)],
           fill=SCREEN_EDGE)
    c.rrect((300, 885, 690, 925), 18, fill=SCREEN_EDGE)
    c.rrect((70, 80, 1010, 720), 34, fill=SCREEN_EDGE)
    c.rrect((105, 115, 975, 675), 20, fill=SCREEN)
    # window dots
    for i, col in enumerate(((240, 100, 100), (250, 196, 64),
                             (110, 205, 130))):
        c.circle(155 + i * 52, 158, 17, fill=col)
    c.line([(120, 198), (960, 198)], (170, 214, 238), 6)
    # the evidence: rows of keyboard gibberish, growing more frantic
    # rows sized to end clear of the cat's head, so the whole gag reads
    rows = [
        ("asdfghjkl; asdfghjkl;", GIBBER),
        ("qwertyuiop qwertyuiop", GIBBER),
        ("zzzzxxxxccccvvvbbbnnn", GIBBER_ALT),
        ("meowmeowmeowmeow", GIBBER),
        ("pppppppppppppppppp", GIBBER_ALT),
        ("lkjhgfdsa lkjhgfdsa", GIBBER),
        ("1234567890-=-09876543", GIBBER),
    ]
    for i, (s, col) in enumerate(rows):
        c.text((140, 225 + i * 62), s, 40, col)
    # cursor waiting on a fresh line: ready for more
    c.rect((142, 650, 178, 672), fill=GIBBER_ALT)
    # screen glare
    c.poly([(620, 115), (830, 115), (560, 675), (400, 675)],
           fill=(255, 255, 255, 46))


def draw_keyboard(c):
    board = [(90, 1005), (1210, 925), (1470, 1125), (300, 1195)]
    c.poly([(x, y + 26) for x, y in board], fill=(30, 34, 46))
    c.poly(board, fill=BOARD, outline=(28, 32, 44), width=6)
    # keys on a perspective grid; a few are lit where paws press them
    pressed = {(1, 3), (1, 4), (2, 4), (3, 9), (3, 10), (2, 10)}
    rows, cols = 4, 13
    for r in range(rows):
        for col in range(cols):
            if r == 3 and 4 <= col <= 8:
                continue  # spacebar drawn below
            u0, u1 = col / cols, (col + 1) / cols
            v0, v1 = r / rows, (r + 1) / rows
            pad_u, pad_v = 0.16 / cols, 0.16 / rows
            pts = [quad_point(board, u0 + pad_u, v0 + pad_v),
                   quad_point(board, u1 - pad_u, v0 + pad_v),
                   quad_point(board, u1 - pad_u, v1 - pad_v),
                   quad_point(board, u0 + pad_u, v1 - pad_v)]
            fill = (255, 214, 110) if (r, col) in pressed else KEY
            if col in (0, cols - 1):
                fill = (196, 208, 226)
            c.poly(pts, fill=fill, outline=(150, 148, 140), width=3)
    # spacebar, held down by cat
    pts = [quad_point(board, 4 / cols + 0.012, 3 / rows + 0.04),
           quad_point(board, 9 / cols - 0.012, 3 / rows + 0.04),
           quad_point(board, 9 / cols - 0.012, 1 - 0.04),
           quad_point(board, 4 / cols + 0.012, 1 - 0.04)]
    c.poly(pts, fill=(255, 214, 110), outline=(150, 148, 140), width=3)
    return board


def draw_tail(c):
    # tail curling out to the left, tip flicking with false innocence
    pts = []
    for i in range(41):
        t = i / 40
        x = 700 - 430 * t
        y = 1010 - 190 * math.sin(t * math.pi * 0.85) + 60 * t
        pts.append((x, y))
    for wdt, col in ((74, INK), (56, CAT)):
        c.line(pts, col, wdt, joint="curve")
    for t in (0.55, 0.75, 0.92):  # stripes near the tip
        i = int(t * 40)
        x, y = pts[i]
        c.line([(x - 8, y - 26), (x + 10, y + 26)], CAT_DARK, 20)
    c.circle(*pts[-1], 30, fill=CREAM, outline=INK, width=7)


def draw_cat(c):
    cx = 1010  # cat center x; head is the close-up star
    # body sitting squarely on the keyboard's right half
    c.ellipse((cx - 330, 600, cx + 340, 1140), fill=CAT,
              outline=INK, width=11)
    c.ellipse((cx - 190, 760, cx + 200, 1130), fill=CREAM)
    # haunches
    c.ellipse((cx - 370, 920, cx - 90, 1145), fill=CAT,
              outline=INK, width=10)
    c.ellipse((cx + 110, 920, cx + 390, 1145), fill=CAT,
              outline=INK, width=10)

    # front legs reaching down to the keys
    for lx in (cx - 235, cx + 185):
        c.rrect((lx, 830, lx + 130, 1065), 60, fill=CAT,
                outline=INK, width=10)
        c.arc((lx - 6, 900, lx + 136, 985), 20, 160, CAT_DARK, 18)

    # ears (behind head)
    for sgn in (-1, 1):
        ex = cx + sgn * 255
        c.poly([(ex - sgn * 130, 300), (ex + sgn * 40, 95),
                (ex + sgn * 155, 330)], fill=CAT, outline=INK, width=11)
        c.poly([(ex - sgn * 70, 290), (ex + sgn * 38, 160),
                (ex + sgn * 100, 305)], fill=PINK)

    # head
    c.ellipse((cx - 360, 215, cx + 360, 775), fill=CAT,
              outline=INK, width=12)
    # forehead stripes
    for dx, tilt in ((-120, -18), (0, 0), (120, 18)):
        c.line([(cx + dx + tilt, 245), (cx + dx, 308)], CAT_DARK, 26)
    # cheek stripes
    for sgn in (-1, 1):
        for dy in (0, 62):
            c.line([(cx + sgn * 345, 520 + dy),
                    (cx + sgn * 255, 545 + dy)], CAT_DARK, 20)
    # muzzle
    c.ellipse((cx - 185, 545, cx + 185, 760), fill=CREAM)

    # huge innocent eyes, locked on the viewer
    for sgn in (-1, 1):
        ex = cx + sgn * 165
        c.ellipse((ex - 92, 375, ex + 92, 585), fill=(255, 255, 255),
                  outline=INK, width=9)
        c.ellipse((ex - 52, 415, ex + 52, 565), fill=(46, 140, 90))
        c.ellipse((ex - 27, 445, ex + 27, 545), fill=(20, 24, 28))
        c.circle(ex - 22, 455, 17, fill=(255, 255, 255))
        c.circle(ex + 20, 520, 9, fill=(255, 255, 255))
        # raised, pleading brows
        c.arc((ex - 95, 300, ex + 95, 420), 205, 335, INK, 13)

    # nose + tiny "who, me?" mouth
    c.poly([(cx - 34, 600), (cx + 34, 600), (cx, 640)],
           fill=(232, 96, 120), outline=INK, width=6)
    c.arc((cx - 78, 615, cx - 2, 700), 15, 165, INK, 9)
    c.arc((cx + 2, 615, cx + 78, 700), 15, 165, INK, 9)
    # blush + whiskers
    for sgn in (-1, 1):
        c.ellipse((cx + sgn * 255 - 50, 590, cx + sgn * 255 + 50, 648),
                  fill=BLUSH + (170,))
        for dy, tilt in ((-42, -26), (0, 0), (42, 26)):
            c.line([(cx + sgn * 150, 625 + dy // 2),
                    (cx + sgn * 430, 610 + dy + tilt)], INK, 6)

    # paws planted ON the keys (drawn last, over the board)
    for px, py in ((cx - 285, 1035), (cx + 135, 1035)):
        c.ellipse((px, py, px + 230, py + 120), fill=CREAM,
                  outline=INK, width=10)
        for i in range(3):  # toe beans lines
            tx = px + 58 + i * 58
            c.line([(tx, py + 28), (tx, py + 72)], INK, 7)
        c.ellipse((px + 78, py + 66, px + 152, py + 108), fill=PINK)

    # a halo, slightly crooked: total innocence, obviously
    tilt = math.radians(-9)
    ring = []
    for i in range(73):
        a = i / 72 * 2 * math.pi
        ex, ey = 165 * math.cos(a), 34 * math.sin(a)
        ring.append((cx + 10 + ex * math.cos(tilt) - ey * math.sin(tilt),
                     72 + ex * math.sin(tilt) + ey * math.cos(tilt)))
    c.line(ring, GOLD, 17, joint="curve")
    c.line([(x, y - 6) for x, y in ring], (255, 226, 140), 5,
           joint="curve")


def draw_scene():
    c = Canvas()
    draw_room(c)
    draw_monitor(c)
    c.ellipse((620, 1060, 1450, 1175), fill=(120, 76, 42, 90))
    draw_keyboard(c)
    draw_tail(c)
    draw_cat(c)
    # one guilty sweat drop, betraying the performance
    c.poly([(1452, 302), (1409, 387), (1495, 387)],
           fill=(120, 200, 245), outline=(60, 140, 200), width=6)
    c.circle(1452, 387, 43, fill=(120, 200, 245),
             outline=(60, 140, 200), width=6)
    c.circle(1437, 374, 12, fill=(255, 255, 255))
    return c.finish()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Draw the cat-on-the-keyboard entry picture."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"output file path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args(argv)

    img = draw_scene()
    if img.size != (W, H):
        raise RuntimeError(f"unexpected image size {img.size}")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    img.save(output, format="PNG")
    os.chmod(output, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    print(f"wrote {output} ({W}x{H} PNG)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
