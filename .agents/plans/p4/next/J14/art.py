"""Rebuild the four campaign poses from the pinned, original J07 hero and new rig.
All coordinates are pixels relative to the feet (right-facing, y up)."""
from pathlib import Path
from math import sin, cos, radians, pi, hypot
import csv, json, uuid, re
from PIL import Image, ImageDraw, ImageOps, ImageChops

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
BASE = TMP / 'p4-j07/Project'
ART = BASE / 'Assets/Resources/P4'
OUT = HERE / 'Assets/Resources/P4/j14'
KEYS = HERE / 'Assets/Art/Characters/CampaignKeys'
STAGE = TMP / 'p4-j14'
for folder in OUT, KEYS, STAGE:
    folder.mkdir(exist_ok=True, parents=True)
looks = ('base','sleeve','sword','both')
source = Image.open(ART / 'hero/base.png').convert('RGBA')
poses = json.loads((ART/'hero/poses.json').read_text(encoding='utf8'))['frames']
W, H, PX, PY = 336, 186, 100, 178
def empty(): return Image.new('RGBA', (W,H))
def point(x,h): return round(PX+x),round(PY-h)
def clip(name,ms):
    f = next(f for f in poses if f['clip']==name and f['ms']==ms)
    x,y,w,h = (f[k] for k in ('x','y','w','h'))
    im = empty()
    im.alpha_composite(source.crop((x,2048-y-h,x+w,2048-y)),(PX-f['px'],PY+f['py']-h))
    return im

def polygon(d,p,c,outline=None): d.polygon([point(*a) for a in p],c,outline=outline)
def line(d,p,c,n=1): d.line([point(*a) for a in p],c,width=n,joint='curve')
def dot(d,x,h,r,c): d.ellipse((*point(x-r,h+r),*point(x+r,h-r)),c)
def cut(im, region):
    mask = Image.new('L', im.size)
    polygon(ImageDraw.Draw(mask), region,255)
    im.putalpha(ImageChops.multiply(im.getchannel('A'),mask))
    return im

# Original side profile; the moving shoulder, grip and faceted weapon are redrawn.
portrait = cut(clip('jump',0),[(-45,140),(45,140),(45,55),(0,58),(-8,61),(-18,66),(-45,66)])
features = cut(portrait.copy(),[(12,86),(24,86),(24,82),(27,80),(28,68),(18,68),(14,74)])
for yy in range(H):
    for xx in range(W):
        r,g,b,a=features.getpixel((xx,yy))
        if a and (r<80 or g>230): portrait.putpixel((xx,yy),(255,205,170,255))
        else: features.putpixel((xx,yy),(0,0,0,0))
legs = [im.crop((PX-30,PY-39,PX+30,PY)) for im in (clip('X',0),clip('A',0))]

def limb(d,a,b,r,palette):
    for i,col in enumerate(palette):
        size=r-i
        pts=[(x,h+(1 if i==2 else 0)) for x,h in (a,b)]
        line(d,pts,col,2*size+1)
        for x,h in pts: dot(d,x,h,size,col)

def blade(x,h,tx,th,ornate):
    im=empty(); d=ImageDraw.Draw(im)
    length=hypot(tx-x,th-h); u=(tx-x)/length; v=(th-h)/length
    def p(a,b): return (x+a*u-b*v,h+a*v+b*u)
    def strip(vertices,col,edge=None): polygon(d,[p(a,b) for a,b in vertices],col,edge)
    ink='#363044'
    strip([(-10,-2),(12,-2),(12,2),(-10,2)],'#41558b',ink)
    for a in (-10,8):
        strip([(a-2,-3),(a+2,-3),(a+2,3),(a-2,3)],'#cdccdd',ink)
    z=4 if ornate else 3
    strip([(10,-z),(length-10,-z),(length,0),(length-10,z),(10,z)],'#777684',ink)
    strip([(11,0),(length-2,0),(length-10,z-1),(11,z-1)],'#fbfbff')
    line(d,[p(11,0),p(length-5,0)],'#d2d1df')
    strip([(6,-6),(9,-8),(11,-5),(11,6),(8,8),(6,6)],'#abaaba',ink)
    line(d,[p(8,0),p(8,5)],'#ffffff',2)
    if ornate:
        line(d,[p(12,-1),p(length*.62,-1)],'#f3ba71',2)
        dot(d,*p(8,0),2,'#9a693e');dot(d,*p(8,1),1,'#ffdf93')
    return im

