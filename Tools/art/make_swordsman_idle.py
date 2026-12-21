#!/usr/bin/env python3
"""生成剑魂（swordsman）待机像素帧 swordsman_idle_0..3.png（64x64 RGBA）。

用法：python Tools/art/make_swordsman_idle.py
纯标准库实现（zlib 手写 PNG），无第三方依赖。

风格参照：
- DNF「像素勇士传说」Q 版小人：约 2 头身、大块面、粗描边、迷你身材；
- DNF 迷你二觉宠物「迷你剑神」：银白长发、黑金长大衣、蓝色腰带、深红羽翼、红瞳。
"""
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "Assets", "Art", "Characters", "Swordsman", "Idle")

W, H = 64, 64

PAL = {
    "o": (0x24, 0x1B, 0x2E, 255),  # 描边（深紫黑，偏暖）
    # 银白长发
    "H": (0xF2, 0xF0, 0xFC, 255),
    "h": (0xDA, 0xD5, 0xF0, 255),
    "s": (0xB6, 0xAF, 0xD9, 255),
    "S": (0x8B, 0x83, 0xB5, 255),
    "q": (0x66, 0x5D, 0x8E, 255),
    # 皮肤
    "K": (0xFF, 0xE3, 0xCB, 255),
    "k": (0xF1, 0xB6, 0x96, 255),
    "d": (0xCE, 0x8C, 0x70, 255),
    # 红瞳
    "E": (0x24, 0x16, 0x2A, 255),
    "F": (0xFF, 0x5A, 0x70, 255),
    "f": (0xC9, 0x27, 0x45, 255),
    "e": (0x7C, 0x18, 0x2F, 255),
    "W": (0xFF, 0xFF, 0xFF, 255),
    # 嘴
    "M": (0xB0, 0x5F, 0x55, 255),
    # 黑金大衣
    "C": (0x2E, 0x2C, 0x44, 255),
    "c": (0x1C, 0x1A, 0x2C, 255),
    "L": (0x4A, 0x48, 0x6E, 255),
    "m": (0x63, 0x60, 0x8C, 255),
    "G": (0xF2, 0xBC, 0x54, 255),
    "g": (0xB4, 0x79, 0x30, 255),
    "Y": (0xFF, 0xDE, 0x96, 255),
    # 蓝色腰带
    "A": (0x3F, 0x93, 0xE2, 255),
    "a": (0x2A, 0x66, 0xB6, 255),
    "n": (0x74, 0xC8, 0xFF, 255),
    # 裤子 / 靴子
    "P": (0x2A, 0x26, 0x3A, 255),
    "p": (0x17, 0x14, 0x1F, 255),
    "Z": (0x45, 0x3A, 0x52, 255),
    # 深红羽翼
    "V": (0x8A, 0x1A, 0x36, 255),
    "v": (0x52, 0x10, 0x26, 255),
    "X": (0xC2, 0x2F, 0x4E, 255),
    # 光剑
    "z": (0x53, 0x5C, 0x82, 255),
    "R": (0xF4, 0xFE, 0xFF, 255),
    "r": (0x96, 0xEA, 0xFF, 255),
    "D": (0x3F, 0xB2, 0xFF, 255),
    "d2": (0x2A, 0x7A, 0xE0, 255),
}


class Layer:
    def __init__(self):
        self.d = {}

    def row(self, y, x0, x1, ch):
        for x in range(x0, x1 + 1):
            self.d[(x, y)] = ch

    def rows(self, spec):
        for y, x0, x1, ch in spec:
            self.row(y, x0, x1, ch)

    def col(self, x, y0, y1, ch):
        for y in range(y0, y1 + 1):
            self.d[(x, y)] = ch

    def put(self, x, y, ch):
        self.d[(x, y)] = ch

    def spans(self, spec_list, ch):
        for y, x0, x1 in spec_list:
            self.row(y, x0, x1, ch)

    def outlined(self, ch="o"):
        out = dict(self.d)
        for (x, y) in self.d:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p = (x + dx, y + dy)
                if p not in self.d:
                    out[p] = ch
        return out

    def stamp(self, canvas, dy=0, dx=0, outline=False):
        d = self.outlined() if outline else self.d
        for (x, y), ch in d.items():
            x2, y2 = x + dx, y + dy
            if 0 <= x2 < W and 0 <= y2 < H:
                canvas[y2][x2] = PAL[ch] if isinstance(ch, str) else ch

    def merge(self, other, outline=False):
        d = other.outlined() if outline else other.d
        for p, ch in d.items():
            self.d[p] = ch


