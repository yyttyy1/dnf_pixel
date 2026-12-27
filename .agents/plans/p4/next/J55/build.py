"""Build the offline skin maps and native, path-scoped scanline masks from authored layers."""
import json
import importlib.util
from functools import cache
from pathlib import Path
from PIL import Image, ImageChops

OUT = Path(__file__).resolve().parent
NEXT = OUT.parent
DAY = OUT.parents[3] / 'art/swordsman/2026-12-25'
TOWN = DAY / 'outfit-motion-v01'
SIZE = (256, 192)
SWORD, MAGE = 'swordsman', 'summoner'
PACKS = {SWORD: ['J47', 'J53', 'J58'], MAGE: ['J48', 'J54']}
CARDINAL_SKIN = {bytes.fromhex(h) for h in 'b65347 e5775d f49a79 ffc9a5 ffebc9'.split()}
# Semantic materials from H7 and C3. The last stop catches brighter warm edge pixels in IdleV2.
SOURCE = {SWORD: '8b3731 bf5e49 e37c63 f6936c ffbb95 ffcba8 ffe5c5',
          MAGE:  'ab4540 e67157 fd9570 ffbb90 ffd1a3 ffe2b8 fff0d5'}
RAMPS = [
    ('porcelain', '瓷白', '98505a c27370 e49789 f6b6a2 ffd7c5 ffead9 fff7e9'),
    ('peach', '蜜桃', '833f49 ab5251 d46c5c e98a70 f9a28a ffbba1 ffdbc1'),
    ('honey', '浅麦', '73363c 99483e b96043 d27c4b df935c ebaa70 fbd090'),
    ('bronze', '古铜', '552b34 70353a 924639 aa593d bc7048 cf8456 eaa870'),
    ('chestnut', '深栗', '38202c 482632 5b3033 703c34 854b38 995e46 b67a59'),
]


def read(file):
    return json.loads(file.read_bytes())


def load(file):
    with Image.open(file) as im:
        return im.copy()


def ramp(row):
    return [bytes.fromhex(h) for h in row.split()]


def rgb(value):
    return '#' + bytes(value).hex()


def light(c):
    return 3*c[0] + 6*c[1] + c[2]


def shade(color, src, dest):
    # Quantise the near-identical PNG variants to the same highlight/shadow continuum.
    y = light(color)
    for i in range(1, len(src)):
        if y <= light(src[i]):
            low, high = light(src[i-1]), light(src[i])
            fraction = max(0, (y - low) / (high - low))
            return rgb(round(a + (b-a)*fraction) for a, b in zip(dest[i-1], dest[i]))
    return rgb(dest[-1])


def layers(frame):
    yield frame['body']
    yield frame['hands']
    for pair in frame.get('sleeves', {}).values():
        yield from pair.values()


def frames(pack):
    yield from read(NEXT/pack/'index.json')['frames']
    if pack == 'J48':
        yield from read(NEXT/pack/'bridge.json')['frames']


@cache
def expression(key):
    if key.startswith('x'):
        return load(DAY / f'B1-recovery/H7/pixel/{key[1:]}/masks/Expression.png').getchannel('A')
    row, col = divmod(read(TOWN/'manifest.json')['frames'][key]['slot'], 8)
    x, y = col*256, row*192
    with Image.open(TOWN/'masks/Expression.png') as sheet:
        return sheet.crop((x, y, x+256, y+192))


