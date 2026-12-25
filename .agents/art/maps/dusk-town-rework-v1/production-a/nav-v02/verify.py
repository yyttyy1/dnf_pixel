"""Read the exported JSON/PNG as a consumer; emit only diagnostics and test results."""
from collections import deque
from math import ceil, floor
import json

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from nav import HERE, SOURCE, W, H, read_scene, save_json, sha, scene


data = json.loads((HERE / 'nav.json').read_bytes())
items = data['interactables']
names = 'dojo notice_board workshop storage inn gate bridge clock cracked_wall'.split()
assert [i['id'] for i in items] == names
assert [i['type'] for i in items] == ['facility']*6 + ['repair']*2 + ['clue']
assert data['worldSha256'] == sha(SOURCE / 'world.png')
assert data['rules']['maxDistanceSquaredExclusive'] == 1600
spawn = data['spawn']['x'], data['spawn']['y']
destinations = {i['id']: (i['approach']['x'], i['approach']['y']) for i in items}
wall = [(1250, 497), (1308, 497), (1308, 530), (1344, 530), (1344, 559), (1353, 559)]
west = [(252, 466), (118, 466), (118, 487), (72, 487), (72, 482), (66, 482), (66, 466), (42, 466)]
forbidden = {
    'dojo': (405, 176), 'board': (632, 317), 'forge': (843, 155),
    'freight': (1064, 177), 'inn': (1098, 535), 'tower': (1304, 256),
    'wall': (1395, 563), 'bench': (1397, 600), 'awning': (455, 365),
    'gateW': (648, 750), 'gateE': (792, 750), 'lamp': (658, 707),
    'cart': (816, 548), 'grove': (1045, 320), 'cottage': (381, 372),
    'well': (1320, 473), 'pond': (1254, 744), 'river': (125, 260),
    'bollard': (150, 453), 'southRail': (152, 480), 'shoreSeat': (94, 473),
    'eastForest': (1500, 218), 'southEdge': (720, 831),
}


def nearby(x, y, discovered=False, blocked=False, rows=items):
    if blocked:
        return None
    best, best_d = None, data['rules']['maxDistanceSquaredExclusive']
    for row in rows:
        if discovered and row['type'] == 'clue':
            continue
        d = (x-row['x'])**2 + (y-row['y'])**2
        if d < best_d:
            best, best_d = row['id'], d
    return best


def sample(mask, x, y):
    return 0 <= x < W and 0 <= y < H and mask.getpixel((floor(x), floor(y))) == 255


def walk(mask, points):
    """Hold a single direction per leg. Exercise 50 ms ticks and shorter releases."""
    x, y = points[0]
    assert sample(mask, x, y)
    for u, v in points[1:]:
        assert x == u or y == v
        dx, dy = u-x, v-y
        speed = 112 if dx else 112*.68
        left = abs(dx or dy)
        while left > 1e-9:
            distance = min(left, speed*.05)
            pieces = ceil(distance)
            for _ in range(pieces):
                sx = (1 if dx > 0 else -1 if dx < 0 else 0) * distance / pieces
                sy = (1 if dy > 0 else -1 if dy < 0 else 0) * distance / pieces
                if not sample(mask, round(x+sx, 8), round(y+sy, 8)):
                    return x, y
                x, y = x+sx, y+sy
            left -= distance
        assert abs(x-u) + abs(y-v) < 1e-7
        x, y = u, v
    return x, y


def distances(mask):
    """Independent 4-neighbour traversal; each pixel stores distance to spawn."""
    distances = [-1]*(W*H)
    raw = mask.tobytes()
    start = spawn[0] + spawn[1]*W
    q = deque([start])
    distances[start] = 0
    reached = 0
    while q:
        p = q.popleft()
        reached += 1
        for target in (p-1, p+1, p-W, p+W):
            if raw[target] and distances[target] == -1:
                distances[target] = distances[p]+1
                q.append(target)
    return reached, distances


