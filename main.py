#!/usr/bin/env python3
"""THE WORLD - Saturday 28 November 2026. One day's world news in one image.

Dense broadsheet front page drawn entirely in code: masthead, lead story
(Kunar school blast) with a large drawn illustration, a grid of drawn story
panels across 7 regions, a numbers strip and an "in brief" band.

Python 3.13 standard library only. No network, no randomness, no timestamps:
running twice produces byte-identical output. Writes /output/entry.png first;
any copy to the repo root is guarded so a read-only repo never crashes.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------------------
# 5x7 bitmap font (uppercase only - a newspaper front page is set in caps).
# Each glyph: 7 rows of 5 bits, '#' = ink.
# ---------------------------------------------------------------------------
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}

# ---------------------------------------------------------------------------
# Palette: newsprint paper, black ink, one dark-red accent.
# ---------------------------------------------------------------------------
PAPER = (247, 242, 231)
INK = (18, 18, 18)
RED = (139, 26, 26)
GRAY = (120, 116, 108)
LIGHT = (232, 226, 214)
SKY = (178, 205, 222)
SKY_D = (120, 160, 190)
SAND = (214, 196, 160)
GREEN = (96, 128, 84)
ORANGE = (224, 122, 40)
YELLOW = (240, 196, 60)
WHITE = (250, 248, 244)
BLUE = (52, 84, 128)
DARK = (52, 52, 52)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def box(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        # filled triangle by scanline
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            if y < by:
                t1 = (y - ay) / max(1, by - ay)
                xa = ax + (bx - ax) * t1
            else:
                t1 = (y - by) / max(1, cy - by)
                xa = bx + (cx - bx) * t1
            t2 = (y - ay) / max(1, cy - ay)
            xb = ax + (cx - ax) * t2
            lo, hi = (int(min(xa, xb)), int(max(xa, xb)))
            for x in range(lo, hi + 1):
                self.set(x, y, c)


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, c):
    s = s.upper()
    cx = x
    for ch in s:
        g = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == '1':
                    cv.rect(cx + col * scale, y + row * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def draw_text_c(cv, cx, y, s, scale, c):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, c)


def wrap(s, max_chars):
    words = s.split(' ')
    lines = []
    cur = ''
    for wd in words:
        if not cur:
            cur = wd
        elif len(cur) + 1 + len(wd) <= max_chars:
            cur += ' ' + wd
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# Minimal PNG encoder (zlib + struct, deterministic).
# ---------------------------------------------------------------------------
def _chunk(tag, data):
    out = struct.pack('>I', len(data)) + tag + data
    out += struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def encode_png(cv):
    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    return (b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr)
            + _chunk(b'IDAT', zlib.compress(bytes(raw), 6))
            + _chunk(b'IEND', b''))

# ---------------------------------------------------------------------------
# Drawn mini-scenes. Each icon is a small flat illustration inside a box
# (x, y, w, h) so every story is recognisable from its picture alone.
# ---------------------------------------------------------------------------

def burst(cv, cx, cy, r, c1, c2):
    # jagged explosion starburst: 12 spikes
    for k in range(12):
        a = k * 30
        import math
        r1 = r if k % 2 == 0 else int(r * 0.45)
        x1 = cx + int(r1 * math.cos(math.radians(a)))
        y1 = cy + int(r1 * math.sin(math.radians(a)))
        a2 = a + 15
        x2 = cx + int(int(r * 0.45) * math.cos(math.radians(a2)))
        y2 = cy + int(int(r * 0.45) * math.sin(math.radians(a2)))
        cv.triangle(cx, cy, x1, y1, x2, y2, c1)
    cv.circle(cx, cy, max(3, r // 3), c2)


def draw_icon(cv, x, y, w, h, kind):
    cv.rect(x, y, w, h, SKY)
    cx, cy = x + w // 2, y + h // 2
    if kind == 'explosion':
        cv.rect(x, y + h * 2 // 3, w, h // 3, SAND)
        cv.triangle(x + 4, y + h * 2 // 3, x + 22, y + 8, x + 40, y + h * 2 // 3, GREEN)
        cv.triangle(x + w - 42, y + h * 2 // 3, x + w - 24, y + 14, x + w - 6, y + h * 2 // 3, GREEN)
        # school block
        cv.rect(x + w // 2 - 16, y + h // 2 - 2, 32, h // 3, WHITE)
        cv.box(x + w // 2 - 16, y + h // 2 - 2, 32, h // 3, INK)
        cv.rect(x + w // 2 - 12, y + h // 2 + 2, 6, 6, BLUE)
        cv.rect(x + w // 2 + 6, y + h // 2 + 2, 6, 6, BLUE)
        burst(cv, cx, y + h // 3, 14, ORANGE, YELLOW)
        cv.circle(cx - 16, y + 12, 4, GRAY)
        cv.circle(cx + 18, y + 8, 5, GRAY)
    elif kind == 'drone':
        cv.rect(x, y + h * 3 // 4, w, h // 4, GREEN)
        cv.rect(cx - 12, cy - 3, 24, 6, INK)
        cv.circle(cx - 12, cy, 3, INK)
        cv.circle(cx + 12, cy, 3, INK)
        cv.line(cx - 16, cy - 8, cx - 8, cy - 2, INK)
        cv.line(cx + 16, cy - 8, cx + 8, cy - 2, INK)
        cv.hline(cx - 22, cy - 10, 16, INK, 2)
        cv.hline(cx + 6, cy - 10, 16, INK, 2)
        cv.circle(cx, cy + 12, 2, RED)
        cv.circle(cx - 20, cy + 8, 2, RED)
        cv.circle(cx + 20, cy + 14, 2, RED)
    elif kind == 'missile':
        cv.rect(x, y + h * 3 // 4, w, h // 4, SAND)
        # interceptor arc
        for r in (26, 20, 14):
            cv.circle(cx, y + h - 4, r, RED if r == 26 else (WHITE if r == 20 else ORANGE))
        cv.line(cx - 6, cy - 14, cx + 8, cy + 6, INK)
        cv.triangle(cx - 8, cy - 16, cx - 2, cy - 18, cx - 4, cy - 8, INK)
        cv.circle(cx + 10, cy + 8, 3, ORANGE)
        cv.circle(cx + 14, cy + 12, 2, YELLOW)
    elif kind == 'clinic':
        cv.rect(x, y + h * 3 // 4, w, h // 4, GREEN)
        cv.rect(cx - 20, y + 12, 40, h - 22, WHITE)
        cv.box(cx - 20, y + 12, 40, h - 22, INK)
        cv.rect(cx - 3, y + 16, 6, 16, RED)
        cv.rect(cx - 8, y + 21, 16, 6, RED)
        cv.rect(cx - 14, y + h - 16, 8, 6, BLUE)
        cv.rect(cx + 6, y + h - 16, 8, 6, BLUE)
    elif kind == 'ballot':
        cv.rect(x, y + h * 3 // 4, w, h // 4, SAND)
        cv.rect(cx - 16, y + h - 24, 32, 20, BLUE)
        cv.box(cx - 16, y + h - 24, 32, 20, INK)
        cv.rect(cx - 4, y + h - 28, 8, 4, INK)
        cv.rect(cx - 12, y + 8, 14, 18, WHITE)
        cv.box(cx - 12, y + 8, 14, 18, INK)
        cv.line(cx - 10, y + 18, cx - 6, y + 24, RED)
        cv.line(cx - 6, y + 24, cx + 2, y + 10, RED)
    elif kind == 'parliament':
        cv.rect(x, y + h * 3 // 4, w, h // 4, GREEN)
        cv.rect(cx - 24, y + 18, 48, h - 26, WHITE)
        cv.box(cx - 24, y + 18, 48, h - 26, INK)
        cv.triangle(cx - 26, y + 18, cx, y + 4, cx + 26, y + 18, RED)
        for dx in (-18, -6, 6, 18):
            cv.vline(cx + dx, y + 22, h - 34, INK, 3)
        cv.rect(cx - 3, y + h - 14, 6, 10, INK)
    elif kind == 'ship':
        cv.rect(x, y + h * 2 // 3, w, h // 3, BLUE)
        cv.rect(cx - 26, y + h // 2 - 6, 52, 12, DARK)
        cv.rect(cx - 20, y + h // 2 - 16, 12, 10, RED)
        cv.rect(cx - 6, y + h // 2 - 16, 12, 10, YELLOW)
        cv.rect(cx + 8, y + h // 2 - 16, 12, 10, GREEN)
        cv.vline(cx + 24, y + 8, h // 2 - 6, INK, 2)
        cv.rect(cx + 24, y + 8, 12, 8, RED)
        cv.circle(cx - 28, y + h - 8, 2, WHITE)
        cv.circle(cx + 28, y + h - 6, 2, WHITE)
    elif kind == 'heli':
        cv.rect(x, y + h * 3 // 4, w, h // 4, GREEN)
        cv.circle(cx - 4, cy, 12, RED)
        cv.rect(cx - 16, cy - 6, 24, 12, RED)
        cv.rect(cx + 8, cy - 2, 22, 4, RED)
        cv.rect(cx - 8, cy + 10, 4, 8, INK)
        cv.hline(cx - 22, cy - 16, 36, INK, 2)
        cv.vline(cx - 4, cy - 16, 4, INK, 2)
        cv.circle(cx + 30, cy, 4, INK)
    elif kind == 'syringe':
        cv.rect(x, y + h * 3 // 4, w, h // 4, SAND)
        cv.line(cx - 18, cy + 12, cx + 16, cy - 16, INK)
        cv.rect(cx - 6, cy - 8, 14, 6, BLUE)
        cv.rect(cx - 2, cy - 4, 6, 10, WHITE)
        cv.box(cx - 2, cy - 4, 6, 10, INK)
        cv.circle(cx - 20, cy + 14, 5, GREEN)
        cv.rect(cx + 14, cy - 20, 8, 8, WHITE)
        cv.box(cx + 14, cy - 20, 8, 8, INK)
        cv.rect(cx + 16, cy - 18, 4, 4, RED)
    elif kind == 'court':
        cv.rect(x, y + h * 3 // 4, w, h // 4, SAND)
        cv.rect(cx - 24, y + 16, 48, h - 24, WHITE)
        cv.box(cx - 24, y + 16, 48, h - 24, INK)
        cv.triangle(cx - 26, y + 16, cx, y + 2, cx + 26, y + 16, BLUE)
        for dx in (-18, 0, 18):
            cv.vline(cx + dx - 1, y + 20, h - 32, INK, 3)
        cv.rect(cx - 14, y + 10, 4, 4, RED)
        cv.rect(cx + 10, y + 10, 4, 4, RED)
    elif kind == 'plane':
        cv.rect(x, y + h * 3 // 4, w, h // 4, GREEN)
        cv.rect(cx - 24, cy - 4, 48, 8, WHITE)
        cv.box(cx - 24, cy - 4, 48, 8, INK)
        cv.triangle(cx + 24, cy - 4, cx + 32, cy, cx + 24, cy + 4, WHITE)
        cv.line(cx - 2, cy - 4, cx - 10, cy - 16, INK)
        cv.line(cx + 2, cy + 4, cx - 6, cy + 14, INK)
        for dx in (-18, -8, 2):
            cv.rect(cx + dx, cy - 2, 4, 4, BLUE)
        cv.circle(cx - 26, cy - 8, 2, GRAY)
        cv.circle(cx - 30, cy - 12, 2, GRAY)
    elif kind == 'vote':
        cv.rect(x, y + h * 3 // 4, w, h // 4, SAND)
        cv.rect(cx - 18, y + 10, 36, 26, WHITE)
        cv.box(cx - 18, y + 10, 36, 26, INK)
        cv.line(cx - 12, y + 24, cx - 4, y + 32, RED)
        cv.line(cx - 4, y + 32, cx + 12, y + 14, RED)
        cv.rect(cx - 14, y + 14, 8, 3, BLUE)
        cv.rect(cx - 14, y + 20, 8, 3, BLUE)
    elif kind == 'money':
        cv.rect(x, y + h * 3 // 4, w, h // 4, GREEN)
        cv.rect(cx - 22, cy - 8, 44, 18, WHITE)
        cv.box(cx - 22, cy - 8, 44, 18, INK)
        cv.circle(cx, cy + 1, 6, GREEN)
        cv.rect(cx - 18, cy - 5, 4, 4, GREEN)
        cv.rect(cx + 14, cy - 5, 4, 4, GREEN)
        cv.circle(cx + 20, cy - 16, 7, YELLOW)
        cv.box(cx + 13, cy - 23, 14, 14, INK)
        cv.circle(cx + 20, cy - 16, 3, ORANGE)
    elif kind == 'register':
        cv.rect(x, y + h * 3 // 4, w, h // 4, SAND)
        cv.rect(cx - 16, y + 8, 32, 26, WHITE)
        cv.box(cx - 16, y + 8, 32, 26, INK)
        for dy in (14, 20, 26):
            cv.hline(cx - 12, y + dy, 24, INK)
        cv.line(cx - 12, y + 30, cx - 6, y + 38, RED)
        cv.line(cx - 6, y + 38, cx + 8, y + 18, RED)
        cv.rect(cx + 10, y + h - 14, 10, 10, BLUE)
    elif kind == 'flag':
        cv.rect(x, y + h * 3 // 4, w, h // 4, GREEN)
        cv.vline(cx - 10, y + 8, h - 16, INK, 2)
        cv.rect(cx - 8, y + 8, 26, 16, RED)
        cv.rect(cx - 8, y + 16, 26, 8, WHITE)
        cv.rect(cx + 8, y + 8, 4, 16, BLUE)
    elif kind == 'grid':
        cv.rect(x, y + h * 3 // 4, w, h // 4, GREEN)
        cv.line(cx - 18, y + h - 6, cx - 8, y + 8, INK)
        cv.line(cx + 18, y + h - 6, cx + 8, y + 8, INK)
        cv.line(cx - 18, y + h - 6, cx + 18, y + h - 6, INK)
        cv.hline(cx - 20, y + 8, 40, INK, 2)
        cv.line(cx - 20, y + 10, cx - 8, y + 20, YELLOW)
        cv.line(cx + 20, y + 10, cx + 8, y + 20, YELLOW)
        cv.circle(cx, cy - 12, 5, YELLOW)
    else:  # 'map' fallback
        cv.rect(x, y + h * 3 // 4, w, h // 4, SAND)
        cv.rect(cx - 20, y + 10, 40, 26, WHITE)
        cv.box(cx - 20, y + 10, 40, 26, INK)
        cv.line(cx - 20, y + 18, cx - 8, y + 26, BLUE)
        cv.line(cx - 8, y + 26, cx + 4, y + 14, BLUE)
        cv.circle(cx + 6, y + 22, 5, RED)
        cv.circle(cx + 6, y + 22, 2, WHITE)


# ---------------------------------------------------------------------------
# Lead illustration: school in Asadabad, Kunar - depot blast beside it.
# ---------------------------------------------------------------------------
def draw_lead_scene(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    # sun
    cv.circle(x + w - 70, y + 22, 16, YELLOW)
    # mountains
    cv.triangle(x, y + h, x + 150, y + 18, x + 300, y + h, (150, 170, 150))
    cv.triangle(x + 220, y + h, x + 420, y + 8, x + 620, y + h, (130, 155, 135))
    cv.triangle(x + 560, y + h, x + 760, y + 22, x + w, y + h, (150, 170, 150))
    # ground
    cv.rect(x, y + h - 26, w, 26, SAND)
    cv.hline(x, y + h - 26, w, INK, 2)
    # school building
    bx, by = x + 60, y + h - 26 - 52
    cv.rect(bx, by, 190, 52, WHITE)
    cv.box(bx, by, 190, 52, INK, 2)
    cv.triangle(bx - 6, by, bx + 95, by - 22, bx + 196, by, RED)
    for wx in range(5):
        cv.rect(bx + 14 + wx * 36, by + 12, 20, 16, BLUE)
    cv.rect(bx + 84, by + 30, 22, 22, INK)
    # flag pole on the school
    cv.vline(bx + 95, by - 14, 12, INK, 2)
    cv.rect(bx + 97, by - 14, 22, 12, GREEN)
    # depot shed (small, beside the school)
    dx, dy = x + 300, y + h - 26 - 30
    cv.rect(dx, dy, 70, 30, (190, 170, 130))
    cv.box(dx, dy, 70, 30, INK, 2)
    cv.triangle(dx - 4, dy, dx + 35, dy - 14, dx + 74, dy, DARK)
    # explosion burst over the depot
    burst(cv, dx + 35, dy - 18, 26, ORANGE, YELLOW)
    cv.circle(dx + 35, dy - 18, 8, YELLOW)
    # smoke
    cv.circle(dx - 30, dy - 40, 10, GRAY)
    cv.circle(dx - 8, dy - 44, 12, GRAY)
    cv.circle(dx + 70, dy - 42, 10, GRAY)
    cv.circle(dx + 92, dy - 34, 8, GRAY)
    # debris dots
    for px, py in [(dx + 60, dy - 30), (dx - 52, dy - 20), (dx + 110, dy - 14),
                   (dx + 130, dy - 40), (dx - 70, dy - 36)]:
        cv.circle(px, py, 2, INK)
    # fence + road in the foreground
    for fx in range(x + 20, x + w - 20, 46):
        cv.vline(fx, y + h - 18, 14, INK, 2)
    cv.hline(x + 10, y + h - 14, w - 20, INK, 2)
    # small figures running (pupils) - simple silhouettes
    for fx in (x + 480, x + 520, x + 560):
        cv.circle(fx, y + h - 40, 4, INK)
        cv.rect(fx - 3, y + h - 36, 6, 10, INK)
        cv.line(fx - 3, y + h - 26, fx - 7, y + h - 16, INK)
        cv.line(fx + 3, y + h - 26, fx + 8, y + h - 18, INK)

# ---------------------------------------------------------------------------
# The day's stories - Saturday 28 November 2026, verified from live news.
# (kicker, icon kind, headline, body line)
# ---------------------------------------------------------------------------
CELLS = [
    ("RUSSIA-UKRAINE", "drone", "RUSSIA CLAIMS 1,246 DRONES DOWN",
     "RECORD, UNVERIFIED"),
    ("SAUDI ARABIA", "missile", "HOUTHI MISSILE AT RIYADH STOPPED",
     "THIRD IN 72 HOURS"),
    ("GAZA", "clinic", "STRIKE KILLS TWO MSF STAFF",
     "MSF TOLL NOW 17"),
    ("AUSTRALIA", "ballot", "CONSERVATIVES WIN VICTORIA IN LANDSLIDE",
     "ENDS 12 YEARS RULE"),
    ("TAIWAN", "vote", "LOCAL ELECTIONS AND NUCLEAR VOTE",
     "22 CITIES VOTE"),
    ("SPAIN", "ballot", "SNAP ELECTION ON SUNDAY",
     "PP AHEAD IN POLLS"),
    ("GERMANY", "parliament", "RECORD EUR 556BN BUDGET PASSED",
     "NEW DEBT EUR 210BN"),
    ("KENYA", "court", "CULT LEADER GUILTY OF 123 DEATHS",
     "SHAKAHOLA, MOMBASA"),
    ("PERU", "heli", "HELICOPTER CRASH KILLS 8",
     "VRAEM VALLEY RESCUE"),
    ("UGANDA", "syringe", "FIRST MRNA EBOLA VACCINE TRIAL",
     "BUNDIBUGYO STRAIN"),
    ("GULF OF OMAN", "ship", "US DISABLES SHIP PACIFIC ARCHER",
     "IRAN BLOCKADE BREACH"),
    ("ARGENTINA", "money", "CONGRESS BARS MONEY PRINTING",
     "MILEI'S KEY PILLAR"),
    ("UKRAINE", "drone", "162 DRONES LAUNCHED, 141 DOWN",
     "KYIV'S NIGHT COUNT"),
    ("BLACK SEA", "flag", "KYIV PROPOSES CEASEFIRE",
     "FOR FOOD EXPORTS"),
    ("SOUTH SUDAN", "register", "VOTER SIGN-UP ENDS",
     "POLLS 11 FEB 2027"),
]

NUMBERS = [
    ("1,246", "DRONES DOWN", "RUSSIA SAYS"),
    ("162", "DRONES SENT", "BY RUSSIA"),
    ("556", "EUR BN", "BUDGET 2027"),
    ("123", "CULT DEATHS", "IN KENYA"),
    ("33", "WARPLANES", "OFF TAIWAN"),
    ("99", "INJURED IN", "KUNAR BLAST"),
]

BRIEF = [
    "DRONES SANK RUSSIAN WARSHIP OFF LIBYA",
    "FLYDUBAI RESUMES TEL AVIV FLIGHTS IN DEC.",
    "ZELENSKYY WARNS OF ATTACK ON POWER GRID",
    "GERMANY: EUR 12BN AID FOR UKRAINE IN 2027",
    "400+ DRONES WERE HEADED FOR MOSCOW",
    "SPAIN POLLS: PEOPLE'S PARTY AHEAD OF PSOE",
    "KYIV PROPOSES BLACK SEA CEASEFIRE",
    "WINGTIPS CLIPPED AT WASHINGTON AIRPORT",
    "33 WARPLANES, 8 WARSHIPS AROUND TAIWAN",
    "PERU CRASH: PILOT WAS THE SOLE SURVIVOR",
]


def draw_cell(cv, x, y, w, h, kicker, kind, headline, body):
    cv.box(x, y, w, h, INK)
    iw = 78
    draw_icon(cv, x + 1, y + 1, iw - 2, h - 2, kind)
    tx = x + iw + 6
    tw = w - iw - 12
    maxc = tw // 12  # scale-2 chars (19 per line at this width)
    draw_text(cv, tx, y + 5, kicker, 2, RED)
    hl = wrap(headline, maxc)
    by = y + 21
    for ln in hl[:3]:
        draw_text(cv, tx, by, ln, 2, INK)
        by += 14
    bl = wrap(body, maxc)
    for ln in bl[:1]:
        draw_text(cv, tx, by + 2, ln, 2, GRAY)


def compose():
    cv = Canvas(W, H, PAPER)
    M = 16
    CW = W - 2 * M

    # --- masthead ---
    cv.hline(M, 8, CW, INK, 3)
    cv.hline(M, 13, CW, INK, 1)
    draw_text(cv, M, 34, "EST. 2026", 2, GRAY)
    draw_text(cv, W - M - text_w("NO. 332", 2), 34, "NO. 332", 2, GRAY)
    draw_text_c(cv, W // 2, 20, "THE WORLD", 7, INK)
    cv.hline(M, 76, CW, INK, 2)
    draw_text_c(cv, W // 2, 84, "SATURDAY 28 NOVEMBER 2026", 3, RED)
    cv.hline(M, 110, CW, INK, 3)

    # --- lead story: Kunar school blast ---
    y = 116
    draw_text(cv, M, y, "AFGHANISTAN - THE LEAD STORY", 2, RED)
    y += 20
    draw_text(cv, M, y, "SCHOOL BLAST KILLS 7 IN KUNAR", 4, INK)
    y += 32
    draw_text(cv, M, y, "EXPLOSION AT A DEPOT OF MINING EXPLOSIVES BESIDE", 2, INK)
    y += 15
    draw_text(cv, M, y, "A MIDDLE SCHOOL IN ASADABAD - 7 PUPILS DEAD, 99 HURT", 2, INK)
    y += 20
    draw_lead_scene(cv, M, y, CW, 100)
    y += 106
    draw_text(cv, M, y, "THE DEPOT STOOD BESIDE THE SCHOOL IN ASADABAD, KUNAR", 2, GRAY)
    y += 20
    cv.hline(M, y, CW, INK, 2)
    y += 8
    draw_text(cv, M, y, "THE DAY'S NEWS - ACROSS 7 REGIONS", 2, INK)
    y += 18

    # --- story grid: 5 rows x 3 columns ---
    cell_w = (CW - 2 * 8) // 3
    cell_h = 88
    for r in range(5):
        for c in range(3):
            idx = r * 3 + c
            kicker, kind, headline, body = CELLS[idx]
            draw_cell(cv, M + c * (cell_w + 8), y + r * (cell_h + 5),
                      cell_w, cell_h, kicker, kind, headline, body)
    y += 5 * (cell_h + 5) - 5
    y += 8
    cv.hline(M, y, CW, INK, 2)
    y += 8

    # --- the day in numbers ---
    draw_text(cv, M, y, "THE DAY IN NUMBERS", 2, RED)
    y += 18
    nb_w = (CW - 5 * 6) // 6
    nb_h = 56
    for i, (num, l1, l2) in enumerate(NUMBERS):
        nx = M + i * (nb_w + 6)
        cv.box(nx, y, nb_w, nb_h, INK)
        draw_text_c(cv, nx + nb_w // 2, y + 4, num, 3, INK)
        draw_text_c(cv, nx + nb_w // 2, y + 27, l1, 2, GRAY)
        draw_text_c(cv, nx + nb_w // 2, y + 42, l2, 2, GRAY)
    y += nb_h + 8
    cv.hline(M, y, CW, INK, 2)
    y += 8

    # --- in brief ---
    draw_text(cv, M, y, "IN BRIEF", 2, RED)
    y += 16
    col_w = CW // 2
    for i, item in enumerate(BRIEF):
        col = i // 5
        row = i % 5
        ix = M + col * col_w
        iy = y + row * 15
        cv.rect(ix, iy + 4, 6, 6, RED)
        draw_text(cv, ix + 12, iy, item, 2, INK)
    y += 5 * 15 + 4
    cv.hline(M, y, CW, INK, 3)
    assert y <= H - 4, "layout overflow: y=%d" % y
    return cv


def main():
    cv = compose()
    data = encode_png(cv)
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)
    # Best-effort copy next to main.py; a read-only repo must never break us.
    try:
        with open("entry.png", "wb") as f:
            f.write(data)
    except OSError:
        pass


if __name__ == "__main__":
    main()
