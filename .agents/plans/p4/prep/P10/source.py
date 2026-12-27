"""Read project painters as data or pure functions. None of their export hooks run."""
from pathlib import Path
from types import SimpleNamespace
import ast
import csv
import json
import math
from copy import deepcopy
import sys
from PIL import Image, ImageChops as C, ImageDraw

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
P4 = OUT.parents[1]
NEXT = P4 / 'next'
DAY = OUT.parents[3] / 'art/swordsman/2026-12-25'
REC = DAY / 'B1-recovery'
J16 = OUT.parents[3] / 'tmp/p4-j16/Project'
RES = J16 / 'Assets/Resources/P4'
SIZE = (256, 192)
OFFSET = (28, 2)  # J14 (100,178) -> battle (128,180)
J14_SIZE = (336, 186)


def read(path):
    return json.loads(path.read_bytes())


def table(path):
    return list(csv.DictReader(path.read_text('utf-8-sig').splitlines()))


def load(path):
    with Image.open(path) as im:
        return im.convert('RGBA')


def alpha(im):
    return im.getchannel('A')


def empty(size=SIZE):
    return Image.new('RGBA', size)


def stack(*layers):
    out = empty(layers[0].size)
    for layer in layers:
        out.alpha_composite(layer)
    return out


def shift(im, offset=OFFSET, size=SIZE):
    out = empty(size)
    out.paste(im, offset)
    assert alpha(im).histogram()[1:] == alpha(out).histogram()[1:], 'art clipped'
    return out


def delta(a, b):
    r, g, b, a = C.difference(a, b).split()
    return C.lighter(C.lighter(r, g), C.lighter(b, a)).point([0] + [255]*255)


def take(im, mask):
    out = empty(im.size)
    out.paste(im, mask=mask)
    return out


def originals():
    return [json.loads(line) for line in (NEXT/'J46/anchors.jsonl').read_text('utf8').splitlines()
            if line.startswith(('{"key":"swordsman/cut/', '{"key":"swordsman/j14/'))]


def painters():
    # J14 creates output directories on import. Select only its drawing statements,
    # use the pinned J16 hero atlas; compare all 126 recompositions to J16 later.
    path = NEXT/'J14/art.py'
    tree = ast.parse(path.read_bytes())
    start = next(i for i, n in enumerate(tree.body) if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == 'source')
    stop = next(i for i, n in enumerate(tree.body) if isinstance(n, ast.FunctionDef) and n.name == 'table')
    tree.body = tree.body[start:stop]
    ns = dict(ART=RES, json=json, Image=Image, ImageDraw=ImageDraw, ImageChops=C, **vars(math))
    exec(compile(tree, str(path), 'exec'), ns)
    # Separate only stars attached to (tx,th). Other stars mark fixed impacts.
    variant = deepcopy(next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name=='effects'))
    variant.name = 'fx_layers'
    calls = [n for n in ast.walk(variant) if isinstance(n,ast.Call) and ast.unparse(n.func)=='star'
             and [ast.unparse(a) for a in n.args[:3]] == ['d','tx','th']]
    assert len(calls)==3
    for call in calls:
        call.args[0] = ast.parse('ImageDraw.Draw(glint)',mode='eval').body
    variant.body.insert(0,ast.parse('glint=empty()').body[0])
    variant.body[-1] = ast.parse('return bg,fg,glint').body[0]
    exec(compile(ast.fix_missing_locations(ast.Module(body=[variant], type_ignores=[])), str(path), 'exec'),ns)
    return SimpleNamespace(**ns)