def test_mask(state, mask, layers):
    assert mask.mode == 'L' and mask.size == (W, H)
    assert set(mask.tobytes()) == {0, 255}
    x0, y0, x1, y1 = mask.getbbox()
    assert x0 >= 28 and y0 >= 34 and x1 <= W-27 and y1 <= H-33
    assert sample(mask, *spawn) and nearby(*spawn) == 'gate'
    assert all(not sample(mask, *xy) for xy in forbidden.values())
    assert all(not sample(mask, *xy) for xy in [(-.1, 488), (W, 220), (710, -.1), (720, H)])
    count, dist = distances(mask)
    assert count == mask.histogram()[255]
    _, safe = distances(mask.filter(ImageFilter.MinFilter(7)))
    opened = state == 'repaired'
    offdeck = mask.copy()
    if opened:
        ImageDraw.Draw(offdeck).rectangle((146, 462, 237, 471), fill=0)
    for kind in ('water', 'fixed', 'grove', 'actors'):
        overlap = ImageChops.darker(offdeck, layers[kind])
        assert not overlap.getbbox(), (kind, overlap.getbbox())
    assert walk(mask, wall) == wall[-1]
    arrival = walk(mask, west)
    if opened:
        assert arrival == west[-1]
        assert walk(mask, list(reversed(west))) == west[0]
    else:
        assert 244 <= arrival[0] < 245 and nearby(*arrival) == 'bridge'
        assert not mask.crop((0, 0, 206, H)).getbbox()
    assert all(sample(mask, x, y) == opened for x in range(146, 238) for y in range(462, 472))
    assert walk(mask, [(720, 728), (720, 810)]) == (720, 810)
    coverage = {}
    for row in items:
        key = row['id']
        x, y = destinations[key]
        steps = dist[y*W+x]
        assert steps > 0 and safe[y*W+x] > 0
        assert nearby(x, y) == key and nearby(x, y, blocked=True) is None
        assert nearby(x, y, discovered=True) == (None if key == 'cracked_wall' else key)
        a, b = row['x'], row['y']
        assert nearby(a+40, b) is None and nearby(a+39.99, b) == key
        channel = sum(sample(mask, u, v) and nearby(u, v) == key
                      for u in range(a-39, a+40) for v in range(b-39, b+40))
        assert channel >= 64
        coverage[key] = dict(steps=steps, triggerPixels=channel)
    # This is an additional regression check only; the sightseeing loop is not the navmesh.
    tour = 0
    for (a, b), (u, v) in zip(scene.route, scene.route[1:]):
        n = max(abs(a-u), abs(b-v))
        for j in range(n):
            assert sample(mask, round(a+(u-a)*j/n), round(b+(v-b)*j/n))
            tour += 1
    return dict(passable=count, reachable=count, unreachable=0, overlapOutsideDeck=0,
                blockedProbes=len(forbidden), tourSamples=tour, interactions=coverage)


