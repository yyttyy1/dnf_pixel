"""Independent RGBA, ORA, atlas and static clearance checks against the J16 inputs."""
from pathlib import Path
from hashlib import sha256
from PIL import Image, ImageChops
import json, io, itertools, re, zipfile
import xml.etree.ElementTree as ET

PKG=Path(__file__).resolve().parents[1]
ART=PKG/'art'
BASE=PKG.parents[3]/'tmp/p4-j16/Project/Assets/Resources/TownV02'
PREP=PKG.parents[1]/'prep'
SIZE=(1536,864)
manifest=json.loads((ART/'manifest.json').read_text(encoding='utf-8'))
atlas=Image.open(PKG/manifest['atlas'])
assert atlas.mode=='RGBA' and atlas.size==(384,384) and atlas.format=='PNG'
assert sha256((PKG/manifest['atlas']).read_bytes()).hexdigest()==manifest['sha256']
code=(PKG/'Assets/Campaign/Runtime/Adventure/TownDecorations.cs').read_text(encoding='utf-8-sig')
offsets=[(int(a),int(b)) for a,b in re.findall(r'Layer\(state\.\w+, (\d+), (\d+)\)',code)]
assert len(offsets)==6
groupNames=['route','chapter2','chapter3','chapter4','ending','ring']
origins=dict(zip(groupNames,offsets))
all_alpha=Image.new('L',SIZE)
layers={}
assert len(manifest['layers'])==15
for i,row in enumerate(manifest['layers']):
    name=row['id']
    p=ART/row['file']
    assert sha256(p.read_bytes()).hexdigest()==row['sha256']
    im=Image.open(p)
    assert im.size==SIZE and im.mode=='RGBA' and im.format=='PNG' and im.getchannel('A').getextrema()==(0,255)
    assert row['frame']==i and list(im.getbbox())==row['alphaBounds']
    xy=origins[name.split('_')[0]]
    assert xy==tuple(row['worldOffset'])
    x,y=i%4*96,i//4*96
    unpack=Image.new('RGBA',SIZE)
    unpack.paste(atlas.crop((x,y,x+96,y+96)),xy)
    assert unpack.tobytes()==im.tobytes(),name
    if name.startswith('ring_'):
        assert im.getbbox()==(814,588,879,617) and row['worldAnchor']==[846,602]
    layers[name]=im
    all_alpha=ImageChops.lighter(all_alpha,im.getchannel('A'))
for a,b in itertools.combinations(layers,2):
    if a.split('_')[0]!=b.split('_')[0]:
        assert not ImageChops.multiply(layers[a].getchannel('A'),layers[b].getchannel('A')).getbbox(),(a,b)
    else:
        assert ImageChops.difference(layers[a],layers[b]).getbbox(alpha_only=False),(a,b)
for a,b in itertools.combinations(('route_standard','route_bridge','route_clock'),2):
    assert ImageChops.difference(layers[a].getchannel('A'),layers[b].getchannel('A')).getbbox()
with zipfile.ZipFile(ART/'J40-town-states.ora') as z:
    tree=ET.fromstring(z.read('stack.xml'))
    merged=Image.new('RGBA',SIZE)
    shown=[]
    for layer in reversed(tree.findall('./stack/layer')):
        name=layer.get('name')
        assert z.read(layer.get('src'))==(ART/f'layers/{name}.png').read_bytes()
        if layer.get('visibility')=='visible':
            merged.alpha_composite(layers[name])
            shown.append(name.split('_')[0])
    assert sorted(shown)==sorted(groupNames)
    assert merged.tobytes()==Image.open(io.BytesIO(z.read('mergedimage.png'))).tobytes()
print('PASS: 15 PNG layers restored pixel-for-pixel from 384x384 atlas; 6 exclusive ORA defaults; no intergroup overlap')
old=[f for f in BASE.glob('town_*.bytes') if f.stem!='town_base']
rumors=list((BASE/'Rumors').glob('*.bytes'))
assert len(old)==7 and len(rumors)==9
sites={'shift':(659,95),'copper':(659,95),'ferry':(88,510),'well':(488,468),'gate':(656,680)}
for path in old+rumors:
    mask=Image.open(path).getchannel('A')
    x,y=sites[path.stem.split('_')[0]] if path in rumors else (0,0)
    assert not ImageChops.multiply(mask,all_alpha.crop((x,y,x+mask.width,y+mask.height))).getbbox(),path
for x,y in ((903,220),(790,465),(600,608),(1244,327),(603,399),(756,676)):
    assert not all_alpha.crop((x-32,y-76,x+32,y+6)).getbbox(),(x,y)
nav=(BASE.parents[1]/'Campaign/Runtime/Adventure/TownWalkV02.cs').read_text(encoding='utf-8-sig')
points=re.findall(r'\("([a-z_]+)", "[^"]+", (\d+), (\d+)\)',nav)
assert len(points)==12
for name,xx,yy in points:
    x,y=int(xx),int(yy)
    assert not all_alpha.crop((x-8,y-8,x+9,y+9)).getbbox(),name
for name in ('broken','repaired'):
    raw=(BASE/f'{name}.bytes').read_bytes()
    assert len(raw)==1536*864
    mask=Image.frombytes('L',SIZE,raw)
    for box in ((814,588,879,617),(720,602,721,729),(720,602,847,603)):
        assert mask.crop(box).getextrema()==(255,255),box
    assert mask.getpixel((782,602))==255 and not all_alpha.getpixel((782,602))
print('PASS: zero contact with 7 facility overlays, 9 J09 masks, 6 resident boxes and 12 site centers; both masks 1885/1885 + spawn path + return')
for legend in manifest['legend']['files']:
    size=legend['size']
    src=PREP/f'P02/art/{size}'/('south_ring_'+legend['state']+'.png')
    assert (ART/legend['file']).read_bytes()==src.read_bytes()
    assert sha256(src.read_bytes()).hexdigest()==legend['sha256']
assert not all_alpha.crop((902,566,926,590)).getbbox()
fx=Image.open(PREP/'P01/quay.png')
assert fx.size==(640,640)
for i in range(64):
    x,y=(i%8)*80,(i//8)*80
    layer=fx.crop((x,y,x+80,y+80))
    if i<40: assert not layer.crop((28,57,53,64)).getbbox(),i
seen=set()
for route in ('standard','bridge','clock'):
    page=Image.open(PKG/f'preview/matrix-{route}.png')
    for i in range(8):
        x=16+(i%2)*664
        y=56+(i//2)*500+34
        seen.add(sha256(page.crop((x,y,x+632,y+452)).tobytes()).digest())
assert len(seen)==24
print('PASS: 24 distinct comparison images, 4 exact P02 slices, P01 40 loop frames clear the static core')