def wind_painter():
    # Extract only the original wind strokes, before cut-specific body/ghost baking.
    path = P4/'mobility/art.py'
    tree = ast.parse(path.read_bytes())
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    cuts = fns['cuts']
    actions, _, loop, *_ = cuts.body
    color, inner = loop.body
    _, begin, draw, trail, sweep, merge = inner.body
    assert isinstance(merge, ast.For) and ast.unparse(merge.target) == '(ix, b)'
    cuts.args.args = [ast.arg(arg='j'), ast.arg(arg='i')]
    cuts.body = [color, begin, draw, trail, sweep, ast.parse('return fx, color').body[0]]
    tree.body = [actions, fns['star'], cuts]
    ns = dict(Image=Image, ImageDraw=ImageDraw, math=math)
    exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), ns)
    return ns['cuts'], ns['actions']


J14 = painters()
WIND, ACTIONS = wind_painter()
J47 = read(NEXT/'J47/index.json')
J47_X = {r['ms']: r for r in J47['frames'] if r['key'].startswith('swordsman/hero/X/')}
H9_FEET = {int(r['source_frame']): r for r in table(REC/'H9/frames.csv')}
sys.path[:0] = [str(DAY/'H8/clean-b/source'), str(DAY/'H9/clean-b/source'), str(NEXT/'J47')]
import cels as chase
import pixel as slam
from body import legs as slam_legs
import blades


def x_layers(t):
    row = J47_X[t]
    def part(name):
        return load(NEXT/'J47'/name)
    hands = part(row['hands'])
    looks = {k: stack(part(row['body']), part(pair['back']), part(pair['front']), hands)
             for k, pair in row['sleeves'].items()}
    return looks, alpha(hands), alpha(part(row['sleeves']['sleeve']['front'])), row


def crossing(group, ms):
    tag = f'{int(ms):03}' if ms == int(ms) else str(ms)
    src = REC/f'H{group}/pixel/{tag}'
    exp = alpha(load(src/'Expression.png'))
    if group == 7:
        looks, fingers, cuff, row = x_layers(ms)
        assert not delta(looks['base'], load(src/'Body.png')).getbbox()
        return looks, fingers, cuff, exp, row['feet'], row['weaponBehind']
    if group == 8:
        base = load(src/'Body.png')
        if ms:
            fingers = alpha(stack(*chase.arms(chase.FRAMES[tag])[-2:]))
        else:
            fingers = x_layers(300)[1]
        a = {**chase.FRAMES[tag]['joints'], **chase.FRAMES[tag]['measured']}
        feet = {k: a[k] for k in ('heel.R', 'ball.R', 'heel.L', 'ball.L')}
        full = load(src/'Full.png')
    else:
        # H9 has no exported Body. Rebuild with the original waist band over
        # the arm, keeping B1-recovery's added pixels on their own body layers.
        fingers = alpha(slam.hands(ms))
        band = slam_legs(ms)[1]
        lower, upper, head, face = (load(src/(k+'.png')) for k in ('LowerBody','UpperBody','Head','Expression'))
        base = stack(lower, upper, band, head, face, slam.hands(ms))
        a = H9_FEET[ms]
        feet = {k: [int(a[k+'_x']), int(a[k+'_y'])] for k in ('heel.R','ball.R','heel.L','ball.L')}
        full = load(REC/f'H9/frames/{tag}.png')
    assert not delta(stack(base, load(src/'Weapon.png'), take(base, fingers)), full).getbbox(), (group, ms)
    mod = DAY/f'H11/parts/H{group}/{tag}'
    wide = base.copy()
    wide.paste(load(mod/'UpperBody.png'), mask=alpha(load(mod/'masks/UpperBody.png')))
    wide.paste(base, mask=fingers)
    return {'base':base, 'sleeve':wide}, fingers, Image.new('L', SIZE), exp, feet, False


