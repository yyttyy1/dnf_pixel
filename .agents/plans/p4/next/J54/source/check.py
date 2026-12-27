"""Read back J54 layers, compare to native C3 and produce 1× and 4× contact sheets."""
import json
from functools import lru_cache
from hashlib import sha256
from PIL import Image, ImageChops
from build import OUT, J38, J48, C3, C, VIEWS, ITEMS, N, MS, NN, base_pose, render, signal


def dump(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n',
                            encoding='utf8', newline='\n')


def read(file):
    return json.loads(file.read_text(encoding='utf8'))


seen = set()


@lru_cache(maxsize=70)
def layer(name):
    file = OUT / name
    assert file.resolve().is_relative_to(OUT / 'layers') and file.suffix == '.png'
    seen.add(name)
    with Image.open(file) as m:
        assert m.mode == 'RGBA' and m.size == (256, 192)
        assert not any(m.getchannel(3).histogram()[1:255]), name
        return m.copy()


def verify():
    book = read(OUT / 'index.json')
    script = (OUT / 'index.js').read_text(encoding='utf8').strip()
    assert script.startswith('window.J54 = ') and script.endswith(';')
    assert json.loads(script[len('window.J54 = '):-1]) == book
    default = read(J48 / 'index.json')
    for field in ('width', 'height', 'pivot', 'ground', 'weapons'):
        assert book[field] == default[field]
    frames = book['frames']
    assert N == 60 and MS == 100 and len(frames) == len({r['id'] for r in frames}) == 240
    assert not {r['key'] for r in frames}.intersection(r['key'] for r in default['frames'])
    assert {r['view'] for r in frames} == set(VIEWS)
    inputs = [J38 / 'source/poses.py', J38 / 'source/idle_layers.py',
              J48 / 'source/staves.py', J48 / 'index.json', C3 / 'source/model.py',
              *(signal.S / name for name in ['idle.py', 'anchors.json', 'keys.json', 'C3.ora'])]
    sheet = Image.new('RGBA', (448, 480), '#29374e')
    counts = {k: [] for k in ITEMS if k != 'none'}
    exposures = {}
    for column, (view, source) in enumerate(VIEWS.items()):
        rows = [r for r in frames if r['view'] == view]
        assert [r['ms'] for r in rows] == list(range(0, 6000, 100))
        pose = base_pose(view)
        _, stack, joints = pose
        if view != 'left':
            inputs += [C3 / source / 'Full.png', C3 / source / 'anchors.json']
            anchors = read(C3 / source / 'anchors.json')
            assert anchors['grip'] == rows[0]['gripMain'] and anchors['joints'] == joints
        unarmed = set()
        for i, row in enumerate(rows):
            key = f'summoner/town/idle-{view}/{i:02}'
            assert set(row) == set(default['frames'][0]) | {'view'}
            assert row['id'] == row['key'] == key and row['clip'] == 'idle-' + view
            assert row['action'] == 'idle' and row['dx'] == 0 and row['durationMs'] == MS
            assert row['side'] == (-1 if view in ('back', 'left') else 1)
            assert set(row['weapons']) == set(ITEMS) and row['gripOff'] is None
            body, front = layer(row['body']), layer(row['hands'])
            _, _, _, meta, parts, spirit = render(pose, view, i)
            grip = tuple(row['gripMain'])
            assert grip == meta['grip'] and tuple(row['gesture']) == meta['gesture']
            assert row['turn'] == meta['weaponTurnDeg']
            assert front.getpixel(grip) == parts['palm'].getpixel(grip) and front.getpixel(grip)[3]
            # Independent of the split: remove focus from the native stack, then compare.
            bare = C.union(parts[n] for n in stack if n != 'focus')
            assert not ImageChops.multiply(bare.getchannel(3), spirit.getchannel(3)).getbbox()
            unarmed.add(sha256(bare.tobytes()).digest())
            for sole in ('nearSole', 'farSole'):
                x, y = joints[sole]
                assert bare.getpixel((x, y - 1))[3] and not bare.getpixel((x, y))[3], key
            silhouettes, variants = set(), set()
            for line, (name, item) in enumerate(row['weapons'].items()):
                m = layer(item['image'])
                result = C.union((body, m, front))
                variants.add(sha256(result.tobytes()).digest())
                assert result.getpixel(grip) == parts['palm'].getpixel(grip), key
                if i == 0:
                    sheet.alpha_composite(result.crop((72, 92, 184, 188)), (112 * column, 96 * line))
                if name == 'none':
                    assert item['tip'] == item['bow'] == item['teeth'] == None
                    assert m.tobytes() == bytes(256 * 192 * 4)
                    assert result.tobytes() == C.union((bare, spirit)).tobytes()
                    continue
                x, y, r, b = m.getbbox()
                assert 0 < x < r < 256 and 0 < y < b < 180 and m.getpixel(grip)[3]
                assert not ImageChops.multiply(m.getchannel(3), spirit.getchannel(3)).getbbox()
                mask = ImageChops.subtract(m.getchannel(3), front.getchannel(3))
                assert item['bow'] == item['tip'] and mask.getpixel(tuple(item['tip']))
                tx, ty = item['teeth']
                assert m.crop((tx - 1, ty - 1, tx + 2, ty + 2)).getbbox()
                silhouettes.add(sha256(mask.tobytes()).digest())
                counts[name].append(mask.histogram()[255])
                assert counts[name][-1] >= 100
                if name == 'worn_staff':
                    assert m.tobytes() == parts['focus'].tobytes()
                    assert result.tobytes() == C.union([parts[n] for n in stack] + [spirit]).tobytes()
                    if i == 0 and view != 'left':
                        with Image.open(C3 / source / 'Full.png') as original:
                            assert C.union((original.convert('RGBA'), spirit)).tobytes() == result.tobytes()
            assert len(silhouettes) == 4 and len(variants) == 5
        first, last = rows[0], rows[-1]
        assert (first['body'], first['hands'], first['weapons']) == (last['body'], last['hands'], last['weapons'])
        exposures[view] = len(unarmed)
        assert len(unarmed) >= 3
    assert seen == {p.relative_to(OUT).as_posix() for p in (OUT / 'layers').rglob('*.png')}
    report = dict(views=list(VIEWS), frames=len(frames), pngs=len(seen), compositions=len(frames)*len(ITEMS),
                  uniqueBodyPoses=exposures, nativeFirstFrame=['front', 'side', 'back'],
                  gripCovered=True, feetPlanted=True, loopSeamExact=True, emptyExact=True,
                  spiritOverlap=0, weaponSilhouettes=4, minVisiblePixels={k:min(v) for k,v in counts.items()})
    dump('inputs.json', {p.relative_to(OUT.parents[3]).as_posix(): sha256(p.read_bytes()).hexdigest()
                         for p in sorted(set(inputs))})
    dump('checks.json', report)
    sheet.save(OUT / 'review.png')
    sheet.resize((sheet.width * 4, sheet.height * 4), NN).save(OUT / 'review-4x.png')
    print(report)


if __name__ == '__main__':
    verify()
