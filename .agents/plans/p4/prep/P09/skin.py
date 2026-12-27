"""J55-compatible native scanline masks. Paths always refer to unflipped images."""
import json
import re
from PIL import Image
from source import NEXT, SIZE, J53, read, idle_transform

J55 = read(NEXT/'J55/palette.json')
PALETTE = {tuple(bytes.fromhex(k)) for k in '8b3731 bf5e49 e37c63 f6936c ffbb95 ffcba8'.split()}


def decode(spans):
    plane = bytearray(SIZE[0]*SIZE[1])
    for i, n in zip(spans[::2], spans[1::2], strict=True):
        plane[i:i+n] = b'\xff'*n
    return Image.frombytes('L', SIZE, bytes(plane))


def spans(im, expr, t, label):
    if expr is None:
        # IdleV2 has its own painted shades. Warp J55's authored selection
        # with precisely the same nearest-neighbour transform as the layer.
        f, = [f for f in J53['frames'] if f['ms'] == t]
        path = f['sleeves'][label.split('-')[0]][label.split('-')[1]] if '-' in label else f[label]
        mask = idle_transform(decode(J55['masks']['swordsman']['J53/'+path])).tobytes()
    elif im.getbbox():
        x0, y0, x1, y1 = im.getbbox()
        mask = bytearray(SIZE[0]*SIZE[1])
        pixels, exclude = im.load(), expr.load()
        for y in range(y0, y1):
            for x in range(x0, x1):
                color = pixels[x, y]
                if color[3] and not exclude[x, y] and color[:3] in PALETTE:
                    mask[y*SIZE[0]+x] = 255
    else:
        return []
    return [v for m in re.finditer(b'\xff+', mask) for v in (m.start(), m.end()-m.start())]


def export(root, masks):
    data = {k: J55[k] for k in ('width', 'height', 'tones')}
    data['maps'] = {'swordsman': J55['maps']['swordsman']}
    data['masks'] = {'swordsman': masks}
    text = json.dumps(data, separators=(',', ':'), ensure_ascii=False)
    (root/'palette.json').write_text(text+'\n', encoding='utf-8', newline='\n')
    apply = (NEXT/'J55/apply.js').read_text('utf-8').replace('window.J55', 'window.P09Skin')
    (root/'palette.js').write_text('window.P09Skin = '+text+';\n'+apply, encoding='utf-8', newline='\n')