def blank():
    return [[None] * W for _ in range(H)]


# ============================================================ 腿 + 靴（不随呼吸动）
def make_legs():
    l = Layer()
    # 左腿
    l.rows([
        (46, 27, 32, "P"), (47, 27, 32, "P"), (48, 27, 32, "P"), (49, 27, 32, "P"),
        (50, 26, 32, "L"), (51, 26, 32, "P"), (52, 26, 32, "p"),
        (53, 25, 32, "p"), (54, 25, 32, "p"), (55, 25, 32, "p"),
        (56, 25, 32, "p"), (57, 25, 32, "p"),
    ])
    # 右腿
    l.rows([
        (46, 35, 40, "P"), (47, 35, 40, "P"), (48, 35, 40, "P"), (49, 35, 40, "P"),
        (50, 35, 41, "L"), (51, 35, 41, "P"), (52, 35, 41, "p"),
        (53, 35, 42, "p"), (54, 35, 42, "p"), (55, 35, 42, "p"),
        (56, 35, 42, "p"), (57, 35, 42, "p"),
    ])
    # 靴口金边 + 靴面高光
    l.rows([
        (50, 26, 32, "G"), (50, 27, 31, "Y"),
        (50, 35, 41, "G"), (50, 36, 40, "Y"),
        (52, 27, 28, "Z"), (53, 27, 28, "Z"), (54, 27, 29, "Z"), (55, 27, 28, "Z"),
        (52, 37, 38, "Z"), (53, 37, 38, "Z"), (54, 37, 39, "Z"), (55, 37, 38, "Z"),
    ])
    return l


