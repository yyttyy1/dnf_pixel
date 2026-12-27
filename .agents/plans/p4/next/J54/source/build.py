"""Build C3 cardinal idle angles. From D:/dnf: python -B .agents/plans/p4/next/J54/source/build.py"""
import json
import sys
from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parents[1]
J48 = OUT.parent / 'J48'
J38 = OUT.parent / 'J38'
sys.path.extend(str(p / 'source') for p in (J38, J48))
from poses import BASE, C, NN, key_axis
from idle_layers import signal
from staves import ITEMS, weapon

C3 = BASE / 'C3'
VIEWS = {'front': 'front', 'right': 'side', 'back': 'back', 'left': 'side'}
N, MS = signal.N, signal.K['ms']


def opposite_profile(parts, joints):
    """Screen left. The character's right arm is now on the far side of the dress."""
    for k in ('locks', 'nearBoot', 'farBoot', 'hem', 'dress'):
        parts[k] = parts[k].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    for k in ('nearSole', 'farSole'):
        x, y = joints[k]
        joints[k] = [255 - x, y]

    # Draw the opposite cheek in C3's working grid. The left ribbon is visible,
    # the little gold star lives on her right and the crown light stays upper left.
    hair, eyes = C.blank(), C.blank()
    p = C.Pen(hair, 0, 98, -1)
    C.dome(p, 'side')
    C.cheeks(p, 'side')
    C.fringe(p, 'side')
    C.shine(C.Pen(hair, 0, 98))
    for tail in C.tails(p, 'side'):
        C.bow(p.sub(*tail))
    C.expression(C.Pen(eyes, 0, 98, -1), 'side')
    for name, image in [('crown', hair), ('face', eyes)]:
        parts[name] = C.blank()
        parts[name].paste(image.crop((88, 98, 168, 162)).resize((70, 56), NN), (93, 98))

    # The far wrist trails clear of the pleats. The visible arm hangs relaxed.
    arms = dict(nearShoulder=(3, 143), nearElbow=(10, 148), nearHand=(16, 156),
                farShoulder=(3, 144), farElbow=(2, 150), farHand=(-1, 157))
    for arm in ('near', 'far'):
        sleeve = parts[arm + 'Sleeve'] = C.blank()
        C.sleeve(C.Pen(sleeve), arms, arm)
        x, y = arms[arm + 'Hand']
        joints[arm + 'Hand'] = [128 + x, y]
    for name, arm, draw in [('focus', 'near', C.key), ('palm', 'near', C.palm),
                            ('rest', 'far', C.resting_hand)]:
        parts[name] = C.blank()
        draw(C.Pen(parts[name], *arms[arm + 'Hand'], -1))
    return 'locks farBoot nearBoot nearSleeve focus palm hem dress farSleeve rest crown face'.split()


def base_pose(view):
    v = VIEWS[view]
    raw, layers, joints = C.frame(v=v)
    with Image.open(C3 / v / 'Full.png') as ref:
        assert raw.tobytes() == ref.convert('RGBA').tobytes(), v
    parts = {n: m for n, _, m in layers}
    stack = opposite_profile(parts, joints) if view == 'left' else list(parts)
    assert stack[stack.index('focus') + 1] == 'palm'
    return parts, stack, joints


def expression(face, view, i):
    if view == 'back' or i not in signal.K['blink']:
        return face
    eye_centers = {'front': [119, 137], 'right': [143], 'left': [113]}
    m = face.copy()
    d = ImageDraw.Draw(m)
    half = (i - 1 not in signal.K['blink'] or i + 1 not in signal.K['blink'])
    for x in eye_centers[view]:
        d.rectangle((x - 5, 123, x + 5, 132), (0, 0, 0, 0))
        if half:
            d.rectangle((x - 3, 128, x + 3, 130), C.col['e1'])
            d.line((x - 2, 131, x + 2, 131), C.col['z4'])
            d.point((x - 1, 128), C.col['w7'])
            d.line((x - 4, 127, x + 4, 127), C.col['u0'], 2)
        else:
            d.line([(x - 4, 128), (x - 2, 130), (x + 2, 130), (x + 4, 128)], C.col['u0'], 2)
    return m


def companion(i, side):
    rx, ry, a = (signal.track(name, i) for name in ('rabbitX', 'rabbitY', 'rabbitTilt'))
    rabbit = signal.move(signal.rabbit(i), rx, ry, a, 'spirit')
    dots = signal.glints(i, rx, ry)
    sprite = C.union((rabbit, dots))
    return sprite if side == 1 else sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def render(base, view, i):
    parts, stack, joints = base
    i %= N
    side = -1 if view in ('back', 'left') else 1
    head, skirt, arm = (signal.track('breathe', i - d) for d in range(3))
    if i == N - 1:
        arm = 0  # C3-idle-v01 closes the delayed wrist track one hold early.
    turn = 4 * round(max(0, signal.track('key', i)) / 4)
    hands = {k: (joints[k][0], joints[k][1] + arm) for k in ('nearHand', 'farHand')}
    meta = key_axis(hands, side, turn)
    layers = {}
    for name, m in parts.items():
        if name == 'focus':
            m = m.rotate(-meta['weaponTurnDeg'], NN, center=tuple(joints['nearHand']))
        elif name == 'face':
            m = expression(m, view, i)
        dy = (head if name in ('locks', 'crown', 'face', 'dress') else skirt if name == 'hem'
              else 0 if name.endswith('Boot') else arm)
        layers[name] = ImageChops.offset(m, 0, dy) if dy else m
    at = stack.index('focus')
    spirit = companion(i, side)
    body = C.union(layers[n] for n in stack[:at])
    front = C.union([layers[n] for n in stack[at + 1:]] + [spirit])
    keys = {k: weapon(k, side, meta, layers['focus']) for k in ITEMS}
    return body, front, keys, meta, layers, spirit


def build():
    book = json.loads((J48 / 'index.json').read_text(encoding='utf8'))
    assert {w['id']: w['name'] for w in book['weapons']} == ITEMS
    book['frames'] = []
    seen = {}

    def save(kind, m):
        fingerprint = (kind, sha256(m.tobytes()).digest())
        if fingerprint not in seen:
            name = f'layers/{kind}/{clip}-{i:02}.png' if kind != 'none' else 'layers/none.png'
            path = OUT / name
            path.parent.mkdir(exist_ok=True, parents=True)
            m.save(path)
            seen[fingerprint] = name
        return seen[fingerprint]

    for view in VIEWS:
        base = base_pose(view)
        clip = 'idle-' + view
        for i in range(N):
            body, front, keys, meta, _, _ = render(base, view, i)
            key = f'summoner/town/{clip}/{i:02}'
            book['frames'].append(dict(
                id=key, key=key, view=view, clip=clip, action='idle',
                side=-1 if view in ('back', 'left') else 1, ms=i * MS, durationMs=MS, dx=0,
                gripMain=meta['grip'], gripOff=None, gesture=meta['gesture'], turn=meta['weaponTurnDeg'],
                body=save('body', body), hands=save('hands', front),
                weapons={k: dict(image=save(k, m), tip=t, bow=t, teeth=u) for k, (m, t, u) in keys.items()}))
    text = json.dumps(book, ensure_ascii=False, separators=(',', ':'))
    for name, data in [('index.json', text), ('index.js', 'window.J54 = ' + text + ';')]:
        (OUT / name).write_text(data + '\n', encoding='utf8', newline='\n')
    print(len(book['frames']), 'poses;', len(seen), 'unique PNG layers')


if __name__ == '__main__':
    build()
