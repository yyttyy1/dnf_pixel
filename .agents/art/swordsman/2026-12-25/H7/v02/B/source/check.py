"""Read-only verification from files on disk. No dependency on build or drawing."""
from hashlib import sha256
from pathlib import Path
from math import dist
import json
from PIL import Image, ImageChops, ImageDraw

here = Path(__file__).resolve().parents[1]
v02 = here.parent
pixel = here / 'pixel'
records = json.loads((here/'checks.json').read_text(encoding='utf8'))
for key, parent in [('files',v02.parents[5]),('saved_pngs',here)]:
    for path, digest in records[key].items():
        assert sha256((parent/path).read_bytes()).hexdigest() == digest, path


def read(name):
    z = Image.open(pixel/name)
    assert z.size == (256,192) and z.mode == 'RGBA'
    assert all(c[3] == 255 or c == (0,0,0,0) for c in z.get_flattened_data())
    return z


canvas = Image.new('RGBA',(256,192))
coverage = {}
for slot in ('Head','Expression','UpperBody','LowerBody','Weapon'):
    part = read(slot+'.png')
    mask = coverage[slot] = read('masks/'+slot+'.png').getchannel('A')
    assert not ImageChops.multiply(canvas.getchannel('A'),mask).getbbox(),slot
    assert not ImageChops.subtract(mask,part.getchannel('A')).getbbox(),slot
    canvas.paste(part,mask=mask)
assert read('315.png').tobytes() == canvas.tobytes()
alpha = canvas.getchannel('A')
ImageDraw.floodfill(alpha,(0,0),127)
assert not alpha.histogram()[0]
assert read('Head.png').getbbox() == (94,50,175,122)
assert canvas.getbbox() == (94,50,194,180)
assert read('Weapon.png').tobytes() == Image.open(v02/'pixel/Weapon.png').tobytes()
weapon = read('Weapon.png').getchannel('A')
assert all(weapon.getpixel((x,135)) for x in range(139,194))
assert all(coverage['Weapon'].getpixel((x,135)) for x in [139,146,*range(152,194)])
loc = here/'poses/anchors.json'
assert sha256(loc.read_bytes()).hexdigest() == records['anchors_sha256']
pts = json.loads(loc.read_text(encoding='utf8'))
prior = json.loads((v02/'poses/anchors.json').read_text(encoding='utf8'))
rig_file = v02.parent.parent/'horizontal-draw-v2/action/v05/rig-check.json'
rig = json.loads(rig_file.read_text(encoding='utf8'))['samples']['315']['screen']
assert pts['projection'] == rig and pts['measured'] == prior['measured']
assert pts['time_ms'] == 315 and len(pts['measured']) == 7
for key, (x,y) in pts['measured'].items():
    if key.startswith('Grip'):
        assert coverage['UpperBody'].getpixel((x,y)) and weapon.getpixel((x,y))
    elif key.startswith('ball'):
        assert coverage['LowerBody'].crop((x,0,x+1,192)).getbbox()[3] == y
    else:
        assert coverage['Weapon'].getpixel((x,y))
maximum = max(dist(pt,rig[k]) for k,pt in pts['measured'].items())
assert maximum <= 1
print(f'315 ms B | 5 parts + masks | reassembly exact | no holes | 7 anchors unchanged | max delta {maximum:.4f} px')
