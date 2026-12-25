"""Read-only against game configuration, world code, TMX and sibling parts."""
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image

sys.dont_write_bytecode=True
from paint import ROOT, LAYERS, S, LIGHTS, compose, clear
BASE=ROOT.parent
sys.path.insert(0,str(BASE.parent/'tiled-scaffold'))
import check_scaffold as sc

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def parts():
    path=ROOT/'placement.json'
    hashes={path.name:sha(path)}
    masks={}
    reference=clear()
    for _,name,pic,x,y in compose():reference.alpha_composite(pic,(x,y))
    out=clear()
    centers=[]
    rows=json.loads(path.read_bytes())
    for item in rows:
        name=item['file']
        part=ROOT/name
        target=item['layer']
        hashes[name]=sha(part)
        x,y=item['x'],item['y']
        assert type(x)==type(y)==int and target in LAYERS
        with Image.open(part) as pic:
            assert pic.format=='PNG' and pic.mode=='RGBA'
            assert pic.getbbox()==(0,0,*pic.size)
            assert 0<=x<=640-pic.width and 0<=y<=360-pic.height
            alphas={a for count,a in pic.getchannel('A').getcolors()}
            assert 0 in alphas and (max(alphas)<255 if target==LAYERS[0] else alphas=={0,255}),name
            if name=='parts/bell-lamp.png':
                assert pic.size==(15,34)
                centers.append((x+7,y+12))
                assert all(pic.getpixel((u,v))[0]>100 for u in range(4,11) for v in range(9,16))
            out.alpha_composite(pic,(x,y))
            mask=masks.setdefault(part.stem,set())
            px=pic.load()
            mask.update((x+i,y+j) for j in range(pic.height) for i in range(pic.width) if px[i,j][-1])
    assert centers==LIGHTS
    assert out.tobytes()==reference.tobytes()
    out.save(ROOT/'props.png')
    return out,masks,dict(parts=len(hashes)-1,placements=len(rows),sha256=hashes,lampCenters=centers)

def context():
    image=Image.open(BASE/'terrain/preview.png').convert('RGBA')
    includes={}
    items=[]
    for folder in ('buildings','workshop','shops','landmarks','bridge','props'):
        src=BASE/folder/'placement.json'
        if not src.exists():continue
        includes[folder]=sha(src)
        for item in json.loads(src.read_bytes()):
            if item['layer'] in sc.BASE:items.append((src.parent,item))
    for folder,item in sorted(items,key=lambda v:v[1]['layer']):
        image.alpha_composite(Image.open(folder/item['file']),(item['x'],item['y']))
    image.save(ROOT/'context.png')
    image.resize((1280,720),Image.Resampling.NEAREST).save(ROOT/'context-2x.png')
    cuts=[(0,184),(0,256),(155,84),(571,98),(179,20),(65,167),(56,285),(422,277)]
    page=Image.new('RGBA',(290,146),'#272837')
    for n,(x,y) in enumerate(cuts):
        page.paste(image.crop((x,y,x+70,y+70)),(2+n%4*72,2+n//4*72))
    page.resize((1160,584),Image.Resampling.NEAREST).save(ROOT/'details-4x.png')
    includes['terrain']=sha(BASE/'terrain/preview.png')
    return includes

def clearance(masks):
    groups={g.get('name'):{o.get('name'):o for o in g.findall('object')}
            for g in ET.parse(sc.SOURCE).findall('objectgroup')}
    data=sc.check_layout(groups)
    footprints={}
    for state in ('broken','repaired'):
        free,near=sc.flood(*data,state=='repaired')
        walk={(x,360-y) for x,y in free}
        hard=set().union(*(masks[n] for n in ('river-seat','split-oak-rail','bell-lamp')))
        trees=set().union(*(masks[n] for n in ('north-grove','western-bank','east-canopy',
                                             'southwest-canopy','southeast-canopy')))
        shadows=set().union(*(m for name,m in masks.items() if 'shadow' in name))
        all_pixels=set().union(*masks.values())
        soft=set().union(*(m for n,m in masks.items() if 'shadow' not in n))-(hard|trees)
        obj=hard|trees|soft
        print(state, len(walk),'hard',len(hard&walk),'trees',len(trees&walk),'carpet',len(soft&walk))
        assert not (hard|trees)&walk,sorted((hard|trees)&walk)[:10]
        assert len(near)==9 and not any((x,360-y) in obj for x,y in near.values())
        assert not any((x,360-y) in obj for x,y in data[2].values())
        assert (data[0][0],360-data[0][1]) not in obj
        for name,x0,y0,x1,y1 in [('bridge',24,226,125,266),('gate',286,272,350,327),
                               ('clock',586,157,612,184),('clue',523,232,605,285),
                               ('plaza',168,183,343,253)]:
            occupied=[(x,y) for x,y in all_pixels if x0<=x<=x1 and y0<=y<=y1]
            assert not occupied,(name,occupied[:5])
        for box in groups['hud_safe'].values():
            l,t,r,b=sc.box(box)
            assert not any(l<=x<r and t<=y<b for x,y in hard)
        footprints[state]=dict(reached=len(walk),near={key:[x,360-y] for key,(x,y) in near.items()},
                hardOnWalk=len(hard&walk),treeOnWalk=len(trees&walk),
                groundCoverOnWalk=len(soft&walk),shadowOnlyOnWalk=len((shadows-obj)&walk))
    return footprints

if __name__=='__main__':
    out,masks,report=parts()
    report['walk']=clearance(masks)
    report['context']=context()
    (ROOT/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
