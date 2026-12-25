"""Review the selected concept A against M3. Writes only beside this file."""
from collections import deque
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
ART = OUT.parent / 'concepts-v2'
TILED = OUT.parent / 'tiled-scaffold'
sys.dont_write_bytecode = True
sys.path[:0] = [str(ART), str(TILED)]
import preview as src
import check_scaffold as scaffold

SIZE = (640, 360)
HOUSES = ('dojo', 'workshop', 'storage', 'inn', 'notice_board', 'clock',
          'bridge', 'cracked_wall', 'gate_w', 'gate_e')
SOLID = set(HOUSES) - {'bridge'}
PROPS = {'bench', 'stump', 'flag', 'lantern', 'cask'}
NAMES = ['ground', *HOUSES, *sorted(PROPS), 'plants', 'riverbank']


def to_png(point):
    return point[0], 360 - point[1]


def baseline():
    objects = {g.get('name'): {o.get('name'): o for o in g.findall('object')}
               for g in ET.parse(scaffold.SOURCE).findall('objectgroup')}
    args = scaffold.check_layout(objects)
    spawn, _, points, _ = args
    states = {}
    for repaired, key in [(False, 'broken'), (True, 'repaired')]:
        free, near = scaffold.flood(*args, repaired)
        states[key] = dict(walk=set(map(to_png, free)),
                           nearest={k: to_png(near[k]) for k in points},
                           placeholder=scaffold.overlaps(free))
    assert states['broken']['walk'] < states['repaired']['walk']
    hud = {k: scaffold.box(o) for k, o in objects['hud_safe'].items()}
    return to_png(spawn), {k: to_png(p) for k, p in points.items()}, states, hud