# ============================================================ 大衣 + 双臂 + 蓝腰带
def make_body():
    l = Layer()
    # 大衣后摆
    l.rows([
        (44, 21, 25, "c"), (45, 20, 25, "c"), (46, 20, 24, "c"), (47, 20, 24, "c"),
        (48, 21, 23, "c"), (49, 22, 23, "c"),
        (44, 41, 43, "c"), (45, 41, 44, "c"), (46, 42, 44, "c"), (47, 42, 44, "c"), (48, 43, 44, "c"),
    ])
    # 大衣躯干
    l.spans([
        (32, 27, 38), (33, 25, 41), (34, 24, 41), (35, 24, 41), (36, 24, 41),
        (37, 24, 41), (38, 24, 41), (39, 25, 41), (40, 25, 41), (41, 25, 41),
        (42, 25, 41), (43, 24, 42), (44, 24, 42), (45, 23, 43), (46, 23, 43),
    ], "C")
    # 大衣明暗
    l.rows([
        (34, 24, 25, "L"), (35, 24, 25, "L"), (36, 24, 25, "L"), (37, 24, 25, "L"),
        (38, 25, 26, "L"), (39, 25, 26, "L"), (40, 25, 26, "L"), (41, 25, 26, "L"),
        (43, 24, 25, "L"), (44, 24, 25, "L"), (45, 23, 24, "L"),
        (34, 25, 26, "m"),
        (33, 39, 41, "c"), (34, 39, 41, "c"), (35, 39, 41, "c"), (36, 39, 41, "c"),
        (37, 39, 41, "c"), (38, 39, 41, "c"), (39, 39, 41, "c"), (40, 39, 41, "c"),
        (43, 39, 42, "c"), (44, 38, 42, "c"), (45, 38, 43, "c"), (46, 36, 43, "c"),
        (43, 29, 29, "c"), (44, 28, 28, "c"), (45, 27, 27, "c"),
        (44, 37, 37, "c"), (45, 36, 36, "c"),
    ])
    # 立领（黑底金边）
    l.rows([(31, 29, 36, "c"), (32, 26, 39, "c"), (33, 26, 40, "c")])
    l.rows([(32, 28, 29, "G"), (32, 36, 37, "G"), (33, 26, 27, "G"), (33, 39, 40, "G"),
            (32, 30, 35, "c")])
    l.put(33, 27, "Y"); l.put(33, 38, "Y")

    # 金色前襟线 + 下摆金边
    l.col(35, 34, 45, "G")
    l.rows([(45, 35, 35, "g"), (44, 35, 35, "g"), (43, 35, 35, "g")])
    l.rows([(46, 23, 43, "G"), (46, 24, 42, "g"), (46, 30, 36, "G")])
    l.put(23, 46, "g"); l.put(43, 46, "g")
    l.rows([(46, 25, 28, "Y"), (46, 39, 41, "Y")])

    # 蓝色腰带
    l.rows([(41, 25, 41, "A"), (42, 25, 41, "a")])
    l.rows([(41, 26, 31, "n"), (41, 39, 41, "a"), (42, 25, 27, "a")])
    l.put(32, 41, "Y"); l.put(36, 41, "g"); l.put(32, 42, "g"); l.put(36, 42, "g")
    # 腰带尾
    l.rows([
        (43, 32, 36, "A"), (44, 31, 35, "A"), (45, 31, 35, "a"),
        (46, 32, 36, "A"), (47, 32, 35, "a"), (48, 33, 35, "a"),
    ])
    l.rows([(43, 34, 35, "n"), (44, 32, 33, "n"), (46, 33, 34, "n"),
            (45, 34, 35, "A"), (47, 34, 35, "A"), (48, 34, 34, "a")])

    # ---- 左臂（画面左，自然下垂）
    l.rows([
        (33, 22, 25, "C"), (34, 21, 25, "C"), (35, 21, 25, "C"), (36, 20, 25, "C"),
        (37, 20, 25, "C"), (38, 20, 24, "C"),
    ])
    l.rows([
        (34, 21, 22, "L"), (35, 21, 22, "L"), (36, 20, 21, "L"), (37, 20, 21, "L"),
        (38, 22, 24, "c"), (36, 23, 25, "c"), (37, 23, 25, "c"),
    ])
    l.rows([(39, 20, 24, "G"), (40, 20, 24, "G"), (39, 21, 23, "Y"), (40, 21, 23, "g")])
    l.rows([(41, 21, 23, "K"), (42, 21, 23, "k"), (41, 22, 23, "k")])

    # ---- 右臂（画面右，伸向剑柄）
    l.rows([
        (33, 38, 41, "C"), (34, 39, 42, "C"), (35, 39, 43, "C"), (36, 40, 44, "C"),
        (37, 41, 45, "C"),
    ])
    l.rows([
        (34, 39, 40, "L"), (35, 39, 40, "L"), (36, 40, 41, "L"),
        (35, 42, 43, "c"), (36, 42, 44, "c"), (37, 43, 45, "c"),
    ])
    l.rows([(38, 42, 45, "G"), (38, 43, 44, "Y"), (39, 42, 45, "G"), (39, 44, 45, "g")])
    return l


