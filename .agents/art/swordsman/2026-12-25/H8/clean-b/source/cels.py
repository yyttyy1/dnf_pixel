"""H8 · B1 cel artwork. No scaling, resampling, alpha filters, baked motion or rule coordinates."""
import sys
sys.dont_write_bytecode=True
from anchors import OUT,STYLE,A,X,read
from PIL import Image,ImageDraw
sys.path.insert(0,str(X.parent/'v02/B/source'))
import draw as b
from art import colors, canvas, compose, stamp
NAMES=['Head','Expression','UpperBody','LowerBody','Weapon']
HEAD,EXPR=[Image.open(STYLE/'pixel'/f'{n}.png').convert('RGBA') for n in NAMES[:2]]
FRAMES=read(OUT/'poses/anchors.json')['frames']

def shift(im,x=0,y=0):
    out=canvas();out.paste(im,(x,y));return out

def clamp(x):return max(0,min(1,x))
def row(im,at,r,s):
    x,y=at
    for j,c in enumerate(s):
        if c!='.': im.putpixel((x+j,y+r),colors[c])

def steel(p):
    # A tapered bevel and a dark underside, anchored by the original guard and tip.
    pts=p['measured'];gx,gy=pts['Guard'];tx,ty=pts['Tip'];px,py=pts['Pommel']
    im=canvas()
    def strokes(x,y,xx,yy,hilt):
        dx,dy=xx-x,yy-y; n=max(abs(dx),abs(dy)); steep=abs(dy)>abs(dx)
        for i in range(n+1):
            u,v=round(x+dx*i/n),round(y+dy*i/n)
            if hilt: s=['69876','68776','69976','68876'][i%4]
            else:
                s='0551' if (i+3)%25<15 else '0451'
                if n-i<4:s=['..0.','.044','.430','0350'][n-i]
            for j,k in enumerate(s):
                if k=='.':continue
                im.putpixel((u+((2-j) if steep else 0),v+(0 if steep else j-2)),colors[k])
    strokes(px,py,gx,gy,True)
    stamp(im,px-2,py-3,'''
.00.
0530
0440
0330
0120
.00.
''')
    strokes(gx,gy,tx,ty,False)
    if abs(ty-gy)>abs(tx-gx):
        stamp(im,gx-4,gy-2,'''
..00000
.0344430
034554220
023421110
.0122100
...000
''')
    else:
        stamp(im,gx-2,gy-4,'''
..0000
.034430
.045433
0145344
0233002
0121101
.012210
.00100
''')
    return im

# Cels for the near joint. Light falls on the upper plane; crease on the bend.
shoulder='''
.....kkkkkkk
...kkppttpptk
..kppppuuuuptk
.kppuuuuuuuupk
.ktpuuuuuuuupk
ktppuuuuuuuuptk
ktppppppppppptk
ktpppppppppptsk
kstpppppppptssk
.kstpppppptssrk
.kstttttttssrk
..kssssssrrrk
...krrrrrrrk
....kkkkkkk
'''
elbow='''
....kkkkkk
...kttpppptk
..ktpuuuuupk
.kstppppppptk
.kstppppppptk
kstppppppptsk
kstppppppptsk
.ksttttttssrk
..kssttsssrk
...krrrsrrk
....kkkkkk
'''
cuff='''
....QQQQQ
...Q55542QQQ
...Q55542154Q
..Q455542154Q
..Q455542154Q
.Q344443124Q
.Q333333123Q
.Q222222123Q
..Q1111112Q
...QQQQQ11Q
.......QQQ
'''
back_cuff='''
...QQQQQ
..Q24443Q
.Q244443Q
.Q234443Q
.Q233332Q
.Q122221Q
.Q111111Q
..QQQQQQ
'''
# Small stacked grip for the foreshortened turn. Keep each thumb distinguishable.
turned_off='''
..kkkkk
.kttpppk
kppptuupk
ktpptpppk
.kttttttk
..krrssk
...kkkk
'''
turned_main='''
...kkkkk
..kppuuuk
.ktppuuupk
.kstpppppk
.ksssptttk
..ktppppk
...krrrk
....kkk
'''

