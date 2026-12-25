"""Rebuild the review from the independent Blender readback only."""
from pathlib import Path
from hashlib import sha256
from math import dist,atan2,degrees,cos,sin,radians,hypot
from PIL import Image,ImageDraw,ImageFont,ImageChops
from functools import lru_cache
import json,csv

OUT=Path(__file__).resolve().parent
B=OUT/'readback';SRC=OUT.parent/'horizontal-draw-v2'
def sha(p):return sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def verify():
    for root,inputs in [(B,load(B/'fingerprints.json')),(SRC,load(B/'samples.json')['inputs'])]:
        for key,expected in inputs.items():assert sha(root/key)==expected,'stale input: '+key
verify()
d=load(B/'samples.json'); times=d['render_times_ms']; rows=[d['samples'][str(t)] for t in range(521)]
assert d['inputs']['action/horizontal-draw.blend']=='188bedcc53aee32d6b859d9cfc090788baca9a25b95fa891b56c8fb4e906987e'
def j(t,key):return rows[t]['world'][key]
def vis(t,side,view='game'):return rows[t]['visibility'][view+'.'+side]['percent']
def write(name,records):
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=records[0]);w.writeheader();w.writerows(records)
def xyz(v):return '/'.join(f'{x:.4f}' for x in v)
def offset(t):return xyz([x-o for x,o in zip(j(t,'Pelvis'),j(0,'Pelvis'))])
def contact(t):return 'ball.R + '+('sole.L' if rows[t]['sole_L']<.001 else 'swing.L')+'; grip.R + grip.L'
events={0:'left_load',145:'coil',176:'drive',220:'sweep',249:'hit',257:'nearest_forward',373:'nearest_right',490:'settle',520:'stop'}
write('timing.csv',[dict(pose_id=f'H3_{t:03d}',source_frame=t,hold_ms=u-t,contacts=contact(t),event=events.get(t,''),root_offset=offset(t),yaw_deg=rows[t]['yaw'],face_deg=rows[t]['face'],grip=xyz(j(t,'Sword_CTRL')),tip=xyz(j(t,'Tip'))) for t,u in zip(times,times[1:]+[520])])
write('occlusion.csv',[dict(ms=t,view=view,hand=s,visible_pct=vis(t,s,view),isolated_area_px2=rec['area'],occluders_4x4=json.dumps({k:v for k,v in rec['cover'].items() if k!='visible'})) for t in times for view in ('game','top') for s in 'RL' for rec in [rows[t]['visibility'][view+'.'+s]]])
fields=['ms','yaw','face','elevation','guard_pitch','guard_to_width','wrist_roll_R','wrist_roll_L','mesh_length','blade_width','grip_R','grip_L','px_R','px_L','sole_R','sole_L','knee_flex_R','knee_flex_L','hip_yaw','chest_yaw']
write('trajectory.csv',[dict(**{k:r[k] for k in fields},**{k:xyz(v) for k,v in r['world'].items() if k in ('Tip','Guard','Pelvis','Sword_CTRL','hand.R','hand.L','ball.R','ball.L','heel.R','heel.L')}) for r in rows])
bg='#111e30'; card='#1b3046'; line='#36536a'; white='#f2f6fb'; dim='#a6bfd3'; hot='#ffcc7c'; cool='#6ce5d5'; rose='#ff958a'
@lru_cache(None)
def font(n,bold=False):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',n)
def text(g,x,y,s,size=18,color=white,bold=False,anchor='lt'):
    g.text((x,y),s,font=font(size,bold),fill=color,anchor=anchor)
def image(t,v):return Image.open(B/v/f'{t:03}.png').convert('RGBA')
def tile(t,v,size=2):
    im=image(t,v); k=im.width//256
    box=(60,59,240,187) if v=='main' else (60,0,240,192)
    crop=im.crop(tuple(z*k for z in box))
    return crop.resize((180*size,(box[3]-box[1])*size),Image.Resampling.LANCZOS)
def paste(im,p,x,y):im.paste(p,(x,y),p)
def page(w,h,title,subtitle):
    im=Image.new('RGB',(w,h),bg); g=ImageDraw.Draw(im)
    text(g,30,23,title,30,white,True);text(g,31,70,subtitle,18,dim)
    text(g,w-30,30,'H3    /    v03    ·    188bedc',18,cool,True,'rt')
    return im,g

def sheet():
    key=[(0,'左侧双握'),(145,'蓄势'),(190,'转胯'),(220,'横拔'),(249,'命中事件'),(315,'过身'),(373,'经过正右'),(520,'右腰停剑')]
    im,g=page(1540,1560,'横斩   /   主视与顶视','上：固定游戏镜头     下：完整顶视     右为正前 0°，下为自身正右 +90°     角度按剑身实测')
    for i,(t,label) in enumerate(key):
        x,y=20+i%4*378,112+i//4*716
        color=hot if t==249 else cool if t==520 else white
        g.rounded_rectangle((x,y,x+364,y+700),10,card,outline=hot if t==249 else line,width=2)
        text(g,x+15,y+17,f'{t:03} ms   {label}',20,color,True);text(g,x+348,y+17,f'{rows[t]["yaw"]:+.1f}°',20,color,True,'rt')
        paste(im,tile(t,'main'),x+2,y+42);g.line((x+14,y+305,x+349,y+305),line,1)
        paste(im,tile(t,'top'),x+2,y+309)
    im.save(OUT/'paired.png')

