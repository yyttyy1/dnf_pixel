"""Read the five-scene package's atlas and a candidate overlay. Never imports the artist's code."""
import hashlib
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
AT = HERE.parents[3]
TMP = AT / 'tmp/p4-walkscale'
TMP.mkdir(parents=True, exist_ok=True)
REL = Path('Assets/Resources/P4')
BASE = AT / 'tmp/p4-ui-hub/sword-revtwq0e/Project' / REL
IDLE = BASE / 'j56/swordsman'
OLD = BASE / 'j51/town'
NEW = HERE.parent / 'WalkArt/overlay' / REL / 'j51/town'
W, H, CX, FY = 256, 192, 128, 180


class Atlas:
    def __init__(self, root):
        self.root = root
        data = json.loads((root / 'index.json').read_bytes())
        assert data['actor'] == 'swordsman'
        self.tones, self.weapons = data['tones'], data['weapons']
        self.cells = data['cells']
        self.clips = {c['id']: c['frames'] for c in data['clips']}
        self.pages = []
        for i, p in enumerate(data['pages']):
            path = root / f'page{i}.png'
            im = Image.open(path).convert('RGBA')
            assert im.size == (p['w'], p['h']), path
            self.pages.append(im)

    @lru_cache(2048)
    def cell(self, n):
        assert 0 < n <= len(self.cells), n
        c = self.cells[n-1]
        page = self.pages[c['page']]
        w, h = c['w'], c['h']
        x, y = c['x'], page.height - c['y'] - h
        u, v = CX+c['dx'], FY-c['dy']-h
        assert 0 <= x < x+w <= page.width and 0 <= y < y+h <= page.height
        assert 0 <= u < u+w <= W and 0 <= v < v+h <= H
        return page.crop((x, y, x+w, y+h)), (u, v)

    def paint(self, clip, i, tone=0, sleeve=0, weapon=0, body=False):
        # WornBook.Compose, including Behind, under-blade and equipment-specific FX.
        f = self.clips[clip][i]
        s = sleeve*len(self.tones)+tone
        def fx(name, pos, common=''):
            return f[name][pos] if f.get(name) else (f.get(common) or -1)
        sword = f['weapon'][weapon] if self.weapons[weapon] != 'none' else -1
        ids = [fx('rearByWeapon',weapon,'rearFx'), f['body'][tone], f['back'][s], sword,
               f['front'][s], f['hands'][tone], fx('frontByWeapon',weapon,'frontFx'),
               fx('ghosts',sleeve*len(self.weapons)+weapon), f.get('underBlade') or -1, fx('glints',weapon)]
        assert ids[1] > 0 and (sword > 0 or self.weapons[weapon] == 'none')
        order = (0,7,3,1,2,8,9,4,5,6) if f.get('behind') else (0,7,1,2,8,9,3,4,5,6)
        im = Image.new('RGBA', (W,H))
        for layer in ((1,) if body else order):
            if ids[layer] != -1:
                im.alpha_composite(*self.cell(ids[layer]))
        return im


def group(i):
    if i < 24: return 'walk'
    if i < 38: return 'run'
    if i < 44: return 'idle'
    if i < 64: return None
    if i < 68: return 'start'
    if i < 284: return 'stop' if (i-68)%9 < 4 else 'accel'
    return 'brake'


@lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh' + ('bd' if bold else '') + '.ttc', size)