def body(look,lean,sink,grip,tip,back,stance):
    # Five separately composable bands; all share the same foot and frame number.
    x,h=grip
    low=empty(); low.alpha_composite(legs[stance].resize((60,39-sink),0),(PX-30,PY-39+sink))
    upper=empty();d=ImageDraw.Draw(upper)
    rear=('#693125','#b75a42','#e8946e');skin=('#703126','#ed9068','#ffcfab')
    shoulder=(lean-5,54-sink)
    def vest(points,col,edge=None): polygon(d,[(a+lean*(z-38)/19,z-sink) for a,z in points],col,edge)
    limb(d,(lean+6,53-sink),back,4,rear)
    dot(d,*back,5,'#5d2921');dot(d,*back,4,'#db7650');dot(d,back[0],back[1]+1,3,'#ffbd91')
    vest([(-12,40),(-9,57),(-4,63),(4,62),(10,54),(10,38),(-7,38)],'#2d3d66','#111536')
    vest([(-1,59),(5,59),(9,52),(9,40),(3,40)],'#ffefd7')
    vest([(-7,58),(-3,57),(0,39),(-5,40)],'#596998')
    vest([(-5,54),(-3,54),(-1,40),(-3,40)],'#8195b8')
    vest([(-3,60),(6,60),(7,57),(0,54)],'#87422e')
    bend=((x+shoulder[0])//2-4,(h+shoulder[1])//2-5)
    limb(d,bend,grip,5,skin)
    if look in ('sleeve','both'):
        limb(d,shoulder,bend,7,('#191e38','#2e3e65','#485d88'))
        line(d,[(bend[0]-4,bend[1]-3),(bend[0]+1,bend[1]-6),(bend[0]+5,bend[1]-5)],'#ffc378',2)
    else: limb(d,shoulder,bend,6,skin)
    cuff=((bend[0]+2*x)//3,(bend[1]+2*h)//3)
    limb(d,cuff,cuff,5,('#332d47','#aba8be','#eceafa'))
    dot(d,x,h,5,'#5b2b28');dot(d,x,h,4,'#ee8c65');dot(d,x,h+1,3,'#ffcdad')
    line(d,[(x-3,h),(x-1,h)],'#df815b')
    head=empty();face=empty()
    for band,piece in ((head,portrait),(face,features)): band.alpha_composite(piece,(lean,-1+sink))
    weapon=blade(x,h,*tip,look in ('sword','both'))
    # The hilt is behind the glove, the rest of the blade clears the shoulder.
    clear=ImageDraw.Draw(weapon);dot(clear,x,h,4,(0,0,0,0))
    return {'legs':low,'upper':upper,'head':head,'face':face,'weapon':weapon}

# (absolute ms, head lead, crouch, wrist, blade tip, free hand, wide stance)
neutral=(0,0,0,11,44,65,24,13,42,0)
tracks={
'whirlwind': [neutral,
 (55,-3,3,-5,39,-51,13,18,48,0),(107,-6,6,-16,41,-73,34,14,54,0),
 (150,-6,7,-20,43,-74,52,14,52,1),(182,-2,5,-8,40,-37,27,18,46,1),
 (210,6,3,19,39,75,37,-16,48,1),(246,7,2,18,42,67,60,-21,44,1),
 (279,3,3,12,45,54,76,-18,49,0),(315,-3,4,2,43,33,56,9,41,0),
 (349,-5,5,-11,42,-38,55,17,47,0),(390,-6,7,-17,40,-75,38,19,49,1),
 (425,-3,6,-14,41,-70,26,20,48,1),(450,1,4,-10,43,-50,12,17,50,1),
 (493,3,3,2,42,18,13,16,46,1),(550,1,1,13,44,58,21,15,40,0),
 (593,*neutral[1:])],
'parry': [(0,-3,4,17,50,36,102,13,45,0),(36,-5,6,11,46,57,68,10,40,0),
 (70,-3,5,9,43,57,51,15,42,1),(84,1,4,16,44,66,47,11,42,1),
 (100,9,6,26,45,79,49,-14,40,1),(130,10,6,27,45,78,51,-17,40,1),
 (170,8,4,25,47,76,57,-14,40,1),(205,3,3,19,47,66,63,4,41,1),
 (245,0,1,13,45,64,42,14,43,0),(281,*neutral[1:])],
'skyfall': [neutral,(54,-2,4,13,42,69,39,10,38,0),(111,-4,7,16,43,64,65,13,39,1),
 (174,-5,4,18,50,47,96,15,46,1),(231,-6,1,20,55,33,112,17,49,1),
 (288,-6,-2,19,59,31,117,15,54,1),(337,-6,-2,19,60,29,119,15,55,1),
 (360,-5,-2,20,58,35,115,16,54,1),(398,-1,0,21,54,64,96,17,50,1),
 (420,4,3,24,46,81,63,21,42,1),(440,8,9,23,35,74,8,20,32,1),
 (479,9,9,21,33,73,5,18,31,1),(520,8,8,20,34,72,7,17,31,1),
 (576,6,6,18,36,69,10,15,34,1),(636,4,3,16,41,67,17,13,39,1),
 (699,1,1,13,43,65,21,11,40,0),(737,*neutral[1:])],
'edge_storm': [neutral,(60,-2,3,10,45,59,57,14,42,0),(118,-5,4,6,44,49,78,10,43,1),
 (174,-7,5,14,49,39,99,12,45,1),(220,-5,4,16,50,50,96,12,46,1),
 (241,0,3,20,47,69,69,16,44,1),(260,6,5,21,40,73,17,-13,47,1),
 (304,6,6,18,38,67,10,-18,49,1),(349,1,5,9,37,44,9,13,46,1),
 (385,-2,4,10,41,61,29,12,47,1),(420,5,3,22,49,65,86,-13,43,1),
 (466,3,1,19,54,48,103,-18,44,1),(520,-4,3,14,53,31,110,11,48,1),
 (554,0,5,18,47,68,72,15,43,1),(580,10,7,24,40,81,37,-16,50,1),
 (620,9,6,24,41,80,39,-14,48,1),(674,6,4,21,42,75,38,-9,48,1),
 (731,4,3,17,43,74,31,11,42,1),(782,1,1,13,44,67,26,13,42,0),(829,*neutral[1:])]
}

def effects(name,t,x,h,tx,th):
    bg,fg=empty(),empty(); d=ImageDraw.Draw(fg); back=ImageDraw.Draw(bg)
    def star(target,cx,cy,s):
        for color,r in [('#39aedf70',s+2),('#a3f5fc',s),('#ffffff',s-2)]:
            polygon(target,[(cx-r,cy),(cx-1,cy+1),(cx,cy+r+2),(cx+1,cy+1),
                            (cx+r,cy),(cx+1,cy-1),(cx,cy-r-2),(cx-1,cy-1)],color)
    def ribbon(target, points, w, fade=1):
        for color,width,alpha in [((50,121,245),w+6,65),((54,193,245),w,168),((158,248,255),3,224),((255,255,255),1,255)]:
            for i in range(len(points)-1):
                a=(i+1)/len(points); thickness=max(1,round(width*(1-(2*a-1)**2)))
                line(target,points[i:i+2],color+(int(alpha*fade*min(1,4*a)),),thickness)
    if name=='whirlwind':
        for impact,sign in [(210,1),(390,-1)]:
            dt=t-impact
            if -60<=dt<140:
                fade=min(1,(140-dt)/120); radius=76 if dt>=0 else 76+dt*.4
                for layer,start in ((back,0),(d,pi)):
                    pts=[]
                    for i in range(41):
                        theta=start+pi*i/40
                        pts.append((sign*radius*cos(theta),39+16*sin(theta)+6*cos(theta)+dt*.065))
                    ribbon(layer,pts,5,fade)
                    line(layer,[(x*.90,y-4) for x,y in pts[11:34]],(158,242,255,int(127*fade)))
                if 0<=dt<52: star(d,sign*73,45+dt*.065,6 if not dt else 3)
                for j in range(6):
                    z=14+j*8; a=sign*((j*31+dt*.35)%134-67)
                    line(d,[(a,z),(a-sign*(2+j%4),z+1)],(130,226,255,int(205*fade)),2 if j%3==0 else 1)
    if name=='parry':
        if t<84:
            ribbon(back,[(37+9*sin(i*pi/24),16+3*i) for i in range(25)],3,(96-t)/96)
            star(d,tx,th,5)
        elif t<=205:
            end=min(80,tx+2); fade=min(1,(215-t)/80)
            ribbon(d,[(end-53+53*i/20,th-i*.15+3) for i in range(21)],5,fade)
            for n in (-1,1):
                line(d,[(35,th+10*n),(end-6,th+4*n)],(102,213,255,int(195*fade)))
            if 100<=t<=130: star(d,78,th,7 if t==100 else 4)
    if name=='skyfall':
        if 174<=t<440:
            star(d,tx,th,3+round((t-174)/44))
            for sign in (-1,1):
                k=round((440-t)*.10)
                line(back,[(116+sign*(k+6),15),(116+sign*(k+14),15),(116+sign*(k+14),23)],'#92e6fa',2)
                dot(back,116+sign*(k+14),24,1,'#ffffff')
        if 337<=t<=636:
            fade=min(1,(650-t)/182); bottom=max(9,9+(440-t)*1.42)
            ribbon(d,[(116,163-(163-bottom)*i/40) for i in range(41)],13,fade)
            for n in (-1,1):
                ribbon(d,[(116+n*10,140-(140-bottom-4)*i/30) for i in range(31)],3,fade)
                if t>=440:
                    ribbon(d,[(116+n*46*i/26,10+29*(i/26)**3) for i in range(27)],7,fade)
                    for j in range(4):
                        a=116+n*(13+9*j); z=20+(j%3)*12+(t-440)*.2
                        line(d,[(a,z),(a+n*3,z+7)],(166,238,255,int(fade*255)),2)
            if t>=440 and t<576:
                star(d,116,13,round(10*fade))
                for n in (-1,1):
                    for j in range(3):
                        a=116+n*(19+6*j);z=17+7*j+(t-440)*.17
                        polygon(d,[(a,z),(a+2*n,z+7),(a+4*n,z+10),(a+3*n,z+3)],(255,224,153,int(232*fade)))
    if name=='edge_storm':
        if 118<=t<260: star(d,tx,th,5)
        for hit,center,sign in [(260,64,-1),(420,112,1),(580,160,-1)]:
            dt=t-hit
            if -35<=dt<152:
                fade=min(1,(152-dt)/133); reach=64 if dt>=0 else 42
                path=[(center+reach*cos(i*pi/32),46+sign*32*cos(i*pi/32)+10*sin(i*pi/32)+dt*.07) for i in range(33)]
                ribbon(d,path,7,fade)
                for k in (-1,1):
                    line(d,[(a,b+k*6) for a,b in path[5:25]],(85,205,255,int(179*fade)),2)
                ribbon(d,[(center+reach-14*(i/20)**2,14+72*i/20) for i in range(21)],5,fade)
                for j in range(4):
                    a=center+reach-(j*17+7); z=47+(j-2)*14+dt*.08
                    line(d,[(a-9,z-sign*4),(a,z)],(165,249,255,int(240*fade)),1+j%2)
                if dt==0: star(d,center+reach-4,47,8)
    return bg,fg

def table(name):
    with (BASE/f'Config/Campaign/{name}.csv').open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))

