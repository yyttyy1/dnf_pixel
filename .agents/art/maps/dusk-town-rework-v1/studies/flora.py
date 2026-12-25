"""Dusk Town layout studies: small botanical reliefs, anchored at ground level."""
from random import Random
from PIL import Image, ImageColor, ImageFilter, ImageDraw, ImageOps


def ramp(colors):
    return [ImageColor.getrgb('#' + c) + (255,) for c in colors.split()]


LEAF = [ramp(s) for s in (
    '193d31 215235 326937 4c883a 71a63d 9ec54e c9dc65 f2e897',
    '203c31 285336 396e33 558f32 81a838 b1c842 dcd965 ffe896',
    '173d36 1d5139 28683b 40893e 65a946 90c851 badc67 ece892')]
WOOD = ramp('38272a 523329 71462e 956039 b58149 d9a95c f5d689 fff0b3')
PETAL = {
    'red': ramp('67212e 9d2033 cc272d f84530 ff7942 fdb230 fff39a'),
    'pink': ramp('702643 a02f55 cb3868 ed6090 ff96ad ffc759 fff8b0'),
    'gold': ramp('763520 a04f1f d3721b f7a120 ffd342 ffed75 fff5c6'),
}

# Each crest curls over the next. These are local facet levels; the canopy
# decides exposure separately for each crest, with cooler occluded undersides.
CREST = '''
         44555  44
      4555566555444
    4556666555544443
    5655555445543333
  4555554455544344433
  56655444454444444332
 455554434444444333322
 454444444444334333322
 3444554443343333433222
3444554444333344433222
3444443344433334332222
 344433333333223322222
 333343333223322222122
  3323332233322222111
  2222322222221122111
   2221222211221111
     11112111111 1
        111  11'''

BOUGH = '''
       45544
    45565554443
   4565544445433
   5554434444433
  455444444334332
  444454433333222
345544443333433222
34444333343333222
 3433333333322222
 333223332222212
  32222223221111
   22212221111
    111 111'''

TRUNK = '''
  11111     111111    1111
   12111  11211211   1211
   112111112211211  12111
    12211112221211112211
    1322212222121122211
     12332222221122211
      123323321122111
       123233211211
        1323321121
        1432332121
        1432133211
       134321232111
       143321222121
      13432212221221
     1244312232213211
    1344321233222132111
  12343221343213211332211
 123322114432113321111111
 1111  134321  132111
       13211    111
       11'''

STUMP = '''
     34555543
   456666565543
  45654455544553
 3564566655654563
 3546564456545463
 4546545555446464
 3654566666554653
 2565444455445621
 2356667566665321
 2323455554432121
 2422313413321121
 2423213312421121
 2432213312321121
 3432143221221122
23432143223221132
34321233213221221
2211233211232111
    221    11'''

HERBS = '''
       32
   43  42    54
    53 32   442
 32  4212  432 3
  32  312  32 32
43 321232 32321
 542122322234  43
  43211212432543
 34221221232232
  222111111222'''

REED = '''
        b
        dc
   b    dc
  dc    db
  dc    cb
  cb    b   4
   3 4  3  43
4  3 4  3  3
 53 343 3 32
  53243 323  4
   4233232 43
 3  42323243
  43 232343
   4323232 43
  3222112123
    111111'''

FLOWERS = ('''
 34 33
4433321
3366522
 235331
 332221
 12211''', '''
 34 3
 43332
 36521
 23231
  121''', '''
 43 4
 3433
 3423
 2232
  11''')
SPRIG = '''
 44  5
  43 5
    3
  44 33
  3   33'''
GLOSS = '''
 7 66
76 6
 5'''

SIZES = dict(tree=(54, 57), bush=(25, 22), stump=(17, 19), reeds=(14, 18),
             red=(17, 16), pink=(17, 16), gold=(17, 16))


