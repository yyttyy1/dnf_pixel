"""J55-compatible skin spans. Garment/steel colors never enter via an RGB heuristic."""
from functools import cache
from PIL import Image

from source import SIZE, SKINS, alpha, poses

FLESH = {poses.walk.C[k] for k in 'mrstpu'}  # k outlines and v eye whites stay fixed
RAMP = SKINS['maps']['swordsman']


@cache
def turn_source():
    # Recover J55's precise IdleV2 cheek and brow selection, before turn_head resizes it.
    data = bytearray(SIZE[0] * SIZE[1])
    runs = SKINS['masks']['swordsman']['J53/parts/i00/body.png']
    for start, count in zip(runs[::2], runs[1::2]):
        data[start:start + count] = b'\xff' * count
    return Image.frombytes('L', SIZE, bytes(data)).crop((99, 72, 156, 126))


def face(code, pieces, a):
    head, eyes = pieces[-4][1], pieces[-3][1]
    if code in ('s1', 's2') or code.startswith('p') and code.endswith('_4'):
        # Same rounded size and top-left as motion-link.turn_head, including eye padding.
        turn = {'s1': .7, 's2': .22}.get(code, .28)
        size = tuple(round(p + (q-p)*turn) for p, q in [(75, 57), (66, 54)])
        x, y = a['neck']
        allowed = Image.new('L', SIZE)
        allowed.paste(turn_source().resize(size, Image.Resampling.NEAREST),
                      (x - size[0]//2 - 2, y - size[1] + 2))
        return alpha(head), allowed
    # H7 expression is a discrete paint layer without flesh-colored padding.
    return alpha(eyes), Image.new('L', SIZE)


def spans(im, face_masks):
    spans = []
    if not im.getbbox():
        return spans
    left, top, right, bottom = im.getbbox()
    pixels = im.load()
    region, override = [m.load() for m in face_masks]
    for y in range(top, bottom):
        for x in range(left, right):
            c = pixels[x, y]
            if not c[3] or not (override[x, y] if region[x, y] else c in FLESH):
                continue
            assert '#' + bytes(c[:3]).hex() in RAMP['original'], (x, y, c)
            offset = SIZE[0] * y + x
            if spans and spans[-2] + spans[-1] == offset:
                spans[-1] += 1
            else:
                spans.extend((offset, 1))
    return spans
