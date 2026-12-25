"""H9 body edits. Row keys are in H7 B source coordinates, never scaled bitmaps."""
from pixel import B, GEOM, POSE, Image, canvas, colors, stamp, compose, move, axis
from PIL import ImageDraw

def strip(dst,src,x1,x2,y,dx,dy):
    part=src.crop((x1,y,x2,y+1)); dst.paste(part,(x1+dx,y+dy),part)

def torso(t):
    g=GEOM[t]; body=canvas()
    cx,cy=g['Chest']; px,py=g['Pelvis']
    # Pull the front placket with the chest. Let the dark rear flap overhang the belt.
    for y in range(cy-7,py):
        w=max(0,(y-cy)/(py-cy))
        dx=round((cx-136)*(1-w)+(px-131)*w)
        sy=round(123+21*w) if y>=cy else y-cy+123
        strip(body,B.vest,114,150,min(sy,142),dx,y-min(sy,142))
    return body

def leather(source):
    boot=canvas(); palette={colors[c] for c in 'QfghlHIUTRP'}
    for y in range(160,180):
        for x in range(106,163):
            color=source.getpixel((x,y))
            if color in palette:boot.putpixel((x,y),color)
    return boot

BOOT_R,BOOT_L=leather(B.near),leather(B.far)

def legs(t):
    g=GEOM[t]; _,rise,bend=POSE[t]
    rx,ry=g['knee.R']; lx,ly=g['knee.L']; px,py=g['Pelvis']
    near,far=canvas(),canvas()
    if bend>=2:
        stamp(near,rx-9,ry-5,'''
.....kkkkkkkk
...kkttttttttk
..kstpppppuuptk
.kstppppppuuptk
.kssstpppppptsk
kssstttpppppsk
krrssssstttsk
.krrsssssssk
..kkkkkkkkk
''')
    else:stamp(near,rx-10,ry-6,'''
.......kkkkkkkkk
.....kkttttttttsk
....ksspppppppptsk
...ksspppppppppptsk
...kstppppppuuuuptk
..ksstpppppuuuuuptk
..ksstpppppuuuuuptk
.kssstppppppppppptk
.kssstttpppppppptsk
.kssssstttttttttsk
.krsssssssssssssk
.krrrsssssssssrk
..kkkkkkkkkkkkk
''')
    stamp(far,lx-9,ly-6,'''
......kkkkkkkk
.....krrrsssssk
....krrsssttttsk
...krrsstttttttsk
..krrssttttttptsk
..krrrsstttpppptsk
..krrrsstttpppptsk
..krrrssttttttttsk
..krrrsssttttttsk
..krrrsssssstssk
..krrrrssssssrk
..krrrrrrrrrrk
...kkkkkkkkkk
''')
    # Preserve the toe box and ball of each foot; the laced shaft leans into the knee.
    for y in range(161,179):
        dx=round((lx-145)*max(0,171-y)/10)
        strip(far,BOOT_L,133,160,y,dx,0)
    boot=canvas()
    for y in range(162,180):
        dx=round((rx-122)*max(0,175-y)/13)
        # Compress the shaft without altering the contact rows.
        if bend>=2:dx+=round(3*max(0,174-y)/12)
        strip(boot,BOOT_R,107,134,y,dx,0)
    rolled=canvas()
    for x in range(106,140):
        lift=round(rise*min(1,max(0,(125-x)/10)))
        sy=164 if bend>=2 else 160
        rolled.paste(boot.crop((x,sy,x+1,180)),(x,sy-lift+(1 if 119<=x<137 and bend>=2 and lift else 0)))
    # Keep the linen around the calf clear of the bent kneecap on the low strike.
    if bend>=2:
        rim=canvas()
        stamp(rim,rx-12,ry-2,'''
........QQQQ
.....QQQllhgQ
...QQlllhhgQ
..QlllhhhgQ
.QlllhhhgQ
.QlhhhgQQ
..QQQQQ
''')
        near=compose(near,rolled,rim)
    else:near=compose(near,rolled)

    # Keep the buckle and belt intact; control each hem separately below the crotch.
    band=move(B.belt,px-131,py-145); shorts=canvas()
    shorts_far=canvas();d=ImageDraw.Draw(shorts_far)
    def panel(c,pts,edge=None):d.polygon(pts,fill=colors[c],outline=colors[edge] if edge else None)
    panel('X',[(px+2,py+1),(px+12,py),(lx+7,ly-6),(lx+7,ly-2),(lx+2,ly+3),(lx-5,ly+3),(lx-9,ly-2),(px+3,py+5)],'Z')
    panel('Y',[(px+5,py+2),(px+11,py+1),(lx+6,ly-5),(lx+6,ly-2),(lx+1,ly+2),(lx-4,ly+2),(lx-8,ly-2)])
    panel('C',[(px+8,py+3),(lx+3,ly-4),(lx+5,ly-3),(lx+1,ly),(lx-6,ly+1),(lx-7,ly-2)])
    for lo,hi,ex,ey in [(110,134,rx-122,ry-160)]:
        for y in range(py-5,160+ey+1):
            u=max(0,(y-py-2)/(160+ey-py-2))
            sy=round(147+u*13) if y>py+2 else y-py+145
            dx=round((px-131)*(1-u)+ex*u)
            strip(shorts,B.pants,lo,hi,sy,dx,y-sy)
    return compose(far,shorts_far,near,shorts,band),band,near,far

