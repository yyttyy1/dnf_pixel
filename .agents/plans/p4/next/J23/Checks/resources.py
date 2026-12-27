"""Verify the candidate bytes, importer metadata, and actual frame endpoints offline."""
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import sys
from PIL import Image

PACKS = Path(__file__).resolve().parents[2]
J38 = PACKS/'J38'
J57 = PACKS/'J57'


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def text(p):
    return p.read_text(encoding='utf-8-sig')


def entries(p):
    return {path:h for h,path in (r.split('  ',1) for r in text(p).splitlines())}


def index_resources(assets):
    keys, guid = {}, {}
    for p in assets.rglob('*'):
        if p.suffix=='.meta':
            require(p.with_suffix('').exists(),('orphan meta',p))
            ids = re.findall(r'^guid: ([0-9a-f]{32})$', text(p),re.M)
            require(len(ids)==1 and ids[0] not in guid,('ambiguous GUID',p,ids))
            guid[ids[0]]=p
        else:
            require(Path(str(p)+'.meta').is_file(),('missing meta',p))
            if p.is_file() and 'Resources' in p.parts:
                key = '/'.join(p.with_suffix('').parts[p.parts.index('Resources')+1:])
                require(key.casefold() not in keys,('ambiguous Resources path',key))
                keys[key.casefold()]=key
    return keys, guid


def imported(p, expected, size):
    require(sha256(p.read_bytes()).hexdigest()==expected,('unrecognized asset',p))
    meta = text(p.with_suffix('.png.meta'))
    for name,value in {'filterMode':0,'enableMipMap':0,'wrapU':1,'wrapV':1,'nPOTScale':0,'alphaUsage':1}.items():
        require(re.findall(rf'^ +{name}: (\d+)$',meta,re.M)==[str(value)],(p,name))
    targets = re.findall(r'^ +buildTarget: (\w+)$',meta,re.M)
    require({'DefaultTexturePlatform','Standalone'}<=set(targets) and
            re.findall(r'^ +textureCompression: (\d+)$',meta,re.M)==['0']*len(targets),(p,'compression'))
    limits = re.findall(r'^ +maxTextureSize: (\d+)$',meta,re.M)
    require(limits and min(map(int,limits))>=max(size),(p,'size limit'))
    with Image.open(p) as im:
        require(im.mode=='RGBA' and im.size==size,(p,im.mode,im.size))
        im.verify()


def atlas(project,keys):
    outputs = entries(J38/'outputs.sha256')
    a = J38/'atlas.json'
    require(sha256(a.read_bytes()).hexdigest()==outputs['atlas.json'],'J38 atlas drift')
    data = json.loads(text(a))
    require(data['cell']==[256,192] and data['columns']==8 and data['origin']=='top-left','atlas contract')
    root = project/'Assets/Resources/P4/J38'
    frames, count = {}, 0
    for page,total in [('idle',60),('motion',32),('bridge',64)]:
        prefix = '' if page=='motion' else page+'-'
        names = [page,prefix+'spirit',prefix+'fx']
        names += [page+'-'+k for k in ('behindweapon','weapon','infrontofweapon')]
        for name in names:
            path = root/(name+'.png')
            key = 'P4/J38/'+name
            require(keys.get(key.casefold())==key,key)
            imported(path,outputs[path.relative_to(project).as_posix()],(2048,768 if page=='motion' else 1536))
            count+=1
        images = [Image.open(root/(name+'.png')) for name in names]
        slots = []
        for clip in data[page]:
            for index,row in enumerate(data['clips'][clip]):
                s = row['slot']
                x,y = s%8*256,s//8*192
                cells = [im.crop((x,y,x+256,y+192)) for im in images]
                require(cells[0].getbbox() and cells[1].getbbox(),(clip,index,'empty body/spirit'))
                full = Image.alpha_composite(Image.alpha_composite(cells[3],cells[4]),cells[5])
                require(full.tobytes()==cells[0].tobytes(),(clip,index,'held staff layer drift'))
                frames[clip,index] = tuple(sha256(im.tobytes()).digest() for im in cells[:3])
                slots.append(s)
            frames[clip,-1] = frames[clip,index]
        require(slots==list(range(total)),page)
        for im in images:
            im.close()
    # Compare actual body, spirit and light pixels at both ends, independently of slot IDs.
    idle = ('idle',0)
    for side,other,support,run,landing in [('right','left',4,0,1),('left','right',0,4,0)]:
        walk = ('walk-'+side,support)
        sprint = ('run-'+side,run)
        edges = {'start-'+side:(idle,('walk-'+side,landing)), 'stop-'+side:(walk,idle),
                 'accelerate-'+side:(walk,sprint), 'brake-'+side:(sprint,walk),
                 f'turn-{side}-to-{other}':(walk,('walk-'+other,4-support))}
        for clip,(first,last) in edges.items():
            require(frames[clip,0]==frames[first] and frames[clip,-1]==frames[last],clip)
    return count


def audit(project,case):
    require(__debug__, 'run with Python checks enabled')
    keys, guids = index_resources(project/'Assets')
    n = atlas(project,keys)
    targets = entries(J57/'changes.sha256')
    for path,h in targets.items():
        if path.endswith('.png'):
            imported(project/path,h,(96,24))
        elif path.endswith('.meta'):
            require(sha256((project/path).read_bytes()).hexdigest()==h,path)
    for key in ['P4/forge/items','P4/forge/staves']:
        require(keys.get(key.casefold())==key,key)
    sys.path.insert(0,str(J57))
    try:
        run_path(str(J57/'check.py'))['artwork'](project)
    finally:
        sys.path.pop(0)
    rt = project/'Assets/Campaign/Runtime'
    calls = {
        'Features/forge/ForgePage.cs':['ForgeTile(entry.Def.id,','ForgeTile(def.id,','{def.name}'],
        'Features/forge/ForgeRouteHud.cs':['ForgeTile(map.Entry.Def.id,','map.Entry.Def.name'],
        'Adventure/CampaignHud.cs':['ForgeTile(item.itemId,','{def.name}'],
        'Features/roster/RosterHud.cs':['"P4/J38/idle"','98f/2048, 1382f/1536, 64f/2048, 64f/1536'],
        'Adventure/SummonArt.cs':['Frame("J38/" + key','body.flipX = false;'],
        'Adventure/TownCanvas.cs':['DrawSummoner('],
    }
    for name,needles in calls.items():
        for needle in needles:
            require(needle in text(rt/name),(name,needle))
    report = (f'{len(guids)} unique GUIDs, {len(keys)} unique Resources keys. J38: {n} original PNGs, '
              '156 body layer composites and 20 three-layer endpoints exact. J57: four staves + inventory, '
              'forge and source hooks. Point, clamp, NPOT, no mipmap/compression (metadata only).')
    print(report,flush=True)
    (case/'resources.txt').write_bytes((report+'\n').encode())
