"""Read the authored cels at their native depth, without running any upstream export."""
import importlib.util
import json
import sys
from functools import cache
from itertools import islice
from pathlib import Path
from types import FunctionType
from PIL import Image, ImageChops as C

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
NEXT = P4/'next'
ART = HERE.parents[3]/'art'
DAY = ART/'swordsman/2026-12-25'
F1 = ART/'production-v1/F1/v02'
TOWN = DAY/'outfit-motion-v01'
HERO = P4/'hero/Resources/P4/hero'
SIZE = (256, 192)
CLIPS = dict(idle=6, walk=24, run=14, jump=35, hurt=10, A=25, S=29, D=17)
GROUP = dict(jump=5, hurt=6, A=8, S=9, D=10)


def read(file):
    return json.loads(file.read_bytes())


def load(file):
    with Image.open(file) as image:
        return image.copy()


def blank():
    return Image.new('RGBA', SIZE)


def stack(*images):
    out = blank()
    for im in images:
        out.alpha_composite(im)
    return out


def select(im, mask):
    result = blank()
    result.paste(im, mask=mask)
    return result


def alpha(im):
    return im.getchannel('A') if 'A' in im.getbands() else im.convert('L')


def delta(a, b):
    r, g, b, a = C.difference(a, b).split()
    return C.lighter(C.lighter(r, g), C.lighter(b, a)).point([0] + [255]*255)


def idle_transform(im):
    return im.resize((308, 230), Image.Resampling.NEAREST).crop((26, 36, 282, 228))


def idle_point(xy):
    return [int((xy[0]+.5)*308/256)-26, int((xy[1]+.5)*230/192)-36]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    before = sys.path.copy()
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(obj)
    finally:
        sys.path[:] = before
    return obj


MOTION = module('p09motion', TOWN/'poses.py')
JUMP = module('p09jump', DAY/'jump-v3/clean-b/source/draw.py')
HURT = module('p09hurt', DAY/'hit-v3/clean-b/source/paint.py')
CHASE = module('p09chase', DAY/'H8/clean-b/source/cels.py')
BREAK = module('p09break', DAY/'H9/clean-b/source/body.py')
GUARD = module('p09guard', DAY/'H10/clean-b/source/drawing.py')
J53 = read(NEXT/'J53/index.json')
TIMING = read(F1/'timing.json')['actions']
MOVE = read(TOWN/'manifest.json')
ANCHORS = {r['key']: r for r in map(json.loads, (NEXT/'J46/anchors.jsonl').read_bytes().splitlines())
           if r['key'].startswith('swordsman/hero/') and r['key'].split('/')[2] in CLIPS}
FITTING = {i: {p['t']: p for p in MOTION.fit.poses(i) if p['hold'] > 0} for i in GROUP.values()}
BLOCK = {p['source_frame']: p for p in read(DAY/'H10/clean-b/anchors.json')['frames']}


@cache
def sheet(path):
    return load(path)


def cell(name, key):
    y, x = divmod(MOVE['slots'][key], MOVE['columns'])
    return sheet(TOWN/(name+'.png')).crop((x*256, y*192, x*256+256, y*192+192))


def recoil(clip, t):
    # Private globals: replay the original cel with a transparent sword and take
    # the exact final foreground pass. Do not erase the blade from a flat PNG.
    hands = []
    if clip == 'jump':
        fn = JUMP.cel

        def arm(near, *args):
            result = JUMP.arm(near, *args)
            if near:
                hands.append(result[1])
            return result

        overrides = dict(arm=arm, sword=lambda p, g, tip: (blank(), g))
    else:
        fn = HURT.build

        def gloves(*args):
            result = HURT.gloves(*args)
            hands.append(result[1])
            return result

        overrides = dict(gloves=gloves, steel=lambda p: blank())
    body = FunctionType(fn.__code__, {**fn.__globals__, **overrides})(t)[0]
    return body, hands[0]


def skill(clip, t, src):
    if clip == 'A':
        # H8 is authored to continue x300. Only read that frame's hand plane.
        if t == 0:
            hands = load(NEXT/'J47/parts/x300/hands.png')
        else:
            hands = stack(*CHASE.arms(CHASE.FRAMES[src.name])[-2:])
        return load(src/'Body.png'), hands
    if clip == 'S':
        import pixel as steel  # H9's library, already loaded by BREAK
        lower, belt, _, _ = BREAK.legs(t)
        hands = steel.hands(t)
        raw = stack(lower, BREAK.arm(t, 'L'), BREAK.torso(t), BREAK.arm(t, 'R'), hands,
                    belt, *steel.profile(t), hands)
        # Reapply B1-recovery's seam repairs on the figure only.
        for part in ('Head', 'Expression', 'LowerBody', 'UpperBody'):
            raw.paste(load(src/(part+'.png')), mask=alpha(load(src/'masks'/(part+'.png'))))
        return raw, hands
    _, _, layers = GUARD.draw(BLOCK[t])
    return stack(*(im for i, im in layers if i != 4)), layers[-1][1]


def split(base, wide, hand, front=None):
    # The delta is applied only to cloth, never a painted thumb. H5–H10 &
    # motion-v06 place the whole sleeve below the hilt, leaving the fist on top.
    wide.paste(base, mask=hand)
    front = front if front is not None else Image.new('L', SIZE)
    back = C.subtract(delta(base, wide), front)
    assert not C.multiply(hand, C.lighter(back, front)).getbbox()
    body = select(base, C.invert(C.lighter(hand, C.lighter(back, front))))
    sleeves = {k: dict(back=select(im, back), front=select(im, front))
               for k, im in (('base', base), ('sleeve', wide))}
    return body, sleeves, select(base, hand)


def actor(clip, t, move=None):
    if clip == 'idle':
        f, = [f for f in J53['frames'] if f['ms'] == t]
        def scaled(path):
            return idle_transform(load(NEXT/'J53'/path))
        return (scaled(f['body']), {k: {z: scaled(path) for z, path in pair.items()}
                                   for k, pair in f['sleeves'].items()}, scaled(f['hands']), None)
    if move:
        key, full, _, layers, *_ = move
        assert layers[-2][0] == 'Weapon' and layers[-1][0] == 'UpperBody'
        bare = stack(*(im for k, im in layers if k != 'Weapon'))
        old, hands = layers[-2][1], layers[-1][1]
        upper, where = (cell(n+'/UpperBody-wide', key) for n in ('parts', 'masks'))
        expr = cell('masks/Expression', key)
    else:
        src, path, alt = MOTION.fit.files(GROUP[clip], t)
        bare, hands = recoil(clip, t) if clip in ('jump', 'hurt') else skill(clip, t, src)
        full, old = load(path), load(src/'Weapon.png')
        upper, where = load(alt/'UpperBody.png'), alpha(load(alt/'masks/UpperBody.png'))
        expr = alpha(load(src/'masks/Expression.png'))
    compare = stack(bare, old, hands)
    assert compare.tobytes() == full.tobytes(), (clip, t, delta(compare, full).getbbox())
    wide = bare.copy()
    wide.paste(upper, mask=where)
    return *split(bare, wide, alpha(hands)), expr


def poses():
    motions = {p[0]: p for p in islice(MOTION.main_poses(), 38)}
    for clip, count in CLIPS.items():
        if clip in GROUP:
            for t, p in FITTING[GROUP[clip]].items():
                yield clip, int(t) if int(t) == t else t, p['hold'], p['points'], None
        else:
            for n in range(count):
                key = f'{clip[0]}{n:02}'
                p = MOVE['frames'][key]
                yield clip, p['start_ms'], p['hold_ms'], p['anchors'], motions.get(key)
