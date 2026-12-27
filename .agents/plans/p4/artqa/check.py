"""Production-size art checks and optional replay contact sheets. Python 3.10+ and Pillow."""
import argparse
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
P4 = HERE.parent
TMP = HERE.parents[2] / 'tmp/p4-artqa'
args = argparse.ArgumentParser(description=__doc__)
args.add_argument('--resources', type=Path, help='Optional merged Unity Resources/P4 directory')
args.add_argument('--replay', action='store_true', help='Render combat snapshots written by replay.ps1')
opt = args.parse_args()
SHEETS = [
    'watcher_guard stone_thrower gatekeeper gatekeeper_extra gatekeeper_slam gatekeeper_p2 gatekeeper_p2_slam gatekeeper_p2_wall',
    'mine_shield mine_slinger mine_overseer mine_overseer_p2',
    'rift_siphon rift_siphon_flood rift_warden rift_lockmaster rift_lockmaster_reflux rift_lockmaster_p2 rift_lockmaster_p2_reflux',
    'court_mirror court_scribe court_keeper court_keeper_drain court_keeper_seal court_keeper_p2 court_keeper_p2_drain court_keeper_p2_seal',
]
BOSSES = ('gatekeeper','mine_overseer','rift_lockmaster','court_keeper')
MAPS = ['monsters/'+name for name in ('field','pair','sentry','available','used')] + [
    k+'/'+s for k in ('mine','rift','court') for s in ('field','boss')]
LOOKS = ['base','sleeve','sword','both']
CLIPS = set('idle walk run jump hurt X A S D'.split())

def resource(key):
    group = key.split('/')[0]
    return (opt.resources or P4/group/'Resources/P4') / key

def need(ok, detail):
    if not ok:
        raise ValueError(detail)

@lru_cache(10)
def image(key):
    with Image.open(resource(key+'.png')) as png:
        need(png.format=='PNG' and png.mode in ('RGB','RGBA'), (key,png.mode))
        return png.convert('RGBA')

def json_file(key):
    return json.loads(resource(key+'.json').read_text(encoding='utf-8-sig'))

def bottom_crop(img,x,y,w,h):
    return img.crop((x,img.height-y-h,x+w,img.height-y))

def validate():
    if opt.resources:
        # Compare independent groups against the merged Resources root, including non-PNG
        # indices. A complete set of sheets alone still falls back to the static avatar.
        originals={p.relative_to(p.parents[1]):p for p in P4.glob('*/Resources/P4/*/*')
                   if p.is_file() and p.suffix in ('.png','.json')}
        absent=[name.as_posix() for name in originals if not (opt.resources/name).is_file()]
        changed=[name.as_posix() for name,path in originals.items()
                 if (opt.resources/name).is_file() and path.read_bytes()!=(opt.resources/name).read_bytes()]
        need(not absent and not changed,{'absent':absent,'different':changed})
        print('Matched source files:',len(originals))
    for key in MAPS:
        bg=image(key)
        need(bg.size==(1194,672) and bg.getchannel('A').getextrema()==(255,255),key)
    for ch, atlas in enumerate(SHEETS,1):
        for key in atlas.split():
            sheet=image('beast%d/%s'%(ch,key))
            w,h=(256,224) if key.startswith(BOSSES) else (128,128)
            need(sheet.size==(8*w,6*h), (key,sheet.size))
            alpha=sheet.getchannel('A')
            for j in range(6):
                for i in range(8):
                    mask=alpha.crop((i*w,j*h,(i+1)*w,(j+1)*h))
                    bbox=mask.getbbox()
                    need(bbox and mask.getextrema()==(0,255), ('blank or opaque',key,i,j))
                    need(bbox[0]>0 and bbox[1]>0 and bbox[2]<w and bbox[3]<h, ('edge',key,i,j,bbox))
                    if j==0 and key!='gatekeeper_extra':
                        need(abs(h-12-bbox[3])<=4, ('idle pivot',key,i,bbox[3],h-12))
    frames = json_file('hero/poses')['frames']
    need(len(frames)==195 and {f['clip'] for f in frames}==CLIPS, 'hero clips')
    for look in LOOKS:
        sheet=image('hero/'+look)
        need(sheet.size==(2048,2048),look)
        occupied=Image.new('1',sheet.size)
        last=defaultdict(lambda:-1)
        for f in frames:
            x,y,w,h,px,py,clip,ms=(f[k] for k in ('x','y','w','h','px','py','clip','ms'))
            need(0<=x<x+w<=2048 and 0<=y<y+h<=2048 and 0<=px<=w and 0<=py<=h,('hero bounds',f))
            need(ms>last[clip],('hero timing',f))
            last[clip]=ms
            rect=(x,y,x+w,y+h)
            need(not occupied.crop(rect).getbbox(),('hero overlap',f))
            occupied.paste(1,rect)
            cell=bottom_crop(sheet,x,y,w,h)
            need(cell.getbbox() and cell.getchannel('A').getextrema()==(0,255),('hero cell',look,f))
    fx=image('monsterfx/mountain')
    need(fx.size==(2048,1024),'monsterfx')
    total=0
    for c in json_file('monsterfx/cues')['clips']:
        frames=c['frames']
        need(len(frames)%7==0 and len(c.get('pins',[]))%3==0, c['id'])
        for i in range(0,len(frames),7):
            t,x,y,w,h,px,py=frames[i:i+7]
            need(0<=x<x+w<=2048 and 0<=y<y+h<=1024,('fx bounds',c['id'],i))
            need(bottom_crop(fx,x,y,w,h).getbbox(),('fx empty',c['id'],i))
            total+=1
    need(total==243, ('fx frames',total))
    print('OK: 11 backdrops, 27 monster sheets (1296 slots), 4 outfits (780 poses), 243 FX frames')

