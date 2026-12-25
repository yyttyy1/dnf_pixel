"""H4 walk: native-grid plates, travelling soles and inked joint silhouettes."""
from pathlib import Path
from functools import lru_cache
from math import hypot, sin, cos, pi
import csv, json, sys
from PIL import Image, ImageDraw, ImageColor

OUT = Path(__file__).resolve().parents[1]
BASE = OUT.parent.parent
ROOT = next(p for p in OUT.parents if (p / 'AGENTS.md').exists())
H7 = BASE/'H7/v02'
IDLE = ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
SIZE=(256,192)
SLOTS=('Head','Expression','UpperBody','LowerBody','Weapon')
with (H7/'palette.csv').open(encoding='utf8') as f:
    C={row['key']:ImageColor.getrgb(row['hex_srgb'])+(255,) for row in csv.DictReader(f)}
def png(p):
    with Image.open(p) as im:return im.convert('RGBA')
head,expr = [png(H7/'B1/pixel'/f'{n}.png') for n in SLOTS[:2]]
art_anchor=json.loads((H7/'B1/poses/anchors.json').read_text())['art_anchors']
poses={p['t_ms']:p['evaluated_px'] for p in json.loads((BASE/'walk-v3/samples.json').read_text())['samples'] if p['clip']=='walk'}
study=json.loads((OUT.parent/'profile-study/measurements.json').read_text())['pose_anchors']
assert head.getbbox()==(94,50,175,122)
def empty():return Image.new('RGBA',SIZE)
def over(*parts):
    dst=empty()
    for p in parts:dst.paste(p,mask=p)
    return dst
def moved(p,x,y):
    im=empty();im.paste(p,(x,y));return im
idle=moved(png(IDLE),64,64)
def xy(p):return tuple(map(round,p))
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def stamp(im,x,y,chart,remap=None):
    if remap:chart=chart.translate(str.maketrans(remap))
    for j,row in enumerate(chart.strip().splitlines()):
        for i,k in enumerate(row.strip()):
            if k!='.':im.putpixel((x+i,y+j),C[k])
def fill(im,key,*pts):ImageDraw.Draw(im).polygon([xy(p) for p in pts],C[key])
def line(im,key,a,b,w=1):ImageDraw.Draw(im).line([xy(a),xy(b)],C[key],w)
def oval(im,key,x,y,w,h):ImageDraw.Draw(im).ellipse((x-w,y-h,x+w,y+h),C[key])

# Editable profile vest: same collar and blue panels as B, waist fully backed.
vest=empty()
stamp(vest,115,116,'''
..........kkkkkkkkkk
..........kmmrrrrrmk
.........JkmrrssrrmkJJ
.......JJJkmrsttssrkMLJ
......JLOJKmspttttrskMLJ
.....JLOOMJrttttttsrhhMJ
.....JLOMMKJmsstsrghllgJ
....JLOOMNNKJrmrghhlllhgJ
....JLLOONNMKJggghlllllgJ
....JLMOOOOMKJghlllllllhgJ
....JLMMMMOOKJghlllllllhgJ
....JLMMMMOOKJghlllllllhgJ
...JKLMMMMOOKJghlllllllhgJ
...JKLMMMMOOKJghlllllllhgJ
...JKLLMMMNOOJghhllllllhgJ
..JKLLLMMMNOOJghhllllllhgJ
..JKLLMMMMNOOJghhhhhhhggfJ
..JKLLMMMMNOOJghhhhhhhggfJ
..JKLLMMMMNOOJghhhllllhgJ
..JKLLMMMMNOOJghhhllllhgJ
.JKKLLMMMMNOOOJghhhllllhgJ
.JJKKLLMMNOOOOJghhlllllhgJ
..JKKLLLMMOOOJghhlllllhgJ
....JJKKLLLMMJghlllllhgJ
.....JggJJJJJJghllllhgJ
.....JghhhhhhghhlllhgJ
......JJJJJJJJJJJJJJJ
''')
belt=empty()
stamp(belt,116,140,'''
..ZZZZZZZZZZZZZZZZZZZ
.Z7YYYYYYYYYYYYYXXZZZ
Z7CCCCCCCCCCCCCYXX034Z
Z7CCCCCCCCCCCCCYXX045Z
Z7YYYYYYYYYYYYYYXX034Z
.Z77777777777777XX011Z
..ZZZZZZZZZZZZZZZZZ00Z
''')

