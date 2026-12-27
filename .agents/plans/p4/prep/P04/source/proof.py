"""Offline overlay: J16 footage inputs from capture.py, live marker/HUD calls from J11.
Evidence only. No game-side assembly or substitution for runtime signal dispatch.
"""
import csv, json, sys
from functools import lru_cache
from math import floor,ceil,sin,pi
from base64 import b64decode
from PIL import Image, ImageDraw, ImageOps, ImageFont
from capture import BASE,TEMP,PACKAGE

draft='--draft' in sys.argv
dest=TEMP if draft else PACKAGE
assets=TEMP if draft else PACKAGE/'Resources/P4/chapterfx'
resources=BASE/'Assets/Resources'
combat=TEMP/'combat'
frames=json.loads((combat/'frames.json').read_text(encoding='utf8'))
with (combat/'events.csv').open(encoding='utf8') as src: events=list(csv.DictReader(src))
poses=json.loads((resources/'P4/hero/poses.json').read_text(encoding='utf8'))['frames']
sheet=Image.open(assets/'mine.png')
spec=json.loads((assets/'mine.json').read_text(encoding='utf8'))
W,H,C=spec['frameWidth'],spec['frameHeight'],spec['columns']

@lru_cache(None)
def font(size): return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
@lru_cache(None)
def sprite(path): return Image.open(resources/(path+'.png')).convert('RGBA')

def select(case,tick):
    return next(f for f in frames if f['id']=='C2-A-pit-guard-'+case and f['tick']==tick)

def effects(f):
    for ev in events:
        if ev['case']!=f['id']: continue
        age=f['tick']-int(ev['tick'])
        if not 0<=age<68: continue
        for c in spec['clips']:
            if (ev['signal'],ev['detail'])!=(c['event'],c['detail']): continue
            a=next(a for a in f['actors'] if a['InstanceId']==ev['source'])
            if not a['IsAlive']: continue
            ms=a['StateMs']
            if c['event']=='WallStunned':
                if a['State']!='Staggered' or not (f['MineChainCut'] if c['id']=='pin' else f['MineCounterExposure']): continue
            else:
                if a['State']=='Attacking':
                    if a['CurrentAttack']['id']!=c['detail']: continue
                elif a['State']=='Recovering' and c['id']!='cart':
                    ms+={'mine_ore':100,'mine_hammer':150,'mine_vent':175}[c['detail']]
                else: continue
                if c['anchor']=='target' and not a['AttackResolved']: continue
            step=int(ms*c['fps']/1000)
            if step>=c['count']: continue
            if c['anchor']=='target': x,y=a['TargetX'],a['TargetY']
            elif c['anchor']=='point': x,y=404,f['MinePinY']
            else: x,y=a['X'],a['Y']
            index=c['start']+step
            l,t=index%C*W,index//C*H
            tile=sheet.crop((l,t,l+W,t+H)); ox=c['pivotX']
            if c['anchor']!='point' and a['Facing']<0: tile,ox=ImageOps.mirror(tile),W-ox
            yield c['id'],step,round(x)-ox,round(y)-c['pivotY'],tile

def warning(surface,edge,e):
    a=e['CurrentAttack']
    if not e['IsWarning'] or a['shape']=='mine_rails': return
    ellipse=a['shape']=='circle'
    x,y=e['TargetX'],e['TargetY']
    if ellipse: rx,ry=a['rangeX']/2+12,a['rangeDepth']/2+10
    else:
        rx,ry=abs(x-e['X'])/2+e['Radius'],a['rangeDepth']/2+12
        x=(x+e['X'])/2
    u=e['StateMs']/a['warningMs']; yellow=a['warningMs']-e['StateMs']>300
    def tint(c):
        return (c[0],round(c[1]*(.62-.42*u)),round(c[2]*(.18-.02*u)),round(c[3]*(.82+.18*sin(pi*u))))
    for j in range(max(424,floor(y-ry)),min(582,ceil(y+ry))):
        for i in range(max(68,floor(x-rx)),min(1126,ceil(x+rx))):
            dx,dy=i+.5-x,abs(j+.5-y)
            inset=(1-((dx/rx)**2+(dy/ry)**2)**.5)*ry if ellipse else min(rx-abs(dx),ry-dy)
            if inset<0: continue
            if inset<5:
                col=(42,32,61,238) if inset<1.5 or inset>=3.5 else (255,255,255,255)
                edge.putpixel((i,j),(col[0],round(col[1]*.75),round(col[2]*.3),col[3]) if yellow else col)
            guide=1e6 if ellipse else dy
            if not ellipse and dy<13: guide=min(guide,abs((rx-e['Facing']*dx)%32-5-dy))
            surface.putpixel((i,j),tint((255,255,255,255) if guide<1.5 else (55,42,96,255) if guide<3 else (255,132,155,84)))

