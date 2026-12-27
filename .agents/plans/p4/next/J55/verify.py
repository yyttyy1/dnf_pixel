"""Independent pixel checks; run from anywhere with Python 3.11+, Pillow and Node 22+."""
import json
import subprocess
from hashlib import sha256
from PIL import Image, ImageChops
from build import OUT, NEXT, SIZE, MAGE, SWORD, PACKS, frames, layers, read, load, cardinal, expression, mage_expression
from review import sheet


def mask(runs):
    raw = bytearray(256*192)
    for i, n in zip(runs[::2], runs[1::2], strict=True):
        raw[i:i+n] = b'\xff' * n
    return Image.frombytes('L', SIZE, bytes(raw))


def check_sword(pack, frame, masks):
    key = frame['id']
    if pack == 'J58':
        for rel in layers(frame):
            k = pack+'/'+rel
            # Independent of the J58 authored spatial masks: all five skin stops,
            # and only those pixels, should be covered on each of the new poses.
            im = load(NEXT/k)
            refs = {bytes.fromhex(h + 'ff') for h in 'b65347 e5775d f49a79 ffc9a5 ffebc9'.split()}
            raw = im.tobytes()
            ref = Image.frombytes('L',SIZE,bytes(255 if raw[i:i+4] in refs else 0 for i in range(0,len(raw),4)))
            assert ref.tobytes() == mask(masks[k]).tobytes(), k
    if key.startswith('x'):
        for rel in layers(frame):
            k = pack+'/'+rel
            assert not ImageChops.multiply(mask(masks[k]), expression(key)).getbbox(), k
    if key.startswith('i'):
        dy = int(key >= 'i02')
        group = [frame['body'], frame['hands'], *frame['sleeves']['base'].values()]
        union = Image.new('L', SIZE)
        for rel in group:
            union = ImageChops.lighter(union, mask(masks[pack+'/'+rel]))
        # Ear, face, neck, arms, gripping fingers, open hand and knees.
        for x,y in [(112,112+dy),(136,106+dy),(132,131),(116,132),(142,134),
                    (109,153+dy),(146,149+dy),(119,164),(141,163)]:
            assert union.getpixel((x,y)), (key, x, y)
        # Expression, hair, shirt, forearm wrap, trousers and socks.
        eye = 113 + dy + int(key == 'i04')
        for x,y in [(126,eye),(135,121+dy),(144,eye),(119,100+dy),
                    (133,136),(110,142),(123,155),(120,166),(140,165)]:
            assert not union.getpixel((x,y)), (key, x, y)
        assert not masks[pack+'/'+frame['sleeves']['sleeve']['back']]


def check_mage(pack, frame, masks):
    key = frame['id']
    _,_,clip,phase = key.split('/')
    parts = [mask(masks[pack+'/'+rel]) for rel in layers(frame)]
    # In the left profile some rear-arm pixels are under an opaque foreground skirt.
    foreground = load(NEXT/pack/frame['hands'])
    union = ImageChops.lighter(ImageChops.subtract(parts[0], foreground.getchannel('A')), parts[1])
    protect = mage_expression(pack, key)
    if pack == 'J48':
        folder = NEXT/'J38/frames'/('idle' if clip == 'idle-left' else clip)/phase
        for name in ('Spirit', 'FX', 'LowerBody'):
            guard = load(folder/(name+'.png')).getchannel('A')
            # Check final visible pixels; a foreground hand can cover a boot.
            if name == 'LowerBody':
                actual = load(NEXT/pack/frame['body'])
                actual.alpha_composite(load(NEXT/pack/frame['hands']))
                diff = ImageChops.difference(actual, load(folder/(name+'.png'))).convert('RGB')
                visible = ImageChops.lighter(*diff.split()[:2])
                visible = ImageChops.lighter(visible,diff.split()[2])
                guard = ImageChops.subtract(guard, visible.point([0]+[255]*255))
            protect = ImageChops.lighter(protect,guard)
    else:
        mod, _ = cardinal()
        pet = mod.companion(int(phase), frame['side'])
        protect = ImageChops.lighter(protect, pet.getchannel('A'))
    assert not ImageChops.multiply(protect, union).getbbox(), key
    assert union.getbbox() and union.getbbox()[3] <= 165, key
    x,y = frame['gripMain']
    # The palm may be entirely hidden by the near arm or dress.
    assert ImageChops.lighter(*parts).crop((x-4,y-4,x+5,y+5)).getbbox(), key
    if frame.get('view') == 'back':
        assert union.getbbox()[1] > 140, key
    else:
        assert union.histogram()[255] > 240, key


def verify():
    data = read(OUT/'palette.json')
    assert len({t['id'] for t in data['tones']}) == 6
    assert data['tones'][0]['id'] == 'original'
    result = {'frames': {}, 'weaponsExcluded': 0}
    for role, packs in PACKS.items():
        masks = data['masks'][role]
        seen, weapons = set(), set()
        for pack in packs:
            rows = list(frames(pack))
            result['frames'][pack] = len(rows)
            for frame in rows:
                seen.update(pack+'/'+path for path in layers(frame))
                weapons.update(pack+'/'+w['image'] for w in frame['weapons'].values())
                (check_sword if role == SWORD else check_mage)(pack,frame,masks)
        assert seen == masks.keys() and not weapons.intersection(seen)
        result['weaponsExcluded'] += len(weapons)
    # Feed the actual PNGs to the JS function using one RGBA frame per call.
    with subprocess.Popen(['node',str(OUT/'check.mjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for rows in data['masks'].values():
            for path in rows:
                proc.stdin.write(load(NEXT/path).tobytes())
        proc.stdin.close()
        report = proc.stdout.read()
        assert proc.wait() == 0
    result.update(json.loads(report))
    assert sheet(data).tobytes() == load(OUT/'review.png').tobytes()
    result['sha256'] = {n:sha256((OUT/n).read_bytes()).hexdigest() for n in ('palette.js','palette.json','review.png')}
    print(json.dumps(result, indent=2))
    (OUT/'checks.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8', newline='\n')


if __name__ == '__main__':
    verify()