def draw(im, kind, x, y, seed=1):
    """Composite one plant, with x,y on the lower centre pixel."""
    w, h = SIZES[kind]
    rng = Random(seed)
    leaf = rng.choice(LEAF)
    layer = Image.new('RGBA', (w, h))
    pixels = layer.load()

    def stamp(shape, left, top, palette, exposure=0, flip=False):
        for j, row in enumerate(shape.strip('\n').splitlines()):
            for i, level in enumerate(row):
                u, v = left + i, top + j
                if flip:
                    u = w - 1 - u
                if level != ' ' and 0 <= u < w and 0 <= v < h:
                    tone = min(len(palette) - 1, max(1, int(level, 16) + exposure))
                    pixels[u, v] = palette[tone]

    if kind == 'tree':
        stamp(TRUNK, 13, 35, WOOD)
        shift = rng.randint(-3, 3)
        stamp(CREST, 15 + shift, 25, leaf, -1)
        stamp(BOUGH, 30, 27, leaf, -1)
        stamp(CREST, 29, 18, leaf, -1)
        stamp(CREST, 3, 18, leaf)
        stamp(CREST, 23 + shift, 7, leaf)
        stamp(BOUGH, 35, 16, leaf, -1)
        stamp(CREST, 6, 8, leaf)
        stamp(BOUGH, 1, 20, leaf)
        stamp(BOUGH, 8, 26, leaf, -1)
        stamp(CREST, 15 + shift, 1, leaf, 1)
        stamp(CREST, 15 + shift, 16, leaf)
        stamp(BOUGH, 26 + shift, 22, leaf, -1)
        for left, top, exposure in [(2, 23, 0), (11, 30, 0), (17, 33, -1),
                                     (23, 37, -1), (31, 33, -1), (43, 25, 0),
                                     (37, 15, 0), (9, 15, 1), (27, 22, 1)]:
            stamp(SPRIG, left, top + rng.randint(-1, 1), leaf, exposure)
        for left, top in [(10, 11), (19 + shift, 5), (18 + shift, 19)]:
            stamp(GLOSS, left, top, leaf)
        stamp(SPRIG, 9, 49, leaf)
        stamp(SPRIG, 36, 48, leaf, -1)
    elif kind == 'bush':
        stamp(CREST, 1, 3, leaf)
        stamp(BOUGH, rng.randint(2, 5), 1, leaf)
        stamp(GLOSS, rng.randint(5, 8), 4, leaf)
        stamp(SPRIG, 9, 12, leaf)
        stamp(SPRIG, 15, 8, leaf)
    elif kind == 'stump':
        stamp(STUMP, 0, 0, WOOD)
    elif kind == 'reeds':
        stamp(REED, 0, 1, leaf + WOOD, flip=rng.choice([True, False]))
    else:
        stamp(HERBS, 0, 5, leaf, flip=rng.choice([True, False]))
        c = PETAL[kind]
        stamp(FLOWERS[1], 5 + rng.randint(-1, 1), 0, c)
        stamp(FLOWERS[0], 0, rng.randint(3, 5), c)
        stamp(FLOWERS[2 if kind == 'pink' else 0], 10, rng.randint(3, 5), c)
        stamp(FLOWERS[0], rng.randint(4, 6), 7, c)

    ink = WOOD[0] if kind == 'stump' else leaf[0]
    mask = layer.getchannel('A')
    # A four-neighbour stroke keeps diagonal petal tips from squaring off.
    cross = ImageFilter.Kernel((3, 3), (0, 1, 0, 1, 1, 1, 0, 1, 0), scale=1)
    edge = ImageOps.expand(mask, 1).filter(cross).crop((1, 1, w + 1, h + 1))
    if kind == 'tree':
        outline = Image.new('RGBA', (w, h), ink)
        outline.paste(WOOD[0], (0, 43, w, h))
    else:
        outline = Image.new('RGBA', (w, h), ink)
    outline.putalpha(edge)
    outline.alpha_composite(layer)
    # A cool, compact cast beneath each relief. Feather in whole-pixel steps.
    shadow = Image.new('RGBA', (w, h))
    pen = ImageDraw.Draw(shadow)
    profile = {'tree': [8, 13, 18, 19, 19, 16, 12, 7], 'bush': [7, 10, 11, 10, 6],
               'reeds': [4, 6, 4]}.get(kind, [6, 8, 7, 5])
    for row, width in enumerate(profile):
        mid = w // 2 + (4 if kind == 'tree' else 1)
        v = h - len(profile) + row
        pen.line((mid - width, v, mid + width, v), (46, 58, 33, 98))
        pen.line((mid - width + 3, v, mid + width - 3, v), (43, 48, 27, 138))
    shadow.alpha_composite(outline)
    im.alpha_composite(shadow, (int(x) - w // 2, int(y) - h + 1))
