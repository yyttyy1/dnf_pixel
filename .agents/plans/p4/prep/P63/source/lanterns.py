"""Original P63 lantern artwork, world coordinates from the top left. No imported pixels."""
import math
from PIL import Image, ImageColor
from plates import LEAF, KITE, ACORN, DIAMOND, KNOT, TASSEL, RIBBON

SIZE = 1536, 864
THEMES = ('copper_leaf', 'paper_kite')
# 钉位、绳垂、偏移、辅灯数量。小段绳不设辅灯，不按镜头缩放。
SWAGS = [
    ('gate_west', 446, 678, 562, 681, 8, -4, 2),
    ('gate_east', 836, 666, 911, 691, 4, 3, 2),
    ('grove_west', 372, 287, 516, 281, 10, -3, 4),
    ('grove_east', 997, 300, 1100, 304, 10, 4, 2),
    ('notice', 586, 247, 670, 249, 6, 0, 2),
    ('plaza', 854, 244, 944, 246, 3, -4, 2),
    ('riverside', 175, 345, 224, 349, 6, 3, 0),
    ('clock_east', 1368, 375, 1477, 372, 8, -4, 2),
    ('north_hall', 444, 104, 525, 111, 7, 5, 2),
    ('storehouse', 1029, 121, 1099, 121, 5, -2, 2),
    ('market', 1279, 597, 1341, 590, 6, -1, 2),
    ('mill', 1004, 655, 1075, 656, 5, -1, 2),
]

RAMPS = {
    '#': '2c1928 381e31 452132 562738 672e38',
    'b': '57223a 782e37 a54932 d67436 fbac51',
    'o': 'a43c24 da6a1f f59c2e ffc34a ffea89',
    'r': '871e37 b52b3d d94242 fb6549 ff9770',
    't': '1b2853 174064 165d78 118f93 2bc5ad',
    's': 'eb7027 ff9a28 ffb933 ffd755 fff196',
    'v': '11889c 13b5bb 51dbd1 88f5dc c8ffeb',
    'x': 'ffb849 ffd456 ffe783 fffab0 ffffe3',
    'X': 'ffdc73 ffe680 fff18f fffbbd ffffed',
}


def paint(theme):
    kite = theme == THEMES[1]
    palette = dict(RAMPS)
    if kite:
        palette.update({'#': '1e1b39 27234c 332754 453367 574074',
                        'b': '522147 893056 b8435f e9676b ffa47e',
                        'r': '932248 bf2d52 ee4671 ff7692 ffa892',
                        'x': '5cc6d3 aaffdd c9fff3 e3fff2 fffff4'})
    palette = {k: [ImageColor.getrgb('#'+s) for s in v.split()] for k,v in palette.items()}
    ink = Image.new('RGBA', SIZE)
    spill = Image.new('RGBA', SIZE)
    meta = []

    def place(plate, cx, top, symmetric=True, turn=0):
        rows = plate.strip().splitlines()
        w = len(rows[0])
        assert all(len(row) == w for row in rows)
        full = [row + row[-2::-1] for row in rows] if symmetric else rows
        left = cx - (w - 1 if symmetric else (2 if plate == RIBBON else 3))
        for y, row in enumerate(full):
            for x, material in enumerate(row):
                if material == '.': continue
                sx = x - (cx - left)
                # Left key: fold ridges catch a second highlight. Paper brightens at its wick.
                level = 2 + (sx < 0) - (sx > 0) + (y < 3) - (y >= len(rows)-3)
                if material in 'svxX':
                    level = 4 - int(2.7*math.hypot(sx / w, y / len(rows) - .43))
                    level += (material in 'xX')
                elif material in 'bo':
                    level += (row[x-1] == '#') + ((x + 2*y + turn) % 11 < 2)
                elif material == 't':
                    level += (y % 5 == 0)
                ink.putpixel((left+x,top+y),palette[material][min(4,max(0,level))] + (255,))

    def light(cx, cy, r):
        color = (82,255,234) if kite else (255,174,54)
        for x in range(-r,r+1):
            for y in range(-r,r+1):
                falloff = 1 - (x*x + y*y)/(r*r)
                a = round(10*max(0,falloff)**2)*4
                if a: spill.putpixel((cx+x,cy+y),color+(a,))

    def strand(x, y, height):
        for j in range(1,height):
            ink.putpixel((x,y+j),palette['o'][2] + (255,))
            ink.putpixel((x+1,y+j),palette['#'][0] + (255,))

    for n, (key, x1,y1,x2,y2,sag,offset,count) in enumerate(SWAGS):
        def cord(x):
            u = (x-x1)/(x2-x1)
            return round(y1*(1-u)+y2*u+4*sag*u*(1-u))
        for x in range(x1,x2+1):
            y = cord(x)
            for dy,mat,z in ((-1,'#',1),(0,'o' if (x+n)%7<4 else 'b',3),(1,'#',0)):
                ink.putpixel((x,y+dy),palette[mat][z]+(255,))
        for x,y in ((x1,y1),(x2,y2)):
            place(KNOT,x,y-5)
        cx = (x1+x2)//2+offset
        top = cord(cx)+2
        place(KITE if kite else LEAF, cx,top,turn=n)
        place(RIBBON if kite else TASSEL, cx,top+24,False,n)
        light(cx,top+11,21)
        side = []
        for j in range(count):
            p = (.18,.82)[j] if count==2 else (.105,.283,.717,.895)[j]
            x = x1+round((x2-x1)*p)
            y = cord(x)
            h = 3+(j*4+n*2)%7
            strand(x,y,h)
            place(DIAMOND if kite else ACORN,x,y+h,turn=n+j)
            light(x,y+h+6,10)
            side.append([x,y+h])
        meta.append(dict(id=key,pins=[[x1,y1],[x2,y2]],main=[cx,top],pendants=side))
    contact = Image.new('RGBA', SIZE,(39,15,39,0))
    contact.putalpha(ink.getchannel('A').point(lambda a: a*77//255))
    spill.alpha_composite(contact,(1,2))
    spill.alpha_composite(ink)
    return spill,meta
