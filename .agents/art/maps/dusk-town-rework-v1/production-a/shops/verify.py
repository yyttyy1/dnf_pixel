"""Verify placed art against the live M3 layout. Compose review images only here."""
from xml.etree import ElementTree as ET
from pathlib import Path
from hashlib import sha256
import json
import sys
from PIL import Image, ImageChops

sys.dont_write_bytecode = True
import paint
HERE = Path(__file__).resolve().parent
MAPS = HERE.parent.parent
sys.path.insert(0, str(MAPS / 'tiled-scaffold'))
import check_scaffold as sc

def empty(): return Image.new('RGBA',paint.SIZE)
def digest(file): return sha256(file.read_bytes()).hexdigest()
def count(image): return sum(image.getchannel('A').histogram()[1:])
def save(name,data): (HERE/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
def scale(image, n): return image.resize((image.width*n,image.height*n),Image.Resampling.NEAREST)
def footprint(image):
    return {'bboxExclusive':image.getbbox(),'pixels':count(image)}

evidence = {}
def read_source(file):
    evidence[file.relative_to(sc.REPO).as_posix()]=digest(file)
    return file

tmx = ET.parse(read_source(MAPS/'tiled-scaffold/tiled/DuskTown.tmx'))
objects = {g.get('name'):{o.get('name'):o for o in g.findall('object')} for g in tmx.findall('objectgroup')}
layout = sc.check_layout(objects)
valid = {g.get('name') for g in tmx.findall('layer')}
native = paint.build()
layers = [empty() for _ in range(19)]
rows = json.loads((HERE/'placement.json').read_bytes())
assert len(rows)==len(native)==len(set(q['file'] for q in rows))
hashes = {k:digest(HERE/k) for k in ['paint.py','placement.json','verify.py']}
for item in rows:
    name, plane, x, y = (item[k] for k in ('file','layer','x','y'))
    i = int(plane[:2])
    assert plane in valid and plane==paint.planes[i]
    assert type(x)==type(y)==int
    file = HERE/name
    im = Image.open(file)
    assert im.format=='PNG' and im.mode=='RGBA' and im.getbbox()==(1,1,im.width-1,im.height-1)
    assert 0<=x<=640-im.width and 0<=y<=360-im.height
    if i!=6: assert not sum(im.getchannel('A').histogram()[1:-1])
    restored = empty()
    restored.alpha_composite(im,(x,y))
    assert restored.tobytes()==native[file.stem][1].tobytes()
    layers[i].alpha_composite(im,(x,y))
    hashes[name]=digest(file)

closed, hard = empty(),empty()
for i in (6,7,8,9):
    closed.alpha_composite(layers[i])
    if i>6: hard.alpha_composite(layers[i])
diff = layers[18]
opened = Image.alpha_composite(closed,diff)
assert (closed.tobytes(),opened.tobytes())==(paint.composite(False).tobytes(),paint.composite(True).tobytes())
assert opened.getchannel('A').tobytes()==closed.getchannel('A').tobytes()
assert opened.getbbox()==(372,100,577,231) and not opened.crop((550,0,640,157)).getbbox()
for rect in ((451,131,466,166),(471,193,486,228)):
    assert not diff.crop(rect).getbbox()
delta = 0
for x in range(372,577):
    for y in range(100,231):
        if diff.getpixel((x,y))[3]:
            assert closed.getpixel((x,y))!=opened.getpixel((x,y))
            assert hard.getpixel((x,y))[3]==255
            assert 487<=x<=556 and 140<=y<=229
            delta+=1
assert count(diff)==delta
assert all(count(diff.crop(box))>32 for box in [(506,140,531,165),(508,201,533,220),(487,202,506,212),(533,202,551,212)])
report = {'art':footprint(hard),'plusShadow':footprint(closed),'stateOnly':footprint(diff),
          'opaqueColors':len(set(c[1] for im in (hard,diff) for c in im.getcolors() if c[1][3]==255))}
assert report['opaqueColors']<=128
for repaired in [False,True]:
    reached,best = sc.flood(*layout,repaired)
    assert best['storage']==(432,180) and best['inn']==(520,122) and best['clock']==(586,196)
    occupied = sum(1 for x,y in reached if opened.getpixel((x,360-y))[3])
    assert occupied==0
    report['bridgeOpen' if repaired else 'bridgeBroken']={'reachable':len(reached),'overlap':occupied}
for key, anchor in [('storage',(432,180)),('inn',(520,238)),('eastApproach',(586,164))]:
    u,v = anchor
    report[key] = dict(screen=anchor,nearestHardPixel=round(min(((x-u)**2+(y-v)**2)**.5
        for x in range(372,577) for y in range(100,231) if hard.getpixel((x,y))[3]),2))
print(report)

# Use only local production deliveries for this context proof. Unlike the
# atlas, this optional review can display two hero stand-ins simultaneously.
background = Image.open(read_source(HERE.parent/'terrain/preview.png')).convert('RGBA')
assert background.size==paint.SIZE
street = [empty() for _ in range(17)]
for owner in ('buildings','workshop','shops','landmarks','bridge','props','states'):
    folder = HERE.parent/owner
    listing = folder/'placement.json'
    if not listing.exists(): continue
    for item in json.loads(read_source(listing).read_bytes()):
        i=int(item['layer'][:2])
        if i>14 and i!=16: continue
        part=Image.open(read_source(folder/item['file']))
        pos=(item['x'],item['y'])
        street[i].alpha_composite(part,pos)
        if owner in ('workshop','landmarks') or (owner=='props' and i>=10):
            mask=empty()
            mask.alpha_composite(part,pos)
            forbidden=opened if owner in ('workshop','landmarks') else diff
            assert not ImageChops.multiply(forbidden.getchannel('A'),mask.getchannel('A')).getbbox(), item
for im in street: background.alpha_composite(im)
light = Image.alpha_composite(background,diff)
background.convert('RGB').save(HERE/'town-preview.png')
light.convert('RGB').save(HERE/'town-open.png')
pair=Image.new('RGB',(456,171))
for n,scene in enumerate((background,light)):
    pair.paste(scene.crop((366,85,594,256)),(228*n,0))
scale(pair,3).save(HERE/'toggle-3x.png')
hero=Image.open(read_source(sc.REPO/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png')).convert('RGBA')
hero=hero.resize(tuple(round(.44*i) for i in hero.size),Image.Resampling.NEAREST)
for x,y in ((432,180),(520,238),(586,164)):
    light.alpha_composite(hero,(x-hero.width//2,y-hero.height))
scale(light.crop((365,90,620,264)),4).convert('RGB').save(HERE/'standpoints-4x.png')
for file in ('concepts-v2/concept-a.png','concept-review/progress.md','production-a/workshop/proof-4x.png'):
    read_source(MAPS/file)
save('checks.json',report)
save('sha256.json',hashes)
save('proof-inputs.json',evidence)
