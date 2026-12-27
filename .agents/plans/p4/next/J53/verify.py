"""Read back J53 and check the authored frame, hand occlusion and both directions."""
import json
from hashlib import sha256
from PIL import Image, ImageChops as C, ImageOps
from build import OUT, J47, I1, SIZE, TOWN, SOURCE, read, load, cell


def same(a, b):
    return a.mode == b.mode and a.size == b.size and a.tobytes() == b.tobytes()


def compose(layers, flipped=False):
    im = Image.new('RGBA', SIZE)
    for layer in layers:
        im.alpha_composite(ImageOps.mirror(layer) if flipped else layer)
    return im


def verify():
    data = read(OUT / 'index.json')
    code = (OUT / 'index.js').read_text('utf8').strip()
    assert code.startswith('window.J53 = ') and code.endswith(';')
    assert json.loads(code[len('window.J53 = '):-1]) == data
    frames = data['frames']
    src = read(J47 / 'index.json')
    assert dict(data, frames=[]) == dict(src, frames=[])
    assert dict(frames[0], durationMs=None) == dict(src['frames'][0], durationMs=None)
    assert [f['id'] for f in frames] == [f'i0{i}' for i in range(6)]
    actor = TOWN.parents[4] / 'Assets/Art/Characters/Swordsman/IdleV2'
    clock = read(actor / 'provenance.json')
    assert [f['durationMs'] for f in frames] == clock['durationsMs']
    weapons = [k['id'] for k in data['weapons']]
    sleeves = [k['id'] for k in data['sleeves']]
    seen, images = set(), {}
    digest = sha256()
    time = point_count = 0
    records = []

    def png(path):
        assert (OUT / path).resolve().is_relative_to(OUT / 'parts')
        im = load(OUT / path)
        assert im.size == SIZE and im.mode == 'RGBA'
        assert not sum(im.getchannel('A').histogram()[1:255]), path
        if path.startswith('parts/i00/'):
            assert same(im, load(J47 / path)), path
        seen.add(path)
        return im

    for i, f in enumerate(frames):
        key = f['id']
        assert f['ms'] == time and f['holdMs'] == f['durationMs']
        assert not f['hitstopMs'] and not f['weaponBehind'] and f['gripOff'] is None
        assert f['feet'] == frames[0]['feet'] and f['key'] == f'swordsman/town/{key}'
        assert set(f['weapons']) == set(weapons) and set(f['sleeves']) == set(sleeves)
        time += f['durationMs']
        original = Image.new('RGBA', SIZE)
        original.paste(load(actor / f'hero_idle_{i}.png'), (64, 64))
        assert same(original, cell(key, 'base')), key
        a = SOURCE['frames'][key]['anchors']
        grip = f['gripMain']
        assert grip == a['Grip_Main']
        dy = grip[1] - frames[0]['gripMain'][1]
        body, hand = png(f['body']), png(f['hands'])
        assert hand.getpixel(grip)[3] == 255
        blades = {w: png(f['weapons'][w]['image']) for w in weapons}
        assert not blades['none'].getbbox()
        for w, blade in blades.items():
            if w == 'none':
                continue
            info = f['weapons'][w]
            assert same(blade, C.offset(load(I1 / f'parts/{w}.png'), 0, dy))
            assert info['guard'] == a['Guard']
            left, top, right, bottom = blade.getbbox()
            assert 0 < left < right < SIZE[0] and 0 < top < bottom < SIZE[1]
            mirror = ImageOps.mirror(blade)
            for x, y in (grip, info['guard'], info['tip'], info['pommel']):
                assert blade.getpixel((x, y))[3] == 255
                assert mirror.getpixel((255 - x, y)) == blade.getpixel((x, y))
                point_count += 1

        for s in sleeves:
            back, front = [png(f['sleeves'][s][k]) for k in ('back', 'front')]
            bare = compose([body, back, front, hand])
            # Outside the original sword and its repaired knee/boot footprint,
            # every channel must match the authored pose, including the blink.
            delta = C.difference(bare, cell(key, s))
            footprint = cell(key, 'masks/Weapon')
            footprint.paste(255, (116, 150, 140, 180))
            delta.paste((0, 0, 0, 0), mask=footprint, box=(0, 0, *SIZE))
            assert not delta.getbbox(alpha_only=False), (key, s)
            if i:
                assert same(bare.crop((0, 156, 256, 192)), images[0, s, 'none'].crop((0, 156, 256, 192)))
            for w, blade in blades.items():
                parts = [body, back, blade, front, hand]
                view = images[i, s, w] = compose(parts)
                mirror = compose(parts, True)
                assert same(ImageOps.mirror(view), mirror)
                if w == 'none':
                    assert same(view, bare)
                else:
                    # Rebuild independently with the visible-only blade mask.
                    check = bare.copy()
                    cover = C.lighter(front.getchannel('A'), hand.getchannel('A'))
                    check.paste(blade, mask=C.subtract(blade.getchannel('A'), cover))
                    assert same(view, check) and not same(view, bare), (key, s, w)
                    if not i and s == 'base':
                        assert same(view, load(I1 / f'held/{w}.png')), w
                digest.update(view.tobytes())
                digest.update(mirror.tobytes())
        for w in weapons:
            delta = C.difference(images[i, 'base', w], images[i, 'sleeve', w])
            assert delta.getbbox(alpha_only=False) and delta.getbbox(alpha_only=False)[3] <= 156
        records.append({'id': key, 'ms': f['ms'], 'durationMs': f['durationMs'], 'gripMain': grip})

    assert time == clock['totalMs'] == 1680
    assert len(seen) == 61 and len(images) == 60
    assert seen == {p.relative_to(OUT).as_posix() for p in (OUT / 'parts').rglob('*.png')}
    assert len({im.tobytes() for im in images.values()}) == 60
    report = dict(durationMs=time, png=len(seen), combinations=len(images), mirrorPairs=len(images),
                  j47ExactLayers=10, originalFrames=6, i1ExactPoses=4, weaponPointChecks=point_count,
                  rgbaDigest=digest.hexdigest(), frames=records)
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', 'utf8')
    print({k: v for k, v in report.items() if k != 'frames'})
    return images


if __name__ == '__main__':
    verify()
