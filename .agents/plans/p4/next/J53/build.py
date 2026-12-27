"""Export the six authored IdleV2 poses as J47-compatible equipment slots."""
from functools import cache
import json
from pathlib import Path
from PIL import Image, ImageChops as C, ImageDraw

OUT = Path(__file__).resolve().parent
ART = OUT.parents[3] / 'art'
J47 = OUT.with_name('J47')
TOWN = ART / 'swordsman/2026-12-25/outfit-motion-v01'
I1 = ART / 'production-v1/I1/rework-v02/blades'
SIZE = (256, 192)


def read(path):
    return json.loads(path.read_text('utf-8-sig'))


def load(path):
    with Image.open(path) as im:
        return im.copy()


SOURCE = read(TOWN / 'manifest.json')
TEMPLATE = read(J47 / 'index.json')
IDLE = TEMPLATE['frames'][0]


@cache
def sheet(name):
    return load(TOWN / f'{name}.png')


def cell(key, name):
    row, col = divmod(SOURCE['frames'][key]['slot'], SOURCE['columns'])
    x, y = col * SIZE[0], row * SIZE[1]
    return sheet(name).crop((x, y, x + SIZE[0], y + SIZE[1]))


def cut(im, mask):
    result = Image.new('RGBA', SIZE)
    result.paste(im, mask=mask)
    return result


def bare(key, look):
    im = Image.new('RGBA', SIZE)
    for part in SOURCE['combinations'][look][:-1]:
        im.paste(cell(key, 'parts/' + part), mask=cell(key, 'masks/' + part))
    return im


def save(im, path):
    (OUT / path).parent.mkdir(parents=True, exist_ok=True)
    im.save(OUT / path)
    return path


def frame(key, legs):
    src = SOURCE['frames'][key]
    a = src['anchors']
    dy = a['Grip_Main'][1] - IDLE['gripMain'][1]
    assert a['Grip_Main'][0] == IDLE['gripMain'][0] and dy in (0, 1)
    folder = f'parts/{key}/'

    # IdleV2's flattened sword edge spans BOTH its rest and lowered masks.
    # Lock the occlusion strip to I1's repaired standing knee and boot. Do not
    # paste the old palm under the moving hilt; that doubles the knuckles.
    looks = {k: bare(key, k) for k in IDLE['sleeves']}
    for im in looks.values():
        im.paste(legs.crop((116, 150, 140, 180)), (116, 150))

    def forearm(top, bottom):
        area = Image.new('L', SIZE)
        ImageDraw.Draw(area).rectangle((104, top + dy, 116, bottom + dy), 255)
        return C.multiply(area, cell(key, 'masks/UpperBody'))

    hand = forearm(143, 154)
    cuff = forearm(138, 142)
    delta = C.difference(looks['base'], looks['sleeve'])
    back = Image.new('L', SIZE)
    for channel in delta.split():
        back = C.lighter(back, channel)
    back = C.subtract(back.point([0] + [255] * 255), cuff)
    panel = C.lighter(back, cuff)
    assert not C.multiply(hand, panel).getbbox()
    rest = C.invert(C.lighter(panel, hand))
    body = save(cut(looks['base'], rest), folder + 'body.png')
    hands = save(cut(looks['base'], hand), folder + 'hands.png')
    sleeves = {k: {tag: save(cut(im, mask), f'{folder}{k}-{tag}.png')
                   for tag, mask in [('front', cuff), ('back', back)]}
               for k, im in looks.items()}
    weapons = {}
    for name, meta in IDLE['weapons'].items():
        if name == 'none':
            weapons[name] = meta
            continue
        sword = load(I1 / f'parts/{name}.png')
        assert sword.getbbox()[3] + dy <= SIZE[1]
        image = save(C.offset(sword, 0, dy), f'{folder}{name}.png')
        weapons[name] = dict(image=image, guard=a['Guard'],
                             tip=[meta['tip'][0], meta['tip'][1] + dy],
                             pommel=[meta['pommel'][0], meta['pommel'][1] + dy])
    return dict(IDLE, id=key, key=f'swordsman/town/{key}', ms=src['start_ms'],
                durationMs=src['hold_ms'], holdMs=src['hold_ms'],
                gripMain=a['Grip_Main'], gripOff=a['Grip_Off'],
                feet={k: a[k] for k in IDLE['feet']}, body=body, hands=hands,
                sleeves=sleeves, weapons=weapons)


def build():
    save(Image.new('RGBA', SIZE), IDLE['weapons']['none']['image'])
    legs = Image.alpha_composite(bare('i00', 'base'), load(I1 / 'parts/reveal.png'))
    frames = [frame(f'i{n:02}', legs) for n in range(6)]
    data = dict(TEMPLATE, frames=frames)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    (OUT / 'index.json').write_text(text + '\n', encoding='utf8')
    (OUT / 'index.js').write_text('window.J53 = ' + text + ';\n', encoding='utf8')
    print('J53:', [(f['id'], f['ms'], f['durationMs']) for f in frames])


if __name__ == '__main__':
    build()