def comparison(idle, old, new):
    # Native art pixels. All frames use the same foot origin regardless of the sword tip.
    samples = [('待机',None),('起步 1',64),('起步 2',65),('起步 3',66),('起步 4',67),
               ('迈步',15),('换脚',21),('收步',97),('转回',98),('站定',None)]
    step = 114
    image = Image.new('RGB',(100 + step*len(samples),410),'#f6f2e8')
    d = ImageDraw.Draw(image)
    d.text((22,14),'剑士  /  待机到行走',fill='#262b38',font=font(21,True))
    d.text((image.width-22,30),'同一脚底线  ·  原图 1∶1',fill='#485461',font=font(15),anchor='rm')
    for j,(label,slot) in enumerate(samples):
        x = 90 + step*j + step//2
        d.text((x,65),label,fill='#4c5660',font=font(15),anchor='mm')
    for row,(atlas,title,color) in enumerate([(old,'原版','#9a4639'),(new,'新版','#176a60')]):
        y=225+row*162
        d.rectangle([10,y-143,image.width-11,y+8],fill='#ded3b7')
        d.line((90,y-109,image.width-19,y-109),fill='#c3b99f')
        d.line((90,y,image.width-19,y),fill='#8a806d')
        d.text((48,y-62),title,fill=color,font=font(19,True),anchor='mm')
        for j,(_,slot) in enumerate(samples):
            x=90+step*j+step//2
            im=idle.paint('angled',0) if slot is None else atlas.paint('town',slot)
            image.paste(im,(x-CX,y-FY),im)
    image.save(HERE/'proportions.png')


MOTION = [i for i in range(316) if group(i) not in (None,'idle')]


def head_bounds(im):
    y = im.getbbox()[1]
    x, _, r, _ = im.crop((0,y,W,y+46)).getbbox()
    return x,y,r-x


def head_print(im,x,y,view):
    # The alternate sleeve crosses the left shoulder at y=51..53. The complete
    # head including this region is also checked on the unoccluded body layer.
    if view == 'angled':
        return im.crop((x,y,x+57,y+55)).tobytes()
    return (im.crop((x,y,x+61,y+51)).tobytes() +
            im.crop((x+33,y+51,x+61,y+54)).tobytes())


def verify(idle,new):
    assert len(MOTION)==290 and len(new.clips['town'])==316
    assert len(new.tones)==6 and new.tones==idle.tones
    assert len(new.weapons)==5 and new.weapons==idle.weapons
    refs={}
    for view in ('angled','right'):
        for tone in range(6):
            im=idle.paint(view,0,tone,body=True)
            x,y,width=head_bounds(im)
            depth=55 if width==57 else 54
            refs[view,tone]=im.crop((x,y,x+width,y+depth)).tobytes()
            for s in range(2):
                im=idle.paint(view,0,tone,s)
                refs[view,tone,s]=head_print(im,x,y,view)
    counts=Counter()
    for slot in MOTION:
        first=new.paint('town',slot)
        x,y,width=head_bounds(first)
        assert width in (57,61) and 107 <= FY-y <= 110, slot
        view='angled' if width==57 else 'right'
        depth=55 if width==57 else 54
        for t in range(6):
            body=new.paint('town',slot,t,body=True)
            assert body.crop((x,y,x+width,y+depth)).tobytes()==refs[view,t], (slot,t,view)
            for s in range(2):
                for w in range(5):
                    pose=new.paint('town',slot,t,s,w)
                    assert head_bounds(pose)==(x,y,width), (slot,t,s,w)
                    assert head_print(pose,x,y,view)==refs[view,t,s], (slot,t,s,w,view)
                    counts[view]+=1
    return dict(counts)


def sample(atlas,clip,i,revision):
    pose=atlas.paint(clip,i)
    body=atlas.paint(clip,i,body=True)
    x,y,width=head_bounds(pose)
    # The top of the blue lower garment, excluding the edge and above-waist accessories.
    px=body.load()
    waist=next(h for h in range(44,27,-1) if sum(
        a and b>85 and r<65 and b>max(r,g)+50 for col in range(CX-16,CX+17)
        for r,g,b,a in [px[col,FY-h]]) >= 6)
    record=dict(revision=revision,clip=clip,slot=i,state=group(i) if clip=='town' else clip,
                top=FY-y,width=width,waist=waist,sole=FY-body.getbbox()[3])
    # Hand-labelled last chin outline: J56 angled 54, right 53, J51 walk 71
    # (zero-based relative to the first opaque hair pixel). No extrapolation to old running heads.
    depth={57:55,61:54}.get(width)
    if revision=='old' and group(i)=='walk': depth=72
    if depth:
        px=pose.load()
        region=[(u,v,r,g,b) for u in range(x,x+width) for v in range(depth)
                for r,g,b,a in [px[u,y+v]] if a]
        iris=[FY-y-v for _,v,r,g,b in region if v<depth-7 and b>80 and r<45 and b>max(r,g)+50]
        skin=[(u,v) for u,v,r,g,b in region if v<depth-2 and r>=200 and 65<g<225 and r>g+28 and b<g-10]
        face_w,face_h=[max(axis)-min(axis)+1 for axis in zip(*skin)]
        record.update(head_h=depth,face_w=face_w,face_h=face_h,
                      eye=round(sum(iris)/len(iris),1) if iris else None)
        colors=Counter(body.crop((CX-16,y+depth,CX+17,y+depth+18)).get_flattened_data())
        def n(*palette): return sum(colors[tuple(bytes.fromhex(c))+(255,)] for c in palette)
        record.update(vest=n('36466d','495a81','859abd'),shirt=n('fcf0db','e8d9c4'))
    return record


