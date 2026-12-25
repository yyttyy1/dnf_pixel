"""Reproject existing IdleV2 frames and check them against saved native pixels. No Unity IO."""
from pathlib import Path
import csv
import difflib
import hashlib
import json
import re
from struct import pack, unpack

from PIL import Image, ImageChops, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
TRIAL = OUT.parent
ROOT = TRIAL.parents[3]
HERO = ROOT / 'Assets/Art/Characters/Swordsman'
H7 = ROOT / '.agents/art/swordsman/2026-12-25/H7/v02'
VIEW = ROOT / 'Assets/Scripts/Adventure/CombatSliceView.cs'
W, H, PPU = 1194, 672, 32
fingerprints = {}


def source(p):
    name = p.relative_to(ROOT).as_posix()
    if name not in fingerprints:
        fingerprints[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def read(p):
    return source(p).read_text(encoding='utf-8-sig')


def table(name):
    return list(csv.DictReader(read(TRIAL / (name + '.tsv')).splitlines(), delimiter='\t'))


def save(name, rows):
    with (OUT / (name + '.tsv')).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def f32(x):
    return unpack('<f', pack('<f', x))[0]


def screen(x, y):
    # CombatSliceView.Position then SceneCheck.Snap, screen coordinates are edges.
    world_x, world_y = (round(x) - W / 2) / PPU, (H / 2 - round(y)) / PPU
    return round(world_x * PPU + W / 2), round(H / 2 - world_y * PPU)


def placements(x, y, lift, margin):
    target = screen(x, f32(y - lift))[1]
    old = screen(x, f32(f32(y + 13) - lift))[1]
    simple = screen(x, f32(f32(y + margin) - lift))[1]
    fixed = screen(x, round(f32(y - lift)) + margin)[1]
    return target, old, simple, fixed


def check_sources():
    view = read(VIEW)
    probe = read(TRIAL / 'SceneCheck.cs.in')
    assert 'w=1194,h=672' in probe and 'cam.orthographicSize,h/64f' in probe
    assert 'I(v.x*32+597),I(336-v.y*32)' in probe and 'view.Draw(b,true)' in probe
    assert 'Width = 1194, Height = 672' in read(ROOT / 'Assets/Scripts/Combat/BattleSimulation.cs')
    assert 'BattleSimulation.Width / stageCamera.aspect' in read(VIEW.with_name('M3TownGame.cs'))
    assert 'PixelsPerUnit = 32' in view and 'BattleSimulation.Height / 2 - Mathf.Round(y)' in view
    assert 'bool fallback = hero.sprite == actor;' in view
    before = 'battle.Y + (fallback ? 13 : 0) - lift);'
    after = 'fallback ? Mathf.Round(battle.Y - lift) + 12f : battle.Y - lift);'
    assert view.count(before) == 1
    path = VIEW.relative_to(ROOT).as_posix()
    patch = difflib.unified_diff(view.splitlines(True), view.replace(before, after).splitlines(True),
                                 fromfile='a/' + path, tofile='b/' + path)
    (OUT / 'combat-display.patch').write_text(''.join(patch), encoding='utf-8', newline='\n')
    prefab = read(HERO / 'Hero.prefab')
    clip = read(HERO / 'HeroIdle.anim')
    frames = []
    for i in range(6):
        path = HERO / f'IdleV2/hero_idle_{i}.png'
        frame = Image.open(source(path)).convert('RGBA')
        settings = read(path.with_suffix('.png.meta'))
        for s in ['spriteMode: 1', 'filterMode: 0', 'alignment: 7',
                  'spritePivot: {x: 0.5, y: 0}', 'spritePixelsToUnits: 32']:
            assert s in settings, (path, s)
        guid = re.search(r'guid: ([a-f0-9]+)', settings)[1]
        assert guid in clip
        if i == 0:
            assert 'm_Sprite: {fileID: 21300000, guid: ' + guid in prefab
        assert frame.size == (128, 128) and {v for n, v in frame.getchannel('A').getcolors()} == {0, 255}
        frames.append(frame)
    return frames


def bottom(img, left, right, top=108):
    return top + img.getchannel('A').crop((left, top, right, img.height)).getbbox()[3]


def measure(img, flip):
    # Separate the support sole and far toe from the moving sword. Flip half-open intervals, not indices.
    def edge(a, b):
        return bottom(img, 128 - b, 128 - a) if flip else bottom(img, a, b)
    return edge(50, 60), edge(78, 84), edge(67, 74)


def native(name):
    img = Image.open(source(TRIAL / 'native' / (name + '.png'))).convert('RGB')
    assert img.size == (W, H)
    return img


def native_proof(frame, evidence):
    shots = {r['id']: r for r in table('snapshots')}
    layers = {r['id']: r for r in table('layers') if r['owner'] == 'hero'}
    assert shots.keys() == layers.keys() and len(layers) == 48
    # A red channel match also survives hurt tint (1, .36, .30). Probe all 8 painted sole pixels.
    sole, _, _ = measure(frame, False)
    indices = [x for x in range(50, 60) if frame.getpixel((x, sole - 1))[3]]
    assert indices == list(range(51, 59))
    sample = [frame.getpixel((x, sole - 1))[0] for x in indices]
    rows = []
    for name, actor in layers.items():
        assert actor['uid'] == 'hero_idle_0' and actor['flip'] == 'False'
        shot = shots[name]
        x, y, lift = [f32(float(shot[k])) for k in ('playerX', 'playerY', 'jump')]
        target, old, simple, fixed = placements(x, y, lift, 128 - sole)
        sx, sy = screen(x, y)
        assert (sx, old) == (int(actor['x']), int(actor['y']))
        assert simple == fixed and fixed - 128 + sole == target
        photo = native(name)
        # Search around the rounded logical foot, not around feet.tsv or the recorded root.
        def score(dx, row):
            return sum(abs(photo.getpixel((sx - 64 + col + dx, row))[0] - c)
                       for col, c in zip(indices, sample))
        matches = [(dx, row) for row in range(target - 4, target + 5)
                   for dx in (-1, 0, 1) if score(dx, row) == 0]
        assert matches == [(0, old - 128 + sole - 1)], (name, matches)
        last = matches[0][1]
        assert last + 1 - target == 1
        rows.append(dict(id=name, playerY=shot['playerY'], lift=shot['jump'], footX=sx, shadowY=sy,
                         targetY=target, rootY=old, soleLastRow=last, soleEdge=last + 1,
                         error=last+1-target, predictedRootY=fixed, predictedEdge=fixed-128+sole,
                         redL1_up=score(0,last-1), redL1_at=score(0,last), redL1_down=score(0,last+1),
                         flash=name in evidence['heroFlash']))
    save('native', rows)


def cases():
    rows = []
    for y in (500, 500.5, 501.5, 500.5 + 2**-15, 501.5 - 2**-15, 566.584):
        y = f32(y)
        target, old, simple, fixed = placements(280, y, 0, 12)
        rows.append(dict(float32Y=y, shadowY=target, oldEdge=old-12, numericOnlyEdge=simple-12,
                         predictedEdge=fixed-12, oldErr=old-12-target, numericOnlyErr=simple-12-target,
                         predictedErr=fixed-12-target))
    assert any(r['numericOnlyErr'] for r in rows) and not any(r['predictedErr'] for r in rows)
    save('rounding', rows)


def crosscheck_h7():
    rows = []
    for label, folder in [('A', H7), ('B', H7 / 'B')]:
        data = json.loads(read(folder / 'poses/anchors.json'))
        assert data['time_ms'] == 315 and data['root_offset'] == [0, 0] and data['ppu'] == 32
        image = Image.open(source(folder / 'pixel/LowerBody.png')).convert('RGBA')
        assert list(image.size) == data['canvas'] == [256, 192]
        for key in ('ball.R', 'ball.L'):
            x, y = data['measured'][key]
            edge = bottom(image, x, x + 1, 160)
            assert edge == y
            rows.append(dict(variant=label, ms=data['time_ms'], anchor=key, x=x, measuredEdge=y,
                             alphaEdge=edge, canvasPivotY=data['pivot'][1], margin=data['pivot'][1]-edge))
    save('h7-contact', rows)


def compare(frames):
    # At 10-back the spawn tile is empty. At 08-jump the same shadow is unobstructed.
    tile = (216, 380, 344, 514)
    bg = native('10-back').crop(tile)
    bg.paste(native('08-jump').crop((216, 480, 344, 514)), (0, 100))
    spawn = native('01-spawn').crop(tile)
    rows, views = [], []
    for i, original in enumerate(frames):
        for flip in (False, True):
            frame = original.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else original
            near, far, sword = measure(frame, flip)
            assert (near, far) == (116, 115)
            target, old, _, fixed = placements(280, 500, 0, 128-near)
            def place(root):
                img = bg.copy()
                img.paste(frame, (0, root - tile[1] - frame.height), frame)
                return img
            a, b = place(old), place(fixed)
            if i == 0 and not flip:
                assert not ImageChops.difference(a, spawn).getbbox()
            delta = ImageChops.difference(a, b)
            count = sum(n for n, color in delta.getcolors(128*134) if any(color))
            views.append((a, b, delta))
            rows.append(dict(frame=i, flipX=flip, target=target, supportSrc=near, farToeSrc=far,
                             swordSrc=sword, beforeRoot=old, afterRoot=fixed,
                             supportBefore=old-128+near, supportAfter=fixed-128+near,
                             farToeBefore=old-128+far, farToeAfter=fixed-128+far,
                             swordBefore=old-128+sword, swordAfter=fixed-128+sword,
                             changedRGB=count, deltaBoxOnScreen=tuple(v + tile[k % 2]
                               for k, v in enumerate(delta.getbbox()))))
    save('comparison', rows)
    return views


def sheet(views, detail):
    zoom = 5 if detail else 1
    crop = (41, 108, 89, 130) if detail else (0, 0, 128, 134)
    w, h = (crop[2]-crop[0])*zoom, (crop[3]-crop[1])*zoom
    canvas = Image.new('RGB', (66+6*(w+5)+10, 86+6*(h+6)), '#131e2a')
    d = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=15)
    def text(x, y, s, color='#e5edf7'):
        d.text((x, y), s, fill=color, font=font)
    text(14, 10, 'IdleV2   /   280,500    |    Offline projection    |    ' +
         ('5x sole     Cyan = ground edge y500' if detail else '1:1     Absolute RGB difference'))
    for n, triplet in enumerate(views):
        row, flip = divmod(n, 2)
        y = 70 + row * (h+6)
        if not flip:
            text(15, y+h//2-8, f'F{row}')
        for k, (img, title) in enumerate(zip(triplet, ('+13', '+12', '|RGB diff|'))):
            x = 55 + (k+3*flip)*(w+5) + flip*15
            if row == 0:
                text(x, 42, ('Left' if flip else 'Right') + '   ' + title,
                     ('#ffbc79', '#68ead8', '#c2cee3')[k])
            view = img.crop(crop).resize((w,h), Image.Resampling.NEAREST)
            canvas.paste(view, (x,y))
            if detail and k < 2:
                line = y + (120 - crop[1]) * zoom
                d.line((x,line,x+w-1,line), '#43f8e4')
    canvas.save(OUT / ('soles-5x.png' if detail else 'compare-1x.png'))


if __name__ == '__main__':
    evidence = json.loads(read(TRIAL / 'evidence.json'))
    frames = check_sources()
    native_proof(frames[0], evidence)
    cases()
    crosscheck_h7()
    views = compare(frames)
    for detail in (False, True):
        sheet(views, detail)
    for name, digest in fingerprints.items():
        if name.startswith('Assets/') and not name.endswith('.meta'):
            assert digest == evidence['sourceSHA256'][name], name
        if '/native/' in name:
            assert digest == evidence['hashesSHA256']['native/' + Path(name).name], name
    (OUT / 'sources.json').write_text(json.dumps(fingerprints, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print('48/48 native sole signatures: edge error +1. Spawn ROI: 0 changed pixels.')
    print('12 offline projections: support 501 -> 500, far toe 500 -> 499. H7 A/B: 180/179.')
