"""Read back art; test source fidelity, walk/HUD masks, and attachment positions."""
from pathlib import Path
from xml.etree import ElementTree as ET
import hashlib
import json
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE.parents[1]/'tiled-scaffold'))
import check_scaffold as sc
import paint

SIZE = 640,360
MAP = ET.parse(sc.SOURCE)
OBJECTS = {g.get('name'):{o.get('name'):o for o in g.findall('object')}
           for g in MAP.findall('objectgroup')}
EXPECTED = dict(west='gate_west_column',east='gate_east_column',
                tower='clock_obstacle',wall='cracked_wall_obstacle')
FIXED = dict(bell=(583,68),dial=(583,103),westLamp=(271,295),eastLamp=(365,295),
             sconce=(548,243),cordLeft=(555,248),cordRight=(568,248))

def blank():
    return Image.new('RGBA',SIZE)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inspect():
    manifest = HERE/'placement.json'
    items = json.loads(manifest.read_bytes())
    originals = paint.draw()
    hashes = {p.name:digest(p) for p in [manifest,HERE/'paint.py',HERE/'verify.py']}
    picture,hard = blank(),blank()
    bounds = {k:blank() for k in EXPECTED}
    for row, (name,(z,ink)) in zip(items,originals,strict=True):
        file = HERE/row['file']
        assert file.name==name+'.png' and row['layer']==sc.BASE[z]
        hashes[file.name]=digest(file)
        im=Image.open(file)
        xy=row['x'],row['y']
        assert im.format=='PNG' and im.mode=='RGBA' and all(type(n) is int for n in xy)
        a = set(im.getchannel('A').tobytes())
        assert a == ({0,54,81,108,143} if z==6 else {0,255}), (file,a)
        assert xy==ink.getbbox()[:2] and im.tobytes()==ink.crop(ink.getbbox()).tobytes()
        picture.alpha_composite(im,xy)
        if z!=6:
            hard.alpha_composite(im,xy)
            bounds[name.split('-')[0]].alpha_composite(im,xy)
    for group,key in EXPECTED.items():
        x,y,right,bottom = sc.box(OBJECTS['obstacles_expanded7'][key+'_expanded7'])
        l,t,r,b = bounds[group].getbbox()
        assert x<l<r<=right and y<t<b<=bottom, (key,l,t,r,b)
        if group in ('west','east'):
            assert (l,t,r,b)==(x+1,272,right,308)
    assert bounds['tower'].getbbox()[1]==34
    assert not picture.crop((286,250,351,327)).getbbox()
    for o in OBJECTS['hud_safe'].values():
        assert not picture.crop(sc.box(o)).getbbox(),o.get('name')
    return picture,hard,{k:v.getbbox() for k,v in bounds.items()},hashes

def routes(picture):
    spawn, limits, points, blocks = sc.check_layout(OBJECTS)
    results = {}
    for fixed in (False,True):
        free,near = sc.flood(spawn,limits,points,blocks,fixed)
        free = {(x,360-y) for x,y in free}
        hits = sum(picture.getpixel(p)[3]>0 for p in free)
        assert hits==0 and all(p in free for p in ((320,250),(318,286),(562,274),(586,164)))
        assert all((x,y) in free for y in range(272,327) for x in range(286,351))
        results['repaired' if fixed else 'broken'] = dict(reachable=len(free),landmarkOverlaps=hits,
            nearest={key:(x,360-y) for key,(x,y) in near.items()})
    return results

def detail(image,box,scale):
    p=image.crop(box)
    return p.resize((p.width*scale,p.height*scale),Image.Resampling.NEAREST)

def proofs(image):
    paper=Image.new('RGBA',SIZE,'#ddd29b')
    paper.alpha_composite(image)
    for n,box,zoom in [('tower',(547,30,620,160),6),('gate',(235,268,402,312),6),('wall',(522,235,600,270),8)]:
        detail(paper,box,zoom).save(HERE/(n+'-proof.png'))

def town(hard):
    # Placement demonstration only. The delivered art itself has no bitmap inputs.
    path=HERE.parent/'terrain/preview.png'
    view=Image.open(path).convert('RGBA')
    assert view.size==SIZE
    materials={'terrain/preview.png':digest(path)}
    entries=[]
    for group in ['buildings','workshop','shops','bridge','landmarks','props']:
        folder=HERE.parent/group
        manifest=folder/'placement.json'
        if not manifest.exists():
            continue
        materials[group+'/placement.json']=digest(manifest)
        for item in json.loads(manifest.read_bytes()):
            if item['layer'] not in sc.BASE:
                continue
            entries.append((sc.BASE.index(item['layer']),folder/item['file'],(item['x'],item['y'])))
    for z,file,xy in sorted(entries,key=lambda it:it[0]):
        with Image.open(file) as src:
            view.alpha_composite(src,xy)
    for name,p in FIXED.items():
        assert hard.getpixel(p)[3]==255 and hard.getpixel(p)==view.getpixel(p), (name,p)
    for x in (271,365):
        mask=(x-3,293,x+4,298)
        assert view.crop(mask).tobytes()==hard.crop(mask).tobytes()
    view.convert('RGB').save(HERE/'town-preview.png')
    card=Image.new('RGBA',(290,154),'#312437')
    for box,at in [((540,22,633,176),(0,0)),((522,232,605,277),(98,0)),((224,255,416,322),(98,48))]:
        card.paste(view.crop(box),at)
    # The three thin crosses are nearest reachable feet. This annotated row is for review only.
    draw=ImageDraw.Draw(card)
    for x,y in [(46,142),(138,42),(192,79)]:
        for w,c in [(3,'#2c2543'),(1,'#9affff')]:
            draw.line((x-3,y,x+3,y),fill=c,width=w)
            draw.line((x,y-3,x,y+3),fill=c,width=w)
    for box,at in [((530,239,595,265),(184,10)),((239,272,286,308),(111,117)),((351,272,398,308),(219,117))]:
        card.alpha_composite(hard.crop(box),at)
    detail(card,(0,0,*card.size),4).convert('RGB').save(HERE/'proof-4x.png')
    return materials

if __name__=='__main__':
    picture,hard,boxes,files=inspect()
    paths=routes(picture)
    proofs(picture)
    materials=town(hard)
    report=dict(boundsExclusive=boxes,attachments=FIXED,paths=paths,sourceSha256=files,
                previewSources=materials,solidPixels=hard.getchannel('A').histogram()[255],
                rgbaSha256=hashlib.sha256(picture.tobytes()).hexdigest())
    (HERE/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('All landmarks clear. Solid pixels:',report['solidPixels'],'Reference:',report['rgbaSha256'])
