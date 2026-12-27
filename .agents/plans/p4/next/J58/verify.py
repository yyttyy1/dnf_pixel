"""Read the exported layers, check the handheld, feet and dressing permutations."""
import hashlib
import json
from PIL import Image, ImageChops as C, ImageOps
from build import HERE, SOURCE, IDLE, SIZE, VIEWS, load, compose
from pose import SKIN


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def check():
    data = read(HERE / 'index.json')
    js = (HERE / 'index.js').read_text(encoding='utf8').strip()
    assert js.startswith('window.J58 = ') and json.loads(js[len('window.J58 = '):-1]) == data
    assert dict(data, frames=[]) == dict(IDLE, frames=[])
    assert len(data['frames']) == 24 == len(set(f['id'] for f in data['frames']))
    paths = set()
    def layer(path, mode='RGBA'):
        assert (HERE / path).resolve().is_relative_to(HERE / 'parts')
        paths.add(path)
        image = load(HERE / path)
        assert image.size == SIZE and image.mode == mode
        assert not sum(image.getchannel(mode[-1]).histogram()[1:255]), path
        return image

    colors = set(SKIN.values())
    frames = {v:[f for f in data['frames'] if f['view']==v] for v in VIEWS}
    rendered = {}
    foot = {}
    digest = hashlib.sha256()
    for view, poses in frames.items():
        t = 0
        for i, f in enumerate(poses):
            assert f['ms'] == t and f['durationMs'] == f['holdMs'] == IDLE['frames'][i]['durationMs']
            assert f['feet'] == poses[0]['feet'] and f['weaponBehind'] == (view == 'back')
            t += f['durationMs']
            body, hand = layer(f['body']), layer(f['hands'])
            assert hand.getpixel(f['gripMain'])[3] == 255
            blades = {w:layer(meta['image']) for w,meta in f['weapons'].items()}
            assert not blades['none'].getbbox()
            for w, blade in blades.items():
                if w == 'none':
                    continue
                for xy in [f['gripMain']] + [f['weapons'][w][p] for p in ('guard','pommel','tip')]:
                    assert blade.getpixel(xy)[3] == 255, (f['id'], w, xy)
                x1,y1,x2,y2 = blade.getbbox()
                assert 0 < x1 < x2 < SIZE[0] and 0 < y1 < y2 < SIZE[1]
            for mask, layers in [('skin', [body,hand]),('skin-base', [layer(f['sleeves']['base']['back'])])]:
                m = layer(f"parts/{f['id']}/{mask}.png",'L')
                assert m.getbbox()
                pixels = set()
                for piece in layers:
                    x1,y1,x2,y2 = piece.getbbox()
                    src = piece.load()
                    pixels.update((x,y) for x in range(x1,x2) for y in range(y1,y2) if src[x,y] in colors)
                assert len(pixels) == m.histogram()[255] and all(m.getpixel(pt) for pt in pixels)
            for s, parts in f['sleeves'].items():
                back, front = layer(parts['back']), layer(parts['front'])
                base = compose(f,s,'none')
                foot.setdefault(view, base.crop((0,158,256,192)).tobytes())
                assert foot[view] == base.crop((0,158,256,192)).tobytes()
                assert base.getbbox()[3] == 180
                for w, blade in blades.items():
                    im = compose(f,s,w)
                    check_image = base.copy()
                    mask = base.getchannel('A') if f['weaponBehind'] else C.lighter(front.getchannel('A'),hand.getchannel('A'))
                    check_image.paste(blade, mask=C.subtract(blade.getchannel('A'), mask))
                    assert im.tobytes() == check_image.tobytes(), (f['id'],s,w)
                    assert im.getpixel(f['gripMain']) == hand.getpixel(f['gripMain'])
                    assert (w == 'none') == (im.tobytes() == base.tobytes())
                    rendered[(view,i,s,w)] = im
                    digest.update(im.tobytes())
            assert len(set(rendered[(view,i,s,w)].tobytes() for s in f['sleeves'] for w in blades)) == 10
        assert t == 1680
    for (v,i,s,w), im in rendered.items():
        if v == 'left':
            assert ImageOps.mirror(im).tobytes() == rendered['right',i,s,w].tobytes()
    for v in VIEWS:
        faces = {rendered[v,i,'base','none'].crop((96,74,160,127)).tobytes() for i in (2,3,4)}
        assert len(faces) == (1 if v=='back' else 3)
    assert len(rendered)==240 and len(paths)==289
    assert paths == {p.relative_to(HERE).as_posix() for p in (HERE/'parts').rglob('*.png')}
    report = dict(frames=24, durationMs=1680, views=list(frames), rgba=241, skinMasks=48,
                  combinations=len(rendered), heldPoints=384, uniqueCompositions=len({im.tobytes() for im in rendered.values()}),
                  rgbaDigest=digest.hexdigest())
    (HERE/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report)


if __name__ == '__main__':
    check()