def unlocked(skill, slot):
    name = skill.removeprefix('swordsman_')
    ms, lean, sink, x, y, tx, ty, bx, by, stance = J14.tracks[name][slot]
    looks = {}
    for kind in ('base', 'sleeve'):
        bands = J14.body(kind, lean, sink, (x,y), (tx,ty), (bx,by), stance)
        looks[kind] = shift(stack(*(bands[k] for k in ('legs','upper','head','face'))))
    hand = J14.empty()
    J14.dot(ImageDraw.Draw(hand), x, y, 5, '#ffffff')
    head = alpha(stack(bands['head'], bands['face']))
    fingers = C.subtract(alpha(hand), head)
    # Keep the H5 expression mask, including the mouth shared with the skin ramp.
    exp = Image.new('L', SIZE)
    with Image.open(REC/'H5/pixel/000/masks/Expression.png') as m:
        exp.paste(m, (lean, sink-1))
    exp = C.lighter(exp, alpha(shift(bands['face'])))
    back, front, glint = J14.fx_layers(name, ms, x, y, tx, ty)
    # Source front light passes over arms but behind the face and weapon.
    # Four cells also have a few lit knuckles, which must come above the hand.
    over = take(front, fingers)
    under = take(front, C.invert(C.lighter(fingers, head)))
    block = stack(bands['head'],bands['face']) if glint.getbbox() else empty(J14_SIZE)
    if block.getbbox():
        white = Image.new('RGBA',J14_SIZE,'white')
        block = take(white,head)
    return looks, alpha(shift(take(hand, fingers))), Image.new('L', SIZE), exp, (back, under, over, glint, block)


def tracks():
    refs = originals()
    assert len(refs) == 87
    for j, (group, times) in enumerate(ACTIONS):
        length = (27,27,36)[j]
        def frame(t):
            if t <= 5: return (t-1)*2//5
            if t <= 19: return 2+(t-6)*4//14
            return 6+(t-20)*2//(length-19)
        for i, ms in enumerate(times):
            ref = refs[j*8+i]
            assert ref['key'] == f'swordsman/cut/{j+1}/{i}' and ref['source'] == f'H{group}/{ms:g}'
            # On the terminal tick AdvanceCrossing has already unset Traversing.
            ticks = [t for t in range(1,length) if frame(t)==i]
            row = dict(id=f'cut{j+1}_{i}', key=ref['key'], name=f'三渡 · {j+1}/{i}', crossing=j+1,
                       frame=i, firstTick=ticks[0], lastTick=ticks[-1], crossingLength=length,
                       ms=(ticks[0]-1)*1000/120, holdMs=len(ticks)*1000/120, hitstopMs=0,
                       onHitStopTicks=(5 if j==2 else 2) if 2<=i<=5 else 0)
            yield row, ref, (group,ms)
    events = {(r['skillId'], r['segmentId'], float(r['at'])):int(r['hitstopMs'])
              for r in table(J16/'Config/Campaign/SkillEvents.csv') if r['active']=='true'}
    elapsed, counts = {}, {}
    for clip in read(RES/'j14/motions.json')['clips']:
        skill, segment, duration = (clip[k] for k in ('skill','segment','duration'))
        labels = {'whirlwind':'旋风','parry':'招架','skyfall':'天落','edge_storm':'刃风'}
        for i,ms in enumerate(clip['ms']):
            slot = clip['start']+i
            ref = refs[24+slot]
            assert ref['key'] == f'swordsman/j14/{skill}/{segment}/{ms}' and ref['slot']==slot
            assert ref['actionMs']==elapsed.get(skill,0)+ms
            hit = next((v for (s,z,t),v in events.items() if s==skill and z==segment and abs(t*duration-ms)<.0001),0)
            row = dict(id=f'j14_{slot:02}', key=ref['key'], name=f"{labels[skill[10:]]} · {ref['actionMs']} ms",
                       skill=skill, segment=segment, duration=duration, slot=slot, ms=ms, actionMs=ref['actionMs'],
                       holdMs=(clip['ms']+[duration])[i+1]-ms, hitstopMs=hit)
            yield row,ref,(skill,counts.get(skill,0))
            counts[skill] = counts.get(skill,0)+1
        elapsed[skill] = elapsed.get(skill,0)+duration