# ============================================================ 头发（后层大块）
def make_hair_back():
    l = Layer()
    SP = [
        (5, 31, 33), (6, 30, 34), (7, 27, 36), (8, 24, 38), (9, 22, 40),
        (10, 21, 42), (11, 20, 44), (12, 19, 45), (13, 18, 46), (14, 18, 46), (15, 17, 47),
        (16, 17, 47), (17, 17, 47), (18, 17, 47), (19, 16, 47), (20, 16, 47),
        (21, 16, 47), (22, 16, 46), (23, 16, 46), (24, 16, 46), (25, 16, 46),
        (26, 16, 45), (27, 16, 45), (28, 16, 45), (29, 16, 44), (30, 16, 43),
        (31, 16, 42), (32, 16, 42), (33, 16, 41), (34, 16, 40), (35, 16, 39),
        (36, 16, 38), (37, 16, 37), (38, 16, 36), (39, 16, 35), (40, 16, 34),
        (41, 16, 33), (42, 16, 32), (43, 16, 31), (44, 16, 30), (45, 16, 29),
        (46, 17, 28), (47, 18, 27), (48, 20, 26), (49, 22, 25),
    ]
    l.spans(SP, "H")
    # 两侧翘起的发梢（连在发块上，让轮廓不那么圆）
    l.rows([(15, 16, 16, "H"), (16, 14, 16, "H"), (17, 14, 15, "H"),
            (16, 47, 48, "H"), (17, 48, 49, "H"), (18, 48, 49, "H")])
    right_of = {y: x1 for y, x0, x1 in SP}
    left_of = {y: x0 for y, x0, x1 in SP}
    # 右侧发丝压暗（光从左上来）
    for y in range(9, 34):
        x1 = right_of[y]
        if y <= 13:
            for x in range(x1 - 1, x1 + 1):
                l.put(x, y, "h")
        elif y <= 20:
            for x in range(x1 - 2, x1 + 1):
                l.put(x, y, "h")
            l.put(x1, y, "s")
        elif y <= 26:
            for x in range(x1 - 3, x1 + 1):
                l.put(x, y, "h")
            l.put(x1, y, "s"); l.put(x1 - 1, y, "s")
        else:
            for x in range(x1 - 3, x1 + 1):
                l.put(x, y, "s")
            l.put(x1, y, "S")
    # 左侧长发下半渐深
    for y in range(20, 50):
        x0 = left_of[y]
        if y < 28:
            for x in range(x0, x0 + 3):
                l.put(x, y, "h")
        elif y < 36:
            for x in range(x0, x0 + 4):
                l.put(x, y, "s")
            for x in range(x0, x0 + 2):
                l.put(x, y, "S")
        elif y < 44:
            for x in range(x0, x0 + 5):
                l.put(x, y, "S")
            for x in range(x0, x0 + 2):
                l.put(x, y, "q")
        else:
            for x in range(x0, x0 + 5):
                l.put(x, y, "q")
            l.put(x0, y, "S")
    # 右半冠部大块阴影（光从左上）与顶部高光
    l.rows([
        (9, 35, 39, "h"), (10, 36, 41, "h"), (11, 35, 43, "h"), (12, 34, 45, "h"),
        (13, 33, 46, "h"), (14, 32, 46, "h"), (15, 31, 47, "h"), (16, 30, 47, "h"),
        (17, 29, 47, "h"), (18, 30, 47, "h"), (19, 31, 47, "h"), (20, 32, 47, "h"),
        # 白色高光发丝（打破阴影）
        (11, 38, 39, "H"), (12, 37, 38, "H"), (14, 36, 37, "H"), (15, 35, 36, "H"),
        (17, 34, 35, "H"), (19, 34, 35, "H"),
        # 左侧边缘浅阴影
        (15, 17, 19, "h"), (17, 17, 20, "h"), (19, 16, 20, "h"), (21, 16, 21, "h"),
        (8, 31, 34, "h"), (9, 28, 30, "h"), (10, 25, 27, "h"), (11, 23, 25, "h"),
        (12, 22, 24, "h"), (13, 21, 23, "h"),
        (15, 22, 24, "H"), (17, 21, 23, "h"), (19, 20, 22, "h"),
        (14, 27, 27, "s"), (18, 26, 26, "s"), (22, 25, 25, "S"), (26, 24, 24, "S"),
        (30, 23, 23, "S"), (34, 22, 22, "q"), (38, 21, 21, "q"), (42, 20, 20, "q"),
        (45, 19, 19, "q"),
        (12, 31, 31, "s"), (16, 30, 30, "s"), (20, 29, 29, "S"), (25, 30, 30, "S"),
        (30, 30, 30, "S"), (35, 29, 29, "q"), (40, 28, 28, "q"),
    ])
    return l


# ============================================================ 深红羽翼（左后）
def make_wing():
    l = Layer()
    spans = [
        (20, 15, 17),
        (21, 13, 19), (22, 12, 21), (23, 11, 22), (24, 10, 23),
        (25, 9, 24), (26, 10, 24), (27, 11, 25), (28, 10, 25),
        (29, 9, 26), (30, 10, 26), (31, 12, 26), (32, 14, 27),
        (33, 15, 27), (34, 13, 27), (35, 12, 27), (36, 11, 27),
        (37, 10, 27), (38, 11, 27), (39, 12, 27), (40, 14, 27),
        (41, 16, 27), (42, 18, 27), (43, 20, 26),
    ]
    l.spans(spans, "V")
    base = dict(l.d)
    for (x, y) in base:
        # 左上受光、右下压暗（自动描边色）
        if (x, y - 1) not in base or (x - 1, y) not in base:
            l.d[(x, y)] = "X"
        elif (x, y + 1) not in base or (x + 1, y) not in base:
            l.d[(x, y)] = "v"
    # 羽片中缝暗线
    l.rows([(26, 16, 22, "v"), (31, 16, 23, "v"), (36, 15, 24, "v"), (40, 18, 24, "v")])
    return l


