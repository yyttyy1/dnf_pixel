"""Verify delivered art directly; Pillow only, no running game or Blender required."""
import io
import json
import math
import sys
import xml.etree.ElementTree as ET
import zipfile
from copy import deepcopy
from PIL import Image, ImageChops, ImageFilter, ImageSequence

from build import sha, stage
from motion import COUNT, OUT, REF, SLOTS, SOCKETS, TICK, TMP
from review import REVIEW, NEAREST, cells


def load(p):
    return json.loads(p.read_text('utf8'))


def merge_ora():
    with zipfile.ZipFile(OUT / 'layers/06A.ora') as z:
        root = ET.fromstring(z.read('stack.xml'))
        layers = {n.get('name'): Image.open(io.BytesIO(z.read(n.get('src')))).convert('RGBA')
                  for n in root.findall('./stack/layer')}
        assert list(layers) == ['pixel finish'] + [s[0] for s in SLOTS['06A']]
        merged = Image.new('RGBA', (64 * COUNT, 64))
        for part in reversed(layers.values()):
            merged.alpha_composite(part)
        assert merged.tobytes() == Image.open(io.BytesIO(z.read('mergedimage.png'))).tobytes()
        return layers, merged


def validate(tag, atlas, data):
    assert data['npc'] == 'guard' and data['name'] == '青棠' and data['skin'] == tag
    assert data['worldFoot'] == [756, 676] and data['footEdge'] == [32, 58]
    assert data['frameMs'] == TICK and data['durationMs'] == COUNT * TICK and data['repeat']
    assert data['cell'] == [64, 64] and len(data['frames']) == COUNT
    assert atlas.mode == 'RGBA' and atlas.size == (COUNT * 64, 64)
    assert set(atlas.getchannel(3).tobytes()) == {0, 255}
    ref = Image.open(REF / f'sprites/{tag}.png').convert('RGBA')
    for i, row in enumerate(data['frames']):
        rect = (64 * i, 0, 64 * (i + 1), 64)
        frame = atlas.crop(rect)
        assert row['index'] == i and row['ms'] == TICK and row['blenderFrame'] == 3 * i
        assert set(row['sockets']) == set(data['socketParts'])
        assert list(frame.getbbox()) == row['bounds']
        l, t, r, b = row['bounds']
        assert l >= 1 and t >= 2 and r <= 63 and b == 58
        if i in (0, 23):
            assert frame.tobytes() == ref.tobytes()
        assert frame.crop((0, 57, 64, 64)).tobytes() == ref.crop((0, 57, 64, 64)).tobytes()
        if tag == '06A':
            assert frame.tobytes() == Image.open(OUT / f'frames/06A/{i:02}.png').tobytes()


def contacts(layers, data):
    assert data['socketParts'] == {name: item[0] for name, item in SOCKETS['06A'].items()}
    stats = {'shield': [], 'sword': [], 'neck': [], 'plume': []}
    for i, row in enumerate(data['frames']):
        box = (64 * i, 0, 64 * (i + 1), 64)
        masks = {slot: layer.crop(box).getchannel(3) for slot, layer in layers.items()}
        for boot in ('boot.L', 'boot.R'):
            assert layers[boot].crop(box).tobytes() == layers[boot].crop((0, 0, 64, 64)).tobytes()
        def overlap(a, b, near=False):
            mask = masks[a].filter(ImageFilter.MaxFilter(3)) if near else masks[a]
            return ImageChops.multiply(mask, masks[b]).histogram()[255]
        stats['sword'].append(overlap('sword', 'cuirass'))
        stats['shield'].append(overlap('shield', 'cuirass'))
        stats['neck'].append(overlap('face', 'cuirass'))
        stats['plume'].append(overlap('plume', 'helm', True))
        assert not overlap('sword', 'helm', True) and not overlap('sword', 'face', True)
        assert overlap('cuirass', 'boot.L') and overlap('cuirass', 'boot.R')
        sockets = row['sockets']
        for name, (x, y) in sockets.items():
            assert 0 <= x < 64 and 0 <= y < 64
            assert masks[data['socketParts'][name]].getpixel((round(x), round(y)))
        assert masks['cuirass'].getpixel(tuple(map(round, sockets['shoulder'])))
        # A gauntlet can reach past the cuff, but there must be a real overlap at the hand.
        x, y = map(round, sockets['grip'])
        contact = ImageChops.multiply(masks['cuirass'], masks['sword'])
        assert contact.crop((x - 3, y - 3, x + 4, y + 4)).getbbox()
        for a, b in [('grip', 'tip'), ('grip', 'guard'), ('support', 'bell')]:
            base = math.dist(SOCKETS['06A'][a][1:], SOCKETS['06A'][b][1:])
            assert abs(math.dist(sockets[a], sockets[b]) - base) < .01
    minimums = {k: min(v) for k, v in stats.items()}
    assert all(minimums.values())
    return minimums


