"""Compose 1x transparencies, review sheets and exact half-ms APNGs."""
import csv,hashlib,json,sys,struct,zlib,io
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageSequence
sys.dont_write_bytecode=True
import chase as c
OUT=c.OUT;ROOT=next(f for f in OUT.parents if (f/'AGENTS.md').exists())
read=json.loads((OUT/'readback.json').read_text('utf8'))
assert read['clean_grip_count']==761
for p,sha in read['source'].items():assert hashlib.sha256((OUT.parent/p).read_bytes()).hexdigest()==sha
def rows(file):
    with (ROOT/'Config'/f'{file}.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
animations={v['Id']:int(v['FrameMs'])*len(v['Frames'].split('|')) for v in rows('Animation')}
def timeline(id):
    key='swordsman_'+id
    seg=[r for r in rows('SkillSegment') if r['SkillId']==key]
    evt,=[r for r in rows('SkillEvent') if r['SkillId']==key and r['Active']=='1']
    dur=[float(r['DurationScale'])*animations[r['Anim']] for r in seg]
    idx=int(evt['SegmentIndex'])-1
    return dur,sum(dur[:idx])+dur[idx]*float(evt['At']),int(evt['HitstopMs'])
dur,hit,freeze=timeline('chase');_,xhit,xfreeze=timeline('basic_attack')
assert (dur,hit,freeze,xhit,xfreeze)==([90,110,180],128.5,55,249,70)
def sample(t):return read['poses'][f'{t:g}']
times=c.TIMES
def xy(arr):return ' '.join(f'{x:.3f}' for x in arr)
def write_csv(name,head,rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(head.split());w.writerows(rows)
def table():
    holds=[b-a for a,b in zip(times,times[1:])]+[0];tot=[0,0,0];data=[]
    for i,t in enumerate(times):
        s=sample(t);j=s['image'];idx=0 if t<90 else 1 if t<200 else 2;tot[idx]+=holds[i]
        contacts='+'.join(k for k in 'LR' if s['sole'][k]<.01) or 'flight'
        data.append([f'A{i:02}',s['frame'],t,holds[i],['dash','strike','recovery'][idx],contacts,
            c.MARKS.get(t,''),'0 0 0',xy(s['world']['Pelvis']),xy(j['Grip_Off']),xy(j['Grip_Main']),
            xy(j['Guard']),xy(j['Tip']),round(s['yaw'],3),s['visible_percent']['game.L'],s['visible_percent']['game.R'],
            f'frames/main/{t:05.1f}.png'])
    assert tot==dur
    write_csv('timing.csv','pose_id source_frame time_ms hold_ms segment contacts event root_offset pelvis_xyz grip_L_xy grip_R_xy guard_xy tip_xy yaw_deg visible_L_pct visible_R_pct source',data)

BG='#111e2c';PANEL='#203348';ACTIVE='#17414e';TEXT='#edf4ff';FADE='#9eb9d3';GOLD='#ffd28d';MINT='#76e4d3'
L=Image.Resampling.LANCZOS
@lru_cache(None)
def font(size,bold=False):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
def label(d,x,y,text,size=17,color=TEXT,bold=False,anchor='lt'):
    d.text((x,y),text,font=font(size,bold),fill=color,anchor=anchor)
def paste(im,f,x,y):im.paste(f,(int(x),int(y)),f)
@lru_cache(None)
def src(t,mode='main',prefix=False):
    path=c.SOURCE/'frames'/mode/f'{t:03}.png' if prefix else OUT/'frames'/mode/f'{t:05.1f}.png'
    im=Image.open(path).convert('RGBA');x0,y0,x1,y1=im.getbbox()
    assert x0*y0>0 and x1<im.width and y1<im.height,path
    return im
def crop(t,mode='main',prefix=False):
    f=src(t,mode,prefix);k=f.width//256;box=(76,60,248,192) if mode=='main' else (76,8,248,192)
    assert all(a>=b*k for a,b in zip(f.getbbox()[:2],box[:2])) and all(a<=b*k for a,b in zip(f.getbbox()[2:],box[2:])),(t,mode,f.getbbox())
    return f.crop(tuple(v*k for v in box)).resize((344,(box[3]-box[1])*2),L)
def sheets():
    dest=OUT/'frames'/'native';dest.mkdir(exist_ok=True)
    for t in times:
        for m in ('main','top','clear'):src(t,m)
        src(t).resize((256,192),L).save(dest/f'{t:05.1f}.png')
    keys=[(0,'接普攻'),(62,'压低蓄剑'),(90,'突进'),(110,'前脚落地'),(128.5,'斩过目标'),(149,'带过身前'),(200,'制动'),(380,'低收')]
    for mode,file in [('main','main.png'),('top','top.png'),('clear','top-clear.png')]:
        h=322 if mode=='main' else 422;w=360
        im=Image.new('RGB',(w*4+20,h*2+86),BG);d=ImageDraw.Draw(im)
        title={'main':'主视','top':'俯视','clear':'俯视 · 隐藏头部检查握柄'}[mode]
        label(d,24,18,'A   /   追斩     ·     '+title,24,TEXT,True)
        label(d,im.width-28,24,'普攻 300 ms 接入     /     90 + 110 + 180 ms     /     固定脚底原点',17,FADE,anchor='rt')
        for i,(t,text) in enumerate(keys):
            x=14+(i%4)*w;y=66+(i//4)*h
            d.rounded_rectangle((x,y,x+w-8,y+h-8),10,ACTIVE if t==hit else PANEL)
            label(d,x+16,y+15,text,19,TEXT,True);label(d,x+w-24,y+16,f'{t:g} ms',17,GOLD if t==hit else MINT,anchor='rt')
            paste(im,crop(t,mode),x+4,y+43)
        im.save(OUT/file)
    im=Image.new('RGB',(1100,375),BG);d=ImageDraw.Draw(im)
    label(d,22,15,'相邻姿势   /   浅蓝为前一姿，黄为后一姿；脚底原点对齐',19,TEXT,True)
    for i,t in enumerate([90,128.5,200]):
        x=12+360*i;seq=times[times.index(t)-1:times.index(t)+2]
        d.rounded_rectangle((x,53,x+350,360),8,PANEL)
        label(d,x+15,66,'   ·   '.join(f'{q:g}' for q in seq)+' ms',16)
        for q,col in [(seq[0],MINT),(seq[-1],GOLD)]:
            alpha=crop(q).getchannel('A').point(lambda v:v*.51)
            im.paste(col,(x+3,90,x+347,354),alpha)
        paste(im,crop(t),x+3,90)
    im.save(OUT/'onion.png')

def apng(path,frames,holds):
    # APNG frame control uses a rational delay. A 2000 Hz timebase keeps the
    # half-ms hit and both hit pauses exactly, without GIF rounding.
    def chunk(name,payload):
        raw=name+payload
        return struct.pack('>I',len(payload))+raw+struct.pack('>I',zlib.crc32(raw))
    data=bytearray(b'\x89PNG\r\n\x1a\n');seq=0
    for i,(frame,ms) in enumerate(zip(frames,holds,strict=True)):
        f=io.BytesIO();frame.save(f,format='PNG',compress_level=5);raw=f.getvalue()
        if not i:
            data.extend(raw[8:33]);data.extend(chunk(b'acTL',struct.pack('>II',len(frames),0)))
        data.extend(chunk(b'fcTL',struct.pack('>IIIIIHHBB',seq,*frame.size,0,0,int(ms*2),2000,0,0)));seq+=1
        off=33
        while off<len(raw):
            length=struct.unpack_from('>I',raw,off)[0]
            if raw[off+4:off+8]==b'IDAT':
                block=raw[off+8:off+8+length]
                if not i:data.extend(chunk(b'IDAT',block))
                else:data.extend(chunk(b'fdAT',struct.pack('>I',seq)+block));seq+=1
            off+=length+12
    data.extend(chunk(b'IEND',b''));path.write_bytes(data)
    with Image.open(path) as im:
        assert [round(s.info['duration'],3) for s in ImageSequence.Iterator(im)]==holds

def position(start,t,prefix=False):
    return start if prefix or t<90 else min(1194-68,start+90)

def comparison(t,x=False):
    im=Image.new('RGB',(632,682),BG);d=ImageDraw.Draw(im)
    label(d,22,17,'X   →   A      /      普攻接追斩',22,TEXT,True)
    phase='普攻' if x else '突进' if t<90 else '斩击' if t<200 else '制动'
    if (x and t==249) or (not x and t==128.5):phase+='命中'
    label(d,606,20,f'{phase}     {t:g} ms',18,GOLD,True,'rt')
    f=crop(t,'main',x)
    for i,(start,name) in enumerate([(480,'空地'),(1112,'贴墙')]):
        y=57+i*306;center=148;u=position(start,t,x);shift=u-start
        d.rounded_rectangle((12,y,620,y+296),11,PANEL if not i else ACTIVE)
        label(d,30,y+14,name,18,TEXT,True)
        label(d,602,y+15,f'X   {start}   →   {u}      /      +{shift} px',16,MINT,False,'rt')
        base=y+265
        d.line((34,base,598,base),'#526e83',1)
        for q in range(-50,220,10):
            tx=center+2*q
            d.line((tx,base,tx,base+(9 if q%50==0 else 5)),'#618398')
        if i:
            tx=center+2*(1126-start)
            for yy in range(y+47,base,9):d.line((tx,yy,tx,yy+3),'#bba472',2)
            label(d,600,y+250,'脚底上限 1126',14,GOLD,anchor='rt')
        paste(im,f,center-104+shift*2,base-239)
        tx=center+shift*2
        d.polygon([(tx,base+3),(tx-6,base+12),(tx+6,base+12)],MINT)
    return im

def playback():
    seq=[(t,True) for t in c.X_TIMES]+[(t,False) for t in times]
    holdx=[b-a+(xfreeze if a==xhit else 0) for a,b in zip(c.X_TIMES,c.X_TIMES[1:]+[c.START])]
    holda=[b-a for a,b in zip(times,times[1:])]
    holds=holdx+[h+(freeze if t==hit else 0) for t,h in zip(times,holda)]
    assert sum(holds)==570 and sum(holda)==380
    comparison_frames=[comparison(t,x) for t,x in seq]
    comparison(hit).save(OUT/'comparison.png')
    trace=[]
    for (t,x),h in zip(seq,holds+[0]):
        trace.append(['X' if x else 'A',t,h,position(480,t,x),position(1112,t,x),position(1126,t,x)])
    write_csv('playback.csv','action time_ms review_hold_ms field_x wall_x pinned_x',trace)
    pair=[]
    for t in times:
        im=Image.new('RGB',(716,418),BG);d=ImageDraw.Draw(im)
        for i,(m,n) in enumerate([('main','主视'),('clear','俯视 · 隐藏头部')]):
            x=10+i*354;d.rounded_rectangle((x,10,x+342,408),8,ACTIVE if t==hit else PANEL)
            label(d,x+14,25,n,17,TEXT,True);label(d,x+327,25,f'{t:g} ms',16,GOLD,anchor='rt')
            paste(im,crop(t,m),x,94 if i==0 else 40)
        pair.append(im)
    for speed,suffix in [(1,''),(4,'-slow')]:
        delays=[h*speed for h in holds]+[650]
        apng(OUT/f'combo{suffix}.apng',comparison_frames,delays)
        apng(OUT/f'pose{suffix}.apng',pair,[h*speed for h in holda]+[650])
        # GIF is a convenience copy. Merge close instants, quantize cumulative
        # time and keep at least 20 ms, avoiding browser minimum-delay clamps.
        indices=list(range(len(seq))) if speed==4 else [0,1,3]+[i for i,(t,x) in enumerate(seq) if not x and t in (0,32,62,90,110,128.5,149,175,200,236,280,310,340,360,380)]
        ticks=[round(sum(delays[:i])/10)*10 for i in indices]
        if speed==1:ticks[1]=20
        durations=[b-a for a,b in zip(ticks,ticks[1:])]+[650]
        assert min(durations)>=20
        clips=[comparison_frames[i] for i in indices]
        file=OUT/f'combo{suffix}.gif'
        clips[0].save(file,save_all=True,append_images=clips[1:],duration=durations,loop=0,optimize=True,disposal=1)
        with Image.open(file) as im:assert sum(f.info['duration'] for f in ImageSequence.Iterator(im))==sum(delays)

if __name__=='__main__':table();sheets();playback()