def occlusion():
    im,g=page(1540,914,'双握   /   遮挡复核','上：主视局部，不加标记     下：同一时刻顶视，仅隐藏头部与表情     百分比为主视掌指可见面积')
    for i,t in enumerate([0,249,315,328,373,520]):
        x,y=22+i%3*502,111+i//3*391
        g.rounded_rectangle((x,y,x+489,y+378),12,card)
        text(g,x+15,y+14,f'{t:03} ms',20,white,True)
        for k,s in enumerate('RL'):
            val=vis(t,s);text(g,x+183+k*152,y+14,f'{s}   {val:.2f}%',20,rose if val<10 else hot if val<25 else cool,True)
        for mode,scale,centerpos,dy in [('main',3,rows[t]['game']['Sword_CTRL'],50),('clear',2,(128+j(t,'Sword_CTRL')[0],96+j(t,'Sword_CTRL')[1]),215)]:
            u,v=map(round,centerpos);box=tuple(k*scale for k in (u-30,v-10,u+30,v+10))
            clip=image(t,mode).crop(box).resize((468,156),Image.Resampling.NEAREST)
            paste(im,clip,x+10,y+dy)
            if mode=='clear':
                for s,col in zip('RL',(hot,cool)):
                    hx,hy,_=j(t,'hand.'+s);a,b=x+10+(128+hx-u+30)*7.8,y+dy+(96+hy-v+10)*7.8
                    g.ellipse((a-7,b-7,a+7,b+7),fill=bg,outline=col,width=3)
                    text(g,a,b-17,s,17,col,True,'mb')
        g.line((x+12,y+210,x+475,y+210),line,2)
    im.save(OUT/'occlusion.png')

def trajectory():
    im,g=page(1450,946,'横斩   /   剑尖轨迹','左：每毫秒的实体剑尖与柄心位置     右：以柄心为角顶，平移脚下固定前向作 0°，正右为 +90°')
    g.rounded_rectangle((22,112,839,920),12,card)
    def xy(t,n):
        x,y,_=j(t,n);return (360+3.72*x,504+3.72*y)
    for k in range(-4,7):
        x=360+74.4*k
        if x<826:g.line((x,151,x,889),line,1)
    for k in range(-4,6):
        y=504+74.4*k;g.line((44,y,824,y),line,1)
    text(g,40,127,'剑尖',19,hot,True);text(g,118,127,'柄心',19,cool,True);text(g,197,127,'网格间距 20',17,dim)
    for t in (0,190,211,220,249,285,315,373,520):
        g.line([xy(t,n) for n in ('Sword_CTRL','Tip')],white if t in (0,249,520) else dim,2)
    for n,col in [('Tip',hot),('Sword_CTRL',cool)]:
        g.line([xy(t,n) for t in range(521)],col,4)
    for t,dx,dy in [(0,-78,-10),(190,-70,-10),(211,8,-37),(220,14,-16),(249,10,-6),(285,18,0),(315,14,0),(373,14,10),(520,-83,5)]:
        x,y=xy(t,'Tip');g.ellipse((x-6,y-6,x+6,y+6),hot)
        text(g,x+dx,y+dy,f'{t} ms',16,white,True)
    x,y=935,261
    g.line((x,y,x+360,y),dim,2);g.line((x,y,x,y+313),dim,2)
    text(g,x+363,y-10,'0°  前',18,dim);text(g,x+4,y+318,'+90°  右',18,dim)
    g.arc((x-116,y-116,x+116,y+116),0,100,cool,3)
    text(g,x+117,y+64,'+100°',24,cool,True)
    text(g,884,132,'520 ms   /   收势方向',23,white,True)
    for t,col in [(249,hot),(520,cool)]:
        th=radians(rows[t]['yaw']);a=x+310*cos(th);b=y+310*sin(th)
        g.line((x,y,a,b),col,5);g.ellipse((a-6,b-6,a+6,b+6),col)
    text(g,1125,160,'249 ms    −12°',18,hot,True)
    for i,(t,title) in enumerate([(0,'左侧起手'),(249,'命中事件'),(373,'横扫过右侧'),(490,'停住'),(520,'保持')]):
        y=636+55*i;g.line((876,y,1416,y),line)
        text(g,883,y+16,f'{t:03} ms',18,dim);text(g,1025,y+16,title,18,white)
        text(g,1400,y+16,f'{rows[t]["yaw"]:+.2f}°',19,hot if t==249 else cool,True,'rt')
    im.save(OUT/'trajectory.png')

