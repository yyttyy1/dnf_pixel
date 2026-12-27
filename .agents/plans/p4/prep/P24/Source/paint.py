"""Original lampwright rig. Pixel coordinates and indexed material ramps, no filtering."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

PACK = Path(__file__).resolve().parents[1]
TEX = PACK / 'Art/elite1.png'
# ink; linen; verdigris; lacquer; copper; flame; metal; silk
K,B,I,H,T,V,J,G,R,A,O,U,D,C,Y,L,F,M,P,S,W,Q = ('#'+v for v in (
    '191629 282138 403051 6c4c5b 143044 165157 20827a 70c397 762f31 b34629 '
    'ee7034 fcaa4a 904f38 ca7940 f7c861 fff2aa fffff1 44506b 838da2 c2d2c8 914143 e05944').split())

# Lantern centre, pelvis shift, crouch, scarf lift, wick power, visor angle.
POSES = (
    [(21,77,0,0,1,1,0),(21,76,0,0,2,1,0),(20,75,0,-1,3,1,0),(19,74,0,-1,2,1,0),
     (19,75,0,0,1,1,0),(20,77,0,1,0,1,0),(21,78,0,1,-1,1,0),(22,80,0,2,-2,1,1)],
    [(23,83,-1,4,-3,1,2),(24,85,-1,5,-2,1,3),(23,82,-1,3,0,1,2),(21,73,0,1,2,1,0),
     (19,61,1,0,4,2,-1),(18,49,2,-1,6,2,-2),(19,40,3,-2,7,2,-3),(22,34,3,-2,6,2,-3)],
    [(25,29,4,-3,7,3,-4),(26,28,4,-3,6,3,-4),(27,27,4,-4,5,3,-4),(27,27,4,-4,4,3,-4),
     (26,28,4,-3,3,3,-3),(25,29,3,-3,2,3,-3),(24,30,3,-2,4,3,-2),(21,41,1,0,8,3,0)],
    [(19,85,-6,10,13,2,7),(20,88,-7,12,16,1,9),(21,88,-7,12,14,1,9),(20,87,-6,10,10,0,8),
     (19,86,-5,9,8,0,7),(19,86,-4,8,4,0,6),(20,87,-4,8,2,0,6),(21,88,-4,8,1,0,6)],
    [(21,88,-4,9,0,0,6),(22,89,-4,10,-1,0,7),(22,89,-4,10,-2,0,7),(22,89,-4,10,-3,0,7),
     (21,89,-4,9,-2,0,6),(20,88,-4,8,-1,0,6),(20,87,-4,8,0,0,5),(20,87,-4,8,1,0,5)],
    [(21,88,-4,8,0,0,5),(22,87,-4,8,-1,0,5),(23,86,-3,7,-1,1,4),(23,83,-2,5,-2,2,3),
     (23,80,-1,3,-1,2,2),(22,77,0,1,0,2,1),(21,76,0,0,1,1,0),(21,77,0,0,2,1,0)])


class Brush:
    def __init__(self, canvas, x, y):
        self.d = ImageDraw.Draw(canvas)
        self.x, self.y = x, y

    def pts(self, xy):
        return [(x+self.x, y+self.y) for x,y in zip(xy[::2],xy[1::2])]

    def p(self, color, *xy, rim=K):
        self.d.polygon(self.pts(xy), fill=color, outline=rim)

    def l(self, color, *xy, width=1):
        self.d.line(self.pts(xy), color, width=width)

    def e(self, color, *xy, rim=K):
        self.d.ellipse(self.pts(xy), fill=color, outline=rim)

    def r(self, color, *xy):
        self.d.rectangle(self.pts(xy), color)


def lantern(b, power):
    # Upturned eaves of the copper cap, faceted rice paper, guard bars, bell clapper.
    b.e(D,-4,-20,4,-11); b.e(K,-2,-18,2,-14)
    b.p(D,-14,-13,-10,-11,-5,-15,5,-15,10,-11,14,-13,11,-7,-11,-7)
    b.l(Y,-12,-11,-9,-10,-4,-14,2,-14); b.l(C,-11,-9,10,-9)
    b.p(R,-10,-8,10,-8,13,-3,13,6,8,12,-8,12,-13,6,-13,-3)
    shades = [(M,T,V),(A,O,U),(O,U,L),(U,L,F)][power]
    b.p(shades[0],-9,-7,9,-7,11,-3,11,6,7,10,-7,10,-11,6,-11,-3,rim=None)
    b.p(shades[1],-8,-6,6,-6,7,0,6,8,-7,8,-9,1,rim=None)
    b.p(shades[2],-1,-8,4,0,2,6,-3,7,-6,3,-5,-1,-3,0,rim=None)
    b.l(D,-10,-6,-7,-3,-7,6,-5,10); b.l(R,6,-7,8,-3,8,6,6,10)
    b.l(C,-12,-2,-9,-2); b.l(Y if power else S,-11,1,-11,4)
    b.p(D,-9,10,9,10,7,14,3,14,0,17,-3,14,-7,14)
    b.l(Y,-7,11,5,11); b.r(C,-1,16,1,19)
    b.p(Q,-2,19,1,19,3,24,0,23,-1,25,-4,24)
    if power == 3:
        for dx, dy in [(-16,0),(15,-8),(-14,-15),(-11,16)]:
            b.l(Y,dx,dy-3,dx,dy+3); b.l(F,dx-2,dy,dx+2,dy)


def head(b, angle, asleep, wick):
    # Lacquer mask under a pagoda-shaped travelling hat. Lean the hat over the eyes.
    a = angle
    b.p(T,-20,-11,-8,-17,15,-15,21,-5,18,9,11,17,-10,18,-19,12,-22,2)
    b.p(K,-20,-4,8,-7,13,0,7,11,-13,13,-19,8,-20,3)
    if asleep:
        b.l(G,-18,6,-16,8,-13,6); b.l(G,-7,7,-4,9,0,6)
    else:
        for x in (-16,-5):
            b.p(O,x-2,3,x+2,2,x+3,6,x,9,x-2,7,rim=None)
            b.r(L,x-1,4,x+1,7); b.r(F,x,4,x+1,5)
    b.l(J,-5,13,4,10,9,3); b.l(G,3,10,7,6)
    b.e(D,9,-2,22,11); b.e(C,10,0,19,9); b.e(Y,11,1,17,7); b.r(R,13,3,15,5)
    b.l(C,18,10,18,18); b.e(Y,15,15,21,21); b.r(B,17,18,19,18)
    b.p(V,-31,-3+a,-25,-7+a,-9,-23,1,-28,14,-22,26,-11-a,34,-8-a,31,-4-a,8,-1,-16,2+a//2)
    b.p(J,-30,-4+a,-9,-22,1,-26,4,-16,-3,-5,-26,-3+a,rim=None)
    b.p(G,-24,-7+a,-9,-21,-1,-24,-13,-10,rim=None)
    b.p(T,5,-22,16,-19,27,-10-a,31,-8-a,10,-4,2,-5,rim=None)
    b.l(V,-15,-6+a,-5,-18,-1,-23); b.l(G,3,-23,7,-14,8,-7)
    b.l(J,14,-17,19,-11-a,24,-8-a); b.l(G,-6,-6,-3,-13)
    b.p(D,-32,-5+a,-11,-3+a//2,9,-4,34,-10-a,32,-5-a,8,0,-10,2+a//2,-29,a)
    b.l(C,-31,-4+a,-10,-2+a//2,8,-3,32,-9-a)
    b.l(Y,-30,-3+a,-13,-1+a//2,4,-2); b.l(L,-27,-3+a,-19,-2+a)
    b.p(C,-10,-20,-3,-25,0,-30,5,-29,9,-23,12,-20,3,-22,-2,-21)
    b.l(Y,-8,-21,-2,-24,0,-28,3,-28)
    b.p(Y if wick else D,-6,-7,-1,-13,5,-8,0,-2)
    b.p(T,-3,-7,-1,-10,2,-7,0,-5,rim=None)


def coat(b, lift):
    # Back pennant, wick trimmer, folded oilcloth, belted apron, near sleeve.
    v = lift
    b.p(R,0,-18,23,-24,36,-23-v,52,-28-v,48,-21-v,55,-19-v,38,-13-v,24,-14,11,-7)
    b.p(Q,9,-17,24,-23,37,-21-v,50,-26-v,44,-20-v,31,-17-v,23,-18,rim=None)
    b.l(U,20,-21,26,-22,36,-21-v,46,-24-v)
    b.p(B,5,8,28,-3,35,-16,37,-28,41,-33,44,-18,37,-6,33,0,20,12)
    b.p(P,33,-6,39,-16,39,-24,41,-29,43,-19,38,-8,rim=None)
    b.l(S,42,-24,42,-18,39,-11)
    b.e(D,22,-9,35,4); b.e(Y,24,-7,32,1); b.e(R,27,-5,30,-2)
    b.p(T,-13,-16,12,-18,23,-6,26,5,39,17,25,20,29,24,8,24,1,20,-14,22,-21,16,-18,-2)
    b.p(V,6,-9,15,-9,22,4,35,16,22,14,24,20,10,16,rim=None)
    b.l(J,19,6,27,15,33,16); b.l(G,27,15,31,16)
    b.p(J,-18,12,-14,-11,0,-8,1,9,-5,16,-12,17,rim=None)
    b.p(D,-16,-4,4,-4,9,18,2,23,-12,22,-20,17)
    b.p(C,-14,0,0,-2,4,15,-4,19,-15,17,rim=None)
    b.l(Y,-17,12,-16,16,-6,19,3,17); b.l(R,-10,5,-6,10,-3,5,width=2)
    b.l(Y,-12,8,-8,13,-6,13,-2,9); b.l(L,-14,5,-14,9)
    b.p(I,-19,-7,18,-6,19,0,-7,4,-18,1)
    b.l(H,-17,-5,0,-2,10,-3); b.e(D,-13,-7,-1,4); b.e(Y,-12,-6,-3,2); b.r(W,-9,-4,-6,0)
    b.p(R,-17,-18,-9,-24,14,-22,20,-17,11,-10,-3,-9,-14,-11)
    b.l(Q,-15,-16,-6,-13,4,-14,12,-19,width=3)
    b.l(U,-15,-16,-6,-14,1,-15)
    b.p(T,5,-10,11,-17,20,-15,26,-6,23,2,13,9,4,6,0,-2)
    b.p(J,4,-4,9,-13,17,-14,21,-8,14,-6,10,0,rim=None)
    b.l(G,8,-10,11,-13,15,-13)
    b.p(C,2,0,14,-6,19,-1,7,7)
    b.l(Y,4,0,13,-4,15,-3); b.e(I,-3,1,11,14); b.l(H,0,7,4,10,9,8,width=2)
    b.l(P,-1,6,1,4,5,4)


def draw(index):
    row,col = divmod(index,8)
    lx,ly,dx,dy,wind,wick,angle = POSES[row][col]
    x,y = 66+dx, 79+dy//2
    canvas = Image.new('RGBA',(128,128))
    for fx in (54,78):
        b = Brush(canvas,fx,115)
        b.p(I,-7,-19,5,-19,7,-1,5,0,-11,0,-12,-5,-7,-9)
        b.r(H,-5,-12,4,-7); b.l(C,-5,-10,4,-10,width=2); b.l(P,-10,-5,-8,-6,-5,-6)
        b.r(B,-10,-2,6,-1)
    b = Brush(canvas,0,0)
    raised = ly <= 55
    if raised: lx = max(20,lx-6)
    hx,hy = (lx+16,ly+7) if raised else (lx+20,ly-13)
    for color,w in [(K,13),(T,10),(V,7),(J,3)]:
        b.l(color,x-9,y-12,hx+2,hy,width=w)
    coat(Brush(canvas,x,y),wind)
    head(Brush(canvas,x-2,47+dy),angle,row==4 or (row==0 and col==5),wick)
    if raised:
        for color,w in [(K,10),(V,7),(J,3)]:
            b.l(color,x-16,y-10,hx+2,hy+16,hx,hy+4,width=w)
        b.l(G,hx+3,hy+14,hx+8,hy+20)
    # A bent hook on a short bamboo handle, fixed to the lamp ring.
    for color,w in [(K,6),(D,4),(Y,1)]:
        b.l(color,lx,ly-16,lx+5,ly-21,lx+12,ly-21,2*hx-lx-12,2*hy-ly+21,width=w)
    b.e(D,hx-7,hy-3,hx+8,hy+10); b.e(C,hx-6,hy-4,hx+6,hy+7)
    b.e(I,hx-8,hy-6,hx+4,hy+4); b.l(H,hx-6,hy-2,hx-4,hy+1,hx+1,hy,width=2)
    b.l(P,hx-4,hy-5,hx,hy-5)
    lantern(Brush(canvas,lx,ly),wick)
    if row==3 and col<5:
        for i in range(3):
            sx,sy = [(8,81),(34,80),(24,63)][i]
            b.l(O,sx,sy-col*3,sx+i-1,sy+5-col*3,width=2)
            b.l(L,sx,sy-col*3,sx,sy+2-col*3)
    # Outline broken diagonals at native scale; the outside edge stays fully opaque.
    shadow = Image.new('RGBA',canvas.size,K)
    mask = canvas.getchannel('A').filter(ImageFilter.MaxFilter(3))
    shadow.paste((0,0,0,0),mask=mask.point(lambda a: 255-a))
    shadow.alpha_composite(canvas)
    return shadow


def sheet():
    atlas=Image.new('RGBA',(1024,768))
    for i in range(48):
        frame=draw(i)
        a,b,c,d = frame.getbbox()
        assert min(a,b,128-c,128-d)>0, (i,a,b,c,d)
        atlas.paste(frame,(i%8*128,i//8*128))
    return atlas


if __name__=='__main__':
    sheet().save(TEX)
