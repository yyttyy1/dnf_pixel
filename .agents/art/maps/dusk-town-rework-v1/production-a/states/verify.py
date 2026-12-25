"""Check saved RGBA layers on disk and build comparison boards from sibling placements."""
from hashlib import sha256
from itertools import combinations
import json
from PIL import Image, ImageChops

from paint import HERE, SIZE, GATE, STREET, render

PACK = HERE.parent
SOURCES = ('buildings','workshop','shops','landmarks','bridge','props')
NEAREST = Image.Resampling.NEAREST


def read(file):
    with Image.open(file) as im:
        assert im.format == 'PNG' and im.mode == 'RGBA', file
        return im.copy()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def frame():
    return Image.new('RGBA',SIZE)


def background():
    ground = PACK/'terrain/preview.png'
    base = Image.open(ground).convert('RGBA')
    assert base.size==SIZE and base.getchannel('A').getextrema()==(255,255)
    inputs, missing = {str(ground.relative_to(PACK).as_posix()):digest(ground)}, []
    layers = {i:frame() for i in range(6,19)}
    for name in SOURCES:
        path = PACK/name/'placement.json'
        if not path.is_file():
            missing.append(name)
            continue
        inputs[name+'/placement.json'] = digest(path)
        for row in json.loads(path.read_bytes()):
            file = path.parent/row['file']
            inputs[file.relative_to(PACK).as_posix()] = digest(file)
            layers[int(row['layer'][:2])].alpha_composite(read(file),(row['x'],row['y']))
    for i in range(6,15):
        base.alpha_composite(layers[i])
    return base, layers, inputs, missing


def atlas_roundtrip(im):
    out = frame()
    occupied, tiles = 0, set()
    for y in range(0,360,8):
        for x in range(0,640,8):
            tile = im.crop((x,y,x+8,y+8))
            if tile.getbbox():
                occupied += 1
                tiles.add(tile.tobytes())
                out.paste(tile,(x,y))
    assert out.tobytes()==im.tobytes(), 'Invisible RGB or lost tile'
    return occupied, tiles


def check_files():
    report, layers, tiles = {}, {}, set()
    originals = render()
    records = json.loads((HERE/'placement.json').read_bytes())
    assert len(records)==5
    for rec in records:
        name, file = rec['layer'],rec['file']
        expected, src = originals[name]
        assert (rec['x'],rec['y'])==(0,0) and file==expected
        img = read(HERE/file)
        assert img.size==SIZE and img.tobytes()==src.tobytes(), file
        alpha = img.getchannel('A')
        assert alpha.getextrema()==(0,255)
        for region in [(0,0,640,34),(0,337,640,360),(193,308,448,332)]:
            assert not alpha.crop(region).getbbox(), (file,'HUD',region)
        occupied, current = atlas_roundtrip(img)
        tiles.update(current)
        pixels = [(x,y) for y in range(360) for x in range(640) if alpha.getpixel((x,y))]
        i = int(name[:2])
        if i in (16,17):
            assert alpha.getpixel((583,68))==alpha.getpixel((583,103))==255
            assert all((569<=x<=597 and 68<=y<=82) or (x-583)**2+(y-103)**2<=64 for x,y in pixels)
        elif i in (19,20):
            anchors, reach = (GATE,14) if i==19 else (STREET,13)
            assert all(any(abs(x-u)<=reach and abs(y-v)<=reach for u,v in anchors) for x,y in pixels)
            for x,y in anchors:
                assert min(img.getpixel((x,y))[:2])>=225
                assert alpha.crop((x-3,y-2,x+4,y+3)).getextrema()==(255,255)
        else:
            assert i==21 and all(530<=x<595 and 239<=y<265 for x,y in pixels)
            assert all(alpha.getpixel(p)==255 for p in [(548,243),(555,248),(568,248)])
        layers[i] = img
        report[file] = dict(sha256=digest(HERE/file), bboxExclusive=img.getbbox(),
                            alpha=alpha.getextrema(), nonzero=len(pixels), occupied8x8=occupied)
    assert set(layers)=={16,17,19,20,21}
    return layers, report, len(tiles)


def detail(im):
    row = Image.new('RGB',(352,84),'#241930')
    row.paste(im.crop((551,51,615,135)),(0,0))
    row.paste(im.crop((239,270,397,311)),(66,0))
    row.paste(im.crop((469,230,627,271)),(66,43))
    for i,(x,y) in enumerate(STREET):
        row.paste(im.crop((x-20,y-16,x+20,y+25)),(226+42*(i%3),43*(i//3)))
    return row


def pair(top, bottom, path):
    board = Image.new('RGB',(352,170),'#241930')
    board.paste(detail(top),(0,0))
    board.paste(detail(bottom),(0,86))
    board.resize((1408,680),NEAREST).save(HERE/path)


def preview(base, layers):
    def town(*indices):
        comp = base.copy()
        for i in indices:
            comp.alpha_composite(layers[i])
        return comp

    states = [(16,), (15,16,19), (17,), (17,19,20,18,21)]
    frames = [town(*stateset) for stateset in states]
    for x,y in GATE:
        assert frames[1].getpixel((x,y))==frames[3].getpixel((x,y))
    for x,y in STREET:
        assert frames[1].getpixel((x,y))==base.getpixel((x,y))!=frames[3].getpixel((x,y))
    board = Image.new('RGB',(1280,720))
    for i,im in enumerate(frames):
        board.paste(im,(640*(i%2),360*(i//2)))
    board.save(HERE/'preview-1x.png')
    pair(frames[0],frames[3],'proof-4x.png')
    edges=Image.new('RGB',(352,342),'#241930')
    for n,bg in enumerate(('#161228','#fff6dc')):
        for k,index in enumerate((16,17)):
            comp = Image.new('RGBA',SIZE,bg)
            for i in (index,19,20,21):
                comp.alpha_composite(layers[i])
            edges.paste(detail(comp),(0,86*(n*2+k)))
    edges.resize((1408,1368),NEAREST).save(HERE/'edges-4x.png')
    return states


def check():
    art, files, ntiles = check_files()
    base, layers, inputs, missing = background()
    assert not missing, missing
    assert layers[15].getbbox() and layers[18].getbbox()
    for p in GATE+STREET:
        assert layers[13].getpixel(p)[3]==255 and base.getpixel(p)==layers[13].getpixel(p),p
    for p in [(548,243),(555,248),(568,248)]:
        assert base.getpixel(p)==(255,175,92,255),p
    layers.update(art)
    for a,b in combinations(range(15,22),2):
        overlap=ImageChops.darker(layers[a].getchannel('A'),layers[b].getchannel('A')).getbbox()
        assert bool(overlap)==((a,b)==(16,17)), (a,b,overlap)
    states = preview(base,layers)
    report = dict(size=SIZE,files=files,distinct8x8=ntiles,
                  sha256Placement=digest(HERE/'placement.json'),
                  onlyOverlap=[16,17], previewStates=states, previewInputsSHA256=inputs)
    (HERE/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('PASS: 5 state layers,', ntiles, 'distinct tiles; 4 previews; only 16/17 overlap')


if __name__=='__main__':
    check()
