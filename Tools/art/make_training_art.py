"""Redraw the original sunset dojo and sparring post. Python 3 + Pillow."""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw


OUT = Path(__file__).resolve().parents[2] / 'Assets/Art/Training'
W, H = 600, 338
SUN = (352, 95)


def rgb(color):
    return bytes.fromhex(color) if isinstance(color, str) else color


def mix(a, b, t):
    return tuple(round(i + (j - i) * t) for i, j in zip(rgb(a), rgb(b)))


def ramp(stops, x):
    for (lo, a), (hi, b) in zip(stops, stops[1:]):
        if x <= hi:
            return mix(a, b, max(0, (x - lo) / (hi - lo)))
    return tuple(rgb(stops[-1][1]))


class PixelArt:
    def __init__(self, w, h):
        self.im = Image.new('RGBA', (w, h))
        self.pen = ImageDraw.Draw(self.im)
        self.rng = random.Random(2445)

    def box(self, x, y, width, height, color):
        if width and height:
            self.pen.rectangle((x, y, x + width - 1, y + height - 1), tuple(rgb(color)))

    def oval(self, x, y, rx, ry, color):
        self.pen.ellipse((x - rx, y - ry, x + rx, y + ry), tuple(rgb(color)))

    def line(self, color, *xy):
        self.pen.line(xy, tuple(rgb(color)))

    def poly(self, color, *xy):
        self.pen.polygon(xy, tuple(rgb(color)))


