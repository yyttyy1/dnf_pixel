"""Read published files, compare independent witnesses, exercise the offline JS."""
from collections import Counter
from hashlib import sha256
import json
import subprocess
from PIL import Image, ImageDraw, ImageOps, ImageChops as C

from source import (DATA, KEY, NEXT, OUT, SIZE, SKINS, SLEEVES, SWORDS, TEMPLATE,
                    alpha, cell, delta, load, poses_in_order, read, stack)


def same(a, b):
    return a.tobytes() == b.tobytes()


def js_check(palette):
    with subprocess.Popen(['node', str(OUT / 'check.mjs')], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as child:
        for path in palette['masks']['swordsman']:
            child.stdin.write(load(OUT / path.removeprefix('P08/')).tobytes())
        child.stdin.close()
        result = child.stdout.read()
        assert child.wait() == 0
        return json.loads(result)


def matte(runs):
    buf = bytearray(256 * 192)
    for i, n in zip(runs[::2], runs[1::2], strict=True):
        buf[i:i+n] = b'\xff' * n
    return Image.frombytes('L', SIZE, bytes(buf))


def check_skin(f, masks, pieces, parts):
    regions = {p: matte(masks['P08/' + p]) for p in parts}
    assert not regions[f['sleeves']['sleeve']['back']].getbbox()
    assert regions[f['hands']].histogram()[255] >= 30
    key = f['id']
    head, eye = [alpha(im) for _, im in pieces[-4:-2]]
    # Independently validate the semantic selection: color stops are known on
    # H7; on a turning view, forward-transform the J55 authored mask itself.
    union = regions[f['body']]
    for path in [f['hands'], *f['sleeves']['base'].values()]:
        union = C.lighter(union, regions[path])
    if key in ('s1', 's2') or key.startswith('p') and key.endswith('_4'):
        old = matte(SKINS['masks']['swordsman']['J53/parts/i00/body.png'])
        cheek = old.crop((99, 72, 156, 126))
        head_box = head.getbbox()
        # Source has transparent padding; use the actual turning cell dimensions.
        width, height = {'s1': (62, 58), 's2': (71, 63)}.get(key, (70, 63))
        x, y = DATA['frames'][key]['anchors']['neck']
        target = Image.new('L', SIZE)
        target.paste(cheek.resize((width, height), Image.Resampling.NEAREST),
                     (x - width//2 - 2, y - height + 2))
        assert head_box and same(C.multiply(union, head), C.multiply(target, head)), key
        for u, v in [(126, 113), (135, 121), (144, 113)]:  # J55 eyes and mouth
            address = (x - width//2 - 2 + int((u-99+.5)*width/57),
                       y - height + 2 + int((v-72+.5)*height/54))
            assert not union.getpixel(address), (key, address)
    else:
        assert not C.multiply(union, eye).getbbox(), key
        assert C.multiply(union, head).histogram()[255] >= 500, key
    # Rolled boots and knees cross vertically during the drive. Check the actual
    # contact pixels and the boot/linen palette, not a fixed horizontal cutoff.
    for foot in f['contacts']:
        x, y = f['feet'][foot]
        assert not union.getpixel((x, y-1)), (key, foot)
    pigment = parts[f['body']].copy()
    pigment.paste((0, 0, 0, 0), (0, 0, *SIZE), C.invert(union))
    for _, rgb in pigment.crop((0, 151, 256, 192)).getcolors():
        assert not rgb[3] or bytes(rgb[:3]).hex() in {'8b3731','bf5e49','e37c63','f6936c','ffbb95','ffcba8'}, key


def verify():
    data, palette = read(OUT / 'index.json'), read(OUT / 'palette.json')
    assert dict(data, frames=[]) == dict(TEMPLATE, frames=[])
    assert palette['maps']['swordsman'] == SKINS['maps']['swordsman']
    assert palette['tones'] == SKINS['tones']
    masks = palette['masks']['swordsman']
    manifest = (NEXT / 'J46/anchors.jsonl').read_text('utf-8-sig').splitlines()
    spec = {r['key']: r for r in map(json.loads, manifest) if r['key'].startswith(KEY)}
    idle = {f['key'] for f in read(NEXT / 'J53/index.json')['frames']}
    keys = {f['key'] for f in data['frames']}
    assert len(keys) == 290 and keys == set(spec) - idle and not keys & idle
    seen, masked, digest = set(), set(), sha256()
    counters, actions, elapsed = Counter(), Counter(), Counter()
    min_delta = {'native': 99999, 'town': 99999}
    max_y = 0

    def png(path):
        assert (OUT / path).resolve().is_relative_to(OUT / 'parts')
        image = load(OUT / path)
        assert image.mode == 'RGBA' and image.size == SIZE
        assert not sum(alpha(image).histogram()[1:255])
        assert bool(image.getbbox()) == (path != 'parts/none.png'), path
        seen.add(path)
        return image

    empty = png('parts/none.png')
    for f, row in zip(data['frames'], poses_in_order(), strict=True):
        code, original, _, pieces, *_ = row
        assert f['id'] == code and f['key'] == KEY + code
        actions[code[0]] += 1
        s, q = DATA['frames'][code], spec[f['key']]
        assert f['slot'] == s['slot'] == q['slot'] and q['foot'] == data['ground']
        assert f['gripMain'] == q['gripMain'] and f['gripOff'] is q['gripOff'] is None
        assert not f['weaponBehind'] and f['hitstopMs'] == 0
        assert f['ms'] == elapsed[f['clip']] and f['dx'] == s['dx']
        assert f['holdMs'] == f['durationMs'] == s['hold_ms']
        elapsed[f['clip']] += f['holdMs']
        feet = {k: s['anchors'][k] for k in ('heel.L', 'heel.R', 'ball.L', 'ball.R')}
        assert f['feet'] == feet and f['contacts'] == s['contacts']
        paths = [f['body'], f['hands'], *(p for v in f['sleeves'].values() for p in v.values())]
        parts = {p: png(p) for p in paths}
        masked.update('P08/' + p for p in paths)
        body, hand = parts[f['body']], parts[f['hands']]
        check_skin(f, masks, pieces, parts)
        assert same(hand, pieces[-1][1]) and hand.getpixel(tuple(f['gripMain']))[3]
        for foot in f['contacts']:
            x, y = feet[foot]
            assert y == (180 if foot.endswith('R') else 179)
            assert body.getpixel((x, y-1))[3] and ImageOps.mirror(body).getpixel((255-x, y-1))[3]
            counters['soleContacts'] += 1
        if not f['contacts']:
            counters['airborneFrames'] += 1
        blades = {'none': empty}
        assert f['weapons']['none'] == dict(image='parts/none.png', guard=None, tip=None, pommel=None)
        for name in SWORDS:
            weapon = f['weapons'][name]
            assert weapon['guard'] == q['guard'] and weapon['pommel'] == q['pommel']
            blade = blades[name] = png(weapon['image'])
            left, top, right, bottom = blade.getbbox()
            assert 0 < left < right < 256 and 0 < top < bottom <= 178
            max_y = max(max_y, bottom - 1)
            flip, connected = ImageOps.mirror(blade), alpha(blade)
            for x, y in (f['gripMain'], weapon['guard'], weapon['pommel'], weapon['tip']):
                assert connected.getpixel((x, y)) and flip.getpixel((255-x, y)) == blade.getpixel((x, y))
                counters['weaponAnchors'] += 1
            ImageDraw.floodfill(connected, tuple(f['gripMain']), 127)
            assert not connected.histogram()[255], (code, name)
            counters['connectedSwords'] += 1
        views = {}
        for look in SLEEVES:
            back, front = [parts[f['sleeves'][look][tag]] for tag in ('back', 'front')]
            bare = stack(body, back, front, hand)
            old = stack(body, back, pieces[-2][1], front, hand)
            assert same(old, cell(look, f['slot'])), (code, look)
            if look == 'base':
                # Completely independent replay, omit only the original steel paint call.
                assert same(old, original)
                assert same(bare, stack(*(im for part, im in pieces if part != 'Weapon'))), code
            else:
                # A change of look may never bring any steel back into the hidden knee.
                hidden = C.multiply(alpha(pieces[-2][1]), alpha(hand).point(lambda v: 255-v))
                changed = delta(views['base', 'none'], bare)
                shoulder = s['anchors']['shoulder.R']
                elbow = s['anchors']['elbow.R']
                allowed = Image.new('L', SIZE)
                ImageDraw.Draw(allowed).rectangle((min(shoulder[0], elbow[0])-12, min(shoulder[1], elbow[1])-12,
                                                   max(shoulder[0], elbow[0])+12, max(shoulder[1], elbow[1])+12), 255)
                assert not C.subtract(C.multiply(hidden, changed), allowed).getbbox()
            counters['upstreamRecompositions'] += 1
            cover = C.lighter(alpha(hand), alpha(front))
            for name, blade in blades.items():
                layers = (body, back, blade, front, hand)
                view = views[look, name] = stack(*layers)
                mirror = stack(*(ImageOps.mirror(im) for im in layers))
                assert same(mirror, ImageOps.mirror(view))
                expected = bare.copy()
                expected.paste(blade, mask=C.subtract(alpha(blade), cover))
                assert same(view, expected), (code, name)
                if name != 'none':
                    assert not same(view, bare)
                digest.update(view.tobytes())
                digest.update(mirror.tobytes())
                counters['mirrorPairs'] += 1
        for kind in ('native', 'town'):
            scaled = {k: v if kind == 'native' else v.resize((112, 84), Image.Resampling.NEAREST)
                      for k, v in views.items()}
            assert len({v.tobytes() for v in scaled.values()}) == 10, (code, kind)
            changes = [delta(scaled['base', k], scaled['sleeve', k]).histogram()[255] for k in blades]
            min_delta[kind] = min(min_delta[kind], *changes)
    assert masked == set(masks) and len(masked) == 1740
    assert len(seen) == 2901 and seen == {p.relative_to(OUT).as_posix() for p in (OUT/'parts').rglob('*.png')}
    assert elapsed['w'] == 1200 and elapsed['r'] == 420
    assert len(elapsed) == 59
    with Image.open(OUT / 'walk.apng') as animation:
        assert animation.n_frames == 24
        for i in range(24):
            animation.seek(i)
            assert animation.info['duration'] == 50
    report = dict(keys=len(keys), actions=actions, clips=len(elapsed), png=len(seen), **counters,
                  maxSwordY=max_y, minSleeveChangedPx=min_delta, offline=js_check(palette),
                  rgbaSha256=digest.hexdigest(),
                  sha256={p: sha256((OUT / p).read_bytes()).hexdigest() for p in
                          ('index.json', 'index.js', 'palette.json', 'palette.js', 'compare.png', 'details.png', 'walk.apng')})
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8', newline='\n')
    print({k: v for k, v in report.items() if k != 'sha256'})


if __name__ == '__main__':
    verify()
