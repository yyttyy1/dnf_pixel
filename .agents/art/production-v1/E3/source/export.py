"""From E3 run python -B source/export.py. All generated files stay in E3."""
from poses import *
from PIL import ImageFont,ImageChops
import json,hashlib

PRE=OUT/'review'
PNG=OUT/'frames'
for path in PRE,PNG:path.mkdir(exist_ok=True)
paper='#cfbfa4'; ink='#232335'; jade='#18414a'

def shadow():
    im=Image.new('RGBA',SIZE)
    d=ImageDraw.Draw(im)
    for w,h,a in [(51,10,36),(46,8,58),(37,6,88),(29,4,118)]:
        d.ellipse((OX-w,OY-h,OX+w-1,OY+h-1),fill=(32,24,47,a))
    return im

def note(image,x,y,label,light=False):
    ImageDraw.Draw(image).text((x,y),label,font=ImageFont.load_default(size=13),fill='#fff1cc' if light else jade)

def scene(im):
    dest=Image.new('RGB',SIZE,paper)
    dest.paste(shade,mask=shade);dest.paste(im,mask=im)
    return dest

def dump(obj,path):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def gif(seq,filename,scale=1):
    delay=[];t=0
    for dt,im in seq:
        t+=dt*scale
        delay.append((t+5)//10*10-sum(delay))
    seq[0][1].save(PRE/filename,save_all=True,append_images=[im for dt,im in seq[1:]],
                   duration=delay,loop=0,optimize=False,disposal=1)

def rect(row):
    x,y,r,b=row['bbox']
    return min(x,y,SIZE[0]-r,SIZE[1]-b)

shade=shadow()
shade.save(OUT/'shadow.png')
dump(colors,OUT/'palette.json')
frames={}; records=[]; imgs={}; keys={}
for phase in (1,2):
    for action,segments in actions(phase):
        name=f'p{phase}_{action}'
        folder=PNG/name;folder.mkdir(exist_ok=True)
        frames[name]=[]; keys[name]=segments
        clock=0
        for seg,poses in segments.items():
            local_ms=0
            for i,(ms,pose_data) in enumerate(poses):
                im,anchors=render(phase,**pose_data)
                file=folder/f'{seg}_{i:02d}.png'
                im.save(file)
                path=file.relative_to(OUT).as_posix()
                item=dict(clip=name,segment=seg,index=i,clip_ms=clock,segment_ms=local_ms,
                          hold_ms=ms,file=path,origin=[OX,OY],bbox=im.getbbox(),**anchors)
                frames[name].append(item); records.append(item); imgs[path]=im
                clock+=ms;local_ms+=ms
dump(dict(size=SIZE,ppu=32,orientation='left',units='px, top-left; origin & foot y exclusive',
          shadow='shadow.png',clips=frames),OUT/'timeline.json')
with (OUT/'anchors.csv').open('w',encoding='utf8',newline='') as stream:
    w=csv.DictWriter(stream,fieldnames=records[0]);w.writeheader();w.writerows(records)

trio=['p1_gate_charge','p1_gate_slam','p2_gate_wall_charge']
def still(name,segment,index):
    f=[r for r in frames[name] if r['segment']==segment][index]
    return imgs[f['file']]

def playback(name,clock):
    end=sum(f['hold_ms'] for f in frames[name])
    if clock>=end:
        return imgs[frames[name[:2]+'_idle'][0]['file']],'ready'
    f=next(r for r in reversed(frames[name]) if r['clip_ms']<=clock)
    return imgs[f['file']],f['segment']

def panel(members):
    pane=Image.new('RGB',(256*len(members),250),ink)
    for i,(im,label) in enumerate(members):
        pane.paste(scene(im),(256*i,0));note(pane,256*i+10,229,label,True)
    return pane

def both(seq,label):
    gif(seq,label+'.gif');gif(seq,label+'-slow.gif',4)

for name in frames:
    seq=[(f['hold_ms'],scene(imgs[f['file']])) for f in frames[name]]
    both(seq,name)

beats=sorted(set((r['clip_ms']+5)//10*10 for n in trio for r in frames[n])|{1530,1940,2270,2570})
seq=[]
for start,end in zip(beats,beats[1:]):
    group=[]
    for n in trio:
        im,step=playback(n,start)
        group.append((im,f'{n}  /  {step}'))
    seq.append((end-start,panel(group)))
both(seq,'three')

board=Image.new('RGB',(768,750),ink)
inkboard=Image.new('RGB',(768,500),ink)
for i,(seg,idxs) in enumerate([('warning',[3,3,3]),('active',[0,0,0]),('recovery',[3,3,3])]):
    members=[(still(n,seg,j),f'{n}  /  {seg}') for n,j in zip(trio,idxs)]
    board.paste(panel(members),(0,i*250))
    if i<2:
        silhouettes=[]
        for im,label in members:
            mono=Image.new('RGBA',SIZE,ink);mono.putalpha(im.getchannel('A'))
            silhouettes.append((mono,label))
        inkboard.paste(panel(silhouettes),(0,i*250))
board.save(PRE/'three.png');inkboard.save(PRE/'silhouette.png')

states=Image.new('RGB',(256*4,250*3),ink)
for i,names in enumerate([
    [('p1_idle',0),('p2_phase',3),('p2_phase',6),('p2_idle',0)],
    [('p1_hurt',0),('p1_break',3),('p2_bell',5),('p2_death',-1)],
    [('p2_wall_stun',0),('p2_wall_stun',1),('p2_wall_stun',4),('p2_wall_stun',-1)]]):
    members=[]
    for n,j in names:
        f=frames[n][j]
        members.append((imgs[f['file']],f"{n}  /  {f['clip_ms']} ms"))
    states.paste(panel(members),(0,i*250))
states.save(PRE/'states.png')

def onion(a,b):
    result=Image.new('RGB',SIZE,'#172634')
    A,B=(imgs[r['file']].getchannel('A') for r in (a,b))
    result.paste('#de7946',(0,0,*SIZE),A)
    result.paste('#5bdbce',(0,0,*SIZE),B)
    result.paste('#62778d',(0,0,*SIZE),ImageChops.darker(A,B))
    for r,c in ((a,'#ffaf5e'),(b,'#99fff5')):
        draw=ImageDraw.Draw(result)
        draw.line([tuple(r['grip']),tuple(r['tip'])],fill=c,width=2)
    draw.line([(0,OY),(255,OY)],fill='#f1cd82')
    return result

sheet=Image.new('RGB',(1024,750),ink)
for i,n in enumerate(trio):
    clips=frames[n]
    a=next(j for j,r in enumerate(clips) if r['segment']=='active')
    r=next(j for j,v in enumerate(clips) if v['segment']=='recovery')
    for j,k in enumerate([a-2,a-1,a,r-1]):
        before,after=clips[k:k+2]
        sheet.paste(onion(before,after),(256*j,i*250))
        note(sheet,j*256+10,i*250+228,f"{n}  {before['clip_ms']} > {after['clip_ms']}",True)
sheet.save(PRE/'onion.png')

for phase in (1,2):
    preview=Image.new('RGB',(1024,500),ink)
    for i,clip in enumerate(['idle','move']):
        members=[]
        for j in ([0,3] if clip=='idle' else [0,2]):
            frame=imgs[frames[f'p{phase}_{clip}'][j]['file']]
            members.extend([(frame,f'{clip} {j} L'),(frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT),f'{clip} {j} R')])
        preview.paste(panel(members),(0,250*i))
    preview.save(PRE/f'p{phase}_facing.png')

def read_csv(name):
    with (ROOT/'Config'/f'{name}.csv').open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

enemy=next(r for r in read_csv('Enemy') if r['Id']=='gatekeeper')
spec={r['Id']:r for r in read_csv('EnemyAttack') if r['EnemyId']=='gatekeeper'}
assert set(spec)==set(enemy['Attacks'].split('|'))
durations={};hashes={};durcheck={}
for name,items in frames.items():
    phase,action=name.split('_',1)
    durations[name]=sum(f['hold_ms'] for f in items)
    if action in spec:
        assert int(phase[-1])>=int(spec[action]['Phase'])
        totals=[sum(f['hold_ms'] for f in items if f['segment']==s) for s in ('warning','active','recovery')]
        assert totals==[int(spec[action][s]) for s in ('WarningMs','ActiveMs','RecoveryMs')]
        durcheck[name]=totals
    else:
        assert durations[name]==dict(idle=800,move=800,hurt=320,phase=900,wall_stun=1400,
                                     death=600,bell=1800,**{'break':900})[action]
    for f in items:
        path=OUT/f['file'];im=Image.open(path)
        assert im.mode=='RGBA' and im.size==SIZE and im.getbbox()==f['bbox']
        a=im.getchannel('A')
        assert {v for count,v in a.getcolors()}=={0,255}
        assert rect(f)>1 and f['bbox'][3]==OY and max(f['rear'][1],f['front'][1])==OY
        assert a.getpixel(tuple(f['grip'])) and a.getpixel(tuple(f['tip']))
        hashes[f['file']]=hashlib.sha256(path.read_bytes()).hexdigest()
for name,ms in {**durations,'three':2570}.items():
    for suffix,factor in [('',1),('-slow',4)]:
        with Image.open(PRE/f'{name}{suffix}.gif') as g:
            actual=0
            for i in range(g.n_frames):
                g.seek(i);g.load();assert g.info['duration']>0
                actual+=g.info['duration']
            assert actual==factor*ms,(name,actual,ms*factor)

wall=68+int(enemy['Radius'])
margin=min(min(f['bbox'][0]+wall-OX,OX+wall-f['bbox'][2]) for f in records)
assert margin>=1,margin
summary=dict(clips=len(frames),frames=len(records),unique_pngs=len(set(hashes.values())),
             alpha=[0,255],min_margin_px=min(map(rect,records)),wall_edge_margin_px=margin,
             gif_totals_verified=(len(frames)+1)*2,nominal_ms=durations,config_verified=durcheck,
             checks=['reopened RGBA, binary alpha, nonempty, uncropped',
                     'all frames bottom exclusive 212; grip and shield tip opaque',
                     'viewport x=106 / 1088, both facings',
                     'configured attack stages and decoded GIF total durations'])
dump(summary,OUT/'verification.json');print(summary)
dump(hashes,OUT/'sha256.json')
