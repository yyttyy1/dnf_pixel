"""Rebuild P08 movement layers, J47-style frame index and local skin data."""
import json
from PIL import Image, ImageChops as C, ImageDraw

from source import (DATA, FEET, KEY, NAMES, NEXT, OUT, SIZE, SKINS, SLEEVES, SWORDS,
                    TEMPLATE, alpha, cell, cut, delta, group, poses, poses_in_order, stack)
import forge
import skin


def separate(code, pieces, a, slot):
    # Repaint in native source order. A final ownership mask from a dressed sheet
    # would leave sword-shaped holes in the boot, the shorts and the moving elbow.
    assert [k for k, im in pieces[-5:]] == [poses.U, poses.H, poses.E, poses.W, poses.U]
    sword, hand = pieces[-2][1], pieces[-1][1]
    bare = stack(*(im for k, im in pieces if k != poses.W))
    upper = Image.new('L', SIZE)
    for kind, im in pieces[:-2]:
        upper.paste(255 if kind == poses.U else 0, (0, 0, *SIZE), alpha(im))
    # Take the H11 wide sleeve, including the original concealed region of the arm.
    wide = bare.copy()
    cloth = cell('parts/UpperBody-wide', slot)
    exposed = C.lighter(upper, C.invert(alpha(bare)))
    visible = C.multiply(exposed, alpha(cloth))
    wide.paste(cloth, mask=C.subtract(visible, alpha(hand)))
    # A small forearm panel on the near side. Keep the authored hilt crossing over
    # the wrist, while the closed fist sits above every weapon plane.
    elbow = a['elbow.R']
    cuff = Image.new('L', SIZE)
    ImageDraw.Draw(cuff).line([tuple(elbow), tuple(a['Grip_Main'])], 255, width=10)
    cuff = C.multiply(cuff, C.multiply(alpha(pieces[-5][1]), upper))
    cuff = C.subtract(cuff, C.lighter(alpha(sword), alpha(hand)))
    back = C.subtract(delta(bare, wide), cuff)
    assert not C.multiply(back, alpha(hand)).getbbox(), code
    common = C.invert(C.lighter(alpha(hand), C.lighter(back, cuff)))
    return cut(bare, common), hand, {
        key: {'back': cut(look, back), 'front': cut(look, cuff)}
        for key, look in [('base', bare), ('sleeve', wide)]}


def save(path, im):
    im.save(OUT / path)
    return path


def frame(row, masks):
    code, original, _, pieces, *_ = row
    src = DATA['frames'][code]
    a, slot = src['anchors'], src['slot']
    root = f'parts/{code}/'
    (OUT / root).mkdir(parents=True, exist_ok=True)
    face_masks = skin.face(code, pieces, a)

    def part(name, im):
        path = save(root + name + '.png', im)
        masks['P08/' + path] = skin.spans(im, face_masks)
        return path

    body, hand, looks = separate(code, pieces, a, slot)
    assert original.tobytes() == cell('base', slot).tobytes(), code
    for sleeve, layers in looks.items():
        rebuilt = stack(body, layers['back'], pieces[-2][1], layers['front'], hand)
        assert rebuilt.tobytes() == cell(sleeve, slot).tobytes(), (code, sleeve)
    sleeves = {s: {side: part(f'{s}-{side}', im) for side, im in looks[s].items()} for s in SLEEVES}
    weapons = {}
    for which in SWORDS:
        im, tip = forge.draw(which, a)
        weapons[which] = dict(image=save(root + which + '.png', im), guard=a['Guard'],
                              tip=tip, pommel=a['Pommel'])
    weapons['none'] = dict(image='parts/none.png', guard=None, tip=None, pommel=None)
    clip, position = group(code)
    hold = src['hold_ms']
    return dict(id=code, key=KEY + code, name=NAMES[code[0]] + ' · ' + code, slot=slot,
                clip=clip, ms=src.get('start_ms', position * hold), durationMs=hold, holdMs=hold,
                dx=src['dx'], contacts=src['contacts'], hitstopMs=0, weaponBehind=False,
                gripMain=a['Grip_Main'], gripOff=a['Grip_Off'], feet={k: a[k] for k in FEET},
                body=part('body', body), hands=part('hands', hand), sleeves=sleeves, weapons=weapons)


def publish(name, var, data, tail=''):
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    (OUT / (name + '.json')).write_text(text + '\n', encoding='utf8', newline='\n')
    (OUT / (name + '.js')).write_text(f'window.{var} = {text};\n' + tail, encoding='utf8', newline='\n')


def build():
    (OUT / 'parts').mkdir(exist_ok=True)
    save('parts/none.png', Image.new('RGBA', SIZE))
    masks = {}
    frames = [frame(row, masks) for row in poses_in_order()]
    assert len(frames) == 290 and len(masks) == 1740
    publish('index', 'P08', dict(TEMPLATE, frames=frames))
    palette = dict(width=256, height=192, tones=SKINS['tones'], maps={'swordsman': skin.RAMP},
                   masks={'swordsman': masks})
    # Keep J55 and P08 independent, including the precomputed JS path lookup table.
    apply = (NEXT / 'J55/apply.js').read_text('utf8').replace('window.J55', 'window.P08Skin')
    publish('palette', 'P08Skin', palette, apply)
    print('P08:', len(frames), 'frames;', len(masks), 'skin layers')


if __name__ == '__main__':
    build()
