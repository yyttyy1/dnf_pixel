"""Offline P10 compositor. Centre around a common foot for asymmetric FX and flips."""
from functools import lru_cache
from PIL import ImageOps, ImageColor, ImageDraw, Image
from source import OUT, load, read, empty, stack, alpha, SIZE, shift, take, C

DATA = read(OUT/'index.json')
PALETTE = read(OUT/'palette.json')
WEAPONS = [w['id'] for w in DATA['weapons']]
TONES = [w['id'] for w in PALETTE['tones']]
ROWS = DATA['frames']
STAGE = (480,192)
FOOT = (240,180)


@lru_cache(120)
def png(path, tone='original'):
    im = load(OUT/path)
    if tone!='original':
        token = PALETTE['masks']['swordsman']['P10/'+path]
        colors = {ImageColor.getrgb(k)+(255,):ImageColor.getrgb(v)+(255,)
                  for k,v in PALETTE['maps']['swordsman'][tone].items()}
        pixels = im.load()
        for start,n in zip(token[::2],token[1::2]):
            for i in range(start,start+n):
                p = i%256,i//256
                pixels[p] = colors[pixels[p]]
    return im


def pieces(r, garment, weapon, tone='original'):
    pair = r['sleeves'][garment]
    return [png(path,tone) for path in (r['body'],pair['back'],pair['front'],r['hands'])]+[png(r['weapons'][weapon]['image'])]


def person(r, parts, flip=False):
    body,back,front,hands,sword = parts
    layers = [body, back, front, hands]
    layers.insert(0 if r['weaponBehind'] else 2, sword)
    return stack(*(ImageOps.mirror(im) if flip else im for im in layers))


def ghost(actor, spec):
    shadow = Image.new('RGBA',SIZE,tuple(spec['rgb']))
    shadow.putalpha(alpha(actor).point(lambda a:a*spec['alpha']//255))
    return shadow


def sparkle(r,tip):
    fx = r['fx']
    dx,dy = tip[0]-r['tip'][0],tip[1]-r['tip'][1]
    light = shift(png(fx['tipLight']),(dx,dy),tuple(fx['canvas']))
    return take(light,C.invert(alpha(png(fx['tipOcclusion']))))


def scene(r, parts, tip, flip=False, effects=True):
    result = empty(STAGE)
    def add(im, anchor=(128,180), offset=(0,0)):
        x,y = FOOT[0]-anchor[0]+offset[0], FOOT[1]-anchor[1]+offset[1]
        if flip:
            x = STAGE[0]-x-im.width
            im = ImageOps.mirror(im)
        result.alpha_composite(im,(x,y))
    fx = r['fx']
    def light(key, offset=(0,0)):
        if effects and fx.get(key): add(png(fx[key]),fx['foot'],offset)
    light('back')
    if 'crossing' in r:
        actor = person(r,parts)
        if effects and fx['ghost']: add(ghost(actor,fx['ghost']),offset=fx['ghost']['offset'])
        add(actor)
    else:
        body, back, front, hands, sword = parts
        add(body); add(back)
        light('front')
        if effects and tip and fx['tipLight']:
            add(sparkle(r,tip),fx['foot'])
        add(sword); add(front); add(hands)
        light('overHands')
    return result


def render(i, garment, weapon, tone='original', flip=False, effects=True):
    r = ROWS[i]
    return scene(r,pieces(r, garment, weapon, tone),r['weapons'][weapon]['tip'],flip,effects)
