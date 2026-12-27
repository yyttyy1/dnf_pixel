"""Author all 290 active town poses in the existing equipped-facing atlas (Pillow)."""
from pathlib import Path
from functools import lru_cache
import math, json
from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3]/'tmp/p4-ui-hub/sword-revtwq0e/Project'
REL = Path('Assets/Resources/P4')
IDLE = BASE/REL/'j56/swordsman'
OLD = BASE/REL/'j51/town'
OUT = HERE/'overlay'/REL/'j51/town'
TMP = HERE.parents[3]/'tmp/p4-walkart'
PREVIEW = HERE/'preview'
for d in [OUT,TMP,PREVIEW]: d.mkdir(exist_ok=True,parents=True)

# All drawing is in a 256×192 canvas. The face starts at y=72, the planted sole ends at 179.
X, Y = 128, 72
def blank():return Image.new('RGBA',(256,192))
def read(p):return json.loads((p/'index.json').read_text(encoding='utf-8'))
@lru_cache(None)
def page(p,n):return Image.open(p/f'page{n}.png').convert('RGBA')

def layer(a,p,id):
    out=blank()
    if id<1:return out
    z=a['cells'][id-1];u,v,w,h=(z[k] for k in ('x','y','w','h'))
    root=p if (p/f'page{z["page"]}.png').exists() else OLD
    im=page(root,z['page']);v=im.height-v-h
    out.paste(im.crop((u,v,u+w,v+h)),(X+z['dx'],180-z['dy']-h))
    return out

idle=read(IDLE)
right=idle['clips'][1]['frames'][0]
@lru_cache(None)
def source(name,n):return layer(idle,IDLE,right[name][n])

def blit(dst,src,box,dx=0,dy=0):
    x,y,u,v=box
    dst.alpha_composite(src.crop((X+x,Y+y,X+u,Y+v)),(X+x+dx,Y+y+dy))

def polygon(im,pts,col):
    ImageDraw.Draw(im).polygon([(X+round(x),Y+round(y)) for x,y in pts],fill=col)

def segment(im,a,b,r,col):
    d=ImageDraw.Draw(im)
    x,y=round(a[0])+X,round(a[1])+Y;u,v=round(b[0])+X,round(b[1])+Y
    d.line((x,y,u,v),col,2*r+1)
    for i,j in ((x,y),(u,v)):d.ellipse((i-r,j-r,i+r,j+r),col)

@lru_cache(None)
def skin(t):
    tex=source('body',t)
    return [tex.getpixel((X+x,Y+y)) for x,y in [(-13,91),(7,54),(-10,90),(-10,92),(-10,93),(-10,94)]]

def phase(i):return math.cos(math.tau*i/24)

# Foot x remains exactly 2 px apart across all planted ticks. Lift is measured at the sole.
def stride(n):
    if n<=12:return 12-n*2,0
    return [(-13,2),(-12,4),(-10,5),(-8,6),(-5,7),(-1,7),(3,6),(7,5),(10,4),(12,3),(13,1)][n-13]

def step(n):
    return (*stride(n),[0,1,2,3,3,3,2,2,1,1,0,0,0,0,1,3,5,7,8,9,8,6,4,2][n],
            [8,3,0,0,0,0,0,0,0,0,-4,-8,-13,-21,-29,-31,-29,-22,-14,-6,2,8,12,11][n])

def walk(i):
    return ([0,1,1,1,0,-1,-1,-2,-2,-1,-1,0][i%12],round(-11*phase(i)),*step(i),*step((i+12)%24),0)

def mix(a,b,k):return tuple(round(x+(y-x)*k) for x,y in zip(a,b))
rest=(0,-7,-8,0,0,0,7,0,0,0,0)

# Contact lasts four ticks. The planted leg travels 10 px per tick, then rolls up behind.
def run(i):
    feet=[(16,0,1,8),(6,0,4,1),(-4,0,2,-3),(-14,0,0,-15),
          (-19,2,0,-22),(-21,5,0,-35),(-21,8,1,-43),(-20,11,4,-53),
          (-18,13,7,-57),(-14,14,11,-54),(-8,14,13,-41),(1,12,13,-24),
          (9,9,10,-5),(15,5,5,10)]
    return ([0,1,1,0,-1,-2,-1][i%7],round(-14*math.cos(math.tau*i/14)),*feet[i],*feet[(i+7)%14],4)

