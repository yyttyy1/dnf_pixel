"""Profile guard. B1 head, B cloth and boots, keyed crease, arm, hand, steel rows.
The rig supplies grip, tip and joint positions only, never shaded pixels.
"""
import sys
from math import hypot
from PIL import Image
from keys import BASE, KEYS
sys.dont_write_bytecode = True
sys.path.insert(0,str(BASE/'B/source'))
import draw as B
from draw import canvas, stamp, compose, colors
HEAD, EYES = (Image.open(BASE/'B1/pixel'/f'{name}.png').convert('RGBA') for name in ('Head','Expression'))

def shift(img,dx,dy):
    moved = canvas()
    moved.paste(img,(dx,dy))
    return moved

def rows(img,lo,hi,y0,dx):
    result=canvas()
    for y in range(lo,hi):
        result.paste(img.crop((0,y,256,y+1)),(dx(y),y+y0))
    return result

def lower_body(t,art):
    hx,hy=KEYS[t][4:6]
    kx,ky=art['knee.R']; lx,ly=art['knee.L']
    # The heel/sole rows remain untouched. Shear the wraps into the shin.
    near=rows(B.near,162,180,0,lambda y:round(max(170-y,0)*(kx-124)/10))
    far=rows(B.far,161,179,0,lambda y:-5+round(max(169-y,0)*(lx-141)/9))
    shin=canvas()
    for leg in (near,far):
        for y in range(161,168):
            for x in range(108,153):
                if leg.getpixel((x,y)) in [colors[c] for c in 'kmrstpuv']:
                    leg.putpixel((x,y),(0,0,0,0))
    stamp(shin,kx-12,ky-8,'''
.......kkkkkkk
.....kksttttttk
....ksstpppppptk
...ksstppppuuuptk
..kssstppppuuuupk
.ksssttpppppppptk
.kssssttpppppptsk
krrsssstttttttsk
krrrssssssssssk
krrrrrrrrrrrrk
.kkkkkkkkkkkk
''')
    calf=rows(B.far,153,166,ly-157,lambda y:lx-146)
    # Drop the front crease and keep a dark seam between the two knees.
    pants=shift(B.pants,hx,hy)
    fold=canvas()
    stamp(fold,kx-12,ky-13,'''
.....CCBBBBBCYYXXZ
...CCCBBBBBBCCYYXXZ
..CCBBBBBBBBBCCYYXZ
..CBBBBBBBBBBCCYYXZ
.VVVBBBBBBBBBCCYYXZ
..BBVVVBBBBBBCYYXZ
..YCCBVVVBBBCYYXZ
...XYYCCBVBBYYXZ
....ZXXYCCBYYXZ
......ZZXXYXXZ
.........ZZZZ
''')
    belt=shift(B.belt,hx,hy)
    stamp(pants,hx+132,hy+152,'ZZZZZZZ\n.ZZZZZZZ\n.ZZZZZZZ\n..ZZZZZZ\n...ZZZZZ\n....ZZZZ')
    lower=compose(calf,far,shin,near,pants,fold)
    seams={60:(132,157),80:(132,158),350:(131,157)}
    if t in seams: stamp(lower,*seams[t],'Z')
    return lower,belt

def coat(t):
    dx,dy,sx,sy,hx,hy,_=KEYS[t]
    return rows(B.vest,116,143,hy,lambda y:round(hx+(sx-128-hx)*max(0,139-y)/23))

# Seven-pixel face, brighter leading bevel, broken reflection; grip and crossguard
# are indexed in the same sword space so they turn with the wrists, not the camera.
def steel(p):
    gx,gy=p['Guard']; tx,ty=p['Tip']; px,py=p['Pommel']
    w=canvas(); length=hypot(tx-gx,ty-gy); handle=round(hypot(px-gx,py-gy))
    ax,ay=(tx-gx)/length,(ty-gy)/length
    cap=['.00000.','0344440','0255430','0123320','.01110.','..000..']
    brass=['...000000000...','..02334443210..','002445555543200','034555444445430',
           '012333211233210','000111000111000','...000...000...']
    point=['05444310','05444310','05444310','05444310','05444310','0544310','0544310','0544310','054410','054410','05430','05430','0540','0540','050','050','00','0']
    for y in range(ty-4,py+8):
        for x in range(px-7,tx+9):
            u=(x-gx)*ax+(y-gy)*ay
            v=(y-gy)*ax-(x-gx)*ay
            i=round(u); rem=round(length-u)
            if i>2:
                if rem<0: continue
                ramp=point[-1-rem] if rem<len(point) else ('05444310' if i<13 or i>28 else '05555420')
            elif i>=-3: ramp=brass[2-i]
            elif i>=-handle+3: ramp='69876' if i%3 else '68976'
            elif i>=-handle-3: ramp=cap[-i-handle+2]
            else: continue
            k=round(v+(len(ramp)-1)/2)
            if 0<=k<len(ramp) and ramp[k]!='.': w.putpixel((x,y),colors[ramp[k]])
    w.putpixel((tx,ty),colors['0'])
    return w

