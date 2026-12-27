"""Bake project-native B1 poses, H11 equipment and F1 into battle atlases (Pillow)."""
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
ART = HERE.parents[2] / 'art'
SRC = ART / 'swordsman/2026-12-25'
FX = ART / 'production-v1/F1/v02'
DEST = HERE / 'Resources/P4/hero'
SIZE = (256, 192)
SIDE = 2048
LOOKS = ['base', 'sleeve', 'sword', 'both']


def read(path):
    with Image.open(path) as im:
        return im.convert('RGBA')


def body(group, ms):
    """Each H11 swap is a strict superset of that slot's old visible pixels."""
    tag = f'{int(ms):03}' if int(ms) == ms else str(ms)
    src = SRC / f'B1-recovery/H{group}'
    path = src / 'pixel' / tag / {5: 'combined.png', 6: 'frame.png'}.get(group, 'Full.png')
    if group == 9:
        path = src / 'frames' / (tag + '.png')
    elif group == 10:
        path = SRC / 'H10/clean-b/pixel' / (tag + '.png')
    variants = [read(path)]
    swap = SRC / f'H11/parts/H{group}' / tag
    for piece in ['UpperBody.png', 'Weapon.png']:
        img = read(swap / piece)
        mask = read(swap / 'masks' / piece).getchannel('A')
        for base in variants[:]:
            item = base.copy()
            item.paste(img, mask=mask)
            variants.append(item)
    assert not ImageChops.difference(variants[3], read(swap / 'Full.png')).getbbox(alpha_only=False), path
    return variants


def poses():
    move = SRC / 'outfit-motion-v01'
    index = json.loads((move / 'manifest.json').read_bytes())
    source = [read(move / index['pages'][0][look]) for look in LOOKS]
    for name, count in [('idle', 6), ('walk', 24), ('run', 14)]:
        for i in range(count):
            key = f'{name[0]}{i:02}'
            s = index['slots'][key]
            x, y = s % 8 * 256, s // 8 * 192
            variants = [im.crop((x,y,x+256,y+192)) for im in source]
            if name == 'idle':
                # IdleV2's portrait scale is 108 px versus B1's 130 px, preserve the boot line.
                variants = [im.resize((308, 230), Image.Resampling.NEAREST).crop((26,36,282,228))
                            for im in variants]
            yield name, index['frames'][key]['start_ms'], variants
    checks = json.loads((SRC / 'H11/checks.json').read_bytes())
    for group, name in [(5, 'jump'), (6, 'hurt')]:
        for frame in checks['frames']:
            if frame['group'] == group and frame['hold_ms'] > 0:
                yield name, frame['ms'], body(group, frame['ms'])
    actions = json.loads((FX / 'timing.json').read_bytes())['actions']
    for group, name in enumerate('XASD', 7):
        action = actions[name]
        layers = [read(FX / action['layers'][side]) for side in ('back', 'front')]
        for p in action['poses']:
            if p['hold'] <= 0:
                continue
            x, y, w, h = p['rect']
            assert (w, h) == SIZE and p['available']
            back, front = [layer.crop((x, y, x+w, y+h)) for layer in layers]
            yield name, p['ms'], [Image.alpha_composite(Image.alpha_composite(back, b), front)
                                  for b in body(group, p['ms'])]


def build():
    DEST.mkdir(parents=True, exist_ok=True)
    rows = list(poses())
    entries = []
    for i, (name, ms, variants) in enumerate(rows):
        # Crop to the union across looks, including the original anchor and a transparent edge.
        bounds = [im.getbbox() for im in variants]
        l = min(127, *[r[0] for r in bounds])
        t = min(179, *[r[1] for r in bounds])
        r = max(129, *[r[2] for r in bounds])
        b = max(181, *[r[3] for r in bounds])
        entries.append(dict(clip=name, ms=ms, w=r-l, h=b-t, px=128-l, py=b-180))

    # Common shelf packing keeps cuts identical for all four armor variants.
    shelves = []
    y = 1
    for frame in sorted(entries, key=lambda f: (-f['h'], -f['w'])):
        w, h = frame['w'], frame['h']
        for shelf in shelves:
            if shelf[0] + w < SIDE:
                break
        else:
            shelf = [1, y]
            shelves.append(shelf)
            y += h + 2
        frame['x'], frame['y'] = shelf[0], SIDE-shelf[1]-h
        shelf[0] += w + 2
    print('frames', len(entries), 'atlas height', y)
    assert y <= SIDE
    for look, name in enumerate(LOOKS):
        atlas = Image.new('RGBA', (SIDE, SIDE))
        for (_, _, group), f in zip(rows, entries):
            l, b = 128-f['px'], 180+f['py']
            atlas.paste(group[look].crop((l, b-f['h'], l+f['w'], b)), (f['x'], SIDE-f['y']-f['h']))
        path = DEST / (name + '.png')
        atlas.save(path)
        saved = read(path)
        for (clip, ms, group), f in zip(rows, entries):
            x, y = f['x'], SIDE-f['y']
            decoded = Image.new('RGBA', SIZE)
            decoded.paste(saved.crop((x,y-f['h'],x+f['w'],y)), (128-f['px'],180+f['py']-f['h']))
            assert not ImageChops.difference(decoded, group[look]).getbbox(alpha_only=False), (name, clip, ms)
    (DEST / 'poses.json').write_text(json.dumps(dict(frames=entries), separators=(',', ':')), encoding='utf-8')
    picks = [('idle', 0), ('walk', 250), ('run', 120), ('jump', 280), ('hurt', 80),
             ('X', 249), ('A', 128.5), ('S', 343), ('D', 180), ('D', 310)]
    board = Image.new('RGB', (5*234, 4*184), '#243246')
    draw = ImageDraw.Draw(board)
    for i, (name, ms) in enumerate(picks):
        variants = next(v for k, time, v in rows if k == name and time == ms)
        for j, look in enumerate([0, 3]):
            x, y = (i%5)*234, (i//5+2*j)*184
            draw.line((x+5,y+164,x+228,y+164), '#506777')
            im = variants[look]
            if j:
                im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            board.paste(im, (x-11,y-16), im)
            draw.text((x+10,y+7), f'{name} / {ms} ms / {LOOKS[look]}', '#f1d09d')
    board.save(HERE / 'preview.png')


if __name__ == '__main__':
    build()