@lru_cache(None)
def shadow(large):
    # TrainingSprites.Shadow, pixel centres, nearest scale on bosses.
    tex=Image.new('RGBA',(64,14))
    for y in range(14):
        for x in range(64):
            r=((x+.5-32)/32)**2+((y+.5-7)/7)**2
            if r<=1: tex.putpixel((x,y),(38,15,23,80 if r>.65 else 142))
    return tex.resize((102,19),Image.Resampling.NEAREST) if large else tex

def tint(cell,g,b):
    return ImageChops.multiply(cell, Image.new('RGBA',cell.size,(255,round(255*g),round(255*b),255)))

@lru_cache(512)
def monster(key,row,col):
    tex=image(key)
    w,h=tex.width//8,tex.height//6
    return tex.crop((col*w,row*h,(1+col)*w,(1+row)*h))

def actors(s):
    actors=[]
    for e in s['enemies']:
        if not e['IsAlive']: continue
        cell=monster(e['Path'][3:],e['Row'],e['Column'])
        if e['Facing']>0: cell=cell.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        f=min(e['FlashMs']/160,1)
        if f: cell=tint(cell,1-f*.13,1-f*.5)
        x,y=round(e['X']),round(e['Y'])
        actors.append((3*y+1,e['id'],cell,x-cell.width//2,y-cell.height+12,x,y))
    hero=s['hero']
    f=next(f for f in reversed(poses) if f['clip']==hero['Clip'] and f['ms']<=hero['Ms']+.0001)
    look=LOOKS[int(s['room'][1])-1]
    cell=bottom_crop(image('hero/'+look),f['x'],f['y'],f['w'],f['h'])
    px=f['px']
    if hero['Facing']<0:
        cell=cell.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        px=cell.width-px
    if hero['HurtMs']>0 and int(hero['HurtMs']/80)%2==0:
        cell=tint(cell,.48,.4)
    x,y=round(hero['X']),round(hero['Y'])
    actors.append((3*y+2,'hero',cell,x-px,round(hero['Y']-hero['JumpHeight'])-f['h']+f['py'],x,y))
    return sorted(actors,key=lambda a:a[0])

def background(room):
    chapter=int(room[1]); stage=int(room[4])
    return MAPS[stage-1] if chapter==1 else MAPS[5+(chapter-2)*2+int(stage==4)]

def render(s,bg=None):
    scene=image(bg or background(s['room'])).copy()
    cast=actors(s)
    for _,name,_,_,_,x,y in cast:
        shade=shadow(name in BOSSES)
        scene.alpha_composite(shade,(x-shade.width//2,y-shade.height//2))
    for _,_,cell,x,y,_,_ in cast: scene.alpha_composite(cell,(x,y))
    return scene.convert('RGB')

def overlap(a,b):
    _,_,src,l,t,*_ = a
    _,_,over,x,y,*_ = b
    overlap=Image.new('L',src.size)
    overlap.paste(over.getchannel('A'),(x-l,y-t))
    def ink(mask): return sum(v*n for v,n in enumerate(mask.histogram()))
    common=ink(ImageChops.multiply(overlap,src.getchannel('A')))
    return round(common/ink(src.getchannel('A'))*100,1),round(common/ink(over.getchannel('A'))*100,1)

def inspect(rooms):
    result={}
    for room,seq in rooms.items():
        overlaps=[]
        for s in seq:
            enemies=[a for a in actors(s) if a[1]!='hero']
            peak=0
            for i,a in enumerate(enemies):
                for b in enemies[i+1:]:
                    occ=overlap(a,b)
                    if a[0]==b[0]: peak=max(peak,max(occ))
                    else: peak=max(peak,occ[0])
            overlaps.append(peak)
        result[room]={'spawnMaxPct':overlaps[0],'peakPct':max(overlaps),'samplesOver40Pct':sum(v>40 for v in overlaps)}
    return result

def edges(png,sheet):
    # Luma difference between an unlit idle silhouette and the map *under that same edge*.
    # Inset of 1 pixel avoids assuming a particular antialiasing technique.
    if sheet.startswith('hero/'):
        f=next(f for f in poses if f['clip']=='idle')
        cell=bottom_crop(image(sheet),f['x'],f['y'],f['w'],f['h'])
        px,py=f['px'],f['py']
    else:
        cell=monster(sheet,0,0)
        px,py=cell.width//2,12
    mask=cell.getchannel('A').point(lambda v: 255 if v>=128 else 0)
    edge=ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(3)))
    scores=[]
    for x in (245,460,675,890):
        for y in (424,500,582):
            l,t=x-px,y-cell.height+py
            local=image(png).crop((l,t,l+cell.width,t+cell.height)).convert('L')
            diff=ImageChops.difference(local,cell.convert('L')).histogram(edge)
            scores.append(round(sum(diff[24:])/sum(diff)*100,1))
    return min(scores)

def text(img,x,y,label):
    d=ImageDraw.Draw(img)
    d.text((x,y),label,font=ImageFont.load_default(),fill='#f4debc')

def compose(rooms):
    # Fixed 1:1 windows; all moving sprites use the poses, orientations and anchors from a real tick.
    cols=[('C1-03',6,552),('C1-04',18,734),('C2-03',6,600),('C2-04',18,574),
          ('C3-03',10,453),('C3-04',11,330),('C4-03',6,554),('C4-04',13,576)]
    def board(k):
        w,h=594,310
        out=Image.new('RGB',(2*w+18,(h+24)*4+6),'#131724')
        for idx,(room,start,center) in enumerate(cols):
            s=rooms[room][start+k]
            left=center-w//2
            tile=render(s).crop((left,283,left+w,283+h))
            x,y=(idx%2)*(w+6)+6,(idx//2)*(h+24)+6
            out.paste(tile,(x,y+18))
            text(out,x+3,y+1,f'{room}    {"PHASE II" if idx%2 else "FIELD"}    /    {s["t"]:04d} ticks    /    {LOOKS[idx//2].upper()}')
        return out
    frames=[board(k) for k in range(19)]
    frames[4].save(HERE/'battles.png')
    frames[0].save(HERE/'battles.webp',save_all=True,append_images=frames[1:],lossless=True,method=2,loop=0,duration=100)
    compare=Image.new('RGB',(1155,436),'#131724')
    for j,key in enumerate(('C3-02','C3-02-proposal')):
        for i,k in enumerate((0,6,11)):
            frame=rooms[key][k]
            tile=render(frame).crop((195,343,574,533))
            x,y=4+i*384,4+j*218
            compare.paste(tile,(x,y+18))
            text(compare,x+4,y+2,f'{key}    /    {frame["t"]} ticks')
    compare.save(HERE/'rift-spacing.png')

def replay():
    rooms=defaultdict(list)
    for line in (TMP/'frames.jsonl').read_text(encoding='utf-8-sig').splitlines():
        frame=json.loads(line)
        rooms[frame['room']].append(frame)
    need(len(rooms)==17 and all(len(seq)==101 for seq in rooms.values()),'incomplete capture')
    scores={}
    for n,group in enumerate(SHEETS,1):
        ids=group.split()
        roster=[ids[0],ids[2] if n==3 else ids[1],BOSSES[n-1]+'_p2']
        for bg in (MAPS[:5] if n==1 else MAPS[5+(n-2)*2:7+(n-2)*2]):
            scores[bg]={name:edges(bg,f'beast{n}/{name}') for name in roster}
            scores[bg].update({look:edges(bg,'hero/'+look) for look in LOOKS})
    stats={'occlusion':inspect(rooms),'minEdgeContrastPct':scores}
    print(json.dumps(stats,indent=2))
    (HERE/'measurements.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf-8')
    compose(rooms)

if __name__=='__main__':
    validate()
    if opt.replay:
        poses=json_file('hero/poses')['frames']
        replay()