# The arm plates follow the two wrist anchors. The shadow on the far elbow
# remains distinct from the off-hand cuff. There is a 1 px gap between fists.
near=empty(); far=empty(); palm=empty()
stamp(near,119,119,"""
.....kkkkkk
...kkppppptkk
..kppuuuuuuptk
.ktpuuuuuuuupk
ktppuuuuuuuuptk
ktppppppppuuppk
ktppppppppppptk
kstpppppppppptk
kstpppppppppptk
.kstppppppppptk
.kstpppppppppptk
..kstppppppppppk
..kstpppppppppptkk
...kstpppppppuuuuptkk
...kstpppppuuuuuuuuptk
....ksttppppppppppppptk
....kssttpppppppppppptk
.....krsstttpppppppptsk
......krrssstttttttssrk
.......kkrrrssssssrrrk
.........kkkrrrrrkkk
............kkkkk
""")
stamp(far,133,119,"""
.kkkkkkkk
krrsssttskk
krssstttttsk
krsssttttttsk
.krsstttttttsk
..krsstttttttsk
...krsttttttttsk
....krsttttttttsk
.....krsttttttttsk
......krsttttttttsk
.......krsttttptptsk
........krstttpppptk
........krstttpppptk
........krssttttttsk
.......krssttttttsrk
.......krrsssssssrk
........kkrrrrrrrk
..........kkkkkkk
""")
stamp(near,134,129,"""
....QQQQQ
...Q455542Q
..Q4555421Q
..Q4555421Q
.Q45554221Q
.Q34443212Q
.Q3333221Q
Q23332211Q
Q2222211Q
.Q111111Q
..QQQQQQ
""")
stamp(palm,140,134,"""
..kkkk
.kppptk
kpuuuuk
kpuuuuk
.kppppk
.ktptpk
.kssstk
.ktptsk
..ksrk
...kk
""")
stamp(palm,148,136,"""
..kkk
.kpppk
kpuuuuk
kpuuuuk
.kppppk
..kptpk
..ktptk
..ksssk
..ktptk
..kstsk
...kkk
""")