# ============================================================ 脸
def make_face():
    l = Layer()
    spans = [
        (15, 31, 39), (16, 29, 41), (17, 28, 42), (18, 27, 43), (19, 27, 43),
        (20, 26, 43), (21, 26, 43), (22, 26, 43), (23, 26, 43), (24, 26, 43),
        (25, 26, 43), (26, 26, 43), (27, 27, 42), (28, 28, 41), (29, 29, 40),
        (30, 31, 38), (31, 32, 37),
    ]
    l.spans(spans, "K")
    # 脸颊与下颌暗部
    l.rows([
        (27, 41, 42, "k"), (28, 40, 41, "k"), (29, 39, 40, "k"), (30, 37, 38, "k"),
        (29, 30, 31, "k"), (30, 31, 33, "k"), (31, 33, 36, "k"),
        (27, 28, 28, "k"), (28, 28, 29, "k"),
    ])
    # 刘海投影
    l.rows([(17, 29, 41, "k"), (18, 28, 33, "k"), (19, 28, 30, "k"), (18, 37, 41, "k")])
    return l


# ============================================================ 刘海 + 两侧长鬓发
def make_bangs():
    l = Layer()
    bottom = {
        19: 34, 20: 36, 21: 37, 22: 38, 23: 37, 24: 35, 25: 31, 26: 29, 27: 24, 28: 21,
        29: 17, 30: 16, 31: 16, 32: 17, 33: 18, 34: 23, 35: 24, 36: 20,
        37: 17, 38: 16, 39: 16, 40: 17, 41: 17, 42: 19, 43: 22, 44: 27,
        45: 31, 46: 29,
    }
    for x, b in bottom.items():
        for y in range(13, b + 1):
            l.put(x, y, "H")
        l.put(x, b, "o")
    l.rows([
        # 中分线
        (13, 33, 33, "s"), (14, 33, 33, "s"), (15, 33, 34, "s"), (16, 33, 34, "s"),
        (17, 34, 34, "s"), (18, 34, 34, "s"), (19, 34, 34, "s"), (20, 34, 34, "s"),
        (21, 34, 34, "s"),
        # 左刘海高光带
        (14, 25, 27, "h"), (15, 24, 26, "h"), (16, 23, 25, "h"), (17, 22, 24, "h"),
        (18, 21, 23, "h"), (19, 21, 22, "h"), (20, 21, 22, "h"),
        (22, 23, 24, "h"), (24, 25, 25, "h"),
        # 右刘海高光
        (14, 37, 39, "h"), (15, 37, 40, "h"), (16, 37, 40, "h"), (17, 37, 39, "h"),
        (20, 37, 38, "h"), (22, 38, 39, "h"), (25, 40, 41, "h"), (27, 41, 42, "h"),
        # 两侧长发阴影
        (29, 20, 21, "h"), (31, 20, 22, "h"), (33, 20, 23, "s"), (35, 20, 24, "s"),
        (37, 20, 23, "S"), (39, 20, 22, "S"),
        (27, 43, 44, "h"), (29, 44, 45, "h"), (30, 44, 45, "s"),
        (30, 19, 20, "s"), (32, 19, 21, "S"), (34, 19, 21, "S"), (36, 19, 20, "S"),
        (38, 19, 19, "q"),
    ])
    return l


def draw_eyes(l):
    eye = [
        ".ooo.",
        "oEEEo",
        "eWWFe",
        "eFFfe",
        "efffe",
        ".eee.",
    ]
    for x0 in (29, 38):
        for r, rowstr in enumerate(eye):
            for c, ch in enumerate(rowstr):
                if ch != ".":
                    l.put(x0 + c, 20 + r, ch)
        l.put(x0 + 2, 22, "W")
        l.put(x0 + 3, 22, "F")
        l.put(x0 + 1, 23, "F")
        l.put(x0 + 2, 23, "f")
        l.put(x0 + 1, 24, "f")
    # 小嘴（略偏右的抿嘴短线，配合 3/4 朝向）
    l.put(36, 28, "M"); l.put(37, 28, "M")
    l.put(36, 29, "k"); l.put(37, 29, "k")
    l.put(35, 27, "k"); l.put(38, 27, "k")