class Dojo(PixelArt):
    def halo(self, x, y, radius, color, strength):
        pixels = self.im.load()
        for py in range(max(0, y - radius), min(H, y + radius + 1)):
            for px in range(max(0, x - radius), min(W, x + radius + 1)):
                t = 1 - math.hypot(px - x, py - y) / radius
                if t > 0:
                    pixels[px, py] = mix(pixels[px, py], color, strength * t * t)

    def sky(self):
        rr = self.rng.randint
        stops = [(0, '596092'), (41, 'bd829f'), (78, 'ffab82'),
                 (103, 'ffcc87'), (129, 'ffdf9d'), (203, 'ad7683')]
        for y in range(209):
            self.box(0, y, W, 1, ramp(stops, y // 2 * 2))
        x, y = SUN
        self.halo(x, y, 180, 'ffca78', .95)
        self.halo(x, y, 78, 'fff79a', 1)
        # Scalloped, wind-sheared cloud banks with narrow sunlit undersides.
        for cx, cy, size in [(78, 61, 155), (470, 49, 92), (129, 92, 171),
                             (554, 91, 150), (257, 32, 43), (393, 69, 33)]:
            under = ramp(stops, cy + 30)
            shade = mix(ramp(stops, cy - 25), '9c698b', .25)
            for i in range(size // 3):
                dx = rr(-size, size)
                px = cx + dx
                py = cy - int((1 - abs(dx / size)) * rr(0, size // 5))
                width = rr(5, 32)
                height = min(width // 4 + 1, size // 8)
                self.oval(px, py, width, height, under)
                self.oval(px, py - 2, width + 1, height, shade)
            for i in range(23):
                self.box(cx + rr(-size, size), cy + rr(-6, 12), rr(3, 46), 1,
                         self.rng.choice((shade, under)))
        self.oval(x, y, 26, 26, 'fff1a2')
        self.oval(x, y, 25, 25, 'ffffdb')
        for i in range(27):
            py = rr(93, 127)
            self.box(rr(228, 415), py, rr(8, 75), rr(1, 2), ramp(stops, py + 11))

    def ridge(self, points, shade, light, haze, roughness, pine=0):
        """Build a broken silhouette, then illuminate facets facing the sun."""
        rr = self.rng.randint
        heights = [0] * W

        def split(x, y, end, depth):
            if end - x < 2:
                return
            mid = (x + end) // 2
            heights[mid] = (y + heights[end]) // 2 + rr(-depth, depth)
            d = max(1, int(depth * .65))
            split(x, y, mid, d)
            split(mid, heights[mid], end, d)

        for (x, y), (end, target) in zip(points, points[1:]):
            heights[x], heights[end] = y, target
            split(x, y, end, roughness)
        for x, y in enumerate(heights):
            self.box(x, y, 1, 211 - y, shade)
        for x, y in enumerate(heights):
            side = 1 if x < SUN[0] else -1
            if y >= heights[min(W - 1, max(0, x + 4 * side))]:
                continue
            size = rr(2, 12)
            dx = side * size // 2
            self.line(light, x, y, x + dx, y + size, x + dx, y + size + rr(2, 11))
            if rr(0, 4) == 0:
                self.line(light, x + dx, y + size + 16, x + dx, y + size + 20)
        if pine:
            for x, y in enumerate(heights):
                if rr(0, 3):
                    continue
                h = rr(2, pine)
                self.poly(shade, x, y - h, x + 1 + h // 5, y + 3, x - h // 5 - 1, y + 3)
        start = min(heights) + 3
        pixels = self.im.load()
        for y in range(start, 210):
            blend = min(1, (y - start) / (max(heights) + 25 - start))
            for x, top in enumerate(heights):
                if y > top:
                    pixels[x, y] = mix(pixels[x, y], haze, blend)

    def mist(self, left, top, width, tone):
        rr = self.rng.randint
        for _ in range(width // 3):
            x = left + rr(0, width)
            y = top + rr(-4, 4) - int(10 * math.sin((x - left) * math.pi / width))
            self.oval(x, y, rr(5, 44), rr(1, 5), tone)

    def shrine(self, x, base, scale, floors):
        ink, lit = '554569', 'd58473'
        y = base
        for i in range(floors):
            w = scale - i * 2
            h = w // 2
            self.box(x - w // 2, y - h, w, h + 1, ink)
            self.box(x + w // 2 - 2, y - h, 2, h, lit)
            for j in range(1 - w // 2, w // 2 - 1, 3):
                self.box(x + j, y - h + 3, 1, h - 4, 'fdc686')
            y -= h
            for side in (1, -1):
                self.poly(ink, x, y + 1, x + side * (w - 2), y, x + side * w, y - 4,
                          x + side * (w - 4), y - 2, x + side * (w // 2), y - 4,
                          x, y - h - 3)
                if side == 1:
                    self.line(lit, x, y - h - 3, x + w // 2, y - 4, x + w - 4, y - 2, x + w, y - 4)
            y -= 4
        self.line(ink, x, y, x, y - h - 7)
        self.oval(x, y - h - 5, 1, 1, lit)

    def mountains(self):
        self.ridge([(0, 69), (45, 55), (119, 111), (192, 81), (258, 117), (290, 105),
                    (345, 136), (386, 123), (460, 66), (535, 106), (599, 49)],
                   'd38379', 'ffb580', 'ffda96', 5)
        self.mist(190, 140, 259, 'ffcc97')
        self.ridge([(0, 129), (98, 88), (164, 120), (208, 136), (237, 113), (265, 143),
                    (310, 128), (341, 158), (373, 138), (404, 110), (424, 123),
                    (499, 77), (599, 123)], '94628a', 'dd837b', 'f8ae88', 6, 4)
        self.mist(44, 153, 244, 'e99180')
        self.mist(296, 159, 205, 'ffb989')
        self.ridge([(0, 69), (60, 80), (97, 121), (135, 116), (171, 132), (184, 134),
                    (205, 167), (271, 148), (326, 181), (411, 151), (476, 122),
                    (504, 130), (563, 89), (599, 97)], '554569', 'a95d71', 'dd8b83', 5, 7)
        self.shrine(165, 133, 20, 3)
        self.shrine(134, 121, 13, 1)
        self.shrine(143, 126, 11, 1)
        self.shrine(465, 131, 14, 2)
        self.mist(196, 183, 173, 'e99484')
        self.mist(344, 176, 92, 'd67f7b')
        self.ridge([(0, 90), (108, 159), (120, 147), (151, 171), (169, 172), (205, 184),
                    (256, 180), (295, 194), (388, 170), (409, 179), (499, 134), (599, 99)],
                   '25395a', '785372', '81647a', 5, 12)
        self.halo(*SUN, 121, 'ffd284', .55)
        for x, y, w in [(256, 71, 4), (264, 76, 2), (277, 68, 3), (286, 61, 2), (274, 77, 1)]:
            self.line('6d4661', x - w, y - 1, x - 1, y, x, y + 1, x + 1, y - 1, x + w, y - 2)

    def grove(self, x, y, mirror):
        rr = self.rng.randint
        for dx, dy, size in [(18, 27, 23), (78, 7, 25), (99, -11, 18), (113, 9, 14),
                             (70, -20, 19), (133, -1, 12), (52, -48, 20), (41, 11, 42)]:
            cx = x + dx * mirror
            cy = y + dy
            self.poly('272039', x, y + 20, cx - mirror * 12, cy + 12, cx, cy,
                      cx - mirror * 10, cy + 15, x, y + 33)
            palette = ['281f39', '432341', '732942', 'a43a3a', 'd85230', 'ff923c']
            for _ in range(size * 6):
                u, v = rr(-size, size), rr(-size, size)
                if u * u + v * v > size * size:
                    continue
                k = min(4, max(0, int(1.5 - v / size * 1.5 + u / size * 2)))
                px, py = cx + u * mirror, cy + v // 2
                self.oval(px, py, rr(2, 6), rr(1, 4), palette[k])
                self.box(px, py - 3, rr(1, 4), 2, palette[k + 1])
                self.box(px + mirror * 5, py - 5, 2, 1, palette[k + 1])

    def fence(self):
        for x in range(0, W, 16):
            self.box(x, 185, 3, 21, '302644')
            self.box(x + 3, 186, 1, 18, '9a5055')
        for y in (183, 201):
            self.box(0, y, W, 6, '282136')
            self.box(0, y, W, 3, '713448')
            self.box(0, y, W, 1, 'e78654')
        for x in range(12, W, 64):
            self.box(x - 4, 176, 9, 31, '231f36')
            self.box(x - 2, 177, 4, 27, '44223a')
            self.box(x + (3 if x < 300 else -3), 177, 1, 29, 'ba5750')
            self.box(x - 5, 175, 11, 4, '33243b')
            self.box(x - 5, 175, 11, 1, 'e87545')
            self.poly('3d2740', x - 5, 175, x, 170, x + 5, 175)
            self.line('ffb566', x, 170, x + (4 if x < 300 else -4), 174)
            self.box(x - 6, 202, 13, 6, '261e35')
        self.halo(350, 176, 130, 'fd9852', .35)

    def floor(self):
        rr = self.rng.randint
        self.box(0, 207, W, 131, '1e1b30')
        seams = [207, 212, 218, 225, 233, 242, 252, 263, 275, 288, 302]
        for row, (y, end) in enumerate(zip(seams, seams[1:])):
            x = -rr(14, 128)
            while x < W:
                width = rr(68, 161) + row * 4
                skew = round((x - 300) / 520 * (end - y))
                base = self.rng.choice(('673c46', '79484c', '704046', '623947', '824847'))
                self.poly(base, x + 1, y, x + skew + 1, end - 2, x + width + skew,
                          end - 2, x + width - 1, y)
                self.box(x, y, width, 1, mix(base, 'ff9452', .22))
                for _ in range((end - y) * 2):
                    self.box(x + rr(1, width - 22), rr(y + 1, end - 2), rr(2, 21), 1,
                             mix(base, self.rng.choice(('ff9b59', '1e192d')), .16))
                self.line('382237', x, y, x + skew, end - 1)
                self.box(x + 4, y + 2, 2, 1, '412537')
                x += width
        # A golden, broken reflection bisects the platform and cool shadows.
        pixels = self.im.load()
        for y in range(207, 302):
            depth = (y - 207) / 95
            spread = rr(80, 173) + depth * 57
            bright = (.58 - depth * .31) * rr(60, 115) / 100
            center = SUN[0] + rr(-28, 28)
            for x in range(W):
                edge = max(0, (abs(x - 300) - 93) / 210)
                near = mix(pixels[x, y], '231e3d', edge * .86 + depth * .1)
                shine = max(0, 1 - abs(x - center) / spread) * bright
                pixels[x, y] = mix(near, 'ffad62', shine)
        for _ in range(138):
            self.box(345 + rr(-85, 75), rr(207, 267), rr(1, 15), 1,
                     self.rng.choice(('dd7e4b', 'ec9854', 'c97852')))
        for y in (302, 306, 316, 320):
            self.box(0, y, W, 2, '482437')
            self.box(0, y, W, 1, '985148')
        for x in range(12, W, 64):
            self.box(x - 8, 304, 17, 34, '17162b')
            self.box(x - 5, 305, 11, 16, '422338')
            self.poly('986041', x - 4, 312, x, 308, x + 4, 312, x, 316)
            self.oval(x, 312, 1, 1, '2c1c34')

    def lantern(self, x, y):
        ink = '221c35'
        self.box(x - 1, 0, 2, y - 13, ink)
        self.box(x - 1, y + 15, 3, 13, ink)
        self.box(x - 1, y + 20, 3, 3, 'ff9733')
        self.poly('ad2334', x, y + 22, x - 3, y + 38, x + 2, y + 37, x + 1, y + 22)
        self.line('ff5b31', x, y + 24, x - 1, y + 38)
        self.oval(x, y, 13, 17, ink)
        self.oval(x, y, 12, 16, 'b92d37')
        self.oval(x, y, 10, 15, 'f75827')
        self.oval(x, y, 7, 14, 'ffa13d')
        self.oval(x, y, 4, 13, 'fff486')
        for dy in (-10, -5, 0, 5, 10):
            self.box(x - 11 + abs(dy) // 5, y + dy, 23 - abs(dy) // 5 * 2, 1, 'd54833')
        for dy in (-17, 14):
            self.box(x - 7, y + dy, 15, 5, ink)
            self.box(x - 6, y + dy + 1, 13, 1, 'c98340')
        self.halo(x, y, 50, 'ff6c26', .48)
        self.halo(x, y, 19, 'fff17e', .76)

    def pavilion(self):
        ink = '18182d'
        self.box(0, 0, 46, 205, ink)
        for x, width, shade in [(10, 22, '382138'), (34, 11, '712a3b'), (43, 3, 'cd4a34'),
                                (46, 1, 'ffb853'), (24, 3, '442238')]:
            self.box(x, 0, width, 198, shade)
        for y in (56, 68, 163, 173):
            self.box(0, y, 52, 7, ink)
            self.box(0, y, 51, 2, '7f4539')
            self.box(37, y, 14, 1, 'f39345')
        self.box(0, 180, 55, 24, '252036')
        self.box(42, 180, 13, 24, '513245')
        self.box(53, 180, 2, 20, 'ad5340')
        self.box(0, 197, 61, 10, ink)
        self.box(0, 197, 61, 1, 'a74534')
        # Dark, upturned eaves and a stepped bracket supporting the chime.
        self.poly(ink, 0, 0, 149, 0, 132, 15, 108, 19, 72, 20, 43, 50, 0, 50)
        for i in range(5):
            self.box(0, 19 + i * 6, 99 - i * 12, 6, ink)
            self.box(0, 19 + i * 6, 97 - i * 12, 2, '612438')
            self.box(89 - i * 12, 19 + i * 6, 8, 2, 'e97136')
        for x in range(3, 129, 11):
            self.line('3a273e', x, 0, x - 9, 11)
        self.line('753440', 0, 13, 100, 13, 127, 10, 141, 2)
        self.line('df6337', 99, 14, 127, 11, 142, 2)
        self.box(104, 17, 2, 24, ink)
        self.poly(ink, 98, 48, 101, 39, 106, 37, 110, 40, 113, 48)
        self.box(97, 47, 17, 2, ink)
        self.line('ffb556', 109, 40, 111, 46, 113, 47)
        self.box(104, 49, 2, 8, ink)
        self.oval(105, 51, 2, 2, 'b94e31')
        self.poly('a02336', 103, 55, 108, 55, 111, 67, 118, 79, 112, 78, 105, 68)
        self.line('ff6d21', 108, 55, 111, 67, 118, 79)
        self.lantern(68, 75)

    def draw(self):
        self.sky()
        self.mountains()
        self.grove(0, 147, 1)
        self.grove(W - 1, 141, -1)
        self.fence()
        self.floor()
        for _ in range(2):
            self.pavilion()
            self.im = self.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            self.pen = ImageDraw.Draw(self.im)
        for _ in range(89):
            rr = self.rng.randint
            x = rr(0, 194)
            x = x if rr(0, 1) else W - x
            y = rr(207, 301) if rr(0, 1) else rr(100, 218)
            tint = self.rng.choice(('e56030', 'd83c25', '9b2736', 'ff9136'))
            self.line(tint, x, y, x + rr(1, 5), y + rr(-2, 1))
            self.box(x + 1, y, 2, 1, tint)
        return self.im.convert('RGB')


class SparringPost(PixelArt):
    ink = '201425'

    def timber(self, x, y, w, h):
        self.box(x, y, w, h, self.ink)
        self.box(x + 2, y + 2, w - 4, h - 4, '703536')
        self.box(x + 3, y + 2, w * 2 // 3, h - 4, 'bb5c31')
        self.box(x + 3, y + 3, w // 3, h - 6, 'ee9842')
        for px in range(x + 4, x + w - 3, 4):
            self.box(px, y + self.rng.randint(2, h // 2), 1, h // 2 - 2, '91402d')
        self.box(x + 2, y + 1, w - 5, 2, 'ffbb54')
        self.box(x + 2, y + 2, 1, h - 5, 'ffe988')

    def rope(self, x, y, w):
        self.box(x, y, w, 7, self.ink)
        self.box(x + 1, y + 1, w - 2, 5, '853932')
        for px in range(x + 2, x + w - 4, 4):
            self.line('de802f', px, y + 2, px + 2, y + 5)
            self.line('ffc653', px + 1, y + 1, px + 3, y + 4)
            self.box(px, y + 1, 2, 1, 'fff4a5')

    def draw(self):
        # Weighted base, crossed post and wrapped wooden head.
        ink = self.ink
        self.poly(ink, 6, 79, 20, 75, 46, 75, 57, 79, 57, 87, 6, 87)
        self.box(8, 80, 47, 6, '653033')
        self.box(9, 80, 42, 3, 'bc5e2f')
        self.poly('fcac44', 9, 80, 20, 77, 46, 77, 54, 80)
        for x in (15, 45):
            self.box(x, 78, 5, 9, ink)
            self.box(x + 1, 80, 2, 5, '644049')
            self.box(x + 1, 79, 3, 1, 'ba9290')
        self.timber(24, 24, 17, 60)
        self.rope(22, 68, 21)
        self.timber(1, 35, 60, 15)
        self.box(4, 39, 53, 3, 'eda644')
        self.box(4, 43, 53, 2, '88382c')
        for x in (6, 51):
            self.box(x, 34, 6, 17, ink)
            self.box(x + 1, 35, 4, 13, 'b76b2d')
            self.box(x + 1, 36, 4, 4, 'ffcd63')
            self.box(x + 1, 37, 3, 1, 'fffbb0')
        self.timber(18, 2, 28, 33)
        self.rope(17, 27, 30)
        self.oval(31, 3, 13, 3, ink)
        self.oval(31, 3, 11, 2, 'ffcb61')
        self.oval(31, 3, 7, 1, 'bb6632')
        self.box(26, 3, 8, 1, 'fca841')
        self.poly(ink, 40, 12, 53, 3, 63, 4, 59, 7, 63, 11, 53, 10,
                  49, 14, 54, 17, 59, 27, 53, 25, 49, 28, 43, 16)
        self.poly('cd2135', 44, 13, 54, 5, 59, 5, 56, 7, 59, 9, 52, 8, 46, 15)
        self.poly('ac1b35', 45, 14, 53, 18, 56, 24, 53, 22, 50, 25)
        self.line('ff7841', 44, 12, 54, 5, 58, 5)
        self.box(16, 7, 32, 10, ink)
        self.box(17, 8, 29, 7, 'b01932')
        self.box(18, 9, 20, 4, 'f64029')
        self.box(19, 9, 10, 1, 'ffcb5f')
        self.box(22, 17, 16, 8, 'd17832')
        self.poly(ink, 21, 17, 26, 19, 26, 23, 23, 23)
        self.poly(ink, 30, 19, 37, 17, 33, 23, 30, 23)
        self.box(24, 20, 1, 2, 'ffda73')
        self.box(31, 20, 1, 2, 'ffda73')
        # Offset bull's-eye to read as a left-facing target.
        self.oval(32, 48, 18, 19, ink)
        self.oval(33, 48, 15, 17, '6e3531')
        for r, color in [(16, ink), (14, 'ee9237'), (13, 'ffdc84'), (11, 'a32235'),
                         (10, 'e73526'), (7, 'ffdd89'), (4, 'a72235'), (3, 'f43821')]:
            self.oval(28, 48, r - 1, r, color)
        self.line('fffabe', 15, 45, 18, 39, 23, 35, 27, 34)
        self.box(26, 46, 2, 2, 'ffac49')
        return self.im


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    Dojo(W, H).draw().save(OUT / 'DuskDojo.png')
    SparringPost(64, 88).draw().save(OUT / 'TrainingDummy.png')