def sequence():
    poses={i:walk(i) for i in range(24)}
    poses.update({24+i:run(i) for i in range(14)})
    poses.update({64:None,65:rest,66:mix(rest,walk(13),.55),67:walk(14)})
    for i in range(24):
        j=68+9*i
        for n,k in enumerate([.13,.48,.85]):poses[j+n]=mix(walk(i),rest,k)
        poses[j+3]=None
        # Collapse progressively from the current gait to the lead-in of the next run contact.
        for n,k in enumerate((.12,.33,.58,.82,1)):
            poses[j+4+n]=mix(walk((i+n+1)%24),run(((7 if i<12 else 0)-5+n)%14),k)
    for i in (0,1,2,3,7,8,9,10):
        j=284+16*(i//7)+4*(i%7)
        end=[6,9,14,14][i%7]+(12 if i>=7 else 0)
        for n,k in enumerate((.24,.53,.75,.94)):
            poses[j+n]=mix(run((i+n+1)%14),walk((end-4+n)%24),k)
    return poses

def leg(out,t,footstep,near,bob):
    line,shadow,deep,base,light,shine=skin(t)
    hip=(-3 if near else 4,77+bob)
    foot,lift,bend,angle=footstep
    # Upper boot follows the shin, while heel and toe roll about the ground.
    foot+=-1 if near else 1
    floor=108-lift-(0 if near else 1)
    knee_x=round((hip[0]+foot)*.5+bend)
    knee_y=90+bob-round(lift*(.38 if angle < -30 else .72))-(0 if near else 1)
    knee=knee_x,knee_y
    shin=foot,floor-8
    # Narrow strip of exposed calf, warmer on the near side.
    for r,col in [(5,line),(4,light if near else base)]:segment(out,knee,shin,r,col)
    segment(out,(knee_x-3,knee_y),(foot-3,floor-9),1,base if near else shadow)
    if near:segment(out,(knee_x+1,knee_y+2),(foot+1,floor-10),2,shine)
    # Shade each thigh separately. The blue turn-up rides the knee, never the ankle.
    p,q=hip,(knee_x,knee_y-4)
    segment(out,p,q,7,'#122253');segment(out,p,q,6,'#093598' if near else '#072377')
    segment(out,(p[0]+1,p[1]),(q[0]+1,q[1]),4,'#2f55b1' if near else '#1547b2')
    if near:
        x,y=hip;u,v=q
        segment(out,(x+1,y+1),(round((x+u)/2)-1,round((y+v)/2)),1,'#36466d')
        segment(out,(x+1,y+1),(round((x+u)/2),round((y+v)/2)),0,'#859abd')
    slope=round((hip[0]-knee_x)*.23)
    def band(a,b,top,bot,col):
        polygon(out,[(knee_x+dx,knee_y+dy+dx*slope/6) for dx,dy in ((a,top),(b,top),(b,bot),(a,bot))],col)
    band(-7,7,-5,-1,'#122253');band(-6,6,-5,-2,'#1547b2' if near else '#093598')
    band(-5,5,-4,-2,'#3e79e5' if near else '#1547b2');band(-2,4,-4,-3,'#5a9cff' if near else '#3e79e5')
    band(-4,4,0,1,deep if near else shadow)
    # Hand-cleaned profile boot. Only the upper rows follow the shin.
    boot=blank(); tex=source('body',t)
    for y in range(95,108):
        shift=round((knee_x-foot)*max(0,101-y)/14)
        blit(boot,tex,(-14,y,-2 if y<100 else 2,y+1),foot+8+shift,floor-108)
    if angle:boot=boot.rotate(angle,center=(X+foot,Y+floor-5))
    bb=boot.getbbox()
    if not near:boot=boot.point([*[round(i*.77) for i in range(256)]*3,*range(256)])
    out.alpha_composite(boot,(0,Y+floor-bb[3]))

def body(t,pose,bob,swing):
    im=blank();tex=source('body',t)
    line,shadow,deep,base,light,shine=skin(t)
    # Far arm, with a small elbow bend and silver cuff.
    shoulder=(7+round(1.5*swing),57+bob)
    elbow=(8+round(7*swing),66+bob-round(2*swing*swing))
    farx=10+round(11*swing);fary=77+bob-round(4*swing*swing+2*swing)
    for a,b in ((shoulder,elbow),(elbow,(farx,fary-2))):
        segment(im,a,b,5,line);segment(im,a,b,4,deep);segment(im,a,b,3,base)
    blit(im,source('front',0),(-8,66,1,74),farx+4,fary-77)
    blit(im,source('hands',t),(-9,73,1,82),farx+4,fary-77)
    leg(im,t,pose[6:10],False,bob);leg(im,t,pose[2:6],True,bob)
    # Belt, navy waist, ivory shirt and near lapel. A counterturn widens the visible shirt.
    blit(im,tex,(-10,71,10,77),0,bob)
    blit(im,tex,(-20,54,8,71),0,bob)
    turn=round(1.5*(1+swing));edge=10+turn
    def strip(c,points):polygon(im,[(x,y+bob) for x,y in points],c)
    strip('#122253',[(7,54),(edge,56),(edge+1,72),(7,75),(4,61)])
    strip(base,[(3,54),(8,54),(8,61),(5,61)])
    strip('#fcf0db',[(6-turn,60),(9,60),(edge-1,70),(edge-1,72),(4-turn,72)])
    strip('#122253',[(2,54),(6-turn,60),(6-turn,70),(3-turn,70)])
    strip('#859abd',[(1,55),(5-turn,60),(5-turn,69),(1-turn,69)])
    strip('#495a81',[(9,56),(edge-1,58),(edge,69),(10,69)])
    strip('#e8d9c4',[(6-turn,60),(9,60),(9,62),(6-turn,61)])
    strip('#36466d',[(1,55),(4-turn,58),(2-turn,59),(3-turn,61),(1-turn,62)])
    strip('#e8d9c4',[(6-turn,68),(7,68),(9,69),(7-turn,69)])
    # Complete profile, no resampling of eyes, face, or hair.
    lean=pose[-1]
    if lean:
        chest=im.crop((X-33,Y+50+bob,X+34,Y+71+bob))
        im.paste((0,0,0,0),(X-33,Y+50+bob,X+34,Y+71+bob))
        for j in range(21):im.paste(chest.crop((0,j,67,j+1)),(X-33+round(lean*min(1,(20-j)/16)),Y+50+bob+j))
    blit(im,tex,(-34,0,34,54),lean,bob)
    return im

@lru_cache(None)
def blade(w,angle):
    # Integer shears preserve the single-pixel blade edge and the tassel, even at diagonal angles.
    sword=source('weapon',w);x,y=X-4,Y+77
    a=math.tan(math.radians(angle)*.5);b=-math.sin(math.radians(angle))
    for shear,horiz in [(a,True),(b,False),(a,True)]:
        temp=blank();u,v,r,s=sword.getbbox()
        if horiz:
            for row in range(v,s):temp.paste(sword.crop((u,row,r,row+1)),(u+round((row-y)*shear),row))
        else:
            for col in range(u,r):temp.paste(sword.crop((col,v,col+1,s)),(col,v+round((col-x)*shear)))
        sword=temp
    return sword

def draw(pose):
    bob,arm=pose[:2];swing=-arm/11;raise_by=round(3*swing*swing-1*swing+pose[-1]*.6)
    dy=bob-raise_by;frame={}
    frame['body']=[body(t,pose,bob,swing) for t in range(6)]
    # Keep the same anchored hand and a shared grip for all four weapon silhouettes.
    frame['hands']=[blank() for _ in range(6)]
    for t,h in enumerate(frame['hands']):h.alpha_composite(source('hands',t),(arm,dy))
    frame['weapon']=[]
    for w in range(4):
        sword=blade(w,round(15-5*swing+pose[-1]*2))
        sword2=blank();sword2.alpha_composite(sword,(arm,dy));frame['weapon'].append(sword2)
    frame['weapon'].append(blank())
    for k in ('back','front'):
        frame[k]=[]
        for n in range(12):
            im=blank();src=source(k,n)
            # Upper arm follows the shoulder; bend at elbow, keep the cuff at the wrist.
            for y in range(50,74):
                u=min(1,max(0,(y-54)/18));amount=.16+.84*u
                blit(im,src,(-16,y,7,y+1),round(arm*amount+pose[-1]*(1-u)),bob-round(raise_by*u))
            frame[k].append(im)
    return frame

def unpack(a,p,f):
    return {k:[layer(a,p,id) for id in f[k]] for k in ('body','hands','weapon','front','back')}

def render(f,t=0,s=0,w=0):
    im=blank()
    for k,n in [('body',t),('back',t+6*s),('weapon',w),('front',t+6*s),('hands',t)]:
        im.alpha_composite(f[k][n])
    return im

def show(name,poses,cols=6,scale=2):
    img=Image.new('RGBA',(cols*120,((len(poses)+cols-1)//cols)*136),'#d9c89d')
    d=ImageDraw.Draw(img)
    for n,(label,p) in enumerate(poses):
        x=n%cols*120;y=n//cols*136
        d.line((x,y+120,x+119,y+120),'#a59266');d.text((x+5,y+121),label,fill='#30253b')
        img.alpha_composite(p.crop((68,60,188,192)),(x,y))
    img.resize((img.width*scale,img.height*scale),Image.Resampling.NEAREST).save(PREVIEW/f'{name}.png')

standing=unpack(idle,IDLE,idle['clips'][0]['frames'][0])

def export():
    a=read(OLD);frames=a['clips'][0]['frames'];a['cells']=[]
    atlas=[];known={}
    def store(images):
        if not images[0].getbbox():return [-1]*len(images)
        b=images[0].getbbox();assert all(im.getbbox()==b for im in images)
        patches=[im.crop(b) for im in images]
        key=(b,tuple(p.tobytes() for p in patches))
        if key in known:return known[key]
        ids=[]
        for j,patch in enumerate(patches):
            if j and key[1][j]==key[1][0]:ids.append(ids[0]);continue
            atlas.append(patch);ids.append(len(atlas))
            a['cells'].append({'w':patch.width,'h':patch.height,'dx':b[0]-X,'dy':180-b[3]})
        known[key]=ids
        return ids
    poses=sequence()
    assert set(poses)==set(range(38))|set(range(64,316))
    for i,p in poses.items():
        f=standing if p is None else draw(p)
        for k,imgs in f.items():
            count=1 if k=='weapon' else 6
            frames[i][k]=sum([store(imgs[j:j+count]) for j in range(0,len(imgs),count)],[])
    pages=[Image.new('RGBA',(p['w'],p['h'])) for p in a['pages']]
    # Balance shelves over the six unchanged page extents. Leave one transparent texel on all sides.
    heights=[0]*len(pages);shelves=[]
    for i in sorted(range(len(atlas)),key=lambda i:(-atlas[i].height,-atlas[i].width)):
        patch=atlas[i];w,h=patch.width+2,patch.height+2
        dest=next((r for r in reversed(shelves) if r[3]>=h and r[1]+w<=pages[r[0]].width),None)
        if not dest:
            n=min(range(len(pages)),key=lambda j:(heights[j]+h)/pages[j].height)
            dest=[n,0,heights[n],h];shelves.append(dest);heights[n]+=h
        n,x,y,_=dest;dest[1]+=w;page=pages[n];assert y+h<=page.height
        page.paste(patch,(x+1,y+1));a['cells'][i].update(page=n,x=x+1,y=page.height-y-1-patch.height)
    print('Cells:',len(atlas),'page usage:',heights,flush=True)
    for i,img in enumerate(pages):img.save(OUT/f'page{i}.png')
    (OUT/'index.json').write_text(json.dumps(a,separators=(',',':')),encoding='utf-8')

def previews():
    a=read(OUT);frames=a['clips'][0]['frames']
    def select(i):return unpack(a,OUT,frames[i])
    show('walk',[(f'w{i:02}',render(select(i))) for i in range(24)])
    show('run',[(f'r{i:02}',render(select(24+i))) for i in range(14)],7)
    show('angles',[(f'w{i:02} {s}',render(select(i),0,s,w)) for s,w in [(0,4),(1,3)] for i in (0,6,12,18)],4,3)
    show('transition',[('idle',render(standing))]+[(f's{i+1}',render(select(i+64))) for i in range(4)]+[(f'w{i:02}',render(select(i))) for i in [15,17,19,21,23,1,3]]+[(f'p03_{i+1}',render(select(95+i))) for i in range(4)]+[('idle',render(standing)),('idle L',ImageOps.mirror(render(standing)))])

if __name__=='__main__':
    export();previews()