def extract(variant):
    """Replay draw order; record the last opaque owner, not an RGB difference mask."""
    drawing = Image.new('L', SIZE)
    steps = variant == 'b'
    wings = ['dojo', 'workshop', 'storage', 'inn']
    if not steps:
        wings.insert(0, 'dojo')
    sequence = deque(wings + list(HOUSES))
    architecture = src.architecture

    def put(name, layer, at=(0, 0)):
        alpha = layer.getchannel('A')
        if name in HOUSES:
            assert set(alpha.tobytes()) <= {0, 68, 72, 93, 115, 255}, name
        drawing.paste(NAMES.index(name), (*at, at[0] + alpha.width, at[1] + alpha.height),
                      alpha.point(lambda a: 255 if a == 255 else 0))

    def buildings(im, steps):
        # The only remaining direct composites are wings, five shops, three
        # landmarks and two gate halves, in preview.architecture order.
        def record(layer, dest=(0, 0)):
            name = sequence.popleft()
            put(name, layer, dest)
            Image.Image.alpha_composite(im, layer, dest)
        with patch.object(im, 'alpha_composite', record):
            architecture(im, steps)
        assert not sequence

    def isolate(fn, name):
        def capture(im, *args, **kw):
            blank = Image.new('RGBA', im.size)
            fn(blank, *args, **kw)
            owner = name or ('stump' if args[0] == 'stump' else 'plants')
            put(owner, blank)
            Image.Image.alpha_composite(im, blank)
        return capture

    with ExitStack() as stack:
        stack.enter_context(patch.object(src, 'architecture', buildings))
        for mod, fn, code in [(src, 'river', 'riverbank'), (src, 'terraces', 'ground'),
                              (src, 'medallion', 'ground'), (src, 'flag', 'flag'),
                              (src, 'lantern', 'lantern'), (src.town, 'bench', 'bench'),
                              (src.town, 'cask', 'cask'), (src.flora, 'draw', None)]:
            stack.enter_context(patch.object(mod, fn, isolate(getattr(mod, fn), code)))
        replay = src.compose(steps).convert('RGB')
    with Image.open(ART / f'concept-{variant}.png') as png:
        art = png.convert('RGB')
    assert art.size == SIZE and replay.tobytes() == art.tobytes(), 'Original image differs from replay'
    pixels = {k: set() for k in NAMES[1:]}
    for i, v in enumerate(drawing.tobytes()):
        if v:
            pixels[NAMES[v]].add((i % 640, i // 640))
    assert all(pixels[k] for k in HOUSES)
    return art, drawing, pixels


def bounds(pts):
    if not pts:
        return None
    x, y = zip(*pts)
    return min(x), min(y), max(x), max(y)


def in_box(p, box):
    return box[0] <= p[0] < box[2] and box[1] <= p[1] < box[3]


def interaction(p, anchors):
    # Match FindNearby: strict 40 px radius, first CSV record wins ties.
    target, best = None, 1600
    for name, (x, y) in anchors.items():
        d = (p[0]-x)**2 + (p[1]-y)**2
        if d < best:
            target, best = name, d
    return target


def overlay(art, pixels, anchors, spawn, states, hud):
    before, after = states['broken'], states['repaired']
    opened = after['walk'] - before['walk']
    solid = set.union(*(pixels[k] for k in SOLID))
    props = set.union(*(pixels[k] for k in PROPS))
    im = Image.blend(art, Image.new('RGB', SIZE, '#122132'), .23)
    d = ImageDraw.Draw(im, 'RGBA')
    d.point(list(before['walk']), '#35ecde5d')
    d.point(list(opened), '#52a2ffb5')
    d.point(list(props & after['walk']), '#ffac2ed7')
    d.point(list(solid & after['walk']), '#ff415ec9')
    for l, t, r, b in hud.values():
        d.rectangle((l,t,r-1,b-1), '#17273bef' if t != 308 else '#1c224bd4')
    d.point([p for p in solid if p[1]<34 or in_box(p, hud['interaction_prompt_safe'])], '#ff82ef')
    im = im.resize((1280,720), Image.Resampling.NEAREST)
    d = ImageDraw.Draw(im, 'RGBA')
    def label(x, y, txt, size=17, color='#e7eff2', anchor='mm', bold=False):
        font = ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc', size)
        d.text((x,y), txt, fill=color, font=font, anchor=anchor, stroke_width=2, stroke_fill='#132438')
    label(22,32,'A   /   铃庭环街     ·     脚底与地标',25,'#ffe0a1','lm',True)
    label(1254,33,'640 × 360    ·    放大 2 倍          两态固定建筑压路  2,333 点，全部在山门',19,'#e9f1f3','rm')
    for k, name in zip(anchors, ['道场','公告栏','工坊','仓库','旅馆','山门','断桥','钟楼','裂墙'], strict=True):
        x, y = [2*n for n in anchors[k]]
        dx,dy={'gate':(0,24),'inn':(-33,24),'bridge':(45,31),'clock':(33,25),
               'cracked_wall':(0,25)}.get(k,(0,25))
        a, b = [2*n for n in before['nearest'][k]]
        if (x,y)!=(a,b):
            d.line((x,y,a,b), '#fff9da', width=2)
            d.ellipse((x-6,y-6,x+6,y+6),'#f5ba4c','#172638',width=2)
        d.ellipse((a-7,b-7,a+7,b+7),'#fbffe8','#142c3d',width=3)
        label(x+dx, y+dy, name, 17, '#fff9da', bold=True)
    x,y = [2*n for n in spawn]
    d.polygon((x-9,y,x,y-9,x+9,y,x,y+9),'#ffe7be','#162332',width=2)
    label(x,y-25,'回镇',17,'#ffdec9',bold=True)
    label(640,639,'交互提示   ·   此处有 874 个山门触发站位会遮住脚底',17,'#fed9fd')
    for x, col, name in [(22,'#57dbcd','断桥可达'), (186,'#52a2ff','修桥后新增'), (353,'#ff415e','建筑压路'),
                         (525,'#ffac2e','硬道具压路'),(705,'#ff82ef','HUD 压建筑'),(906,'#fbffe8','断桥最近站位'), (1112,'#f5ba4c','偏移的中心')]:
        d.rectangle((x,690,x+13,703),col)
        label(x+23,695,name,17,anchor='lm')
    return im


def main():
    spawn, anchors, states, hud = baseline()
    art, owners, pixels = extract('a')
    assert list(anchors) == ['dojo','notice_board','workshop','storage','inn','gate','bridge','clock','cracked_wall']
    solid = set.union(*(pixels[k] for k in SOLID))
    metrics = {'concept':'A', 'pngSha256':hashlib.sha256((ART/'concept-a.png').read_bytes()).hexdigest(),
               'space':'Top left, y down. Point bboxes inclusive, HUD rectangles exclusive right/bottom.',
               'spawn':spawn, 'anchors':anchors, 'hud':hud, 'maskIds':dict(enumerate(NAMES)), 'states':{}}
    for name, state in states.items():
        walk = state['walk']
        assert all(p in walk and interaction(p, anchors)==k for k,p in state['nearest'].items())
        assert interaction(spawn, anchors)=='gate' and spawn not in solid
        clipped = {p for p in walk if in_box(p,hud['interaction_prompt_safe']) and interaction(p,anchors)}
        assert {interaction(p, anchors) for p in clipped} == {'gate'}
        metrics['states'][name] = dict(
            reached=len(walk), nearest=state['nearest'], gatePromptOverFeet=len(clipped),
            gatePromptFootBounds=bounds(clipped), buildingOnWalk=len(solid & walk),
            placeholderOnWalk=len(state['placeholder']), alsoInPlaceholder=len(solid & state['placeholder']),
            parts={k:dict(visible=len(v), bbox=bounds(v), onWalk=len(v & walk),
                          onWalkBounds=bounds(v & walk), hud={s:sum(in_box(p,h) for p in v) for s,h in hud.items()})
                   for k,v in pixels.items()})
    owners.save(OUT/'concept-a-ids.png')
    (OUT/'measurements.json').write_text(json.dumps(metrics, indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    overlay(art, pixels, anchors, spawn, states, hud).save(OUT/'concept-a-review.png')
    print('A replay RGB identical. Before/after:', [(k,v['reached'],v['buildingOnWalk']) for k,v in metrics['states'].items()])


if __name__ == '__main__':
    main()