def decode(path):
    frames = []
    with Image.open(path) as im:
        assert im.info['loop'] == 0
        for f in ImageSequence.Iterator(im):
            ms = f.info['duration']
            assert ms >= TICK and ms % TICK == 0
            frames.extend([f.convert('RGBA')] * int(ms / TICK))
    return frames


def review(a, b):
    duo, gif, switch = [decode(REVIEW / p) for p in ('costumes.png', '06A.gif', 'switch.png')]
    assert len(duo) == len(gif) == COUNT and len(switch) == COUNT * 2
    for i in range(COUNT):
        assert gif[i].tobytes() == a[i].tobytes()
        for j, art in enumerate((b[i], a[i])):
            panel = duo[i].crop((12 + j * 272, 12, 268 + j * 272, 268))
            expected = Image.new('RGBA', (64, 64), '#d0c9b6' if not j else '#ebdabd')
            expected.alpha_composite(art)
            assert panel.tobytes() == expected.resize((256, 256), NEAREST).tobytes()
    canvas = Image.open(TMP / 'town_base.bytes').convert('RGBA').crop((724, 618, 788, 682))
    for tick, scene in enumerate(switch):
        # Sample both boundaries and every pixel (opaque and clear) against J26.
        art = (a if 12 <= tick < 36 else b)[(tick + 15) % COUNT]
        background = canvas.resize((128, 128), NEAREST)
        shadow = Image.new('RGBA', (128, 128))
        for rect in [(44, 111, 84, 119), (38, 113, 90, 117)]:
            shadow.paste((55, 35, 37, 82), rect)
        background.alpha_composite(shadow)
        background.alpha_composite(art.resize((128, 128), NEAREST))
        assert scene.crop((92, 70, 220, 198)).tobytes() == background.tobytes(), tick


def reject_faults(a, info, layers):
    alpha, foot, wrong = a.copy(), a.copy(), deepcopy(info)
    alpha.putpixel((10, 10), (0, 0, 0, 64))
    foot.putpixel((64 * 5 + 26, 57), (0, 0, 0, 0))
    wrong['frames'][5]['sockets']['grip'] = [1, 1]
    cases = {
        'wrong NPC': lambda: validate('06A', a, dict(info, npc='mage')),
        'wrong slot': lambda: validate('06A', a, dict(info, skin='06B')),
        'shifted origin': lambda: validate('06A', a, dict(info, footEdge=[33, 58])),
        'short strip': lambda: validate('06A', a.crop((0, 0, 64 * 23, 64)), info),
        'half alpha': lambda: validate('06A', alpha, info),
        'moving shoe': lambda: validate('06A', foot, info),
        'loose grip': lambda: contacts(layers, wrong),
        'clock': lambda: validate('06A', a, dict(info, frameMs=125)),
    }
    for reason, exercise in cases.items():
        try:
            exercise()
        except AssertionError:
            continue
        raise ValueError('Invalid fixture accepted: ' + reason)
    return len(cases)


def main():
    if not __debug__:
        raise RuntimeError('Run without -O')
    inputs = stage()
    a, b = OUT / 'atlas/06A.png', TMP / '06B.png'
    info = load(OUT / 'timing/06A.json')
    atlas = Image.open(a)
    layers, merged = merge_ora()
    assert merged.tobytes() == atlas.tobytes()
    assert sha(a) == 'fab6093fbebdfdb57e44e2b034139333352d95fc0f0e03b9c56b975173dbc9fb'
    validate('06A', atlas, info)
    validate('06B', Image.open(b), load(TMP / '06B.json'))
    count = reject_faults(atlas, info, layers)
    print('Invalid fixtures rejected:', count)
    print('Minimum contact (pixels):', contacts(layers, info))
    review(cells(a), cells(b))
    print('OK 24+24 frames, 48 costume ticks; label gap:', 1 + min(f['bounds'][1] for f in info['frames']))
    outputs = {p.relative_to(OUT).as_posix(): sha(p) for p in sorted(OUT.rglob('*'))
               if p.is_file() and p.name not in ('progress.md', 'sha256.json') and '__pycache__' not in p.parts}
    record = dict(inputs=inputs, outputs=outputs)
    seal = OUT / 'sha256.json'
    if sys.argv[1:] == ['--seal']:
        seal.write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
    assert load(seal) == record, 'P62 checksum mismatch'
    print('OK SHA256:', len(inputs), 'inputs;', len(outputs), 'outputs')


if __name__ == '__main__':
    main()