@cache
def cardinal():
    spec = importlib.util.spec_from_file_location('cardinal', NEXT/'J54/source/build.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, {view: module.base_pose(view) for view in module.VIEWS}


@cache
def mage_expression(pack, key):
    _, _, clip, phase = key.split('/')
    if pack == 'J48':
        if clip == 'idle-left':
            clip = 'idle'
        return load(NEXT/f'J38/frames/{clip}/{phase}/Expression.png').getchannel('A')
    module, poses = cardinal()
    view, i = clip.removeprefix('idle-'), int(phase)
    face = module.expression(poses[view][0]['face'], view, i)
    return ImageChops.offset(face.getchannel('A'), 0, module.signal.track('breathe', i))


def idle_skin(x, y, color, key):
    r, g, b = color
    # Authored idle has many RGB variants. Restrict the warm ramp to the traced regions.
    if r < 128 or r-g < 17 or r-b < 25 or g+8 < b or color.hex() in ('fbcb74', 'b16937'):
        return False
    if y >= 160:  # the pale pixels below both knees are cloth wraps
        return (117 <= x <= 127 and 162 <= y <= 164 or (x, y) == (118, 165)
                or 134 <= x <= 143 and 161 <= y <= 164)
    # Head and hand, torso and forearms do not share a single bob track.
    dy = int(key >= 'i02')
    y -= dy
    if 100 <= y <= 125 and 109 <= x <= 147:
        # The expression mask also contains skin in the padding around the eyes.
        if expression(key).getpixel((x, y+dy)):
            return y <= 117 and r >= 185 and (g-b >= 12 or (x,y) == (131,114))
        return True
    if 145 <= y <= 153 and (105 <= x <= 114 or 143 <= x <= 149):
        return True
    if 126 <= y+dy <= 140 and (108 <= x <= 122 or 138 <= x <= 145):
        return True
    y += dy - int('i01' <= key <= 'i04')
    return (125 <= y <= 133 and 125 <= x <= 134 or  # neck
            143 <= y <= 145 and 122 <= x <= 125)     # waist


def scan(role, key, path, palette):
    im = load(NEXT/path)
    assert im.size == SIZE and im.mode == 'RGBA', path
    spans, used = [], set()
    bounds = im.getbbox()
    if not bounds:
        return spans, used
    left, top, right, bottom = bounds
    pixels = im.load()
    native, exp = None, None
    if role == MAGE:
        exp = mage_expression(path.split('/')[0], key).load()
    elif key.startswith('x'):
        exp = expression(key).load()
    elif path.startswith('J58/'):
        layer = Path(path).stem
        if layer not in ('body', 'hands', 'base-back'):
            return spans, used
        file = 'skin-base.png' if layer == 'base-back' else 'skin.png'
        native = load((NEXT/path).with_name(file)).load()
    for y in range(top, bottom):
        for x in range(left, right):
            c = pixels[x, y]
            if c[3] != 255:
                continue
            color = bytes(c[:3])
            if native is not None:
                if not native[x, y] or color not in CARDINAL_SKIN:
                    continue
            elif exp is not None:
                # k0 is shared with the mouth, k7 with the whites of the eyes.
                # k3 and k4 are used in both the skin and the expression overlay.
                if color not in palette or exp[x, y]:
                    continue
            elif not idle_skin(x, y, color, key):
                continue
            used.add(color)
            at = 256*y + x
            if spans and spans[-2] + spans[-1] == at:
                spans[-1] += 1
            else:
                spans.extend((at, 1))
    return spans, used


def build():
    tones = [dict(id='original', name='原色', swatch='#ffcba8',
                  swatches={role: rgb(ramp(src)[5]) for role, src in SOURCE.items()})]
    tones.extend(dict(id=k, name=name, swatch=rgb(ramp(row)[5])) for k, name, row in RAMPS)
    data = dict(width=256, height=192, tones=tones, maps={}, masks={})
    for role, packs in PACKS.items():
        src = ramp(SOURCE[role])
        palette = set(src[:6])
        used, masks = set(), {}
        for pack in packs:
            for frame in frames(pack):
                for rel in layers(frame):
                    path = pack + '/' + rel
                    if path not in masks:
                        masks[path], colors = scan(role, frame['id'], path, palette)
                        used.update(colors)
        data['masks'][role] = masks
        data['maps'][role] = {'original': {rgb(c): rgb(c) for c in sorted(used)}}
        for tone, name, row in RAMPS:
            dest = ramp(row)
            data['maps'][role][tone] = {rgb(c): shade(c, src, dest) for c in sorted(used)}
        print(role, 'layers:', len(masks), 'source colors:', len(used))
    return data


def products(data):
    text = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    script = 'window.J55 = ' + text + ';\n' + (OUT/'apply.js').read_text('utf8')
    return {'palette.json': text + '\n', 'palette.js': script}


if __name__ == '__main__':
    for name, text in products(build()).items():
        (OUT/name).write_text(text, encoding='utf8', newline='\n')