def pose_frames(name,look):
    for ms,lean,sink,x,h,tx,th,bx,bh,stance in tracks[name]:
        rear,front=effects(name,ms,x,h,tx,th)
        bands=body(look,lean,sink,(x,h),(tx,th),(bx,bh),stance)
        pose=rear.copy()
        for band in (bands['legs'],bands['upper'],front,bands['head'],bands['face'],bands['weapon']):pose.alpha_composite(band)
        yield ms,pose

def build():
    # Contact frame names resolve to actual gameplay poses, with timings kept in the CSV clock.
    keys={}
    for n,t in enumerate((0,300,600,900)): keys['walk_'+str(n)]=('walk',t)
    for clip_name,labels,ms in (
        ('X','atk_windup atk_strike atk_recovery',(160,249,392)),
        ('A','chase_dash chase_strike chase_recovery',(62,128.5,280)),
        ('S','break_windup break_strike break_recovery',(235,343,477)),
        ('D','guard_perfect guard_hold guard_recovery',(80,210,350))):
        for k,t in zip(labels.split(),ms):keys[k]=(clip_name,t)
    for name,(action,t) in keys.items():clip(action,t).save(KEYS/('swordsman_'+name+'.png'))
    segments=table('SkillSegments');events=table('SkillEvents'); animations={x['id']:x for x in table('Animations')}
    count=sum(map(len,tracks.values()));cols=6; rows=(count+cols-1)//cols
    sheet=Image.new('RGBA',(cols*W,rows*H));meta=[]; hero=[]
    for look in looks:
        n=0
        for name in tracks:
            frames=dict(pose_frames(name,look)); offset=0
            for segment in (s for s in segments if s['skillId']=='swordsman_'+name):
                label=segment['anim'];duration=int(animations[label]['frameMs'])
                points=[t for t in frames if offset<=t<offset+duration]
                assert points[0]==offset
                contacts=[offset+round(float(r['at'])*duration) for r in events if r['skillId']==segment['skillId'] and r['segmentId']==segment['id']]
                assert all(hit in points for hit in contacts)
                if look=='base':
                    key=(contacts or [points[len(points)//2]])[0]
                    keys[label]=(name,key);frames[key].save(KEYS/(animations[label]['frames']+'.png'))
                    meta.append(dict(skill=segment['skillId'],segment=segment['id'],start=n,ms=[t-offset for t in points],duration=duration))
                for t in points:
                    image=frames[t]; x,y,u,v=image.getbbox()
                    assert x>0 and y>0 and u<W and v<H,(name,t,image.getbbox())
                    sheet.paste(image,(n%cols*W,n//cols*H));n+=1
                    if t in contacts:hero.append(image)
                offset+=duration
        assert n==count
        sheet.save(OUT/(look+'.png'))
    (OUT/'motions.json').write_text(json.dumps({'clips':meta},indent=2)+'\n',encoding='utf8')
    (HERE/'frame-map.csv').write_text('logical,key,ms\n'+''.join(f'swordsman_{k},{action},{t}\n' for k,(action,t) in keys.items()),encoding='utf8')
    preview=Image.new('RGB',(W*7,4*H),'#383449')
    for n,image in enumerate(hero):
        if n//7%2: image=ImageOps.mirror(image)
        preview.paste(image,(W*(n%7),H*(n//7)),image)
    preview.save(HERE/'contacts.png')
    for folder in (OUT,KEYS,HERE/'Assets/Campaign/Runtime/Features/j14'):
        for path in [folder,*folder.iterdir()]:
            if path.suffix=='.meta':continue
            guid=uuid.uuid5(uuid.NAMESPACE_URL,'dnf_pixel/'+path.relative_to(HERE).as_posix()).hex
            text=f'fileFormatVersion: 2\nguid: {guid}\n'
            if path.is_dir():text+='folderAsset: yes\n'
            if path.suffix=='.png':
                donor=ART/'hero/base.png.meta' if folder==OUT else BASE/'Assets/Art/Characters/Swordsman/Idle/swordsman_idle_0.png.meta'
                text=re.sub(r'guid: \w+',f'guid: {guid}',donor.read_text(encoding='utf8'))
                if folder==KEYS:
                    text=text.replace('alignment: 0','alignment: 9').replace('spritePivot: {x: 0.5, y: 0.5}',
                             'spritePivot: {x: 0.29761904, y: 0.043010753}')
            Path(str(path)+'.meta').write_text(text,encoding='utf8',newline='\n')
    print(f'{count} frames per outfit; {len(hero)} contacts; {len(keys)} indexed keys')

if __name__=='__main__': build()
