"""Joint-driven pixel inks. Upper arm, inner fold and vambrace have separate ramps."""
from PIL import ImageDraw,Image
import draw as b
from art import colors,canvas,compose,stamp

# Cuffs in projection: tucked, angled down, extended and tucked against the belt.
PLATES={
'cross':('''
...QQQQQ
..Q45554Q
.Q4555544Q
Q34444432Q
Q33333221Q
.Q222211Q
..Q1111Q
...QQQQ
''',4,4),
'drop':('''
....QQQQ
...Q4554Q
..Q455542Q
.Q45554212Q
Q344442154Q
Q333321544Q
Q223213442Q
.Q1213322Q
..Q12221Q
...Q111Q
....QQQ
''',5,5),
'reach':('''
...QQQQQ
..Q55542QQQ
..Q55542154Q
.Q455542154Q
.Q455542154Q
Q344443124Q
Q333333123Q
Q222222123Q
.Q1111112Q
..QQQQQ11Q
......QQQ
''',5,5),
'rise':('''
...QQQQ
..Q4554QQQ
..Q4554254Q
.Q455542154Q
.Q455542154Q
Q3444432144Q
Q333333212Q
.Q2222211Q
..Q11111Q
...QQQQQ
''',5,5),
'far':('''
...QQQQQ
..Q24443Q
.Q244443Q
.Q234443Q
.Q233332Q
.Q122221Q
.Q111111Q
..QQQQQQ
''',5,4)}

def point(a,b,w):return tuple(round(x+(y-x)*w) for x,y in zip(a,b))

def muscle(im,a,z,near,arm):
    # Round the shoulder, taper at the elbow, reserve a two-step underside.
    g=ImageDraw.Draw(im); steps=max(abs(z[0]-a[0]),abs(z[1]-a[1]),1)
    size=6 if arm and near else 5
    shades='kstpu' if near else 'krstt'
    for index,(border,oy) in enumerate([(0,0),(1,0),(2,-1),(3,-1),(3,-2)]):
        for m in range(steps+1):
            x,y=point(a,z,m/steps);y+=oy
            r=size-border-(1 if (arm and m>steps*.67) or (not arm and m>steps*.64) else 0)
            if index==4 and m>steps*.76:continue
            if index==4:r=max(0,r-1)
            g.ellipse((x-r,y-r,x+r,y+r),fill=colors[shades[index]])

def arm(p,side):
    t=p['time_ms']; j=p['joints'];near=side=='R'
    s,e,w=[j[k+'.'+side] for k in ['shoulder','elbow','wrist']]
    if not near and 270<=t<=350:
        f=canvas(); f.paste(b.rear,(e[0]-157,e[1]-135));return f
    upper=canvas();fore=canvas()
    muscle(upper,s,e,near,True);muscle(fore,e,w,near,False)
    # Internal elbow: warm crease, no black collar between upper and lower arm.
    x,y=e
    for xx in range(x-6,x+7):
        for yy in range(y-6,y+7):
            if upper.getpixel((xx,yy))[3] and fore.getpixel((xx,yy))==colors['k']:
                if upper.getpixel((xx,yy))!=colors['k']:fore.putpixel((xx,yy),colors['t' if near else 's'])
    dst=compose(upper,fore)
    if near:
        kind='cross' if t<=190 else 'drop' if t<=225 else 'reach' if t<=350 else 'rise'
        center=point(e,w,.62)
    else:
        kind='far';center=point(e,w,.72)
    rows,u,v=PLATES[kind]
    stamp(dst,center[0]-u,center[1]-v,rows)
    if near:
        fixes={205:{133:[(146,'r'),(147,'k'),(148,'k'),(149,'s')]},
               210:{131:[(149,'s')],132:[(148,'s'),(149,'r'),(150,'r')],
                    133:[(148,'r'),(149,'r'),(150,'s'),(151,'s')],134:[(152,'r')]},
               215:{131:[(149,'s'),(150,'r')],132:[(151,'s')]}}
        for yy,row in fixes.get(t,{}).items():
            for xx,k in row:dst.putpixel((xx,yy),colors[k])
    else:
        fixes={356:{131:[144],132:[144],133:[144],134:[143]},362:{132:[144]},368:{132:[144]},373:{132:[144]}}
        for yy,row in fixes.get(t,{}).items():
            for xx in row:dst.putpixel((xx,yy),colors['r'])
    return dst

def hands(p):
    t=p['time_ms'];j=p['joints']; out=[]
    for src,k,tx in [(b.handL,'Grip_Off',143),(b.handR,'Grip_Main',148)]:
        x,y=j[k];im=canvas();im.paste(src,(x-tx,y-135))
        if t<=205 or t>=362:
            a=im.crop((x-4,y-6,x+5,y+6)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            im=canvas(); im.paste(a,(x-4,y-6))
        out.append(im)
    return out