def audit():
    source=load(SRC/'action/rig-check.json')['samples']
    residual=max(dist(j(int(t),k),v) for t,q in source.items() for k,v in q.get('world',{}).items())
    assert residual<.01,residual
    results={}
    for v,orig in [('main','main'),('top','top'),('clear','top-clear')]:
        for t in times:
            ours=image(t,v);k=ours.width//256
            a,b,c,e=ours.getbbox();assert 60*k<a<c<240*k and (59*k<b<e<187*k if v=='main' else 0<b<e<192*k)
            path=SRC/'action/frames'/orig/f'{t:03}.png'
            if not path.exists():assert t in (211,257);continue
            theirs=Image.open(path).convert('RGBA')
            delta=ImageChops.difference(ours,theirs)
            r,g,b,a=delta.split()
            different=delta.width*delta.height-ImageChops.lighter(ImageChops.lighter(r,g),ImageChops.lighter(b,a)).histogram()[0]
            results[path.relative_to(SRC).as_posix()]=dict(sha256=sha(path),differing_rgba_pixels=different)
    assert len(results)==90
    peak=max(r['differing_rgba_pixels'] for r in results.values());assert peak<64,peak
    def extent(k):return [min(r[k] for r in rows),max(r[k] for r in rows)]
    def cross(yaw):
        i=next(i for i in range(145,520) if rows[i]['yaw']<=yaw<=rows[i+1]['yaw'])
        return i+(yaw-rows[i]['yaw'])/(rows[i+1]['yaw']-rows[i]['yaw'])
    def lateral(t,s):
        a=radians(rows[t]['chest_yaw']);x,y,z=[u-v for u,v in zip(j(t,'hand.'+s),j(t,'Chest'))]
        return round(y*cos(a)-x*sin(a),4)
    summary=dict(inputs=d['inputs'],cross_ms={'0':cross(0),'90':cross(90)},
      main_visible_pct={t:[vis(t,'R'),vis(t,'L')] for t in times},
      grip_at_chest_lateral_RL={t:[lateral(t,s) for s in 'RL'] for t in (0,520)},
      ranges={k:extent(k) for k in fields},pelvis_z=[min(j(i,'Pelvis')[2] for i in range(521)),max(j(i,'Pelvis')[2] for i in range(521))],
      right_ball_drift_max=max(dist(j(t,'ball.R'),j(0,'ball.R')) for t in range(521)),
      left_ball_step=j(520,'ball.L')[0]-j(0,'ball.L')[0],
      left_ball_drift_before=max(dist(j(t,'ball.L'),j(0,'ball.L')) for t in range(116)),
      left_ball_drift_after=max(dist(j(t,'ball.L'),j(520,'ball.L')) for t in range(216,521)),
      lost_grips_ms=[r['ms'] for r in rows if r['held']!=['L','R']],
      weapon_clashes_ms=[r['ms'] for r in rows if r['intersections']],
      stopped_tip_drift=max(dist(j(t,'Tip'),j(520,'Tip')) for t in range(490,521)),
      reference_joint_max_delta=residual,source_frame_peak_different_pixels=peak,source_frames=results)
    save(OUT/'audit.json',summary)
    print({k:v for k,v in summary.items() if k not in ('inputs','main_visible_pct','source_frames')})

def playback():
    clips=[]
    for t in times:
        im=Image.new('RGB',(772,430),bg);g=ImageDraw.Draw(im)
        text(g,18,14,f'{t:03} ms',20,white,True);text(g,235,14,f'{rows[t]["yaw"]:+.1f}°',20,hot,True)
        text(g,404,14,'俯视   /   隐藏头部',18,cool,True)
        g.line((385,20,385,411),line,1)
        paste(im,tile(t,'main'),12,99);paste(im,tile(t,'clear'),398,43);clips.append(im)
    for rate,name in [(1,'review.apng'),(4,'slow.apng')]:
        durations=[(u-t)*rate for t,u in zip(times,times[1:])]+[800]
        clips[0].save(OUT/name,format='PNG',save_all=True,append_images=clips[1:],duration=durations,loop=0)
        with Image.open(OUT/name) as im:
            assert im.n_frames==len(times)
            for i,ms in enumerate(durations):
                im.seek(i);assert im.info['duration']==ms
    strip=Image.new('RGB',(1128,310),bg);g=ImageDraw.Draw(strip)
    for i,(t,u) in enumerate(((190,220),(235,249),(315,328))):
        text(g,19+i*376,13,f'{t} → {u} ms',18,cool,True)
        f=tile(t,'main');f.putalpha(f.getchannel('A').point(lambda x:x*.32))
        paste(strip,f,8+i*376,42);paste(strip,tile(u,'main'),8+i*376,42)
    strip.save(OUT/'onion.png')

audit();sheet();occlusion();trajectory();playback();verify()
save(OUT/'delivery.json',{p.name:sha(p) for p in OUT.iterdir() if p.suffix in ('.png','.apng','.py','.csv') or p.name=='audit.json'})