def composite(f):
    scene=sprite('P4/mine/'+('field' if f['EncounterId']=='C2-03' else 'boss')).copy()
    edges=Image.new('RGBA',scene.size); bodies=[]; overlays=[]
    for clip,idx,x,y,stamp in effects(f):
        scene.alpha_composite(stamp,(x,y)); overlays.append(f'{clip}:{idx}')
    for e in f['actors']:
        if not e['IsAlive']: continue
        surf=Image.new('RGBA',scene.size); warning(surf,edges,e); scene.alpha_composite(surf)
        image=sprite(e['Path']); w,h=image.width//8,image.height//6
        l,t=e['Column']*w,e['Row']*h; body=image.crop((l,t,l+w,t+h))
        if e['Facing']>0: body=ImageOps.mirror(body)
        bodies.append((round(e['Y'])*3+1,round(e['X'])-w//2,round(e['Y'])+12-h,body))
    hero=sprite('P4/hero/base')
    p=max((p for p in poses if p['clip']==f['Clip'] and p['ms']<=f['Ms']+.001),key=lambda p:p['ms'])
    x,y=p['x'],hero.height-p['y']; body=hero.crop((x,y-p['h'],x+p['w'],y)); px=p['px']
    if f['Facing']<0: body=ImageOps.mirror(body); px=body.width-px
    bodies.append((round(f['Y'])*3+2,round(f['X'])-px,round(f['Y']-f['JumpHeight'])+p['py']-body.height,body))
    for _,x,y,b in sorted(bodies,key=lambda v:v[0]): scene.alpha_composite(b,(x,y))
    scene.alpha_composite(edges)
    for c in f['overlay']['icons']:
        stamp=Image.frombytes('RGBA',(c['width'],c['height']),b64decode(c['data'])).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        if c['flipX']: stamp=ImageOps.mirror(stamp)
        scene.alpha_composite(stamp,(int(c['x'])-stamp.width//2,int(c['y'])-stamp.height//2))
    scene=scene.convert('RGB').resize((1280,720),Image.Resampling.NEAREST)
    d=ImageDraw.Draw(scene,'RGBA')
    for call in f['overlay']['calls']:
        r=call['r']; x,y=r['x'],r['y']
        if 'text' in call: d.text((x,y+r['h']/2),call['text'],font=font(call['size']),fill='#fff5d8',anchor='lm')
        else: d.rectangle((x,y,x+r['w']-1,y+max(1,r['h'])-1),tuple(call['rgba']))
    return scene,'  '.join(overlays) or '—'

if __name__=='__main__':
    picks=[('carts',160,'铲盾前冲 · 1 号脚标与锁点仍在'),('carts',184,'运石手 · 卸斗与落石分离'),
           ('Jumped',184,'首相 · 左向锤面着地'),('Jumped',216,'上道岔 · 铜栓断开'),
           ('Jumped',1520,'二相 · 右向锤面着地'),('Jumped',1536,'外轨预警 · 地标与箭头优先'),
           ('Jumped',1660,'泄压 · 未到反震结算'),('Jumped',1696,'起跳反震 · 炉心回流'),
           ('Escaped',1680,'换轨避开 · 无反震'),('interrupt',1435,'提前截锤 · 无泄压')]
    board=Image.new('RGB',(1280,62+len(picks)*525),'#171828'); text=ImageDraw.Draw(board)
    text.text((24,12),'P04   /   回声铜矿      120 Hz  事件试摆     ·     J16  离线复原     /     C2-A',font=font(24),fill='#f5d192')
    for j,(case,tick,note) in enumerate(picks):
        scene,labels=composite(select(case,tick)); top=62+j*525
        text.text((24,top),f'{j+1:02d}    {note}',font=font(22),fill='#eee5cb')
        text.text((1255,top),f'{case}   /   t{tick}     {labels}',font=font(21),anchor='ra',fill='#7acfbf')
        board.paste(scene.crop((0,149,1280,627)),(0,top+36))
    board.save(dest/'proof.png')
    print('Projected',len(picks),'frames from',len(frames),'snapshots')
    # Fixed crop, 30 Hz, no synthetic in-betweens. Label discontinuous extracts.
    sequence=[]; duration=[]
    for case,start,end,note in [('carts',124,240,'01   横冲  /  斗沿与锁点'),('Jumped',160,244,'02   铜栓断开'),
                                ('Jumped',1500,1556,'03   锤击  /  预警接管'),('Escaped',1640,1732,'04   换轨避开'),
                                ('Jumped',1640,1752,'05   起跳反震'),('Parried',1680,1776,'06   精挡反震')]:
        for t in range(start,end+1,4):
            scene,labels=composite(select(case,t))
            img=Image.new('RGB',(736,368),'#171828'); img.paste(scene.crop((200,270,936,602)),(0,36))
            bar=ImageDraw.Draw(img)
            bar.text((10,7),note,font=font(16),fill='#fff0cf')
            bar.text((724,7),f'C2-A   /   t{t}    {labels}',font=font(16),fill='#8dfbde',anchor='ra')
            sequence.append(img.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
            duration.append([30,40,30][len(sequence)%3])
        duration[-1]+=200
    sequence[0].save(dest/'motion.gif',save_all=True,append_images=sequence[1:],loop=0,duration=duration,optimize=False)
    print('GIF',len(sequence),'frames')