def arm(t,side):
    g=GEOM[t]; near=side=='R'
    shoulder=g['shoulder.'+side]; elbow=g['elbow.'+side]
    wrist=g['Grip_Main' if near else 'Grip_Off']
    image=canvas(); dest=image.load()
    # Three alternating skin bands at the elbow, two facets on the bracer.
    for start,end,width in ((shoulder,elbow,7 if near else 6),(elbow,wrist,5)):
        x0,y0=start; ux,uy,length=axis(start,end)
        for x in range(min(x0,end[0])-8,max(x0,end[0])+9):
            for y in range(min(y0,end[1])-8,max(y0,end[1])+9):
                i=(x-x0)*ux+(y-y0)*uy; j=(y-y0)*ux-(x-x0)*uy
                if end==wrist and i>length-1:continue
                u=round(max(0,-i,i-length))
                if u>width:continue
                r=({7:[7,7,7,6,6,5,4,2],6:[6,6,6,5,5,4,2],5:[5,5,5,4,3,2]})[width][u]
                if abs(round(j))>r:continue
                # Read light from the exposed upper face, including the bent arm.
                v=j if end==wrist else -j
                if end==wrist and near:
                    if i<-2:continue
                    if i<=-1 and j>2:continue
                if (abs(round(j))==r or u==width):
                    if dest[x,y][3]:continue
                    c='k'
                elif end==wrist and -2<=i<0:
                    c='t' if near else 'r'
                else:
                    val=round((v/width+1)*5)
                    c=('tppuuuppstr' if near else 'rsstttssrrm')[val]
                    if end==elbow and i>=length-2 and v<0:c='t' if near else 'r'
                dest[x,y]=colors[c]
    # Bevelled cuff: align it with the forearm leading into the grip.
    x1,y1=wrist
    cuff=['...QQQQQQ..','..Q455542QQ','.Q555542143','Q455554214Q','Q455554214Q','Q344443124Q','Q333333123Q','Q222222123Q','.Q1111112Q.','..QQQQQ11Q.','......QQQ..']
    cx=round(x1-min(9,length*.56)*ux);cy=round(y1-min(9,length*.56)*uy)
    for x in range(cx-8,cx+9):
        for y in range(cy-8,cy+9):
            u=round((x-cx)*ux+(y-cy)*uy);v=round((y-cy)*ux-(x-cx)*uy)
            if max(abs(u),abs(v))>5: continue
            c=cuff[v+5][u+5]
            if not near:c=c.translate(str.maketrans('12345','11234'))
            if c!='.':dest[x,y]=colors[c]
    return image