# ============================================================ 光剑
def make_sword(bright=True):
    l = Layer()
    l.rows([(39, 44, 45, "z"), (40, 44, 45, "z"), (41, 45, 46, "z"), (42, 45, 46, "z")])
    n = 14
    pts = []
    for i in range(n):
        t = i / (n - 1)
        pts.append((round(48 + 11 * t), round(43 + 12 * t)))
    core = (0xF4, 0xFE, 0xFF, 255)
    for i, (x, y) in enumerate(pts):
        l.d[(x, y)] = core if bright else "r"
        l.d[(x + 1, y)] = "r" if bright else "D"
        l.d[(x, y + 1)] = "r" if bright else "D"
        l.d[(x - 1, y + 1)] = "D" if bright else "d2"
        l.d[(x, y + 2)] = "D"
        l.d[(x + 1, y + 1)] = "D" if bright else "d2"
    l.put(60, 56, "o"); l.put(60, 57, "o"); l.put(61, 57, "o"); l.put(59, 57, "o")
    for x, y in [(45, 42), (46, 42), (47, 43), (48, 43), (49, 44), (44, 43), (45, 44)]:
        l.put(x, y, "G")
    l.put(46, 43, "g"); l.put(47, 44, "g"); l.put(48, 45, "g"); l.put(45, 43, "Y")
    return l


def make_hand():
    l = Layer()
    l.rows([
        (41, 45, 46, "K"),
        (42, 44, 47, "K"),
        (43, 44, 47, "K"),
        (44, 45, 46, "k"),
    ])
    l.rows([(42, 45, 46, "K"), (43, 45, 46, "K")])
    l.put(44, 43, "k"); l.put(47, 44, "k")
    return l


def render_frame(idx):
    canvas = blank()
    bob = [0, 1, 1, 0][idx]
    bright = [False, True, True, False][idx]

    # 1) 后发最底
    make_hair_back().stamp(canvas, dy=bob, outline=True)
    # 2) 深红羽翼（压在左后发上，身体在后）
    make_wing().stamp(canvas, dy=bob, outline=True)
    # 3) 腿、大衣、剑
    make_legs().stamp(canvas, outline=True)
    make_body().stamp(canvas, dy=bob, outline=True)
    make_sword(bright=bright).stamp(canvas, dy=bob, outline=True)

    # 4) 头部前层：脸 + 刘海 + 五官
    head = Layer()
    face = make_face()
    fd = face.d
    for (x, y) in fd:
        if (x, y + 1) not in fd:
            head.d[(x, y + 1)] = "o"
        if (x - 1, y) not in fd and x <= 31:
            head.d[(x - 1, y)] = "o"
        if (x + 1, y) not in fd and x >= 38:
            head.d[(x + 1, y)] = "o"
    for (x, y), ch in fd.items():
        head.d[(x, y)] = ch
    hb_keys = ("H", "h", "s", "S", "q")
    for (x, y), ch in make_bangs().d.items():
        cur = head.d.get((x, y))
        if ch != "o" and cur in hb_keys:
            # 后发已有像素与明暗：保留后发层次，不用纯白覆盖
            continue
        head.d[(x, y)] = ch
    draw_eyes(head)
    head.stamp(canvas, dy=bob, outline=False)
    # 5) 握剑的手
    make_hand().stamp(canvas, dy=bob, outline=True)
    return canvas


def write_png(path, pixels):
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for px in row:
            if px is None:
                raw.extend((0, 0, 0, 0))
            else:
                raw.extend(px)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def write_zoom(path, pixels, scale=8, bg=(26, 28, 38, 255)):
    zw, zh = W * scale, H * scale
    rows = []
    for y in range(zh):
        row = []
        sy = y // scale
        for x in range(zw):
            px = pixels[sy][x // scale]
            row.append(px if px is not None else bg)
        rows.append(row)
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for px in row:
            raw.extend(px)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", zw, zh, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    frames = [render_frame(i) for i in range(4)]
    for i, fr in enumerate(frames):
        write_png(os.path.join(OUT_DIR, f"swordsman_idle_{i}.png"), fr)
    tmp = os.path.join(ROOT, ".agents", "tmp")
    os.makedirs(tmp, exist_ok=True)
    for i, fr in enumerate(frames):
        write_zoom(os.path.join(tmp, f"preview_idle_{i}.png"), fr, 8)
    print("written", OUT_DIR)