def faces(idle,old,new):
    data = [(idle,'angled','斜面待机'),(idle,'right','侧面待机'),
            (old,'town','原步行'),(new,'town','新步行')]
    image=Image.new('RGB',(4*380,432),'#f6f2e8')
    d=ImageDraw.Draw(image)
    d.rectangle((0,43,image.width-1,375), fill='#ded3b7')
    for i,(atlas,clip,label) in enumerate(data):
        im=atlas.paint(clip,0)
        x,y,width=head_bounds(im)
        depth={57:55,61:54,81:72}[width]
        center=380*i+190
        d.text((center,20),label,fill='#262b38',font=font(20,True),anchor='mm')
        d.text((center,402),f'{width} × {depth} px',font=font(21,True),fill='#262b38',anchor='mm')
        # Head study only. In the main comparison all actors are aligned at the sole.
        cut=im.crop((x,y,x+width,y+depth))
        cut=cut.resize((width*4,depth*4),Image.Resampling.NEAREST)
        image.paste(cut,(center-2*width,355-depth*4),cut)
    image.save(HERE/'heads-4x.png')


def digest(root):
    return {file.name: hashlib.sha256(file.read_bytes()).hexdigest()
            for file in [root/'index.json', *sorted(root.glob('page*.png'))]}


def run():
    hashes = {k:digest(p) for k,p in [('idle',IDLE),('old',OLD),('new',NEW)]}
    idle,old,new=map(Atlas,[IDLE,OLD,NEW])
    outfitted=verify(idle,new)
    assert sum(outfitted.values()) == 17400
    ref=[sample(idle,c,i,'reference') for c in ('angled','right') for i in range(6)]
    rows=[sample(atlas,'town',i,tag) for atlas,tag in ((old,'old'),(new,'new')) for i in MOTION]
    for r in rows:
        if r['revision']=='new':
            if r['width']==61:
                assert r['top']-r['waist']==73 and r['face_w']==38 and r['face_h']==25, r
                assert r['vest'] and r['shirt'],r
            if r['state'] in ('start','walk','stop'):
                assert r['sole'] in (0,1), r
    (TMP/'slots.json').write_text(json.dumps(ref+rows,indent=2),encoding='utf8')
    ranges={}
    for tag in ('old','new'):
        ranges[tag]={}
        for state in dict.fromkeys(group(i) for i in MOTION):
            selected=[r for r in rows if r['revision']==tag and r['state']==state]
            bounds={'slots':len(selected)}
            for key in ('top','width','head_h','face_w','face_h','eye','waist','sole'):
                if all(key in r for r in selected):
                    values=[r[key] for r in selected]
                    bounds[key]=[min(values),max(values)]
            ranges[tag][state]=bounds
    assert hashes['new']==digest(NEW)
    comparison(idle,old,new)
    faces(idle,old,new)
    summary=dict(sha256=hashes,combinations=outfitted,slots=ranges)
    (HERE/'results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    print(outfitted, ranges['new']['walk'])


if __name__=='__main__':
    run()
