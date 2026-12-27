"""P61 · Rebuild the runtime sheet from editable Tiled layers and check P42 masks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from PIL import Image, ImageChops

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[4]
ART = BASE / 'Art'
TMP = ROOT / '.agents/tmp/p4-prep-p61/rebuild'
MAP = BASE / 'Source/Mist.tmx'
MASKS = BASE.parent / 'P42/Masks'
SIZE = (640, 360)


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def same(pic, ref, label):
    check(pic.mode == ref.mode and pic.size == ref.size and pic.tobytes() == ref.tobytes(), label)


def inputs():
    for item in (BASE / 'inputs.sha256').read_text().splitlines():
        digest, filename = item.split('  ', 1)
        check(sha256((ROOT / filename).read_bytes()).hexdigest() == digest, filename)
    return json.loads((MASKS / 'mist-hotspots.json').read_text(encoding='utf-8-sig'))


def render(tiled, key, layers=()):
    dst = TMP / (key + '.png')
    cmd = [tiled, '--no-smoothing']
    if layers:
        cmd.append('--ignore-visibility')
    for name in layers:
        cmd += ['--show-layer', name]
    subprocess.run(cmd + [MAP, dst], check=True)
    return Image.open(dst).convert('RGBA')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tiled', default='C:/Program Files/Tiled/tmxrasterizer.exe')
    parser.add_argument('--export', action='store_true', help='write new atlas and initial view after checks')
    args = parser.parse_args()
    TMP.mkdir(parents=True, exist_ok=True)
    anchors = inputs()
    ix = json.loads((ART / 'index.json').read_text(encoding='utf-8'))
    points = {obj.get('name'): [int(obj.get(k)) for k in ('x','y')]
              for obj in ET.parse(MAP).findall('objectgroup/object')}
    check(points == ix['anchors'] == dict(arrival=anchors['arrival'], **anchors['sites']), 'P42 anchors')
    check(ix['mapId'] == anchors['mapId'] and ix['origin'] == 'top-left' and
          tuple(ix['mapSize']) == SIZE and ix['grid'] == [3,3], 'P42 map metadata')
    atlas = Image.new('RGBA', (1920,1080))
    tiles, names = [], []
    for i, cell in enumerate(ix['cells']):
        x, y = (i % 3) * 640, (i // 3) * 360
        check(cell['id'] == i and cell['rect'] == [x,y,640,360], 'UV origin or tile span')
        names.append(cell['name'])
        tile = render(args.tiled, names[-1], [names[-1]])
        check(tile.size == SIZE and tile.getchannel('A').getextrema() == ((0,255) if i else (255,255)), names[-1])
        atlas.paste(tile,(x,y))
        tiles.append(tile)
    check(len(tiles) == 9, 'required nine cells')
    for direction in ['west','east']:
        mask = Image.frombytes('L',SIZE,(MASKS / f'mist-{direction}.bytes').read_bytes())
        check(not ImageChops.subtract(mask,tiles[1].getchannel('A')).getbbox(), direction + ' floor missing')
        print(direction, mask.histogram()[255], 'walkable pixels; no holes')
    for x, y in points.values():
        check(all(not tile.crop((x-3,y-2,x+4,y+3)).getbbox() for tile in tiles[3:]), 'state covers foot')
    views = {}
    for key, route, signal in [('arrival',0,0),('cable',1,0),('reed',2,0),('short',1,1),('long',2,2)]:
        stack = [0,1,2,3+route,6+signal]
        check(stack == ix['states'][key], 'state order')
        pic = Image.new('RGBA',SIZE)
        for idx in stack:
            pic.alpha_composite(tiles[idx])
        same(pic, render(args.tiled,key,[names[i] for i in stack]), 'Tiled compositing: ' + key)
        views[key] = pic
    check(len({v.tobytes() for v in views.values()}) == 5, 'visually duplicate states')
    same(views['arrival'], render(args.tiled,'start'), 'Tiled initial state')
    for name, pic in [('mist-atlas.png',atlas),('mist.png',views['arrival'])]:
        dst = ART / name
        if args.export:
            pic.save(dst)
        same(pic,Image.open(dst), 'committed image drift: ' + name)
        print(sha256(dst.read_bytes()).hexdigest(),name)
    board = Image.new('RGB',(2*640,2*360))
    for i,key in enumerate(['cable','reed','short','long']):
        board.paste(views[key], ((i%2)*640,(i//2)*360))
    focus = Image.new('RGB',(304,336))
    for i,key in enumerate(['arrival','short','long']):
        focus.paste(views[key].crop((244,56,396,168)),(0,i*112))
        focus.paste(views[key].crop((244,0,396,56)),(152,i*112))
        focus.paste(views[key].crop((244,221,396,277)),(152,i*112+56))
    for filename, pic in [('routes.png',board), ('lamps-4x.png',focus.resize((1216,1344),0)),
                          ('arrival-2x.png',views['arrival'].resize((1280,720),0))]:
        dst = BASE / 'Preview' / filename
        if args.export:
            dst.parent.mkdir(exist_ok=True)
            pic.save(dst)
        else:
            same(pic,Image.open(dst),'preview drift: ' + filename)
    print('PASS P61: 9 layers, 5 state renders, 6 anchors, 2 masks, 3 scaled comparisons.')


if __name__ == '__main__':
    main()