def arms(p):
    j=p['joints']; r,l=j['Grip_Main'],j['Grip_Off']
    front,rear,left,right=[canvas() for _ in range(4)]
    def band(im,a,d,ramp):
        ax,ay=a;bx,by=d; n=max(abs(ax-bx),abs(ay-by),1)
        for i in range(n+1):
            x,y=round(ax+(bx-ax)*i/n),round(ay+(by-ay)*i/n)
            if abs(ax-bx)>=abs(ay-by):
                for m,c in enumerate(ramp):im.putpixel((x,y+m-len(ramp)//2),colors[c])
            else:
                for m,c in enumerate(ramp):im.putpixel((x+len(ramp)//2-m,y),colors[c])
    sx,sy=j['shoulder.L'];ex,ey=j['elbow.L'];wx,wy=j['wrist.L']
    band(rear,(sx,sy),(ex,ey),'ktttttssrrk')
    stamp(rear,ex-5,ey-5,'''
...kkkkk
..ktttttk
.ktttptttk
kttpppptttk
kttttttttsk
kstttttsssk
krsssssrrrk
.krrrrrrrk
..kkrrrrk
....kkkk
''')
    band(rear,(ex,ey),(wx,wy),'ktttsssrrk');stamp(rear,wx-4,wy-4,back_cuff)
    sx,sy=j['shoulder.R'];ex,ey=j['elbow.R'];wx,wy=j['wrist.R']
    ex=max(ex,sx-3);ey=max(ey,sy+4)
    band(front,(sx,sy),(ex,ey),'ktpuuuuppptsk')
    stamp(front,sx-7,sy-5,shoulder)
    stamp(front,ex-6,ey-5,elbow)
    band(front,(ex,ey),(wx,wy),'ktpuuppptsk')
    stamp(front,ex-2,ey-4,'''
...ttpp
..tpppp
.stpuuu
.stpuuu
.stpppp
.stpppp
.sstttt
..sssss
''')
    # Merge the overlapping interior cel contours; retain the exterior ink.
    inside=front.getchannel('A')
    for y in range(max(sy,ey-5),ey+7):
        for x in range(max(sx-3,ex-5),ex+4):
            if front.getpixel((x,y))!=colors['k']:continue
            if all(inside.getpixel((x+u,y+v)) for u,v in ((1,0),(-1,0),(0,1),(0,-1))):
                front.putpixel((x,y),colors['s' if y>ey+1 else 't'])
    stamp(front,wx-11,wy-6,cuff)
    if abs(r[0]-l[0])<=3:
        stamp(left,l[0]-4,l[1]-4,turned_off)
        stamp(right,r[0]-5,r[1]-1,turned_main)
    else:
        left=shift(b.handL,l[0]-143,l[1]-135);right=shift(b.handR,r[0]-148,r[1]-135)
    return rear,front,left,right

def legs(p):
    j=p['joints'];m=p['measured']; hx,hy=p['waist_delta']
    near,far=canvas(),canvas()
    # Knee caps travel with the bent leg. Keep the load-bearing toe pinned and roll the rear heel.
    for side,im,src,y_top,base_x,base_y in [('L',far,b.far,161,146,158),('R',near,b.near,162,121,161)]:
        ground=180 if side=='R' else 179
        knee=j['knee.'+side];dx=knee[0]-base_x;dy=knee[1]-base_y
        ball=m['ball.'+side]; lift=ground-ball[1]; roll=max(0,round(ball[1]-j['heel.'+side][1])-2) if side=='R' else 0
        split=y_top
        dkx=round(dx*.75); dky=min(dy,3)
        for y in range(src.getbbox()[1],split):
            kx=dkx; kv=round(dky*clamp((split-y)/5))
            for yy in range(y+kv-1,y+kv+1): im.paste(src.crop((107,y,159,y+1)),(107+kx,yy-lift))
        for x in range(107,159):
            pad=round(roll*clamp((125-x)/13))
            for y in range(split,ground):
                c=src.getpixel((x,y))
                if not c[3]:continue
                dx_boot=round(dkx*clamp((ground-4-y)/14))
                im.putpixel((x+dx_boot,y-lift-pad),c)
    pants=canvas()
    for y in range(140,161):
        k=clamp((y-146)/14); push=round((j['knee.R'][0]-121-hx)*k*.7)
        pull=round((j['knee.L'][0]-146-hx)*k*.7)
        for x in range(114,151):
            c=b.pants.getpixel((x,y))
            if not c[3]:continue
            e=push if x<=134 else pull
            pants.putpixel((x+hx+e,y+hy),c)
    return compose(far,near,pants),shift(b.belt,hx,hy),near,far

def torso(p):
    hx,hy=p['waist_delta'];dx,dy=p['head_delta'];vest=canvas()
    for y in range(116,143):
        k=clamp((y-117)/22);x=round(dx*(1-k)+hx*k);yy=round(dy*(1-k)+hy*k)
        vest.paste(b.vest.crop((116,y,147,y+1)),(116+x,y+yy))
    return vest

def cel(k):
    if k=='000':
        for n in [*NAMES,'Body','Full',*['masks/'+s for s in NAMES]]:
            yield n,Image.open(X/'pixel/300'/f'{n}.png').convert('RGBA')
        return
    p=FRAMES[k]; head=shift(HEAD,*p['head_delta']);expr=shift(EXPR,*p['head_delta'])
    sword=steel(p);lower,belt,near,far=legs(p);rear,front,left,right=arms(p); hands=compose(left,right)
    vest=torso(p); upper=compose(rear,vest,front,hands)
    parts=[head,expr,upper,lower,sword]
    order=[(4,lower),(3,upper),(4,belt),(3,front),(1,head),(2,expr),(5,sword),(3,hands)]
    owner=Image.new('L',head.size)
    for i,layer in order:owner.paste(i,mask=layer.getchannel('A'))
    for i,(name,part) in enumerate(zip(NAMES,parts),1):
        mask=canvas();mask.paste((255,255,255,255),mask=owner.point([255 if x==i else 0 for x in range(256)]))
        yield name,part;yield 'masks/'+name,mask
    yield 'Full',compose(*(pic for _,pic in order))
    yield 'Body',compose(*(pic for i,pic in order if i!=5))

def build():
    for k in FRAMES:
        dst=OUT/'pixel'/k;(dst/'masks').mkdir(parents=True,exist_ok=True)
        for name,pic in cel(k):pic.save(dst/f'{name}.png')
    print('Rendered',len(FRAMES),'poses')

if __name__=='__main__':build()
