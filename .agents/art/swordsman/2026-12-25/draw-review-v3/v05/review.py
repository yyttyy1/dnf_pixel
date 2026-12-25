"""Compose the comparison from already delivered images. No shell or source regeneration."""
import json,hashlib,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
from functools import lru_cache

out=Path(__file__).resolve().parent
root=out.parent.parent/'horizontal-draw-v2'
new=root/'action/v05';old=out.parent/'v04/readback'
def load(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
current=load(new/'readback/samples.json');base=load(old/'samples.json')
assert base['inputs']['action/v04/horizontal-draw.blend'].startswith('5304214')
assert current['inputs']['action/v05/horizontal-draw.blend']=='4a1d9c55a5eb07f69e10d06689e9657bbe338e6db7a2c9b2c7fc40fddb4a122a'
for name,h in current['inputs'].items():assert sha(root/name)==h
for name,h in load(new/'readback/fingerprints.json').items():assert sha(new/name if name.startswith('frames/') else new/'readback'/name)==h
for name,h in load(old/'fingerprints.json').items():assert sha(old/name)==h
before=base['samples'];after=current['samples'];spot=load(out/'spot.json')
assert len(after)==521 and len(spot)==17
for t,r in spot.items():
    for k in ('world','game','held','intersections','body_clashes','yaw','face'):assert r[k]==after[t][k]
def point(t,key='Sword_CTRL',coord='game',src=after):return src[str(t)][coord][key]
def dy(t):return point(t)[1]-point(t,src=before)[1]
def vis(t):return [round(after[str(t)]['visibility']['game.'+s]['percent'],2) for s in 'RL']
def frame(t,version,mode='main'):
    folder=old/mode if version==4 else new/'frames'/('top-clear' if mode=='clear' else mode)
    return Image.open(folder/f'{t:03}.png').convert('RGBA')
assert after['315']['world']==before['315']['world']
diff={v:ImageChops.difference(frame(315,4,v),frame(315,5,v)).getbbox(alpha_only=False) for v in ('main','top','clear')}
assert not any(diff.values())
assert all(r['held']==['L','R'] and not r['intersections'] and not r['body_clashes'] for r in after.values())
summary=dict(sha256=current['inputs'],spot_times_ms=list(map(int,spot.keys())),same_315_joints=len(after['315']['world']),changed_bounds_315=diff,
  max_delta_y_214_224=max((dy(t),t) for t in range(214,225)),min_delta_y_214_224=min((dy(t),t) for t in range(214,225)),
  rise_220_249=point(220)[1]-point(249)[1],visible_RL={t:vis(t) for t in current['render_times_ms']},
  tip_stop=max(math.dist(point(t,'Tip','world'),point(520,'Tip','world')) for t in range(490,521)),
  foothold=max(math.dist(point(t,'ball.R','world'),point(0,'ball.R','world')) for t in range(521)),
  step=math.dist(point(520,'ball.L','world'),point(0,'ball.L','world')),
  projection_error=max(max(r['px_R'],r['px_L']) for r in after.values()))
bg='#101e31';card='#1a3048';muted='#b4c8dd';mint='#77e4d2';amber='#ffd28d';ivory='#f1f6fc';line='#395775'
im=Image.new('RGB',(1540,1110),bg);g=ImageDraw.Draw(im)
@lru_cache(None)
def font(n,b):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n)
def text(x,y,msg,n=18,c=ivory,b=False):g.text((x,y),msg,font=font(n,b),fill=c,anchor='lt')
def shot(x,y,t,v,mode,box,size):
    f=frame(t,v,mode);k=f.width//256;f=f.crop(tuple(i*k for i in box)).resize(size,Image.Resampling.LANCZOS);im.paste(f,(x,y),f)
text(30,21,'横斩 v05    /    柄位与命中',31,ivory,True);text(1240,32,'H3    ·    4a1d9c5    /    5304214',17,mint,True)
text(31,72,'同一镜头、相同裁切。上排 v04，下排 v05。黄色短线为旧版柄心高度，绿色短线为新版。',19,muted)
for i,t in enumerate([215,220,235,249]):
    x=20+i*378
    g.rounded_rectangle((x,112,x+365,600),12,card)
    text(x+16,128,f'{t} ms',21,ivory,True);text(x+180,130,('下移 %.2f px'%dy(t)) if t!=249 else '回到原高度',19,mint,True)
    for k,v in enumerate([4,5]):
        y=163+215*k
        shot(x+3,y,t,v,'main',(94,90,238,174),(360,210))
        text(x+304,y+8,'v0'+str(v),15,amber if v==4 else mint,True)
        for src,col in [(before,amber),(after,mint)]:
            level=y+(point(t,src=src)[1]-90)*2.5
            g.line((x+9,level,x+36,level),col,3)
        if not k:g.line((x+12,y+211,x+350,y+211),line,1)
text(31,626,'v05   /   命中、试样、近端缩投与停剑',24,ivory,True)
text(843,631,'上：主视全身    下：同时间去头顶视    右为前 0°，下为右 +90°',18,muted)
for i,(t,title,detail) in enumerate([(249,'命中','刃面离水平 0.01°'),(315,'H7 试样','三视图与 v04 逐像素相同'),(362,'经过镜头轴','护手至尖投影 0.041 px'),(520,'右腰停剑','490–520 ms 剑尖静止')]):
    x=20+i*378;g.rounded_rectangle((x,675,x+365,1092),12,card,outline=mint if t==315 else line,width=2)
    text(x+16,691,f'{t} ms    {title}',18,ivory,True);text(x+275,691,f"{after[str(t)]['yaw']:+.1f}°",18,mint,True)
    shot(x+66,717,t,5,'main',(60,59,240,187),(234,166));g.line((x+16,887,x+350,887),line,1)
    shot(x+106,890,t,5,'clear',(60,0,240,192),(153,163));text(x+18,1059,detail,17,mint if t==315 else muted)
im.save(out/'review.png');summary['image_sha']=sha(out/'review.png')
(out/'audit.json').write_text(json.dumps(summary,indent=2),encoding='utf8');print({k:v for k,v in summary.items() if k not in ['sha256','visible_RL']})
