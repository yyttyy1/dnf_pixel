"""Left street geometry audit and scale proofs; writes only to this package."""
from pathlib import Path
import hashlib, json, sys, math
from PIL import Image, ImageDraw
from xml.etree import ElementTree as ET

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
REWORK=HERE.parent.parent
REPO=REWORK.parents[3]
sys.path.insert(0,str(REWORK/'concept-review'))
import review

def save_json(name,data):
    (HERE/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def blank(): return Image.new('RGBA',(640,360))
def scale(im,n):return im.resize((im.width*n,im.height*n),Image.Resampling.NEAREST)
def pixels(im):
    return {(n%im.width,n//im.width) for n,a in enumerate(im.getchannel('A').tobytes()) if a}

tree=ET.parse(REWORK/'tiled-scaffold/tiled/DuskTown.tmx')
valid={a.get('name') for a in tree.findall('layer')}
_,anchors,states,hud=review.baseline()
sources=['paint.py','placement.json','verify.py']
placements=json.loads((HERE/'placement.json').read_bytes())
parts={'dojo':blank(),'notice_board':blank()}
picture=blank()
for row in placements:
    name=row['file']
    x,y=row['x'],row['y']
    assert type(x)==type(y)==int and row['layer'] in valid
    with Image.open(HERE/name) as src:
        assert src.mode=='RGBA' and 0<=x<=640-src.width and 0<=y<=360-src.height
        alpha=set(src.getchannel('A').tobytes())
        assert 0 in alpha and len(alpha)>1, name
        picture.alpha_composite(src,(x,y))
        if row['layer']!='06_ground_shadow':
            assert alpha=={0,255}
            key='dojo' if name.startswith('dojo-') else 'notice_board'
            parts[key].alpha_composite(src,(x,y))
        else: assert max(alpha)<255
    sources.append(name)
assert picture.crop((48,34,272,182)).tobytes()==Image.open(HERE/'proof.png').tobytes()
assert scale(picture.crop((48,34,272,182)),4).tobytes()==Image.open(HERE/'proof-4x.png').tobytes()
stats={}
for key,im in parts.items():
    hard=pixels(im)
    anchor=anchors[key]
    obstacle=tree.find('.//object[@name="'+key+'_obstacle_expanded7"]')
    a,b,c,d=review.scaffold.box(obstacle)
    assert all(a<x<c and b<y<d for x,y in hard)
    assert not any(review.in_box(p,h) for h in hud.values() for p in hard)
    assert not picture.getpixel(anchor)[3]
    item=dict(bounds_inclusive=review.bounds(hard),hard_pixels=len(hard),anchor=anchor,
              nearest_hard_px=round(min(math.dist(anchor,p) for p in hard),2),states={})
    for state,table in states.items():
        walk=table['walk']
        assert anchor in walk and review.interaction(anchor,anchors)==key
        assert not hard & walk
        item['states'][state]=dict(reachable=len(walk),overlapping_feet=len(hard & walk),
                                   reachable_target=table['nearest'][key])
    stats[key]=item
print(stats)

# Use the neighbouring packages as read-only context, never to generate the art.
scene=Image.open(HERE.parent/'terrain/preview.png').convert('RGBA')
assert scene.size==(640,360)
context={}
def record(path):context[path.relative_to(REPO).as_posix()]=digest(path)
record(HERE.parent/'terrain/preview.png')
layers={}
for package in ['buildings','workshop','props']:
    folder=HERE.parent/package
    record(folder/'placement.json')
    for row in json.loads((folder/'placement.json').read_bytes()):
        name=row['layer']
        if int(name[:2])>=15:continue
        f=folder/row['file']
        record(f)
        if name not in layers:layers[name]=blank()
        with Image.open(f) as sub:
            layers[name].alpha_composite(sub.convert('RGBA'),(row['x'],row['y']))
for name in sorted(layers):scene.alpha_composite(layers[name])
area=(41,24,383,242)
scene.crop(area).convert('RGB').save(HERE/'street.png')
scale(scene.crop(area),4).convert('RGB').save(HERE/'street-4x.png')

hero=REPO/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
record(hero)
sprite=Image.open(hero).convert('RGBA')
sprite=sprite.resize(tuple(round(n*.44) for n in sprite.size),Image.Resampling.NEAREST)
def hero_at(pos):
    x,y=pos
    tmp=blank()
    tmp.alpha_composite(sprite,(x-sprite.width//2,y-sprite.height))
    return tmp
near=scene.copy()
aside=scene.copy()
dx,dy=32,15
for key in parts:
    x,y=anchors[key]
    offset=(x+dx,y+dy)
    assert all(offset in s['walk'] for s in states.values()) and review.interaction(offset,anchors)==key
    center=hero_at((x,y))
    flank=hero_at(offset)
    near.alpha_composite(center)
    aside.alpha_composite(flank)
    icon=(107,71,130,93) if key=='dojo' else (215,149,250,163)
    visible=pixels(parts[key])
    identity={p for p in visible if review.in_box(p,icon)}
    stats[key]['identity_rect_exclusive']=icon
    stats[key]['hero_overlap']=dict(center=len(identity & pixels(center)),offset=len(identity & pixels(flank)),
        offset_point=offset,region_pixels=len(identity))
    assert not identity & pixels(flank)
    print(key,stats[key]['hero_overlap'])

mask=blank()
d=ImageDraw.Draw(mask,'RGBA')
d.point(list(states['repaired']['walk']),'#19e5de77')
for key in parts:
    x,y=anchors[key]
    for a,b,tint in ((x,y,'#fffce1'),(x+dx,y+dy,'#ffe474')):
        d.line((a-3,b,a+3,b),tint)
        d.line((a,b-3,a,b+3),tint)
        d.point((a,b),'#48203a')
mask=Image.alpha_composite(scene,mask)
framing=(46,32,285,211)
sheet=Image.new('RGB',(478,358))
for i,view in enumerate((scene,mask,near,aside)):
    sheet.paste(view.crop(framing),(239*(i%2),179*(i//2)))
scale(sheet,3).save(HERE/'scale-and-walk-3x.png')
save_json('audit.json',stats)
save_json('proof-inputs.json',context)
save_json('sha256.json',{p:digest(HERE/p) for p in sources})
