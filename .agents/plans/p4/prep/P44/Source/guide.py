"""Atlas, silhouette and annotated slow replay from the same combat samples (no Unity)."""
import json
from pathlib import Path
from runpy import run_path
from PIL import Image,ImageDraw,ImageFont,ImageOps

HERE=Path(__file__).resolve().parents[1]
INK='#16182f'; PAPER='#fff2cb'; JADE='#81e5c9'; GOLD='#ffce75'; RED='#ff674a'
def font(size): return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size)
H1,H2,small=font(30),font(19),font(15)


def render(run):
    assets=run/'Assets/Resources/P4'
    atlas=Image.open(assets/'MistCrossing/pilot.png')
    sheet,index=run_path(str(HERE/'Source/paint.py'))['atlas']()
    assert atlas.size==(1536,1280) and atlas.tobytes()==sheet.tobytes()
    assert index==json.loads((HERE/'Art/pilot.json').read_bytes())
    assert set(a for n,a in atlas.getchannel('A').getcolors())=={0,255}
    frames=[atlas.crop((a['x'],a['y'],a['x']+192,a['y']+160)) for a in index['frames']]
    assert len(set(f.tobytes() for f in frames))==64
    silhouette=Image.new('RGB',atlas.size,'#f6efd5')
    silhouette.paste(INK,(0,0,*atlas.size),atlas.getchannel('A'))
    silhouette.save(run/'silhouette.png')
    for frame in frames:
        l,t,r,b=frame.getbbox()
        assert 0<l<r<192 and 0<t<b<160
    manual,flash,light=[json.loads((run/(name+'.json')).read_bytes()) for name in ('manual','flash','light')]
    assert set(f['Pose'] for samples in (manual,flash,light) for f in samples)==set(range(64))
    assert [a['Tick'] for a in manual]==list(range(1,len(manual)+1))
    offset=next(i for i,f in enumerate(manual) if f['Phase']==2 and f['Age']==0)
    assert all(s[offset]['Age']==0 for s in (manual,flash,light))
    assert manual[offset+172]['GapY']==0 and light[offset+172]['GapY'] and not flash[offset+172]['CrestX']
    terrain=Image.open(assets/'rift/field.png').convert('RGBA').crop((336,277,816,595))
    hero=Image.open(assets/'hero/base.png').convert('RGBA')
    poses=json.loads((assets/'hero/poses.json').read_bytes())['frames']
    def picture(samples,i):
        q=samples[i];bg=terrain.copy()
        x,y=round(q['X'])-336,round(q['Y'])-277
        clip='X' if q['SegmentId'] else 'walk' if q['Walking'] else 'idle'
        start=i
        while start>0 and i-start<120:
            prev=samples[start-1]
            if prev['Walking']!=q['Walking'] or bool(prev['SegmentId'])!=bool(q['SegmentId']): break
            start-=1
        ms=q['ElapsedMs']-samples[start]['ElapsedMs']
        if clip=='walk':
            if ms>=150: clip,ms='run',(ms-150)*.87%420
            else: ms*=4
        elif clip=='X':
            t=q['ActionProgress']
            ms=200*t if q['SegmentId']=='windup' else 340+180*t if q['SegmentId']=='recovery' else 200+49*t/.35 if t<.35 else 249+91*(t-.35)/.65
        a=next(s for s in reversed(poses) if s['clip']==clip and s['ms']<=ms+.01)
        u,v=a['x'],hero.height-a['y']-a['h']
        adventurer=hero.crop((u,v,u+a['w'],v+a['h']))
        if q['hero']<0: adventurer=ImageOps.mirror(adventurer)
        pilot=frames[q['Pose']]
        if q['Facing']>0: pilot=ImageOps.mirror(pilot)
        d=ImageDraw.Draw(bg)
        for cx,cy,r in [(240,226,65),(x,y,30)]: d.ellipse((cx-r,cy-4,cx+r,cy+5),fill='#16293e')
        for cy,im,pt in sorted([(y,adventurer,(x-(a['px'] if q['hero']>0 else a['w']-a['px']),y+a['py']-a['h'])),
                                (226,pilot,(144,78))],key=lambda k:k[0]): bg.alpha_composite(im,pt)
        overlay=Image.new('RGBA',bg.size);d=ImageDraw.Draw(overlay)
        def band(yy,half,safe=False):
            top,bottom=yy-277-half,yy-277+half
            dashed=q['stage']=='Tilt'
            color=JADE if safe else GOLD if dashed else RED
            d.rectangle((0,top,480,bottom),fill=color+'20')
            for j in range(0,480,16 if dashed else 480):
                for edge in (top,bottom):
                    d.line((j,edge,j+(10 if dashed else 480),edge),fill=color,width=3)
            if safe:
                for j in range(24,480,108):
                    for edge,sign in [(top,1),(bottom,-1)]:
                        d.line([(j-7,edge+5*sign),(j,edge+12*sign),(j+7,edge+5*sign)],fill=PAPER,width=3)
        if q['ShowLane']: band(q['LaneY'],30)
        if q['GapY']: band(q['GapY'],21,True)
        if q['CrestX']:
            ranges=[(424,q['GapY']-22),(q['GapY']+22,582)] if q['Reflecting'] else [(q['LaneY']-30,q['LaneY']+30)]
            cx=q['CrestX']-336
            for a,b in ranges:
                d.rectangle((cx-21,a-277,cx+21,b-277),fill=RED+'66')
                d.line([(cx+(20-abs((j-a)%18-9))*q['Direction'],j-277) for j in range(a,b+1)],fill=PAPER,width=3)
        bg.alpha_composite(overlay)
        d=ImageDraw.Draw(bg)
        if any(t['BackHit'] for t in samples[i-18:i+1]):
            d.text((240,60),'背击  18',font=H2,anchor='mm',fill=GOLD,stroke_fill=INK,stroke_width=3)
        d.rectangle((0,0,479,37),fill='#21233c')
        d.text((11,18),q['Hint'],font=small,anchor='lm',fill=PAPER)
        d.text((467,18),f"{q['Tick']/120:.2f} s",font=small,anchor='rm',fill=JADE)
        return bg.convert('RGB')

    book=Image.new('RGB',(1024,1264),INK);d=ImageDraw.Draw(book)
    d.text((24,20),'雾渡夜航   /   逆桨艄公',font=H1,fill=PAPER)
    d.text((994,44),'船头看桨，船尾看灯。',font=H2,anchor='rm',fill=GOLD)
    cards=[(manual,48,'01   压舷','虚线跟着脚点，先等他锁桨。'),(manual,185,'02   首浪','实线固定后上下走，错开白色浪脊。'),
           (flash,offset+177,'缆桥   /   短闪','锁桨后截断首浪，返浪仍在。'),(light,offset+174,'苇滩   /   长照','提前看见双箭头，向缺口移动。'),
           (manual,offset+389,'03   返浪','不用信号，转桨后仍有一秒进入缺口。'),(manual,offset+528,'04   绕背','等返浪过后，绕到艄公背面反击。')]
    for j,(s,i,title,text) in enumerate(cards):
        x,y=24+j%2*496,83+j//2*385
        book.paste(picture(s,i),(x,y))
        d.text((x,y+332),title,font=H2,fill=GOLD)
        d.text((x+166,y+335),text,font=small,fill=PAPER)
    d.text((24,1240),'每轮只能发一次信号。过早按下不会重置；可以松键，等下一次压舷。',font=small,fill=JADE,anchor='ls')
    book.save(run/'guide.png')
    film=[picture(manual,i) for i in range(offset-96,offset+603,3)]
    film[0].save(run/'motion.webp',save_all=True,append_images=film[1:],duration=50,lossless=True,method=3,loop=0)
    print('64 indexed poses; full binary alpha, no clipping; 6 replay stills and',len(film),'half-speed samples')