def diagnostic(broken, repaired):
    world = Image.open(SOURCE / 'world.png').convert('RGB')
    added = ImageChops.subtract(repaired, broken)
    font = ImageFont.truetype('msyhbd.ttc', 16)
    small = ImageFont.truetype('msyh.ttc', 15)
    ink = '#142537'
    first = '#4EEBBB'
    second = '#FFBA44'
    cover = Image.blend(world, Image.new('RGB', world.size, ink), .46)
    for field, color in [(broken, first), (added, second)]:
        wash = Image.blend(world, Image.new('RGB', world.size, color), .45)
        cover.paste(wash, mask=field)
        edge = ImageChops.subtract(field, field.filter(ImageFilter.MinFilter(3)))
        cover.paste(color, (0, 0, W, H), edge)
    marks = ImageDraw.Draw(cover)
    marks.line(wall, fill=ink, width=4)
    marks.line(wall, fill='white', width=2)
    for row in items:
        x, y = row['x'], row['y']
        a, b = destinations[row['id']]
        marks.ellipse((x-40, y-40, x+40, y+40), outline='#fff7c2', width=2)
        marks.line((x, y, a, b), ink, 2)
        marks.rectangle((x-3, y-3, x+3, y+3), fill='#ffb54a', outline=ink)
        marks.ellipse((a-5, b-5, a+5, b+5), fill='white', outline=ink, width=2)
        label_y = y+56 if row['id'] == 'gate' else y-57
        marks.text((x, label_y), row['label'], anchor='mm', font=font, fill='white',
                   stroke_width=3, stroke_fill=ink)
    marks.regular_polygon((*spawn, 8), 4, rotation=45, fill='#ff7498', outline=ink, width=2)
    marks.text((spawn[0]-15, spawn[1]), '出生', anchor='rm', font=font, fill='#ffdce5',
               stroke_width=3, stroke_fill=ink)
    marks.rounded_rectangle((24, 20, 792, 59), 8, fill=ink)
    for x, label, color in [(40, '暮铃镇   /   脚点验收', 'white'), (220, '常开道路', first),
                             (321, '修桥后新增', second), (442, '浅圈  交互半径 40', '#fff7c2'),
                             (612, '白点  已验证接近点', 'white')]:
        marks.text((x, 39), label, font=font, anchor='lm', fill=color)
    cover.save(HERE / 'diagnostic.png')
    details = Image.new('RGB', (1440, 376), ink)
    captions = ImageDraw.Draw(details)
    for i, (box, field, path, text) in enumerate([
            ((28, 419, 268, 515), broken, [west[0], (244, 466)], '断桥   /   从镇内靠近，西行止于 x = 244'),
            ((28, 419, 268, 515), repaired, west, '修桥   /   y = 462–471 可通过，向南绕过长凳'),
            ((1224, 485, 1464, 581), broken, wall, '裂墙   /   走树下路肩，从西侧接近')]):
        base = Image.open(SOURCE / 'world.png').convert('RGBA')
        if i == 1:
            base.alpha_composite(Image.open(HERE.parent / 'bridge/town_bridge_open.png'), (120, 218))
        crop = base.crop(box).convert('RGB')
        lens = field.crop(box)
        c = Image.blend(crop, Image.new('RGB', crop.size, ink), .25)
        c.paste(Image.blend(crop, Image.new('RGB', crop.size, first), .42), mask=lens)
        c = c.resize((480, 192), Image.Resampling.NEAREST)
        d = ImageDraw.Draw(c)
        nodes = [(2*(a-box[0])+1, 2*(b-box[1])+1) for a, b in path]
        if len(nodes) > 1:
            d.line(nodes, fill=ink, width=5)
            d.line(nodes, fill='white', width=2)
        for a, b in nodes:
            d.ellipse((a-4, b-4, a+4, b+4), fill=second, outline=ink)
        details.paste(c, (i*480, 57))
        captions.text((i*480+16, 28), text, font=font, fill='white', anchor='lm')
        for j, (a, b) in enumerate(path):
            captions.text((i*480+16+(j%4)*113, 276+(j//4)*28), f'{a}, {b}',
                          font=small, fill=second, anchor='lm')
    captions.text((16, 347), '绿色为可走脚点；白线与上列坐标为通行实测。坐标沿世界左上原点，局部放大 2 倍。',
                  font=small, fill='#9fbbca', anchor='lm')
    details.save(HERE / 'passages.png')


if __name__ == '__main__':
    layers = read_scene()
    masks = {k: Image.open(HERE / fname) for k, fname in data['masks'].items()}
    assert not ImageChops.subtract(masks['broken'], masks['repaired']).getbbox()
    # Check the actual plank alpha, independent of the rectangular exclusion.
    deck = scene.empty()
    for art, i, j in scene.groups['bridge'][1:]:
        deck.alpha_composite(art, (i+120, j+218))
    assert deck.getchannel('A').crop((180, 462, 208, 472)).getextrema() == (0, 0)
    deck.alpha_composite(Image.open(HERE.parent / 'bridge/town_bridge_open.png'), (120, 218))
    assert deck.getchannel('A').crop((146, 462, 238, 472)).getextrema() == (255, 255)
    rows = [dict(id=name, type='facility', x=x, y=0) for name, x in [('first', 8), ('second', 12)]]
    assert nearby(10, 0, rows=rows) == 'first' and nearby(11, 0, rows=rows) == 'second'
    results = {key: test_mask(key, mask, layers) for key, mask in masks.items()}
    diagnostic(**masks)
    files = ['nav.json', *data['masks'].values(), 'diagnostic.png', 'passages.png']
    save_json(HERE / 'validation.json', dict(states=results, blocked=forbidden,
              testPaths=dict(wall=wall, repairedWest=west), sha256={f: sha(HERE / f) for f in files}))
    print('PASS: all passable feet connected, both states,', len(items), 'triggers,',
          len(forbidden), 'negative probes per mask;', {k: v['reachable'] for k, v in results.items()})