@lru_cache(None)
def top(t):
    p=poses[t]
    # Shoulder and hip counter-rotate. Raised chin and shorter tunic match B1.
    main,off,guard,tip,knob=[xy(p[k]) for k in ('Grip_Main','Grip_Off','Guard','Tip','Pommel')]
    main,off,guard,tip,knob=[add(k,(0,-6)) for k in (main,off,guard,tip,knob)]
    dx,dy=main[0]-150,main[1]-141
    up=round(p['Pelvis'][1])-153
    shift=round(.8*sin(t*pi/220))
    h,e=head.copy(),expr.copy()
    sword=empty(); x,y=guard; u,v=tip
    # Rolled bright bevel, dark underside and tapered point.
    for i in range(x,u+1):
        a=round(y+(v-y)*(i-x)/(u-x)); half=min(3, (u-i+2)//3)
        for j in range(-half,half+1):
            k='0543210'[j+3] if abs(j)<half else '0'
            sword.putpixel((i,a+j),C[k])
    for color,w in [('0',5),('6',3),('9',1)]:line(sword,color,knob,guard,w)
    stamp(sword,knob[0]-2,knob[1]-2,"""
.000
04320
05420
03210
.000
""")
    stamp(sword,x-3,y-7,"""
.....00
....0450
....0430
....0310
...04310
...0430
..04430
..05310
..03210
.04310
.0430
.0320
04310
0430
.00
""")
    mitts=moved(palm,dx,dy)
    rear=moved(far,1-dx,up)
    stamp(rear,144+dx,130+dy,'''
...QQQQ
..Q3443Q
.Q344431Q
.Q233321Q
.Q222211Q
..Q1111Q
...QQQQ
''')
    torso=over(rear,moved(vest,shift,up),moved(near,dx,dy),mitts)
    strap=moved(belt,shift,up)
    keys={k:v for k,v in art_anchor.items()}
    keys.update(Grip_Main=main,Grip_Off=off,Guard=guard,Tip=tip,Pommel=knob,waist=(128+shift,143+up),buckle=(136+shift,143+up))
    keys.update({'elbow.R':(131+dx,134+dy),'elbow.L':(150-dx,130+up)})
    return h,e,torso,sword,mitts,strap,keys

if __name__=='__main__':
    h,e,b,w,m,l,k=top(0)
    over(b,l,h,e,w,m).crop((88,44,216,170)).resize((640,630),0).save(OUT/'study.png')

# Each boot has separate heel and ball contacts. Use columns for continuous roll:
# the two actual landing samples stay inked along the bottom EXCLUSIVE edge.
shoe='''
.HIIIIUUUUTTH
HIIUUUTTTTTTH
HIIUUTTTTTTTHHH
HIIUUUUUTTTTTTTHH
HIIIUUUUTTTTTRRTTH
HIIIIUUUUUTTTRRRTTH
HIIIIIIUUUUTTTTTTTH
HHIIIIIIIIIIIIIIIH
.HHHHHHHHHHHHHHHH
'''
shade={'R':'T','T':'U','U':'I','l':'h','h':'g','g':'f','u':'p','p':'t','t':'s','s':'r','r':'m','V':'B','B':'C','C':'Y','Y':'X'}

def footplate(side,heel,ball,knee):
    boot=empty();x0,y0=heel; x1,y1=ball; u,v=knee
    pattern=shoe if side=='R' else shoe.translate(str.maketrans(shade))
    # Hem follows shin. Keep 4 px of linen even at toe-off.
    ax=x0+3; ay=round(y0+(y1-y0)*.27)-4
    cx=round(.38*ax+.62*u);cy=min(ay-3,round(.5*ay+.5*v))
    def c(k):return k if side=='R' else shade.get(k,k)
    for k,r,delta in [('H',7,0),('I',6,0),('U',5,1),('T',3,2)]:
        fill(boot,c(k),(cx-r+delta,cy-2),(cx+r+delta,cy-2),(ax+r+delta,ay),(ax-r+delta,ay))
    for j,row in enumerate(pattern.strip().splitlines()):
        for i,k in enumerate(row):
            if k=='.':continue
            f=i-3; run=min(x1-x0,max(0,f)); yy=y0+round(run*(y1-y0)/(x1-x0))
            xx=x0+f+round((y1-y0)*(8-j)*.035)
            boot.putpixel((xx,yy+j-9),C[k])
    for xx in range(x0-6,x0+17):
        run=min(x1-x0,max(0,xx-x0))
        y=y0+round(run*(y1-y0)/(x1-x0))
        if y < max(y1,y0):ImageDraw.Draw(boot).line((xx,y,xx,max(y1,y0)),fill=(0,0,0,0))
    line(boot,'H',(x0,y0-1),(x1,y1-1),1)
    stamp(boot,cx-8,cy-4,'''
.QQhhhhhhhhhhQQ
QghllllllllllhhQ
QghhllllllllhhgQ
.QghhhhhhhhhggQ
..QggggggggggQ
...QQQQQQQQQQ
''',None if side=='R' else shade)
    return boot,(cx,cy)

def leg(side,heel,ball,knee,hip):
    near_side=side=='R'; ink=lambda k:k if near_side else shade.get(k,k)
    boot,(cx,cy)=footplate(side,heel,ball,knee)
    thigh=empty(); x,y=knee; u,v=hip
    # Large patella and a small highlight, with the far calf a shade lower.
    for r,k in [(12,'k'),(10,'s'),(8,'t')]:line(thigh,ink(k),(x,y),(cx,cy),r)
    stamp(thigh,x-8,y-6,'''
.....kkkkkkkk
...kktttttttsk
..kstpppppppptk
.kstpppppuuuupk
kstpppppuuuuupsk
kstpppppppppppsk
ksttppppppppptsk
kssstttttttttssk
.krssstttttssrk
..krrssssssrrk
...kkrrrrrrkk
.....kkkkkk
''',None if near_side else shade)
    thigh=over(thigh,boot)
    # Orthogonal rolled seam perpendicular to the direction of the thigh.
    length=hypot(x-u,y-v); dx,dy=(x-u)/length,(y-v)/length
    def pt(s,r):return (u+s*dx+r*dy,v+s*dy-r*dx)
    hem=max(4,length-5)
    for k,r,s in [('Z',9,hem),('X',8,hem-1),('Y',7,hem-2),('C',6,hem-3),('B',4,hem-4)]:
        fill(thigh,ink(k),pt(0,-r),pt(s-1,-r),pt(s,-r+3),pt(s,r-2),pt(s-1,r),pt(0,r))
        oval(thigh,ink(k),u,v,r,r)
    line(thigh,ink('B'),pt(hem-2,-7),pt(hem-2,6),2)
    line(thigh,ink('V'),pt(hem-2,-6),pt(hem-2,3),2)
    return thigh,boot

def render(t,route=None):
    p=poses[t]
    h,e,body,w,m,b,keys=top(t)
    keys=keys.copy(); limbs={};boots={}
    for s,d in [('R',1),('L',-1)]:
        if route:
            x,y,lift=route['feet'][s]
            # Lock the middle of a flat outsole to the projected, virtual ground.
            mid=xy((128+x,179.5+y-lift));heel,ball=add(mid,(-3,0)),add(mid,(8,0))
            hip=add(keys['waist'],(-4*d,4))
            knee=xy(((hip[0]+mid[0])*.5+4+lift*.5, (hip[1]+mid[1]-7)*.5-lift*.55))
            keys['sole.'+s]=mid
        else:
            heel,ball,knee,hip=[xy(p[k+'.'+s]) for k in ('heel','ball','knee','hip')]
            hip=add(hip,(0,-6));knee=add(knee,(0,-3))
        limbs[s],boots[s]=leg(s,heel,ball,knee,hip)
        for n,v in [('heel',heel),('ball',ball),('knee',knee),('hip',hip)]:keys[n+'.'+s]=v
    lower=over(limbs['L'],limbs['R'],b)
    draw=[(4,lower),(3,body),(4,b),(1,h),(2,e),(5,w),(3,m)]
    result=over(*(v for _,v in draw))
    return result,[h,e,body,lower,w],draw,keys,boots

if __name__=='__main__':
    sheet=Image.new('RGB',(135*4,145*2),'#344660')
    for i in range(8):
        pic=render(round(i*5.5)*10)[0].crop((86,40,221,185))
        sheet.paste(pic,(135*(i%4),145*(i//4)),pic)
    sheet.resize((sheet.width*3,sheet.height*3),0).save(OUT/'test.png')
