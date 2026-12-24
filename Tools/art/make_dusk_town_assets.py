#!/usr/bin/env python3
"""Original M3 pixel-art generator. No external images or third-party assets are read."""
from __future__ import annotations

import hashlib
import json
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Assets" / "Art" / "World" / "DuskTown"
ARCHIVE = ROOT / ".agents" / "art" / "maps" / "2026-12-25-dusk-town-m3"
W, H = 640, 360


def rgba(hex_value: str, alpha: int = 255):
    h = hex_value.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


class Canvas:
    def __init__(self, w: int, h: int, fill=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.p = bytearray(fill * (w * h))

    def copy(self):
        out = Canvas(self.w, self.h)
        out.p[:] = self.p
        return out

    def put(self, x: int, y: int, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 4
            self.p[i:i + 4] = bytes(color)

    def rect(self, x: int, y: int, w: int, h: int, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 4
            self.p[i:i + len(row)] = row

    def ellipse(self, cx: int, cy: int, rx: int, ry: int, color):
        if rx <= 0 or ry <= 0:
            return
        x0, x1 = max(0, cx - rx), min(self.w - 1, cx + rx)
        y0, y1 = max(0, cy - ry), min(self.h - 1, cy + ry)
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            for x in range(x0, x1 + 1):
                dx = (x - cx) / rx
                if dx * dx + dy * dy <= 1.0:
                    self.put(x, y, color)

    def line(self, x0: int, y0: int, x1: int, y1: int, color, width: int = 1):
        dx, dy = x1 - x0, y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        half = width // 2
        for i in range(steps + 1):
            x = round(x0 + dx * i / steps)
            y = round(y0 + dy * i / steps)
            self.rect(x - half, y - half, width, width, color)

    def poly(self, points, color):
        if not points:
            return
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            nodes = []
            j = len(points) - 1
            for i, (xi, yi) in enumerate(points):
                xj, yj = points[j]
                if (yi < y and yj >= y) or (yj < y and yi >= y):
                    if yj != yi:
                        nodes.append(int(xi + (y - yi) / (yj - yi) * (xj - xi)))
                j = i
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                self.rect(nodes[k], y, nodes[k + 1] - nodes[k] + 1, 1, color)

    def outline(self, color):
        source = bytes(self.p)
        for y in range(1, self.h - 1):
            for x in range(1, self.w - 1):
                i = (y * self.w + x) * 4
                if source[i + 3]:
                    continue
                if any(source[((yy * self.w + xx) * 4) + 3]
                       for xx, yy in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                    self.p[i:i + 4] = bytes(color)

    def png(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = b"".join(b"\x00" + bytes(self.p[y * self.w * 4:(y + 1) * self.w * 4])
                       for y in range(self.h))

        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(
                ">I", zlib.crc32(kind + data) & 0xffffffff)

        data = b"\x89PNG\r\n\x1a\n"
        data += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0))
        data += chunk(b"IDAT", zlib.compress(raw, 9))
        data += chunk(b"IEND", b"")
        path.write_bytes(data)


def hash_at(x, y, salt=0):
    n = (x * 73856093) ^ (y * 19349663) ^ (salt * 83492791)
    n = (n ^ (n >> 13)) * 1274126177
    return (n ^ (n >> 16)) & 0xffffffff


def textured_path(canvas: Canvas, mask: Canvas, dark, base, light):
    for y in range(canvas.h):
        for x in range(canvas.w):
            if not mask.p[(y * canvas.w + x) * 4 + 3]:
                continue
            h = hash_at(x // 3, y // 3, 11)
            color = light if h % 11 == 0 else dark if h % 7 == 0 else base
            if y % 12 == 0 and (x + (y // 12) * 5) % 13 == 0:
                color = dark
            canvas.put(x, y, color)
    # Separate mortar pixels make the surface read as stone rather than grid paper.
    for y in range(4, canvas.h, 13):
        for x in range((y // 13 * 5) % 17, canvas.w, 19):
            if mask.p[(y * canvas.w + x) * 4 + 3]:
                canvas.put(x, y, dark)
                if x + 1 < canvas.w:
                    canvas.put(x + 1, y, dark)


def grass_base():
    c = Canvas(W, H, rgba("#57934b"))
    greens = [rgba("#4f8946"), rgba("#64a254"), rgba("#47803f"), rgba("#73aa57")]
    for y in range(H):
        for x in range(W):
            h = hash_at(x, y, 3)
            if h % 31 == 0:
                c.put(x, y, greens[h % len(greens)])
            if h % 109 == 0:
                c.put(x, y - 1, rgba("#76aa55"))
                c.put(x + 1, y, rgba("#3f743b"))
    # Broad, orderly garden patches rather than random noise.
    patches = [(18, 30, 78, 38), (472, 48, 145, 38), (91, 300, 140, 45),
               (410, 310, 170, 34), (218, 20, 92, 32)]
    for x, y, rx, ry in patches:
        c.ellipse(x + rx // 2, y + ry // 2, rx // 2, ry // 2, rgba("#4f8846"))
        for yy in range(y, y + ry, 9):
            for xx in range(x + (yy % 5), x + rx, 13):
                if hash_at(xx, yy, 17) % 3:
                    c.rect(xx, yy, 2, 4, rgba("#6aa052"))
    return c


def draw_tree(c: Canvas, x: int, y: int, size=1):
    trunk = rgba("#694532")
    dark, mid, light = rgba("#255b3d"), rgba("#34784a"), rgba("#5b9e53")
    c.rect(x - 3 * size, y - 5 * size, 6 * size, 17 * size, trunk)
    c.rect(x - 5 * size, y + 9 * size, 10 * size, 3, rgba("#3f5531"))
    c.ellipse(x, y - 10 * size, 15 * size, 13 * size, dark)
    c.ellipse(x - 7 * size, y - 15 * size, 13 * size, 12 * size, mid)
    c.ellipse(x + 7 * size, y - 14 * size, 14 * size, 13 * size, mid)
    c.ellipse(x, y - 21 * size, 15 * size, 13 * size, light)
    for yy in range(y - 32 * size, y - 2 * size, 5 * size):
        for xx in range(x - 16 * size, x + 17 * size, 7 * size):
            if hash_at(xx, yy, 27) % 4 == 0:
                c.rect(xx, yy, 3, 2, rgba("#80b765"))


def flower_bed(c: Canvas, x: int, y: int, w: int, h: int):
    c.rect(x, y, w, h, rgba("#704b38"))
    c.rect(x + 2, y + 2, w - 4, h - 4, rgba("#8f6541"))
    for yy in range(y + 5, y + h - 3, 8):
        for xx in range(x + 5, x + w - 3, 9):
            c.rect(xx, yy, 3, 4, rgba("#4e8a44"))
            color = [rgba("#f6d06c"), rgba("#ef8d78"), rgba("#f6e8be"), rgba("#d78ac2")][
                hash_at(xx, yy, 31) % 4]
            c.rect(xx - 1, yy - 1, 5, 3, color)
            c.put(xx + 1, yy + 1, rgba("#9f5e3e"))


def draw_paths(base: Canvas):
    mask = Canvas(W, H)
    for a, b, width in [
        ((320, 180), (118, 120), 24), ((320, 180), (232, 164), 20),
        ((320, 180), (334, 118), 26), ((320, 180), (432, 156), 22),
        ((320, 180), (520, 211), 22), ((320, 180), (318, 316), 32),
        ((320, 180), (84, 248), 23), ((520, 211), (574, 135), 15),
        ((334, 118), (574, 135), 13), ((232, 164), (118, 120), 14),
    ]:
        mask.line(a[0], a[1], b[0], b[1], (255, 255, 255, 255), width)
    mask.ellipse(320, 180, 93, 48, (255, 255, 255, 255))
    mask.ellipse(118, 124, 42, 24, (255, 255, 255, 255))
    mask.ellipse(334, 121, 45, 25, (255, 255, 255, 255))
    mask.ellipse(520, 212, 38, 22, (255, 255, 255, 255))
    textured_path(base, mask, rgba("#8f7a60"), rgba("#c8b58c"), rgba("#e0cfa8"))


def draw_stream_and_bridge_base(c: Canvas):
    # Stream stays visually outside the walkable centre; the bridge is the explicit crossing.
    for y in range(H):
        bend = int(7 * math.sin(y / 37.0))
        x = 43 + bend
        c.rect(x - 5, y, 31, 1, rgba("#b6aa76"))
        c.rect(x, y, 23, 1, rgba("#2d7482"))
        if y % 7 < 3:
            c.rect(x + 4 + (y * 3) % 11, y, 8, 1, rgba("#5fa6a2"))
        if y % 19 == 0:
            c.rect(x + 2, y, 3, 1, rgba("#bad7c6"))
    # Broken abutments and black gap; bridge-open overlay supplies the full deck.
    c.rect(47, 241, 25, 15, rgba("#76695c"))
    c.rect(49, 243, 21, 11, rgba("#b1a083"))
    c.rect(91, 241, 25, 15, rgba("#76695c"))
    c.rect(93, 243, 21, 11, rgba("#b1a083"))
    c.rect(72, 240, 19, 17, rgba("#183840"))
    c.rect(75, 243, 13, 3, rgba("#3f8790"))
    c.rect(76, 251, 10, 2, rgba("#3f8790"))
    c.rect(70, 235, 3, 22, rgba("#5e4a38"))
    c.rect(90, 235, 3, 22, rgba("#5e4a38"))
    c.rect(69, 257, 26, 3, rgba("#463c32"))


def draw_dojo(c: Canvas):
    x, foot = 118, 127
    c.rect(x - 54, foot - 20, 108, 35, rgba("#9b6c4a"))
    c.rect(x - 50, foot - 25, 100, 40, rgba("#dcc59a"))
    c.rect(x - 44, foot - 18, 88, 28, rgba("#c6a979"))
    c.rect(x - 15, foot - 7, 30, 22, rgba("#5d3e35"))
    c.rect(x - 11, foot - 4, 22, 19, rgba("#834b3b"))
    # Sweeping asymmetric roof gives the dojo a unique silhouette.
    c.poly([(x - 69, foot - 25), (x - 48, foot - 62), (x - 18, foot - 74),
            (x + 22, foot - 72), (x + 55, foot - 55), (x + 72, foot - 24),
            (x + 54, foot - 18), (x - 53, foot - 18)], rgba("#7e382f"))
    c.poly([(x - 59, foot - 28), (x - 42, foot - 58), (x - 15, foot - 69),
            (x + 21, foot - 67), (x + 49, foot - 51), (x + 61, foot - 28)],
           rgba("#ad4f3c"))
    for row in range(4):
        yy = foot - 34 - row * 8
        c.line(x - 51 + row * 4, yy + 7, x + 51 - row * 2, yy - 1, rgba("#d07a55"), 2)
    c.rect(x - 67, foot - 26, 137, 5, rgba("#4b2f2d"))
    c.rect(x - 2, foot - 58, 30, 11, rgba("#f0cf75"))
    c.rect(x + 1, foot - 55, 24, 5, rgba("#6a3e2f"))
    c.rect(x - 61, foot + 13, 122, 5, rgba("#72503d"))
    for xx in (x - 58, x + 54):
        c.rect(xx, foot - 14, 5, 29, rgba("#634234"))
    # Two hanging paper banners.
    for xx in (x - 37, x + 31):
        c.rect(xx, foot - 17, 6, 21, rgba("#f3e7c7"))
        c.rect(xx + 2, foot - 12, 2, 10, rgba("#c14f3d"))


def draw_workshop(c: Canvas):
    x, foot = 334, 131
    c.rect(x - 47, foot - 23, 94, 39, rgba("#7f5b45"))
    c.rect(x - 43, foot - 28, 86, 42, rgba("#d4b586"))
    c.rect(x - 57, foot - 62, 18, 45, rgba("#725348"))
    c.rect(x - 55, foot - 65, 14, 5, rgba("#4d3936"))
    c.poly([(x - 59, foot - 24), (x - 45, foot - 54), (x + 28, foot - 54),
            (x + 57, foot - 23)], rgba("#5c3d35"))
    c.poly([(x - 52, foot - 29), (x - 40, foot - 50), (x + 24, foot - 50),
            (x + 48, foot - 29)], rgba("#8d5840"))
    for xx in range(x - 40, x + 45, 12):
        c.line(xx, foot - 49, xx + 10, foot - 29, rgba("#b6754e"), 2)
    # Large furnace mouth is the landmark even without a label.
    c.rect(x - 19, foot - 10, 38, 27, rgba("#5b4038"))
    c.rect(x - 15, foot - 6, 30, 23, rgba("#241f24"))
    c.ellipse(x, foot + 8, 12, 11, rgba("#d75b2d"))
    c.ellipse(x, foot + 11, 7, 8, rgba("#ffb14c"))
    c.rect(x - 33, foot + 11, 18, 8, rgba("#737576"))
    c.rect(x + 19, foot + 10, 20, 9, rgba("#a76546"))
    for sx, sy in [(x - 48, foot - 69), (x - 52, foot - 78), (x - 45, foot - 86)]:
        c.ellipse(sx, sy, 5, 4, (224, 213, 190, 180))


def draw_board(c: Canvas):
    x, foot = 232, 172
    c.rect(x - 31, foot - 54, 62, 46, rgba("#4f392e"))
    c.rect(x - 27, foot - 51, 54, 38, rgba("#bd8050"))
    c.poly([(x - 36, foot - 54), (x, foot - 68), (x + 36, foot - 54)], rgba("#7b3e32"))
    c.rect(x - 33, foot - 53, 66, 4, rgba("#d39a5b"))
    for xx in (x - 27, x + 23):
        c.rect(xx, foot - 14, 5, 25, rgba("#4b342b"))
    c.rect(x - 20, foot - 46, 15, 20, rgba("#f0dfae"))
    c.rect(x - 2, foot - 48, 19, 14, rgba("#9fc5c0"))
    c.rect(x + 19, foot - 43, 7, 20, rgba("#e8b66d"))
    for yy in range(foot - 43, foot - 31, 5):
        c.rect(x - 17, yy, 8, 1, rgba("#775b49"))
    for yy in range(foot - 45, foot - 37, 5):
        c.rect(x, yy, 14, 1, rgba("#526d6d"))
    c.rect(x - 20, foot - 12, 40, 4, rgba("#5e4032"))


def draw_storage(c: Canvas):
    x, foot = 432, 164
    c.rect(x - 45, foot - 26, 90, 38, rgba("#6e5144"))
    c.rect(x - 41, foot - 29, 82, 41, rgba("#cfb188"))
    c.poly([(x - 52, foot - 27), (x - 34, foot - 56), (x + 31, foot - 56),
            (x + 53, foot - 27)], rgba("#70372f"))
    c.poly([(x - 45, foot - 31), (x - 31, foot - 53), (x + 28, foot - 53),
            (x + 45, foot - 31)], rgba("#9e4a3a"))
    for xx in range(x - 37, x + 42, 11):
        c.line(xx, foot - 52, xx + 8, foot - 31, rgba("#c46c4d"), 2)
    c.rect(x - 15, foot - 12, 30, 24, rgba("#4e3832"))
    c.rect(x - 11, foot - 8, 22, 20, rgba("#6b4a3b"))
    # Outdoor equipment rack and three readable items.
    c.rect(x - 62, foot - 31, 4, 43, rgba("#503c33"))
    c.rect(x - 32, foot - 31, 4, 43, rgba("#503c33"))
    c.rect(x - 61, foot - 25, 33, 3, rgba("#503c33"))
    c.line(x - 54, foot - 30, x - 44, foot - 3, rgba("#9fc4d4"), 3)
    c.rect(x - 56, foot - 33, 6, 7, rgba("#d6af62"))
    c.line(x - 39, foot - 29, x - 41, foot - 4, rgba("#b87b5b"), 3)
    c.ellipse(x - 41, foot - 2, 5, 4, rgba("#cd9d5a"))
    # Crates outside do not block the road and never define collision.
    for xx in (x + 29, x + 43):
        c.rect(xx, foot - 5, 11, 13, rgba("#8a5a3c"))
        c.rect(xx + 2, foot - 3, 7, 9, rgba("#b67a4c"))


def draw_inn(c: Canvas):
    x, foot = 520, 220
    c.rect(x - 48, foot - 37, 96, 50, rgba("#8f6c50"))
    c.rect(x - 44, foot - 41, 88, 53, rgba("#dfc394"))
    c.rect(x - 43, foot - 30, 86, 8, rgba("#6b4437"))
    c.poly([(x - 57, foot - 39), (x - 37, foot - 70), (x + 34, foot - 70),
            (x + 57, foot - 39)], rgba("#864332"))
    c.poly([(x - 49, foot - 43), (x - 33, foot - 66), (x + 31, foot - 66),
            (x + 49, foot - 43)], rgba("#b45e42"))
    for xx in range(x - 38, x + 39, 11):
        c.line(xx, foot - 65, xx + 7, foot - 43, rgba("#d47c51"), 2)
    c.rect(x - 12, foot - 10, 27, 23, rgba("#533c34"))
    c.rect(x - 8, foot - 7, 19, 20, rgba("#795144"))
    c.rect(x + 20, foot - 25, 18, 17, rgba("#4a544b"))
    c.rect(x + 14, foot - 8, 29, 21, rgba("#a86b45"))
    for xx in range(x + 18, x + 41, 6):
        c.rect(xx, foot - 5, 3, 14, rgba("#6c4937"))
    c.rect(x - 31, foot - 23, 14, 16, rgba("#526766"))
    c.rect(x - 28, foot - 20, 8, 10, rgba("#8aa59b"))
    # Herb sign: green leaf and cream bottle, distinct from every weapon shop.
    c.rect(x - 45, foot - 47, 22, 15, rgba("#f0dca8"))
    c.ellipse(x - 36, foot - 40, 4, 6, rgba("#5d9a58"))
    c.rect(x - 35, foot - 47, 2, 10, rgba("#86613c"))
    # Reservoir and chimney.
    c.rect(x + 25, foot - 80, 13, 35, rgba("#7b5c4d"))
    c.rect(x + 23, foot - 83, 17, 4, rgba("#4d3a35"))
    c.rect(x - 45, foot + 12, 90, 4, rgba("#76533d"))


def draw_clock_base(c: Canvas):
    x, foot = 580, 143
    c.rect(x - 28, foot - 48, 56, 58, rgba("#61727a"))
    c.rect(x - 24, foot - 52, 48, 62, rgba("#82929a"))
    c.poly([(x - 32, foot - 50), (x - 21, foot - 82), (x + 21, foot - 82),
            (x + 32, foot - 50)], rgba("#4c5c66"))
    c.poly([(x - 27, foot - 52), (x - 18, foot - 78), (x + 18, foot - 78),
            (x + 27, foot - 52)], rgba("#6c7d86"))
    # Open belfry leaves room for stopped/ringing bell layers.
    c.rect(x - 19, foot - 76, 38, 31, rgba("#26343f"))
    for xx in (x - 25, x - 15, x + 15, x + 23):
        c.rect(xx, foot - 54, 7, 40, rgba("#53656e"))
    c.rect(x - 24, foot - 16, 48, 22, rgba("#6b7b82"))
    c.rect(x - 11, foot - 7, 22, 16, rgba("#33434d"))
    c.ellipse(x, foot - 38, 14, 14, rgba("#b68f55"))
    c.rect(x - 12, foot - 38, 24, 20, rgba("#283640"))
    # Clock hands stay fixed; the bell overlay changes.
    c.rect(x - 1, foot - 37, 3, 18, rgba("#d8b36a"))
    c.rect(x - 9, foot - 39, 10, 3, rgba("#d8b36a"))
    c.rect(x - 33, foot + 7, 66, 6, rgba("#3e4b52"))
    # Cracked-wall clue immediately south-east of the tower.
    wx, wy = 562, 254
    c.rect(wx - 27, wy - 13, 54, 23, rgba("#6b777b"))
    c.rect(wx - 24, wy - 10, 48, 18, rgba("#899293"))
    crack = [(wx + 3, wy - 10), (wx - 2, wy - 3), (wx + 5, wy + 1),
             (wx, wy + 8)]
    for a, b in zip(crack, crack[1:]):
        c.line(a[0], a[1], b[0], b[1], rgba("#2d3d45"), 2)
    c.rect(wx + 13, wy - 4, 4, 8, rgba("#d5ac61"))
    c.rect(wx - 20, wy + 9, 12, 3, rgba("#4b5c62"))


def draw_gate(c: Canvas):
    x, foot = 318, 326
    # Wall pillars and open wooden gate at the southern exit.
    for xx in (x - 66, x + 42):
        c.rect(xx, foot - 47, 24, 43, rgba("#a9977e"))
        c.rect(xx + 3, foot - 43, 18, 39, rgba("#d0bf9d"))
        c.poly([(xx - 3, foot - 47), (xx + 12, foot - 58), (xx + 27, foot - 47)],
               rgba("#7d3e33"))
    c.rect(x - 42, foot - 38, 84, 9, rgba("#594335"))
    c.rect(x - 39, foot - 35, 78, 4, rgba("#c69356"))
    c.rect(x - 4, foot - 52, 9, 52, rgba("#5a4033"))
    # Road sign with arrow boards.
    c.rect(x + 75, foot - 42, 5, 43, rgba("#594032"))
    c.poly([(x + 62, foot - 39), (x + 91, foot - 39), (x + 98, foot - 34),
            (x + 91, foot - 29), (x + 62, foot - 29)], rgba("#e0bb73"))
    c.rect(x + 68, foot - 35, 22, 3, rgba("#76513a"))
    c.rect(x + 68, foot - 32, 15, 2, rgba("#76513a"))
    # Gate-side lamp post is base geometry; glow is a state layer.
    c.rect(x - 2, foot - 75, 4, 40, rgba("#433b37"))
    c.poly([(x - 8, foot - 84), (x + 8, foot - 84), (x + 5, foot - 73),
            (x - 5, foot - 73)], rgba("#bd8e4c"))
    c.rect(x - 4, foot - 72, 8, 9, rgba("#3d413f"))


def draw_street_props(c: Canvas):
    # Lamps have dark posts in the base; light layers add only the glow.
    for x, y in [(185, 213), (267, 202), (372, 200), (465, 186), (516, 251), (318, 274)]:
        c.rect(x - 2, y - 33, 4, 35, rgba("#3d3938"))
        c.rect(x - 6, y - 38, 12, 6, rgba("#b58a4c"))
        c.rect(x - 4, y - 34, 8, 9, rgba("#3b4542"))
        c.rect(x - 7, y + 1, 14, 3, rgba("#373434"))
    # Benches, posts, barrels and ordered hedges keep routes readable.
    for x, y in [(250, 229), (392, 229), (185, 279), (455, 278)]:
        c.rect(x - 14, y - 6, 28, 5, rgba("#8f5e3f"))
        c.rect(x - 12, y - 1, 4, 9, rgba("#5c4234"))
        c.rect(x + 8, y - 1, 4, 9, rgba("#5c4234"))
    for x, y in [(168, 253), (174, 253), (455, 127), (461, 132), (284, 270)]:
        c.rect(x, y - 13, 12, 16, rgba("#80563d"))
        c.rect(x + 2, y - 11, 8, 12, rgba("#ac754a"))
        c.rect(x, y - 8, 12, 2, rgba("#594132"))
    # Hedges border north and lower routes without covering foot markers.
    for x0, x1, y in [(35, 190, 45), (395, 612, 52), (100, 246, 334), (400, 590, 340)]:
        for xx in range(x0, x1, 17):
            c.ellipse(xx, y, 11, 8, rgba("#326e43"))
            c.ellipse(xx - 2, y - 3, 8, 6, rgba("#4d8f4a"))


def make_town_base():
    c = grass_base()
    draw_paths(c)
    draw_stream_and_bridge_base(c)
    draw_street_props(c)
    draw_tree(c, 35, 68, 1)
    draw_tree(c, 610, 76, 1)
    draw_tree(c, 35, 326, 1)
    draw_tree(c, 615, 318, 1)
    flower_bed(c, 144, 159, 58, 25)
    flower_bed(c, 376, 135, 56, 24)
    flower_bed(c, 472, 245, 70, 25)
    flower_bed(c, 205, 282, 58, 22)
    draw_dojo(c)
    draw_workshop(c)
    draw_board(c)
    draw_storage(c)
    draw_inn(c)
    draw_clock_base(c)
    draw_gate(c)
    return c


def bridge_open():
    c = Canvas(W, H)
    # Deck spans the stream, with railings outside the walkable foot line.
    c.rect(67, 238, 50, 20, rgba("#573f31"))
    for i, y in enumerate(range(240, 257, 4)):
        c.rect(69 + (i % 2), y, 46, 3, rgba("#b48250"))
        c.rect(69 + (i % 2), y, 46, 1, rgba("#dfac68"))
    for x in range(72, 117, 9):
        c.rect(x, 236, 3, 26, rgba("#4f392e"))
    c.rect(67, 235, 50, 3, rgba("#765039"))
    c.rect(67, 260, 50, 3, rgba("#765039"))
    # Warm repair ribbons make the world change readable from normal play distance.
    c.rect(94, 241, 7, 14, rgba("#e8b85d"))
    c.rect(96, 244, 3, 7, rgba("#8b4937"))
    return c


def bell_canvas(ringing: bool):
    c = Canvas(W, H)
    x, foot = 580, 143
    offset = 5 if ringing else 0
    c.rect(x - 1, foot - 78, 3, 24, rgba("#463b34"))
    c.poly([(x - 9 + offset, foot - 55), (x - 7 + offset, foot - 72),
            (x + 7 + offset, foot - 72), (x + 10 + offset, foot - 55),
            (x + 14 + offset, foot - 52), (x - 13 + offset, foot - 52)],
           rgba("#bb8645"))
    c.rect(x - 4 + offset, foot - 76, 8, 5, rgba("#e0b866"))
    c.ellipse(x + offset, foot - 49, 5, 4, rgba("#77472f"))
    c.rect(x + 13, foot - 76, 2, 44, rgba("#a87846"))
    if ringing:
        c.line(x - 18, foot - 73, x - 12, foot - 66, rgba("#ffe08a"), 2)
        c.line(x + 15, foot - 74, x + 21, foot - 67, rgba("#ffe08a"), 2)
        c.line(x - 21, foot - 62, x - 14, foot - 57, rgba("#ffd36d"), 2)
        c.line(x + 17, foot - 63, x + 23, foot - 57, rgba("#ffd36d"), 2)
    return c


def lamp_glows(all_lamps: bool):
    c = Canvas(W, H)
    lamps = [(185, 213), (267, 202), (372, 200), (465, 186), (516, 251), (318, 274)]
    targets = lamps if all_lamps else [(318, 274)]
    for x, y in targets:
        for radius, alpha in ((24, 16), (18, 24), (12, 42), (7, 90)):
            c.ellipse(x, y - 34, radius, radius, (255, 198, 88, alpha))
        c.rect(x - 3, y - 39, 6, 10, rgba("#ffe184"))
        c.rect(x - 1, y - 38, 2, 7, rgba("#fff3bc"))
    return c


def inn_open():
    c = Canvas(W, H)
    x, foot = 520, 220
    c.rect(x - 31, foot - 23, 14, 16, rgba("#f5ca67"))
    c.rect(x - 28, foot - 20, 8, 10, rgba("#fff0ad"))
    c.ellipse(x - 24, foot - 15, 19, 16, (255, 188, 82, 45))
    c.rect(x - 9, foot - 8, 21, 20, rgba("#e4b65e"))
    c.rect(x - 5, foot - 5, 13, 16, rgba("#ffd879"))
    c.rect(x - 5, foot - 5, 2, 16, rgba("#7c5239"))
    c.rect(x + 5, foot - 5, 2, 16, rgba("#7c5239"))
    c.rect(x + 26, foot - 43, 4, 9, rgba("#f4cb68"))
    c.rect(x + 25, foot - 45, 6, 3, rgba("#fff0ae"))
    # Herb pots appear by the reopened door.
    for xx in (x + 43, x + 51):
        c.rect(xx, foot + 5, 6, 8, rgba("#9b6140"))
        c.ellipse(xx + 3, foot + 2, 5, 5, rgba("#5c9e54"))
    return c


def rescued_lamplighter():
    c = Canvas(W, H)
    x, y = 478, 266
    # Rounded small-proportion NPC with a lit hand lantern and warm scarf.
    c.ellipse(x, y + 14, 14, 5, rgba("#263a37", 100))
    c.rect(x - 7, y + 1, 6, 14, rgba("#3e5062"))
    c.rect(x + 2, y + 1, 6, 14, rgba("#3e5062"))
    c.poly([(x - 11, y - 11), (x + 10, y - 12), (x + 13, y + 6),
            (x - 12, y + 7)], rgba("#b95b3d"))
    c.rect(x - 12, y - 2, 26, 4, rgba("#e6bd63"))
    c.ellipse(x, y - 20, 11, 11, rgba("#e1b58c"))
    c.ellipse(x - 1, y - 25, 12, 8, rgba("#33484c"))
    c.rect(x - 8, y - 19, 2, 3, rgba("#29343a"))
    c.rect(x + 5, y - 19, 2, 3, rgba("#29343a"))
    c.rect(x - 17, y - 9, 5, 17, rgba("#71533e"))
    c.rect(x + 13, y - 9, 5, 16, rgba("#71533e"))
    c.rect(x + 16, y - 13, 3, 20, rgba("#493c34"))
    c.rect(x + 12, y - 15, 11, 12, rgba("#bd8e49"))
    c.rect(x + 15, y - 12, 5, 7, rgba("#ffe58a"))
    c.ellipse(x + 17, y - 9, 17, 17, (255, 201, 91, 42))
    return c


def noise_ground(w: int, h: int, base, dark, light, salt):
    c = Canvas(w, h, base)
    for y in range(h):
        for x in range(w):
            n = hash_at(x, y, salt)
            if n % 41 == 0:
                c.put(x, y, dark)
            elif n % 53 == 0:
                c.put(x, y, light)
    return c


def make_battle_backdrop(kind: str):
    w, h = 1194, 672
    if kind == "mountain":
        c = noise_ground(w, h, rgba("#566a4d"), rgba("#4c6047"), rgba("#617358"), 71)
        # Broad stone road band matches walkable depth and stays below warnings.
        c.rect(50, 382, w - 100, 238, rgba("#8b8168"))
        c.rect(54, 388, w - 108, 226, rgba("#9b9072"))
        for y in range(402, 620, 31):
            for x in range(70 + (y // 31 % 2) * 26, w - 80, 77):
                c.rect(x, y, 33, 2, rgba("#7d755f"))
        for x in range(68, w - 60, 118):
            c.ellipse(x, 354, 35, 19, rgba("#426145"))
            c.ellipse(x + 12, 350, 26, 14, rgba("#4f7551"))
        # Deliberately low-contrast edge fences, outside normal combat lines.
        for xx in (22, w - 27):
            for yy in range(394, 626, 34):
                c.rect(xx, yy, 5, 20, rgba("#69513b"))
            c.rect(xx - 3, 404, 11, 4, rgba("#816342"))
            c.rect(xx - 3, 570, 11, 4, rgba("#816342"))
    else:
        c = noise_ground(w, h, rgba("#4e5d69"), rgba("#45535f"), rgba("#596a75"), 83)
        c.rect(42, 374, w - 84, 254, rgba("#6f7478"))
        c.rect(48, 384, w - 96, 232, rgba("#7e8180"))
        for y in range(398, 606, 42):
            c.rect(60, y, w - 120, 2, rgba("#62696f"))
        for x in range(83, w - 40, 116):
            c.rect(x, 384, 2, 232, rgba("#62696f"))
        for x in range(56, w - 30, 163):
            c.rect(x, 342, 54, 34, rgba("#596772"))
            c.rect(x + 6, 348, 42, 22, rgba("#42515d"))
            c.rect(x + 15, 354, 24, 2, rgba("#a07b4d"))
        for x in (24, w - 32):
            for y in range(372, 620, 64):
                c.rect(x, y, 7, 42, rgba("#7b684f"))
                c.rect(x - 3, y + 4, 13, 4, rgba("#947651"))
    return c


def write_aseprite(path: Path, layers):
    """Write a minimal multi-layer, full-canvas RGBA .aseprite file."""
    frames = 1
    chunks = []
    for index, (name, canvas, visible) in enumerate(layers):
        name_b = name.encode("utf-8")
        layer = struct.pack("<HHHHHHB3xH", 1 | 2 | (0 if visible else 4), 0, 0, 0, 0, 0, 255, len(name_b)) + name_b
        chunks.append(struct.pack("<IH", len(layer) + 6, 0x2004) + layer)
        raw_pixels = bytes(canvas.p)
        cel = struct.pack("<HhhBHh5xHH", index, 0, 0, 255, 0, 0, canvas.w, canvas.h) + raw_pixels
        chunks.append(struct.pack("<IH", len(cel) + 6, 0x2005) + cel)
    payload = b"".join(chunks)
    frame = struct.pack("<IHHH2xI", 16 + len(payload), 0xF1FA, len(chunks), 100, len(chunks)) + payload
    header = struct.pack("<IHHHHHIHIIB3xHBBhhHH84x",
                         128, 0xA5E0, frames, W, H, 32, 1, 100, 0, 0, 0, 0, 1, 1, 0, 0, 16, 16)
    path.write_bytes(header + frame)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    base = make_town_base()
    bridge = bridge_open()
    clock_stopped = bell_canvas(False)
    clock_ringing = bell_canvas(True)
    gate_on = lamp_glows(False)
    all_on = lamp_glows(True)
    inn = inn_open()
    rescued = rescued_lamplighter()
    mountain = make_battle_backdrop("mountain")
    tower = make_battle_backdrop("tower")
    assets = {
        "town_base.png": base,
        "town_bridge_open.png": bridge,
        "town_clock_stopped.png": clock_stopped,
        "town_clock_ringing.png": clock_ringing,
        "town_lamp_gate_on.png": gate_on,
        "town_lamps_all_on.png": all_on,
        "town_inn_open.png": inn,
        "town_lamplighter_rescued.png": rescued,
        "battle_mountain.png": mountain,
        "battle_tower.png": tower,
    }
    for name, canvas in assets.items():
        canvas.png(OUT / name)
    write_aseprite(OUT / "dusk_town_layers.aseprite", [
        ("base", base, True),
        ("state_bridge_open", bridge, False),
        ("state_clock_stopped", clock_stopped, False),
        ("state_clock_ringing", clock_ringing, False),
        ("state_lamp_gate_on", gate_on, False),
        ("state_lamps_all_on", all_on, False),
        ("state_inn_open", inn, False),
        ("state_lamplighter_rescued", rescued, False),
    ])
    manifest = {
        "stage": "v0.4/M3",
        "date": "2026-12-25",
        "authorship": "Original project pixel art generated from primitives in make_dusk_town_assets.py; no reference frames, tilesets, layouts, characters or icons were copied.",
        "reference_boundary": "Style direction only: top-down 3/4 pixel diorama, rounded proportions, dense ordered paths/gardens/buildings; no source pixels imported.",
        "asset_spec": {"town_canvas": [W, H], "battle_canvas": [1194, 672],
                       "pixels_per_unit": 32, "filter": "Point", "compression": "none"},
        "files": {},
    }
    for name in assets:
        data = (OUT / name).read_bytes()
        manifest["files"][name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    (ARCHIVE / "provenance.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ARCHIVE / "README.md").write_text(
        "# 暮铃镇 M3 原创地图留档\n\n"
        "本目录记录 v0.4/M3 城镇、状态层与战斗底图。全部像素由项目绘制脚本原创生成；"
        "没有读取或复制参考视频抽帧、原版瓦片、布局、建筑、角色、任务图标。\n\n"
        "- 城镇：640×360 RGBA，俯视 3/4，暖米石/赭红屋顶/草木绿/金色灯火。\n"
        "- 战斗：1194×672 低对比材质底图，给预警、脚底、轮廓和掉落留出对比。\n"
        "- 分层母版：`Assets/Art/World/DuskTown/dusk_town_layers.aseprite`。\n"
        "- 状态层通过 `WorldFlags` 切换，不烘焙进底图。\n", encoding="utf-8")
    print(f"generated {len(assets)} PNG + layered aseprite at {OUT}")


if __name__ == "__main__":
    main()