def hands(t,p):
    mx,my=p['Grip_Main']; ox,oy=p['Grip_Off']
    near=canvas(); far=canvas()
    stamp(far,ox-5,oy-4,'''
...kkkkkk
..kstttttk
.kstpppptsk
ksstpppttsk
ksttsstttsk
.kstpttttsk
..kstttssk
...krrrrk
....kkkk
''')
    if t<370:
        stamp(near,mx-5,my-4,'''
...kkkkkk
..kpuuuupk
.kpuppppptk
kppptttuupk
kptppsppptk
kptppstttsk
.ktpptppptk
..kstttssk
...krrrrk
....kkkk
''')
    else:
        if t==410: stamp(near,153,129,'k')
        stamp(near,mx-4,my-5,'''
...kkkk
..kpuupkk
.kpuuuuupk
kpppptpppk
kptpptttsk
kpttpppptk
.ktpstttsk
.ktppppptk
..kstttsk
...krrrk
....kkk
''')
    return compose(far,near)

def sleeve(im,a,b,ramp,cap=0):
    # Each column is a keyed band; shoulder, crook and cuff have distinct profiles.
    x0,y0=a; x1,y1=b
    for x in range(x0,x1+1):
        y=round(y0+(x-x0)*(y1-y0)/(x1-x0))
        profile=ramp[0 if x<x0+cap else -1 if x>x1-cap else 1]
        for j,c in enumerate(profile):
            im.putpixel((x,y+j-len(profile)//2),colors[c])

def backarm(a,p):
    x,y=a['elbow.L']; ox,oy=p['Grip_Off']; sx,sy=a['shoulder.R']
    arm=canvas()
    sleeve(arm,(sx+7,sy),(x+2,y),['ksstttssrk','ksstttttssrrk','ksttttssrk'],2)
    sleeve(arm,(x-2,y),(ox,oy),['rsttttssrk','kstttttssrk','kstttssrk'],2)
    stamp(arm,ox-10,oy-4,'''
..QQQQQ
.Q24443Q
Q233443Q
Q233332Q
Q223332Q
Q122221Q
Q111111Q
.Q1111Q
..QQQQ
''')
    return arm

def frontarm(a,p):
    sx,sy=a['shoulder.R']; ex,ey=a['elbow.R']; mx,my=p['Grip_Main']
    arm=canvas()
    sleeve(arm,(sx,sy),(ex,ey),['kpuuuupppppttsk','kpuuuuppppptssrk','ktppppptssrk'],4)
    stamp(arm,sx-6,sy-7,'''
....kkkkkkk
...kppppppt
..kppuuuuupp
.kppuuuuuuppp
.ktpuuuuuuppp
ktppuuuuuupppp
ktpppppppppppp
ktpppppppppppp
ktppppppppppp
ksttppppppppt
.ksttppppppt
..ksstttttt
...krrssss
....kkkrr
.......kk
''')
    sleeve(arm,(ex,ey),(mx-1,my),['kstppppptssrk','kpuuuuppptssk','kppppptssk'],2)
    stamp(arm,ex-6,ey-5,'''
......ks
......stp
.....stppp
.....stppp
....ttpppp
....ttpppp
....ttpppt
...tttttts
..sstttss
.rrsssss
krsssssr
.kkrrrk
...kkk
''')
    cx=mx-10; cy=my+round((ey-my)*10/(mx-ex))
    stamp(arm,cx-5,cy-6,'''
..QQQQQ
.Q55554QQQQ
.Q555544554Q
.Q455543454Q
.Q344443344Q
..Q34443234Q
..Q33333233Q
..Q22222223Q
...Q222212Q
...Q111112Q
....QQQ11Q
.......QQ
''')
    return arm

def draw(frame):
    t=frame['source_frame']; p=frame['measured']; a=frame['art_anchors']
    dx,dy=KEYS[t][:2]
    head=shift(HEAD,dx,dy); eyes=shift(EYES,dx,dy)
    legs,belt=lower_body(t,a); blade=steel(p); palms=hands(t,p)
    top=compose(backarm(a,p),coat(t),frontarm(a,p),palms)
    parts=[head,eyes,top,legs,blade]
    stack=[(3,legs),(2,top),(3,belt),(0,head),(1,eyes),(4,blade),(2,palms)]
    full=compose(*(layer for _,layer in stack))
    return full,parts,stack
