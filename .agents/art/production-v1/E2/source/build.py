"""Run python -B source/build.py; RGBA frames and exact APNG review."""
import csv, hashlib, json
from math import floor
from PIL import Image, ImageDraw, ImageOps, ImageChops
from paint import Art, BASE, ROOT, H7, actor, stone
from poses import clips

NEAR=Image.Resampling.NEAREST
for folder in ('frames','props','thumb','review'):
    (BASE/folder).mkdir(exist_ok=True)
for i in range(8):stone(i).save(BASE/f'props/stone_{i:02}.png')
shadow=Image.new('RGBA',(128,128)); draw=ImageDraw.Draw(shadow)
draw.ellipse((42,111,85,120),(24,20,44,77));draw.ellipse((48,113,80,118),(22,17,37,70+55))
shadow.save(BASE/'props/shadow.png')


def disintegrate(im,n):
    # Collapse from the crown down, punched-out clusters rather than alpha fade.
    for y in range(0,116,3):
        for x in range(0,128,4):
            if y+((((x//4)*13)^((y//3)*43))%35)<n:
                im.paste((0,0,0,0),(x,y,x+4,y+3))


def render():
    rows=[]; views={}
    for clip,series in clips.items():
        t=0;views[clip]=[]
        for i,(d,label,params) in enumerate(series):
            name=f'{clip}_{i:02}'; path=f'frames/{name}.png'
            im,thumb=actor(**params)
            if clip=='death' and i>3: disintegrate(im,[105,137][i-4])
            im.save(BASE/path); preview=im.copy()
            rock=params.get('rock'); thumbpath=''
            if rock:
                thumbpath=f'thumb/{name}.png';thumb.save(BASE/thumbpath)
                preview.alpha_composite(stone(),(rock[0]-14,rock[1]-14));preview.alpha_composite(thumb)
            state=clip
            if clip=='attack':state='Warning' if t<750 else 'Attacking' if t==750 else 'Recovering'
            rows.append(dict(clip=clip,state=state,pose_id=name,source_frame=path,action=label,
                start_ms=t,end_ms=t+d,hold_ms=d,hand_x=params['hand'][0],hand_y=params['hand'][1],
                rock_x=rock[0] if rock else 27 if t==450 and clip=='attack' else '',
                rock_y=rock[1] if rock else 43 if t==450 and clip=='attack' else '',thumb=thumbpath,
                rock=('in_hand' if rock else 'release' if t==450 else 'air' if 450<t<750 else 'land' if t==750 else '') if clip=='attack' else '',
                contacts=' '.join(side for side,foot in zip(('far','near'),params.get('feet',((54,116),(75,116)))) if foot[1]==116),
                root_x=64,root_y=116,root_offset='0 0'))
            views[clip].append((t,d,preview));t+=d
    with (BASE/'timing.csv').open('w',encoding='utf-8',newline='') as out:
        w=csv.DictWriter(out,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    return views,rows


views,rows=render()
for clip,vs in views.items():
    cols=min(8 if len(vs)==8 else 7,len(vs)); canvas=Image.new('RGB',(cols*112,136*((len(vs)+cols-1)//cols)),'#eee0bd')
    pen=ImageDraw.Draw(canvas)
    for i,(t,d,im) in enumerate(vs):
        u=i%cols*112; v=i//cols*136
        pen.line((u,v+116,u+111,v+116),'#c3a879');canvas.paste(im,(u-8,v),im)
        pen.text((u+12,v+120),f'{t} +{d} ms','#322a40')
    canvas.save(BASE/f'review/{clip}-strip.png')
    if clip=='attack': canvas.resize((canvas.width*2,canvas.height*2),NEAR).save(BASE/'review/throw-2x.png')
im=views['idle'][0][2]
im.resize((512,512),NEAR).save(BASE/'review/idle-4x.png')
print('body frames:',len(rows),'durations:',{k:sum(f[1] for f in v) for k,v in views.items()})
print('bounds outside ground:',[(r['pose_id'],Image.open(BASE/r['source_frame']).getbbox()) for r in rows if Image.open(BASE/r['source_frame']).getbbox()[3]>116])


def flight(t,side=-1,dx=290,dy=15):
    u=min(1,max(0,(t-450)/300))
    return (round(side*(37+(dx-37)*u)),round(-73+(dy+63)*u-280*u*(1-u)),floor(8*u)%8)


def sample(clip,t):
    return next(im for start,d,im in views[clip] if start<=t<start+d)


def scene(clip,t,side=-1):
    x,y=364,166
    im=Image.new('RGBA',(446,208),'#283048')
    pen=ImageDraw.Draw(im); pen.rectangle((0,141,445,207),fill='#5c5866')
    pen.line((0,142,445,142),'#736777');pen.line((0,166,445,166),'#645f6b')
    if clip!='death' or t<410:im.alpha_composite(shadow,(x-64,y-116))
    im.alpha_composite(sample(clip,t),(x-64,y-116))
    if clip=='attack' and 450<=t<=750:
        ox,oy,turn=flight(t)
        im.alpha_composite(stone(turn),(x+ox-14,y+oy-14))
    return im.convert('RGB') if side<0 else ImageOps.mirror(im.convert('RGB'))


def snapshots(clip):
    duration=sum(item[1] for item in views[clip]); times={a[0] for a in views[clip]}|{duration}
    if clip=='attack':times.update(range(450,751,10))
    starts=sorted(times)
    return [(scene(clip,start),end-start) for start,end in zip(starts,starts[1:])]


def movie(seq,name,scale=1,factor=1,apng=False):
    frames=[]; delays=[]; clock=0
    for image,dur in seq:
        dt=dur*factor
        # Only GIF is quantized to 10 ms. APNG retains the full 1ms contact.
        hold=dt if apng else 10*(round((clock+dt)/10)-round(clock/10))
        clock+=dt
        if hold:
            frames.append(image.resize((image.width*scale,image.height*scale),NEAR) if scale>1 else image)
            delays.append(hold)
    frames[0].save(BASE/f'review/{name}',save_all=True,append_images=frames[1:],duration=delays,loop=0,optimize=False)


attack=snapshots('attack')
movie(attack,'throw.png',apng=True); movie(attack,'throw-slow.png',factor=4,apng=True)
movie(attack,'throw.gif',scale=2);movie(attack,'throw-slow.gif',factor=4,scale=2)
library=[]
for clip in ('idle','move','move','attack','hurt','stagger','death'):
    library.extend((frame.crop((300,50,428,178)),duration) for frame,duration in snapshots(clip))
movie(library,'motions.gif',scale=3);movie(library,'motions-slow.gif',scale=3,factor=4)

board=Image.new('RGB',(892,624))
for i,t in enumerate((285,450,570,735,750,946)):
    frame=scene('attack',t,-1 if i%2==0 else 1)
    ImageDraw.Draw(frame).text((10,10),f'{t} ms',fill='#ffdb7b');board.paste(frame,(i%2*446,i//2*208))
board.save(BASE/'review/flight.png')


def onions(clip):
    series=views[clip]; count=len(series)-(0 if clip in ('idle','move') else 1)
    out=Image.new('RGB',(128*min(6,count),136*((count+5)//6)),'#efdfc8')
    for i in range(count):
        t,_,prev=series[i];t1,_,curr=series[(i+1)%len(series)]
        current=Image.new('RGB',(128,128),'#efdfc8')
        current.paste('#e99477',(0,0,128,128),prev.getchannel('A'))
        current.paste('#5aa7b3',(0,0,128,128),curr.getchannel('A'))
        current.paste(ImageOps.colorize(curr.convert('L'),'#212235','#a59992'),(0,0),
                      ImageChops.multiply(prev.getchannel('A'),curr.getchannel('A')))
        pos=(128*(i%6),136*(i//6));out.paste(current,pos)
        ImageDraw.Draw(out).text((pos[0]+14,pos[1]+120),f'{t} > {t1}','#37384b')
    out.save(BASE/f'review/{clip}-onion.png')


for clip in views:onions(clip)


def contrast():
    image=Image.new('RGB',(5*128,128*3),'#eee0bd')
    for i,im in enumerate([sample('idle',0),sample('attack',285),sample('attack',420),sample('attack',490),sample('attack',946)]):
        u=i*128; image.paste(im,(u,0),im)
        image.paste('#25223b',(u,128,u+128,256),im.getchannel('A'))
        image.paste('#34304a',(u,256,u+128,384));flip=ImageOps.mirror(im);image.paste(flip,(u,256),flip)
    image.save(BASE/'review/contrast.png')


contrast()
metadata=dict(version='E2 v01',date='2026-12-25',status='original draft, review pending; not integrated',
              license='Original art and drawing code created for dnf_pixel. No third-party art. Shared palette: project H7.',
              enemy_id='stone_thrower',attack_id='thrower_stone',canvas=[128,128],anchor=[64,116],unity_pivot=[.5,.09375],
              coords='top left, +x right, +y down, outside edges exclusive; mirror x at 64 using 128-x for points',
              master_facing=-1,ppu=32,phases_ms=[750,1,350],timeline='timing.csv',
              duration_ms={k:sum(f[1] for f in v) for k,v in views.items()},
              layering=['props/shadow.png','frames/<pose_id>.png','props/stone_00.png if held, else flying rock by time','thumb/<pose_id>.png if listed'],
              rock=dict(canvas=[28,28],pivot=[14,14],landing_anchor=[14,24],grip_start_ms=90,release_ms=450,
                release_hand=[33,50],release_center=[27,43],release_offset_left=[-37,-73],release_offset_right=[37,-73],
                lock_at_ms=0,land_ms=750,center_at_landing='TargetX, TargetY-10',target='locked CombatEnemy.TargetX/Y',
                flight='u=clamp((Warning.StateMs-450)/300); center=lerp(start,end,u)+(0,-280*u*(1-u)); turn=floor(8*u)%8',
                interrupt='drop visual at Staggered, Dead, room reset; no projectile object or hitbox',
                active='Attacking uses stone_00 on locked ground for attack state only; hide at Recovering'),
              hashes={str(p.relative_to(BASE).as_posix()):hashlib.sha256(p.read_bytes()).hexdigest() for k in ('frames','thumb','props') for p in sorted((BASE/k).glob('*.png'))})
(BASE/'manifest.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False)+'\n','utf-8')
