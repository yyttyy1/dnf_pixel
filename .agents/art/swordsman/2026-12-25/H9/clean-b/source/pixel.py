"""Native 1-pixel drawing tools. H7 B1 gives the unaltered head and expression.
H7 B gives the swatches, back of the vest, boot leather, knee and belt stamps.
"""
from poses import OUT, H7, POSE, GEOM, TIMES, SLOTS
import math, sys
from PIL import Image, ImageDraw, ImageChops
sys.path.insert(0, str(H7/'B/source'))
import draw as B
from art import canvas, colors, stamp, compose

HEAD, EYES = [Image.open(H7/'B1/pixel'/f'{part}.png').convert('RGBA') for part in SLOTS[:2]]

def move(image,x,y):
    o=canvas();o.paste(image,(x,y));return o

def profile(t):
    (x,y),_,_=POSE[t]
    return move(HEAD,x-136,y-120),move(EYES,x-136,y-120)

def axis(a,b):
    x,y=b[0]-a[0],b[1]-a[1]
    h=math.hypot(x,y)
    return x/h,y/h,h

def weapon(t):
    # Project a different facet from the foreshortened horizontal X blade.
    # Broad central silver rib, cool underside, 8 px taper to a single tip.
    g = GEOM[t]; (cx,cy)=guard=g['Guard']; tip=g['Tip']; px,py=pommel=g['Pommel']
    ux,uy,length=axis(guard,tip); _,_,tail=axis(pommel,guard)
    out=canvas(); dest=out.load()
    grip=['.00..','0330.','05430','04530','04420','03310','01210','.00..']
    cross=['..000..','.03430.','.04530.','.04530.','0145430','0244330','0233320','0222210','0111110','.02110.','.02110.','.01110.','..000..']
    for x in range(min(px,cx,tip[0])-9,max(px,cx,tip[0])+10):
        for y in range(min(py,cy,tip[1])-9,max(py,cy,tip[1])+10):
            u=(x-cx)*ux+(y-cy)*uy; v=(y-cy)*ux-(x-cx)*uy
            i,j=round(u),round(v); q=round(u+tail); c='.'
            if 1<=i<=length+0.5:
                distance=length-u
                if distance>=8:
                    c=('055544310' if i%31<15 else '054444310')[j+4] if abs(j)<=4 else '.'
                elif distance>=-0.1:
                    # Plan the two staggered facets independently at the point.
                    radius=min(4,round(distance*.52))
                    if abs(j)<=radius: c='0' if abs(j)==radius else ('5' if j<=0 else '3')
            if q>=0 and i<0 and abs(j)<=2:
                c=('69876' if i%3==0 else '68976')[j+2]
            if -2<=q<=2 and -4<=j<=3 and grip[j+4][q+2]!='.': c=grip[j+4][q+2]
            if abs(i)<=3 and abs(j)<=6 and cross[j+6][i+3]!='.': c=cross[j+6][i+3]
            if c!='.': dest[x,y]=colors[c]
    dest[tip]=colors['0']
    return out

def hands(t):
    g=GEOM[t]; palm=canvas(); a,b=axis(g['Guard'],g['Tip'])[:2]
    # Each glove wraps behind the hilt. Leave a strip of blue between hands.
    for key, rows in [('Grip_Off', ['..kkk..','.kpttk.','kpppptk','kpuuutk','kpppptk','kttttsk','ksrrrsk','kstttsk','.krssk.','..kkk..']),
                      ('Grip_Main',['..kkk..','.kpppk.','kpuuuuk','kpuuuuk','kpppppk','kttpppk','ksstttk','kpttssk','.ksssk.','..kkk..'])]:
        x,y=g[key]
        for dx in range(-7,8):
            for dy in range(-7,8):
                i=round(dx*a+dy*b);j=round(dy*a-dx*b)
                if not(-3<=i<=3 and -5<=j<=4): continue
                if key=='Grip_Main' and i==-3: continue
                if key=='Grip_Off' and i==3: continue
                c=rows[j+5][i+3]
                if c!='.': palm.putpixel((x+dx,y+dy), colors['k' if abs(i)==2 and ((key=='Grip_Main')==(i<0)) else c])
    return palm

def visible_parts(parts,order):
    owner = Image.new('L',(256,192)); assembled=canvas()
    for idx, layer in order:
        owner.paste(idx,mask=layer.getchannel('A'))
        assembled.alpha_composite(layer)
    masks={}
    for idx,name in enumerate(SLOTS,1):
        mask=canvas();mask.paste((255,255,255,255),mask=owner.point([255 if k==idx else 0 for k in range(256)]))
        masks[name]=mask
    return assembled,masks

def save_parts(t,parts,masks):
    p=OUT/'pixel'/f'{t:03}';(p/'masks').mkdir(exist_ok=True,parents=True)
    for name,piece in parts.items():
        piece.save(p/f'{name}.png');masks[name].save(p/'masks'/f'{name}.png')
