"""Rebuild the bridge from handed-off RGBA images, then check both states."""
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from PIL import Image

sys.dont_write_bytecode = True
import paint

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1] / 'tiled-scaffold'))
import check_scaffold as sc

SIZE = (640, 360)
GAP = (60, 240, 88, 257)
WALK = (28, 240, 118, 257)
DETAIL = (20, 222, 132, 270)


def rgba():
    return Image.new('RGBA', SIZE)


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def put_json(name, data):
    (ROOT / name).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def pixels(im):
    a = im.getchannel('A')
    x0, y0, x1, y1 = a.getbbox()
    return {(x,y) for x in range(x0,x1) for y in range(y0,y1) if a.getpixel((x,y))}


def read_parts():
    rows = json.loads((ROOT / 'placement.json').read_bytes())
    base, top, damage, deck, update = (rgba() for _ in range(5))
    info = {}
    for row, (file, name, original) in zip(rows, paint.parts(), strict=True):
        assert row['file'] == file and row['layer'] == name and name in sc.LAYERS
        x, y = row['x'], row['y']
        with Image.open(ROOT / file) as part:
            assert part.format == 'PNG' and part.mode == 'RGBA'
            assert all(a or (r,g,b)==(0,0,0) for r,g,b,a in part.get_flattened_data())
            assert 0 <= x <= 640-part.width and 0 <= y <= 360-part.height
            if name.startswith('15_'):
                assert (x,y)==(0,0) and part.size==SIZE
            placed = rgba()
            placed.paste(part, (x,y))
        assert placed.tobytes() == original.tobytes(), file
        p = pixels(placed)
        assert p
        info[file] = {'bboxExclusive':placed.getbbox(), 'pixels':len(p)}
        if name.startswith('15_'):
            update.alpha_composite(placed)
        else:
            base.alpha_composite(placed)
        if name.startswith(('07_', '09_')):
            top.alpha_composite(placed)
        if file == 'bridge-break.png':
            damage.alpha_composite(placed)
        elif name.startswith('08_'):
            deck.alpha_composite(placed)
    return base, top, damage, deck, update, info


def check_layout(base, top, damage, deck, update):
    root = ET.parse(sc.SOURCE).getroot()
    groups = {g.get('name'):{o.get('name'):o for o in g.findall('object')}
              for g in root.findall('objectgroup')}
    args = sc.check_layout(groups)
    assert args[2]['bridge'] == (108,112)
    result = {}
    reachable = []
    for repaired, state, station in ((False,'broken',(124,248)), (True,'open',(108,248))):
        reached, targets = sc.flood(*args, repaired)
        x, y = targets['bridge']
        assert (x,360-y) == station
        points = {(x,360-y) for x,y in reached}
        reachable.append(points)
        assert (124,248) in points and ((108,248) in points)==repaired
        assert all(((x,y) in points)==repaired for x in range(28,124) for y in range(240,257))
        standing = {(x,y) for x,y in pixels(top) if x<68}
        assert not standing.intersection(points)
        result[state] = {'reachable':len(points), 'triggers':len(targets), 'nearestBridge':station,
                         'standingPostOverlap':0,
                         'insetHardwareOnWalkable':len(pixels(top).intersection(points))}
    assert pixels(damage) <= {(x,y) for x,y in pixels(update) if update.getpixel((x,y))[3]==255}
    assert not pixels(base).intersection(reachable[0])
    assert not top.crop(WALK).getbbox()
    assert not base.crop(GAP).getbbox()
    assert update.crop((60,237,88,260)).getchannel('A').getextrema() == (255,255)
    for im in (deck, Image.alpha_composite(base, update)):
        assert im.crop((93,240,118,257)).getchannel('A').getextrema() == (255,255)
    assert Image.alpha_composite(deck, update).crop(WALK).getchannel('A').getextrema()==(255,255)
    assert not base.getpixel((124,248))[3] and not update.getpixel((124,248))[3]
    assert not update.getpixel((108,248))[3] and deck.getpixel((108,248))[3]==255
    result.update(addedReachable=len(reachable[1]-reachable[0]), waterVisibleWhenBroken=28*17,
                  fullyCoveredGapWithEdges=28*23, fullyReplacedSplinters=len(pixels(damage)),
                  fixedHardwareInFootStrip=0, continuousDeck=90*17)
    return result


def previews(base, update):
    terrain = ROOT.parent / 'terrain'
    sys.path.insert(0, str(terrain))
    from brushes import WATER
    source = terrain / 'preview.png'
    snapshot = digest(source)
    with Image.open(source) as background:
        bg = background.convert('RGBA')
    assert bg.size == SIZE and bg.getchannel('A').getextrema() == (255,255)
    closed = Image.alpha_composite(bg, base)
    opened = Image.alpha_composite(closed, update)
    assert closed.crop(GAP).tobytes() == bg.crop(GAP).tobytes()
    assert set(bg.crop(GAP).get_flattened_data()) <= set(WATER)
    assert not set(opened.crop(GAP).get_flattened_data()).intersection(WATER)
    for file, im in [('broken',closed),('repaired',opened)]:
        im.save(ROOT / f'preview-{file}.png')
    composite = Image.new('RGBA', (112,96))
    for j, im in enumerate((closed, opened)):
        composite.paste(im.crop(DETAIL), (0,48*j))
    for n in (1,4,8):
        composite.resize((112*n,96*n), Image.Resampling.NEAREST).save(ROOT/f'proof-{n}x.png')
    # Profile edge coverage separately from the approved terrain context.
    edges = Image.new('RGBA',(112*3,96))
    for j, color in enumerate(('#372844','#ffe9be')):
        for i, im in enumerate((base, update, Image.alpha_composite(base, update))):
            mat = Image.new('RGBA', (112,48),color)
            mat.alpha_composite(im.crop(DETAIL))
            edges.paste(mat, (112*i,48*j))
    edges.resize((1344,384), Image.Resampling.NEAREST).save(ROOT/'alpha-4x.png')
    assert digest(source) == snapshot
    return snapshot


if __name__ == '__main__':
    base, top, damage, deck, update, info = read_parts()
    checks = check_layout(base, top, damage, deck, update)
    source = previews(base, update)
    put_json('measurements.json', {'sourceTerrainPreviewSHA256':source, 'parts':info,'checks':checks})
    put_json('sha256.json',{name:digest(ROOT/name) for name in ['placement.json', *info]})
    print(json.dumps(checks))
