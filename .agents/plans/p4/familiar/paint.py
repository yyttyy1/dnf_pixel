"""Original Dusk Town companions. Rebuild with python paint.py (Pillow)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'Resources' / 'P4' / 'familiar'
INK = '#231d37'
CREAM = '#fff7dd'
LIGHT = '#fffefe'
GOLD = '#ffc858'
ROPE = '#b43541'
GLOW = '#fff8a9'


class Brush:
    def __init__(self):
        self.image = Image.new('RGBA', (64, 64))
        self.ink = ImageDraw.Draw(self.image)
        self.shift()

    def shift(self, x=0, y=0):
        self.x, self.y = x, y

    def coords(self, xy):
        return [(x + self.x, y + self.y) for x, y in zip(xy[::2], xy[1::2])]

    def p(self, color, *xy):
        self.ink.polygon(self.coords(xy), color)

    def l(self, color, *xy):
        self.ink.line(self.coords(xy), color)

    def r(self, color, *xy):
        self.ink.rectangle(self.coords(xy), color)

    def bell(self, x, y):
        self.shift(x, y)
        self.p(INK, -2,-2, 1,-2, 3,0, 3,3, 1,5, -1,5, -3,3, -3,0)
        self.p('#cc6337', -1,-1, 1,-1, 2,0, 2,3, 0,4, -2,3, -2,0)
        self.r(GOLD, -2,0, 1,2)
        self.r(GLOW, -1,-1, 0,1)
        self.l('#783043', -1,3, 2,3)
        self.l(INK, 1,2, 1,4)

    def glint(self, x, y, color, h=2):
        self.shift(x,y)
        self.p(color, 0,-h, 1,-1, h-1,0, 1,1, 0,h, -1,1, 1-h,0, -1,-1)
        self.l(LIGHT, 0,-1, 0,1)

    def finish(self):
        alpha = self.image.getchannel('A')
        outline = Image.new('RGBA', self.image.size, INK)
        outline.putalpha(alpha.filter(ImageFilter.MaxFilter(3)))
        self.image = Image.alpha_composite(outline, self.image)
        self.ink = ImageDraw.Draw(self.image)
        self.shift()


def ember(f, hit):
    b = Brush()
    p, l, r = b.p, b.l, b.r
    orange, red, rust, umber, fur = '#ff8033', '#e4432b', '#9e273a', '#62233c', '#ffd195'
    dx = [0,-2,-3,2,6,5,2,1][f] if hit else 0
    dy = [0,2,3,-2,-3,-1,2,1][f] if hit else [0,0,-1,-1,-1,0,1,1][f]
    spring = hit and f in (3,4,5)
    tip = [-1,-2,-1,2,4,2,0,-1][f] if hit else [0,-1,-2,-3,-2,0,1,2][f]
    # A wick in a three-pronged brush. The root follows the spine, not the tip.
    b.shift(dx,dy)
    p(rust, 25,45, 21,46, 13,44, 7,38, 5,31+tip, 9,34+tip, 8,26+tip,
      11,21+tip, 10,16+tip, 18,21+tip, 21,29+tip, 24,26+tip, 22,37, 27,42)
    p(red, 23,43, 16,42, 10,37, 7,33+tip, 11,35+tip, 9,27+tip, 12,22+tip,
      11,17+tip, 18,22+tip, 20,32+tip, 23,29+tip, 20,38)
    p(orange, 18,39, 13,36+tip, 10,28+tip, 12,22+tip, 11,17+tip,
      17,22+tip, 18,31+tip, 21,29+tip, 19,36+tip)
    p(GOLD, 10,16+tip, 17,21+tip, 18,25+tip, 16,24+tip, 17,31+tip,
      13,27+tip, 12,31+tip, 10,27+tip, 12,22+tip)
    p(GLOW, 10,16+tip, 15,20+tip, 16,23+tip, 13,21+tip, 12,25+tip, 12,21+tip)
    l(fur, 12,33+tip, 14,35+tip, 16,35+tip)
    # Far legs, warm saddle, neck ruff.
    b.shift(dx, 0)
    if spring:
        p(umber, 23,42+dy, 15,48+dy, 12,47+dy, 11,50+dy, 17,51+dy, 28,47+dy)
        p(umber, 34,41+dy, 39,51+dy, 45,51+dy, 44,49+dy, 40,48+dy, 39,42+dy)
    else:
        p(umber, 27,44+dy, 27,54, 32,54, 32,52, 30,51, 32,44+dy)
        p(umber, 36,43+dy, 38,54, 43,54, 43,52, 41,51, 40,44+dy)
    b.shift(dx,dy)
    p(rust, 20,42, 23,38, 36,36, 43,40, 40,46, 35,49, 23,48)
    p(orange, 20,42, 24,38, 37,36, 38,43, 29,46, 24,44)
    p(red, 21,46, 21,42, 25,40, 28,41, 29,46, 26,49)
    l(fur, 22,40, 24,38, 29,38)
    p(fur, 30,40, 39,37, 44,40, 42,44, 40,44, 40,47, 37,46, 36,49, 33,46)
    p(CREAM, 33,41, 43,39, 42,43, 39,43, 39,45, 36,43, 35,46)
    b.shift(dx,0)
    if spring:
        p(red, 22,43+dy, 17,48+dy, 15,51+dy, 22,51+dy, 28,46+dy)
        p(umber, 17,48+dy, 20,50+dy, 19,52+dy, 13,52+dy, 13,50+dy)
        p(orange, 34,44+dy, 38,43+dy, 42,45+dy, 48,44+dy, 48,47+dy, 39,48+dy, 35,47+dy)
        p(umber, 45,44+dy, 49,43+dy, 51,44+dy, 51,46+dy, 46,47+dy)
        l(fur, 45,44+dy, 48,43+dy, 50,43+dy)
    else:
        p(red, 21,44+dy, 20,51, 23,53, 26,51, 25,49+dy, 27,46+dy)
        p(umber, 20,50, 24,50, 26,53, 26,55, 20,55)
        p(orange, 32,44+dy, 36,45+dy, 36,52, 33,52)
        p(umber, 33,50, 36,50, 36,52, 39,53, 39,55, 33,55)
        l(rust, 34,52, 36,52, 38,54)
        l(fur, 33,47+dy, 33,49)
        l(rust, 21,51, 23,51, 25,53)
    # A braided red collar and a little foundry bell.
    b.shift(dx,dy)
    p(umber, 29,35, 42,36, 42,40, 37,42, 32,41)
    l(ROPE, 30,37, 34,40, 39,40, 42,38)
    l('#ff6252', 33,38, 36,39, 40,39)
    b.bell(40+dx + (-2 if spring else 0), 41+dy)
    # Ears fold backward a few pixels for the leap. White tip and cheek stay readable.
    b.shift(dx, dy + (1 if hit and f in (2,5) else 0))
    fold = 5 if spring else (1 if f in (1,2) else 0)
    p(umber, 39,24, 42,18, 47-fold,14, 48,24, 46,28)
    p(red, 40,24, 46-fold,16, 47,24)
    p(fur, 43,23, 46-fold,18, 46,23)
    p(rust, 30,25, 36,21, 43,21, 48,26, 49,31, 53,32, 51,36,
      45,39, 35,39, 31,37, 27,37, 29,34, 25,33, 29,30)
    p(orange, 31,25, 36,22, 43,22, 47,25, 49,31, 51,32, 46,35, 35,36, 30,32)
    p(red, 29,30, 32,24, 36,23, 37,26, 33,31, 34,34, 28,33)
    p(umber, 28,29, 24-fold,14, 33,19, 38,24, 36,26, 34,30)
    p(orange, 29,28, 25-fold,16, 33,20, 36,24, 34,26)
    p(rust, 30,28, 27-fold,19, 33,23, 34,26)
    p(fur, 30,29, 28-fold,21, 32,24, 31,25, 34,25, 32,27, 34,27)
    l(GOLD, 27-fold,17, 32,20, 35,23)
    l(GOLD, 36,22, 42,21, 46,24)
    p(fur, 27,32, 36,33, 40,35, 45,34, 49,31, 52,32, 51,36, 46,38, 36,38, 31,36, 28,36, 31,34)
    p(CREAM, 30,33, 37,34, 42,36, 46,34, 49,32, 51,33, 50,36, 44,37, 36,37)
    p(CREAM, 41,24, 44,24, 45,27, 42,26, 40,27)
    r(INK, 50,31, 53,32)
    l(INK, 52,33, 51,33)
    if f == 6 and not hit:
        l(INK, 38,31, 40,32, 43,31)
    else:
        r(INK, 39,28, 43,32)
        l(INK, 37,27, 40,27, 43,28)
        if spring: l(orange, 38,27, 42,28)
        r('#02a8ba',40,31, 42,32)
        r('#7cffff',41,32, 42,32)
        r(LIGHT,40,28 + int(spring),41,29)
    l(red, 34,31, 37,32)
    b.finish()
    if spring:
        b.shift(dx,dy)
        p(orange, 30,47, 48,47, 54,42, 51,48, 46,49)
        l(GLOW, 36,47, 49,47, 53,43)
        b.glint(15+dx,39+dy, GOLD, 3)
    b.glint(6+dx,25+tip+dy,GOLD, 3 if f in (1,2,3) else 2)
    return b.image


def mist(f, hit):
    b = Brush()
    p, l, r = b.p, b.l, b.r
    deep, mid, blue = '#273062', '#3557a7', '#459ed9'
    ice, snow, cyan = '#9de9ff', '#e8ffff', '#5cf4f1'
    dx = [0,-2,-3,2,3,1,0,0][f] if hit else 0
    dy = [0,-2,-4,-1,2,3,2,1][f] if hit else [0,2,3,2,0,-2,-3,-2][f]
    flap = [0,-10,-14,6,14,12,8,3][f] if hit else [-9,-12,-7,0,7,12,4,-3][f]
    firing = hit and f in (3,4)

    def wing(side):
        # A folded, foreshortened wing; separate feather tips hinge about the wrist.
        hinge = (23 if side < 0 else 42) + dx
        b.shift(hinge, 33+dy)

        def pose(*pts):
            return [q for x,y in zip(pts[::2],pts[1::2]) for q in
                    (side * round(x * (1 - abs(flap)/54)),
                     y + round(x*flap/18))]

        p(deep, *pose(0,-3, 10,-7, 19,-10, 18,-5, 15,-2, 18,-3, 16,1, 13,3, 14,5, 10,7, 7,10, -2,7))
        p(mid, *pose(0,-3, 10,-7, 19,-10, 17,-6, 13,-2, 16,-2, 13,2, 10,3, 13,4, 9,6, 7,8, 2,8))
        p(blue, *pose(0,-3, 11,-7, 18,-9, 16,-6, 10,-3, 7,-1, 13,-2, 10,1, 5,3, 8,4, 5,6, 0,5))
        p(ice, *pose(-1,-4, 8,-6, 19,-10, 15,-7, 5,-3, 8,-2, 4,0, 1,0))
        l(snow, *pose(8,-6, 18,-10))
        l(deep, *pose(15,-3, 10,0))
        l(cyan, *pose(11,3, 8,4))

    wing(1)
    b.shift(dx,dy)
    p(deep, 31,39, 33,45, 26,49, 20,48, 15,44, 21,42, 25,39)
    p(mid, 27,39, 29,45, 21,47, 16,44)
    l(blue, 16,44, 22,44, 27,41)
    p(deep, 23,27, 41,29, 43,37, 39,45, 31,47, 25,44, 22,38)
    p(mid, 23,31, 33,31, 38,44, 32,45, 24,40)
    p(blue, 27,34, 41,30, 42,39, 38,44, 33,44, 29,40)
    p(ice, 30,35, 42,33, 41,39, 37,43, 34,42)
    p(snow, 34,34, 42,34, 41,38, 37,41, 36,39, 35,40)
    for x, y in ((31,45), (39,44)):
        p(INK, x-2,y-1, x+2,y-1, x+3,y+1, x+2,y+3, x,y+2, x-2,y+3)
        l(GOLD, x-1,y+1, x,y, x+1,y, x+2,y+1)
    wing(-1)
    b.shift(dx,dy)
    # Two silk bands tie the bird to the same workshop as the fox and the guard.
    p('#671d4b', 26,32, 41,31, 43,34, 40,38, 31,37, 22,41, 18,40, 24,36, 27,36)
    p(ROPE, 27,33, 42,32, 42,35, 38,37, 31,36, 19,40, 24,37)
    l('#ff7556', 24,37, 30,35, 37,36, 40,35)
    b.bell(37+dx+round(flap/8),38+dy)
    b.shift(dx,dy)
    # Snow mask, gold eyes and horns shaped like a little pair of tuning forks.
    p(deep, 20,12, 30,16, 34,15, 41,16, 48,12, 46,21, 48,23, 47,29,
      49,31, 44,31, 45,33, 40,35, 34,35, 27,33, 24,33, 25,31, 20,30,
      23,27, 22,22)
    p(mid, 21,13, 31,17, 34,16, 42,17, 47,13, 45,21, 47,26, 43,31, 28,31, 24,27, 24,21)
    p(blue, 23,16, 29,18, 36,16, 41,18, 46,15, 43,20, 38,21, 36,25, 33,22, 26,21)
    p(ice, 21,13, 30,17, 33,20, 29,19, 31,22, 26,20)
    p(ice, 40,20, 47,13, 45,19, 42,21, 43,19)
    p(CREAM, 33,17, 36,14, 39,17, 36,21)
    p(GOLD, 35,17, 36,15, 38,17, 36,20)
    p(ice, 25,21, 31,21, 37,25, 41,21, 45,21, 47,27, 43,32, 37,34, 28,32, 23,29, 26,28)
    p(snow, 25,22, 30,21, 37,26, 42,21, 45,22, 46,27, 43,31, 37,33,
      35,31, 32,32, 26,30, 28,29, 26,27)
    for x, w in ((28,6),(40,4)):
        if (not hit and f==2) or (hit and f in (1,2)):
            l(deep,x,26,x+2,27,x+w,26)
        else:
            p(deep, x,24, x+2,23, x+w,24, x+w,28, x+w-2,29, x+1,29, x,28)
            r(GOLD, x+1,25, x+w-1,28)
            r(INK, x+2,25, x+w-1,27)
            r(LIGHT, x+1,24, x+2,25)
            if firing:
                l(mid, x-1,22+(2 if x==40 else 0), x+w+1,22+(2 if x==28 else 0))
    p('#a54d3f', 35,28, 37,27, 39,28, 37,31)
    l(GOLD,36,28,38,28)
    l(INK, 37,29, 37,29+int(firing))
    b.finish()
    if hit and f in (1,2,3,4,5):
        a = [0,2,4,6,5,3,0,0][f]
        b.glint([0,48,48,55,57,59,0,0][f], 28+dy, cyan, a)
        b.glint(51,19+dy, ice, 2)
        if firing:
            b.glint(53,37+dy, ice, 2)
            b.shift(54,28+dy)
            l(ice, -3,-6, -5,-3, -5,3, -3,6)
    else:
        b.glint(25+dx,50+dy,ice,2)
    return b.image


def stone(f, hit):
    b = Brush()
    p, l, r = b.p, b.l, b.r
    rock, slate, sky = '#353052', '#53577e', '#8893bd'
    ore, gem = '#1d94a4', '#4bf4ce'
    brown, clay, sand = '#793e41', '#c27145', '#fcb760'
    dx = [0,-2,-3,3,5,4,2,1][f] if hit else 0
    dy = [0,1,2,0,1,2,1,0][f] if hit else [0,0,-1,-1,-1,0,0,1][f]
    tuck = [0,2,3,5,5,4,2,0][f] if hit else 0
    tip = [1,2,3,0,-3,-2,-1,0][f] if hit else [0,1,2,1,0,-1,-2,-1][f]
    bash = hit and f in (3,4,5)
    b.shift(dx,dy)
    # Tail made of little tiles bound in copper.
    p(rock, 19,38, 12,43, 6,42+tip, 11,47+tip, 17,48, 22,44)
    l(sky, 6,42+tip, 10,43+tip, 14,42)
    l(clay, 11,43+tip, 13,46+tip)
    l(clay, 14,42, 16,46)
    p(brown, 16,38, 33,31, 44,34, 48,44, 39,50, 23,50)
    p(clay, 22,43, 45,37, 43,45, 39,48, 28,49)
    b.shift(dx,0)
    for x in (24,41):
        p(brown, x,45+dy, x+6,46+dy, x+7,53, x+1,53)
        r(clay, x+5,51, x+7,52)
    # Grounded claws brace the body for the headbutt.
    for x in (18, 34):
        bend = (-3 if x == 18 else 2) if bash else 0
        b.shift(dx + x,0)
        p(INK,-2,43+dy, 4,42+dy, 6+bend,50, 8+bend,54, 6+bend,55, -3+bend,55, -3+bend,49)
        p(rock,-2,44+dy, 4,43+dy, 5+bend,51, 6+bend,54, -2+bend,54, -2+bend,48)
        p(slate, -1,45+dy, 4,44+dy, 4+bend,48, -2+bend,50)
        l(clay,-2+bend,50, 4+bend,49)
        r(sand, 2+bend,49, 4+bend,49)
        for toe in (0,4):
            p(sand, toe+bend,54, toe+1+bend,52, toe+3+bend,54)
            l(CREAM, toe+1+bend,52, toe+2+bend,53)
    # Rust scarf and articulated copper-edged carapace.
    b.shift(dx,dy)
    p('#702143', 30,39, 44,36, 45,43, 40,47, 35,46)
    p(ROPE, 32,39, 43,38, 43,43, 37,45)
    l('#ff7249', 34,42, 38,44, 42,43)
    b.bell(dx+41,dy+46)
    b.shift(dx,dy)
    p(INK, 11,36, 16,26, 25,21, 35,22, 41,27, 41,38, 36,42, 24,45, 14,44)
    p(rock, 12,36, 16,27, 25,22, 35,23, 40,28, 39,38, 34,41, 24,44, 15,43)
    p(slate, 13,35, 17,27, 23,24, 17,34, 15,36)
    l(sky, 14,33, 17,27, 22,24)
    p(slate, 18,36, 21,27, 26,22, 31,23, 25,29, 22,37, 19,40)
    p(sky, 22,29, 25,23, 30,23, 26,26)
    l(INK, 18,39, 16,35, 20,27)
    l(INK, 25,42, 22,35, 27,26)
    l(clay, 13,40, 17,42, 23,42, 31,40)
    l(sand, 16,41, 21,41)
    p(rock, 24,37, 27,27, 32,22, 40,26, 38,39, 31,42)
    p(slate, 25,36, 28,27, 32,23, 38,26, 35,35, 30,39)
    l(sky, 26,33, 28,27, 33,24)
    # Exposed turquoise crystals; top facet flashes as the shield deploys.
    for x, y, h in ((15,30,7), (23,26,11), (31,25,7)):
        h += 2 if bash else (1 if f == 3 else 0)
        p(INK,x-3,y, x-4,y-h+2, x+1,y-h-2, x+4,y-h+3, x+3,y+1, x,y+3)
        p(ore,x-2,y, x-3,y-h+2, x+1,y-h, x+3,y-h+3, x+2,y+1, x,y+2)
        p(gem, x-3,y-h+2, x+1,y-h, x+2,y-h+3, x-1,y-h+4, x-1,y-1)
        l(GLOW if bash else CREAM, x-3,y-h+2, x+1,y-h)
        l('#20697f', x+2,y-h+4, x+1,y)
    p(INK, 27,34, 31,29, 35,33, 32,39)
    p(clay,28,34,31,30,34,33,32,38)
    p(GOLD, 28,34,31,30,33,33,31,35)
    r(ore,30,33,32,35)
    r(gem if not bash else LIGHT,30,33,31,34)
    # A snout at the end of a low wedge, with one black bead of a nose.
    b.shift(dx - tuck//2,dy+tuck)
    p(INK, 35,33, 40,29, 49,30, 51,36, 57,40, 54,43, 46,45, 40,44, 36,41)
    p(clay,36,34,48,31,50,37,56,40,53,43,46,44,40,43,37,40)
    p(sand, 39,36, 48,34, 50,38, 55,40, 52,42, 45,43, 39,40)
    p(CREAM,44,41,48,39,55,40,52,42,46,43)
    r(INK,54,39,56,41)
    l(sky,54,39,55,39)
    if f == 1 and not hit:
        l(INK,42,37,45,38,47,37)
    else:
        r(INK,43,34,47,38)
        r(CREAM,44,35,45,36)
        l(ore,45,38,46,38)
    # The helmet slides forward to form a fighting visor, while the muzzle retracts.
    b.shift(dx,dy+round(tuck*.75))
    p(INK, 31,32, 34,24, 40,21, 48,23, 52,31, 54,32, 52,34, 41,34, 38,39, 32,37)
    p(rock,32,31,35,25,41,22,48,24,51,31,53,32,51,33,40,33,37,38,33,36)
    p(slate,34,29,36,25,41,22,47,24,50,30,40,31,36,34,33,32)
    p(sky,36,26,40,23,47,24,42,25,39,29,37,29)
    l(clay, 38,37, 40,32, 52,32)
    l(GOLD, 39,34, 41,31, 50,31)
    l(CREAM,42,31,46,31)
    p(brown,36,34,34,25,31,22,36,23,39,27,39,32)
    p(sand,35,28,33,23,36,24,38,27,38,30)
    l(CREAM,33,23,36,24,38,27)
    p(INK,44,27,51,24,55,20,54,28,50,32,46,31)
    p(clay,45,27,51,25,54,22,53,28,50,31,47,30)
    p(GOLD,45,27,51,25,54,22,52,27,48,29)
    l(GLOW,46,27,51,25,54,22)
    b.finish()
    if bash:
        b.shift(dx,dy)
        l(gem, 54,22, 57,31, 57,43, 54,50)
        l(LIGHT, 56,30, 56,42)
        b.glint(18+dx,22+dy,gem,3)
    return b.image


def export():
    OUT.mkdir(parents=True, exist_ok=True)
    board = Image.new('RGB',(512,384),'#2c3c56')
    anim = [Image.new('RGB',(192,64),'#283752') for _ in range(16)]
    for row, draw in enumerate((ember,mist,stone)):
        atlas = Image.new('RGBA',(512,128))
        for n in range(16):
            strike, i = divmod(n,8)
            frame = draw(i,strike)
            left,top,right,bottom = frame.getbbox()
            assert 0 < left < right < 64 and 0 < top < bottom < 64, (draw.__name__,n,frame.getbbox())
            assert set(frame.getchannel('A').tobytes()) == {0,255}
            if draw != mist and not (strike and draw == ember and 3<=i<=5):
                assert bottom == 57, (draw.__name__, n, bottom)
            atlas.paste(frame,(64*i,64*strike))
            anim[n].paste(frame,(64*row,0),frame)
        path = OUT / (draw.__name__+'.png')
        atlas.save(path)
        with Image.open(path) as tex:
            assert tex.mode == 'RGBA' and tex.size == (512,128)
            for n in range(16):
                x,y = (n%8)*64, (n//8)*64
                assert tex.crop((x,y,x+64,y+64)).tobytes() == draw(n%8,n//8).tobytes()
        board.paste(atlas,(0,128*row),atlas)
        print(path.name, '16 frames validated')
    board.resize((1536,1152),0).save(ROOT/'preview.png')
    anim = [im.resize((768,256),0) for im in anim]
    anim[0].save(ROOT/'preview.gif',save_all=True,append_images=anim[1:],duration=[120,130]*4 + [60,60,70,60]*2,loop=0)


if __name__ == '__main__':
    export()
