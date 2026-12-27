"""Draw the two-bell keeper. All points are in native pixel units, no filtered sampling."""
from pathlib import Path
from math import cos, sin, pi, radians
from PIL import Image, ImageDraw, ImageOps

here = Path(__file__).resolve().parent
dest = here.parent / 'duel/Resources/P4/duel'
ink, dark, coat, fold, edge, silk = '#111127','#241935','#352553','#563879','#85639a','#c799bd'
rust, amber, sun, glint = '#733949','#bf6a3b','#ffc661','#ffefae'
steel, slate, bone, white = '#524b70','#8d93b9','#d6e4ee','#fffaf2'
sea, ice, mint, cold = '#20547a','#498fc2','#50f3ed','#dcfff8'
flare, red, rose = '#b02a4a','#ff4351','#ff9a6a'
W, H = 160, 96

def draw(exposed, action, f):
    canvas = Image.new('RGBA',(W,H))
    d = ImageDraw.Draw(canvas)
    wave = (0,1,2,2,1,0,-1,-1)
    charge, impact = action == 1, action == 2
    recoil = (6,5,4,2,1,0,0,0)[f] if impact else 0
    up = f * 3 if charge else -recoil if impact else 0
    y = 40 + (5 if exposed else 0) + (wave[f] if not action else recoil - max(up,0)//7)
    pulse = (charge or (impact and f < 3))
    outer, glow, shine = (flare,red,glint) if pulse else (amber,sun,glint) if exposed else (sea,mint,cold)
    def line(pts, c, width=1): d.line(pts,fill=c,width=width)
    def shape(pts,c,outline=None): d.polygon(pts,fill=c,outline=outline)
    def diamond(x,y,r,h,c): shape([(x,y-h),(x+r,y),(x,y+h),(x-r,y)],c)
    def spark(x,y,n,c):
        line([(x-n,y),(x+n,y)],c)
        line([(x,y-n-1),(x,y+n+1)],c)
        diamond(x,y,n//2+1,n//2+1,c)
        d.point((x,y),white)
    def pair(s, x, yz):
        def pts(data): return [(x+s*a,yz+b) for a,b in data]
        def poly(data,c,b=None): shape(pts(data),c,b)
        def path(data,c,w=1): line(pts(data),c,w)
        return poly,path
    # The broken dial loses alternate spokes when both pads are occupied.
    for i in range(12):
        a = radians(i*30 + ((-7+f*2) if charge else (7-f) if impact else 0))
        drift = 4 if i%2 and exposed else 0
        def point(angle,r): return (80+round(cos(angle)*(r+drift)),y+round(sin(angle)*(r+drift))+drift)
        angles = [a+radians(t) for t in range(-12,13,3)]
        for radius, width, c in [(31,5,ink),(31,3,rust),(32,1,amber if exposed else glint),(30,1,sun)]:
            line([point(angle,radius) for angle in angles],c,width)
        xz,yz = point(a,31)
        diamond(xz,yz,3,4,ink); diamond(xz,yz,2,3,amber if exposed else sun)
        diamond(xz,yz,1,1,glow)
    for s in [-1,1]:
        P,L = pair(s,80,y)
        # Heavy cloth, lighter trailing ribbons and overlaid collar.
        swing = wave[(f+2)%8] if not action else up//4
        P([(2,-5),(20,-8),(26,4),(30,24),(38+swing,34),(23,30),(25,39),(13,34),(8,43),(0,38),(0,0)],dark,ink)
        P([(17,-4),(24,5),(28,24),(34+swing,32),(23,28),(16,16),(14,8)],fold)
        L([(17,-4),(24,5),(28,24),(34+swing,32)],edge)
        P([(10,4),(17,13),(18,24),(23,36),(14,30),(9,18)],coat)
        L([(13,9),(15,22),(21,32)],edge)
        P([(7,11),(11,21),(7,40),(3,31)],fold)
        L([(10,24),(7,35)],amber)
        L([(7,24),(5,30)],sun)
        P([(2,4),(8,-6),(22,-11),(20,-6),(29,-8),(23,1),(18,6),(6,10)],rust,ink)
        P([(4,3),(12,-4),(21,-8),(18,-2),(26,-6),(21,1),(6,7)],amber)
        L([(3,5),(12,-4),(21,-9)],glint)
        L([(5,8),(17,5),(24,-1)],sun,2)
        P([(5,4),(16,-2),(13,3)],dark)
        # Silver split mask and ascending prongs.
        P([(0,-21),(8,-18),(13,-11),(10,0),(5,6),(0,3)],slate,ink)
        P([(0,-20),(8,-17),(11,-10),(8,0),(4,4),(0,-2)],bone)
        P([(0,-20),(5,-17),(7,-10),(2,-7),(0,-10)],white)
        P([(8,-12),(11,-18),(15,-25),(14,-11),(11,-4),(8,-7)],rust,ink)
        P([(9,-12),(14,-22),(13,-12),(11,-7)],sun)
        L([(9,-12),(14,-22)],glint)
        P([(2,-6),(10,-12),(9,-5),(5,-1),(2,-2)],ink)
        L([(3,-5),(8,-8)],glow,2)
        L([(3,-5),(5,-6)],shine)
        L([(7,-2),(5,1)],steel)
    line([(80,y-20),(79,y-13),(81,y-11),(79,y-6),(81,y-4),(80,y+3)],ink)
    diamond(80,y-14,3,5,ink); diamond(80,y-14,2,4,glow); diamond(80,y-14,1,2,white)
    # Detached bronze bell-fists swing out, lift, and slam back in.
    for s in [-1,1]:
        bx = 80+s*(44+(6 if exposed else 0)+up//2+(wave[(f+1)%8] if not action else 0))
        by = y+13+(4 if exposed else 0)-up+(wave[(f+3)%8] if not action else 0)
        if impact: by = y+11+recoil+(3 if exposed else 0)+wave[(f+2)%8]
        rootx = 80+s*22
        for j in range(6):
            t = j/6
            xj = round(rootx + (bx-rootx)*t)
            yj = round(y-3+(by-10-y+3)*t+sin(t*pi)*6)
            diamond(xj,yj,4,4,ink); diamond(xj,yj,3,3,rust); diamond(xj,yj-1,2,2,sun)
            diamond(xj,yj,1,1,dark)
        P,L = pair(s,bx,by)
        # Hood and handle / counterweight.
        diamond(bx,by-10,6,8,ink); diamond(bx,by-10,5,6,amber); diamond(bx,by-10,3,4,dark)
        P([(-8,-6),(-3,-11),(4,-11),(10,-6),(11,3),(15,11),(8,15),(-9,15),(-14,11),(-10,4)],rust,ink)
        P([(-7,-5),(-2,-9),(3,-9),(8,-5),(9,4),(-9,4)],amber)
        P([(-7,-5),(-3,-8),(-1,-8),(-2,4),(-8,4)],sun)
        L([(-7,-4),(-3,-8)],glint,2)
        P([(-8,-1),(0,2),(9,-1),(11,5),(0,10),(-11,5)],dark,ink)
        L([(-9,1),(0,5),(9,1)],glow,2)
        L([(-11,7),(0,11),(11,7)],sun,2)
        L([(-12,10),(0,13),(12,10)],glint,2)
        diamond(bx,by+2,5,7,ink); diamond(bx,by+2,4,5,outer); diamond(bx,by+2,2,4,glow); diamond(bx,by+1,1,2,shine)
        if charge:
            for j in range(3):
                h = (f*3+6*j)%17
                L([(14+j*2,h-2),(14+j*2,h-6)],glow if j<2 else rose)
            if f>3: spark(bx,by+2,f-2,shine)
        if impact and f < 4:
            for j in (-1,1):
                L([(j*4,14),(j*(15+f),14),(j*(20+f),11)],white if f<2 else rose,2)
                L([(j*12,12),(j*17,6-f)],red,2)
    # Orange eye is the eight second vulnerability window, independent of attack.
    cy = y+16
    cc = sun if exposed else mint
    r = 12 if exposed else 9
    diamond(80,cy,r+2,r+4,ink); diamond(80,cy,r,r+2,rust if exposed else steel)
    diamond(80,cy,r-1,r+1,glint if exposed else ice); diamond(80,cy,r-2,r,dark)
    diamond(80,cy,r-3,r-3,red if exposed else sea)
    diamond(80,cy,r-4,r-5,cc); diamond(80,cy,3,r-4,white); diamond(80,cy,1,3 if exposed else 2,rust if exposed else ink)
    if exposed:
        for j in range(6):
            x = (1 if j%2 else -1)*(18+(j*7+f)%13)
            spark(80+x,cy+13-((j*7+f*4)%31),1+(f+j)%2,sun)
    else:
        for s in (-1,1):
            P,L = pair(s,80,cy)
            L([(3,-12),(10,-8),(12,-1)],ice,2)
            L([(12,1),(10,8),(3,12)],mint,2)
    return canvas

def build():
    sheet = Image.new('RGBA',(W*8,H*6))
    frames = []
    for row in range(6):
        states=[]
        for col in range(8):
            frame=draw(row>=3,row%3,col)
            left,top,right,bottom=frame.getbbox()
            assert min(left,top,W-right,H-bottom)>0, (row,col,frame.getbbox())
            sheet.paste(frame,(W*col,H*row))
            states.append(frame)
        assert len({f.tobytes() for f in states})==8, row
        frames.append(states)
    sheet.save(dest/'eraser.png')
    with Image.open(dest/'eraser.png') as result: assert result.tobytes()==sheet.tobytes()
    bg=Image.open(dest/'tower.png').convert('RGBA')
    actors=Image.open(dest/'actors.png').convert('RGBA')
    def stage(row,col):
        scene=bg.copy()
        overlay=Image.new('RGBA',scene.size)
        p=ImageDraw.Draw(overlay)
        if row>=3: p.rectangle((318,161,582,265),outline=sun,width=2)
        else:
            for x,z in ((170,177),(730,249)): p.rectangle((x-50,z-28,x+50,z+28),outline=sun,width=2)
        if row%3:
            p.rectangle((0,185,899,251),fill=(255,40,72,66),outline=red,width=3)
            extent=450 if row%3==2 else round(450*col/8)
            for x1,x2 in ((0,extent),(900-extent,900)): p.line((x1,218,x2,218),white,4)
        scene.alpha_composite(overlay)
        scene.alpha_composite(frames[row][col].resize((320,192),Image.Resampling.NEAREST),(290,33))
        for x,z,mirror in ((348,205,False),(552,220,True)) if row>=3 else ((170,177,False),(730,249,True)):
            sy=96 if row>=3 else 0
            n=col if row>=3 else 2
            hero=actors.crop((n*128,sy,(n+1)*128,sy+96))
            scene.alpha_composite(ImageOps.mirror(hero) if mirror else hero,(x-64,z-90))
        return scene.convert('RGB')
    preview=Image.new('RGB',(900,3*317))
    for i,(r,c) in enumerate(((0,0),(1,7),(3,5))): preview.paste(stage(r,c),(0,317*i))
    preview.save(here/'preview.png')
    sequence=[stage(r,c) for r in range(6) for c in range(8)]
    sequence[0].save(here/'motions.webp',save_all=True, lossless=True, append_images=sequence[1:],duration=([100]*8+[150]*8+[50]*8)*2, loop=0)
    print('48 RGBA frames; UV bounds, uniqueness per row, readback passed')

if __name__=='__main__': build()
