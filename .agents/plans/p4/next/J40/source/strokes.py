"""Raster strokes at the 1536 x 864 world pixel grid. Upper-left origin, RGBA8."""
from PIL import Image, ImageDraw
from math import sin, cos, pi

W, H = 1536, 864
INK, LINE, WOOD, OAK, GOLD, LIGHT = '#382337','#683440','#a15538','#d57a3e','#f7ac53','#ffe696'
SEA, JADE, JADE_L = '#214963', '#20828e', '#87e5c5'
WINE, RED, RED_L = '#84293a','#d34331','#ff8550'
NAVY, BLUE, BLUE_L = '#343358','#5066a0','#b1def1'
CREAM, DUNE, STONE, DARK = '#ffefbd','#e8c584','#cc9c60','#9c6846'
SHADOW = (57, 31, 52, 83)

def canvas():
    im=Image.new('RGBA',(W,H))
    return im,ImageDraw.Draw(im)


def knot(kind):
    im,d=canvas()
    # Tie onto the existing west flag bracket. Shapes hang to the left of the red pennant.
    x,y=590,713
    d.rectangle((x-5,y-1,x+15,y+2),INK)
    d.rectangle((x-4,y,x+14,y),OAK)
    for cx in (x-3,x+11):
        d.rectangle((cx-1,y-2,cx+2,y+3),LINE)
        d.rectangle((cx,y-1,cx+1,y+2),GOLD)
    if kind=='standard':
        for inset,c in ((0,INK),(1,WOOD),(2,CREAM)):
            d.polygon([(x-1+inset,y+1),(x+10-inset,y+1),(x+10-inset,y+21),(x+7-inset,y+31-inset),
                       (x+3-inset,y+28-inset),(x-4+inset,y+30-inset),(x-1+inset,y+19)],c)
        d.rectangle((x+1,y+3,x+8,y+4),RED)
        for xx,yy,side in ((x+5,y+7,1),(x+2,y+13,-1),(x+4,y+19,1)):
            d.rectangle((xx-1,yy,xx+1,yy+2),LINE)
            d.rectangle((xx-1+side,yy+4,xx+side,yy+4),LINE)
            d.point((xx-side,yy),DUNE)
        d.line([(x-1,y+26),(x+6,y+26)],RED,2)
    elif kind=='bridge':
        for xx in (x-2,x+10):
            d.line([(xx,y+1),(xx-1,y+29),(xx+1,y+32)],INK,3)
            d.line([(xx,y+1),(xx-1,y+29),(xx+1,y+31)],DUNE)
        for row in range(4):
            xx,yy=x-5-row//2,y+5+row*6
            d.rectangle((xx,yy,xx+18,yy+4),INK)
            d.rectangle((xx+1,yy+1,xx+17,yy+3),WOOD)
            d.line([(xx+1,yy+1),(xx+16,yy+1)],GOLD)
            for knot in (xx+3,xx+15):
                d.rectangle((knot,yy+1,knot+1,yy+3),NAVY)
                d.point((knot,yy+1),BLUE_L)
    else:
        for xx,h in ((x-1,10),(x+8,17)):
            yy=y+h
            d.rectangle((xx-1,y+2,xx+1,yy+2),INK)
            d.line([(xx,y+2),(xx,yy+2)],JADE_L)
            d.rectangle((xx-1,yy-2,xx+1,yy),RED)
            d.ellipse((xx-4,yy,xx+4,yy+11),INK)
            d.ellipse((xx-3,yy+1,xx+3,yy+9),WOOD)
            d.ellipse((xx-3,yy+1,xx+1,yy+6),GOLD)
            d.line([(xx-2,yy+3),(xx-2,yy+5)],LIGHT)
            d.rectangle((xx-5,yy+7,xx+5,yy+10),INK)
            d.line([(xx-4,yy+8),(xx+4,yy+8)],GOLD)
            d.rectangle((xx-1,yy+11,xx+1,yy+13),WINE)
            d.point((xx,yy+11),RED_L)
    return im


def copper_awning(kind):
    im,d=canvas()
    # Copper seam fitted to the main eave; keep the smith's hammer and forge visible.
    x,y=821,133
    d.rectangle((x,y,x+88,y+5),INK)
    d.rectangle((x+1,y+1,x+87,y+3),WOOD)
    d.line([(x+1,y+1),(x+87,y+1)],GOLD)
    d.line([(x+10,y+3),(x+85,y+3)],OAK)
    for a in range(x+2,x+88,12):
        d.rectangle((a,y,a+3,y+5),LINE)
        d.rectangle((a+1,y+1,a+2,y+3),OAK)
        d.point((a+1,y+1),LIGHT)
    for i in range(3):
        d.ellipse((x+1,y+5+i*3,x+4,y+9+i*3),INK,WOOD)
        d.point((x+1,y+6+i*3),GOLD)
    cx,cy=x+11,y-9
    d.rectangle((cx-2,cy,cx+2,y+1),INK)
    d.rectangle((cx-1,cy,cx,y),WOOD)
    def turn(radius,angle):
        return cx+round(radius*cos(angle)),cy+round(radius*sin(angle))
    if kind=='wind':
        for i in range(4):
            a=i*pi/2
            for inset,col in ((0,INK),(1,SEA),(2,JADE)):
                d.polygon([turn(2,a),turn(12-inset,a-.03),turn(13-inset,a-.55+inset*.08),turn(6,a-.84+inset*.12)],col)
            d.line([turn(5,a-.25),turn(11,a-.15)],JADE_L)
            d.line([turn(3,a),turn(10,a)],OAK)
    else:
        def wheel(r,color,width=1):
            d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=color,width=width)
        for i in range(8):
            a=i*pi/4
            d.line([(cx,cy),turn(12,a)],INK,3)
            d.line([(cx,cy),turn(11,a)],GOLD)
        for r,c,w in ((11,INK,5),(10,WOOD,3),(9,GOLD,1)):
            wheel(r,c,w)
        for i in range(8):
            a=pi/4*i
            d.line([turn(11,a-.20),turn(11,a+.20)],INK,4)
            d.line([turn(11,a-.18),turn(11,a+.18)],BLUE_L,2)
        d.arc((cx-10,cy-10,cx+10,cy+10),193,269,LIGHT)
    for r,c in ((4,INK),(3,OAK),(2,GOLD),(1,LINE)):
        d.ellipse((cx-r,cy-r,cx+r,cy+r),c)
    d.point((cx-1,cy-2),LIGHT)
    return im


def sail(kind):
    im,d=canvas()
    # A reclaimed boat sail stretched between two shore-side posts. High edge is the selected bank.
    x,y=103,483
    east=kind=='east'
    def p(a,b): return (x+a if east else x+41-a,y+b)
    d.ellipse((x-3,y+42,x+45,y+46),SHADOW)
    for a,start in ((3,14),(39,0)):
        xx,yy=p(a,start)
        d.rectangle((xx-2,yy,xx+2,y+44),INK)
        d.rectangle((xx-1,yy+1,xx+1,y+43),WOOD)
        d.line([(xx-1,yy+2),(xx-1,y+40)],OAK)
        for offset in (start+2,40):
            d.rectangle((xx-2,y+offset,xx+2,y+offset+2),LINE)
            d.line([(xx-1,y+offset+1),(xx+1,y+offset+1)],GOLD)
    def poly(vertices,color): d.polygon([p(*v) for v in vertices],color)
    poly([(2,18),(16,14),(39,3),(38,21),(41,31),(19,37),(0,37),(4,25)],INK)
    poly([(4,19),(16,15),(37,6),(36,20),(39,30),(19,35),(2,35),(6,25)],DUNE)
    poly([(5,19),(17,15),(36,7),(34,17),(8,27),(6,24)],CREAM)
    poly([(6,24),(21,20),(36,12),(36,19),(19,25),(5,28)],JADE if east else RED)
    poly([(5,24),(19,20),(36,12),(35,15),(18,22)],JADE_L if east else RED_L)
    poly([(3,32),(18,31),(37,25),(38,29),(17,34),(3,34)],SEA if east else WINE)
    for a,b in ((11,18),(27,11)):
        d.line([p(a,b),p(a-1,25),p(a+1,34 if a==11 else 32)],DARK)
    d.line([p(3,16),p(15,13),p(39,2)],LINE,2)
    d.line([p(3,15),p(15,12),p(39,1)],GOLD)
    poly([(39,2),(32,0),(24,3),(31,4),(28,6),(39,4)],WINE)
    d.line([p(37,2),p(30,2)],RED_L,2)
    return im


def star_ruler(kind):
    im,d=canvas()
    x,y=860,502
    # On the shop's west roof beam. Short dashed shadow tapers towards the north rim, never over the copper.
    d.polygon([(x+5,545),(x+12,545),(849,587),(845,587)],SHADOW)
    for n in range(4):
        a,b=859-4*n,562+7*n
        d.line([(a,b),(a-4,b-1)],SHADOW,2)
    d.rectangle((x-3,y,x+18,y+3),INK)
    d.rectangle((x-2,y+1,x+17,y+1),GOLD)
    for a in (x+1,x+14):
        d.rectangle((a,y+3,a+1,y+9),LINE)
        d.point((a,y+5),GOLD)
    morn=kind=='morning'
    def edge(v,col): d.polygon([(x+a,y+b) for a,b in v],col)
    if morn:
        edge([(0,7),(5,7),(8,13),(11,7),(16,7),(16,39),(8,43),(0,39)],INK)
        edge([(1,8),(4,8),(8,15),(12,8),(15,8),(15,38),(8,41),(1,38)],GOLD)
        edge([(2,9),(4,9),(8,17),(12,9),(14,9),(14,37),(8,40),(2,37)],BLUE)
        edge([(8,15),(10,21),(14,23),(10,24),(8,30),(6,24),(2,23),(6,21)],LIGHT)
        d.rectangle((x+7,y+22,x+9,y+23),CREAM)
    else:
        d.rectangle((x,y+7,x+16,y+34),INK)
        d.rectangle((x+1,y+8,x+15,y+33),GOLD)
        d.rectangle((x+2,y+9,x+14,y+32),NAVY)
        for rad,c in ((10,INK),(9,GOLD),(7,BLUE),(6,NAVY)):
            d.ellipse((x+8-rad,y+33-rad,x+8+rad,y+33+rad),c)
        d.ellipse((x+2,y+28,x+14,y+39),LIGHT)
        d.ellipse((x+3,y+26,x+13,y+35),NAVY)
        d.rectangle((x+7,y+12,x+9,y+19),BLUE_L)
        d.rectangle((x+5,y+15,x+11,y+16),BLUE_L)
    for j in range(3):
        a,b=x+3,y+(29 if morn else 18)+j*3
        d.rectangle((a,b,a+3+j,b),BLUE_L)
        d.point((x+13,b),GOLD)
    return im


def table(kind):
    im,d=canvas()
    x,y=464,545
    def stool(xx,yy):
        d.ellipse((xx-1,yy+6,xx+11,yy+10),SHADOW)
        d.rectangle((xx+1,yy+3,xx+8,yy+9),INK)
        d.rectangle((xx+2,yy+4,xx+7,yy+8),WOOD)
        d.ellipse((xx-1,yy,xx+10,yy+6),INK)
        d.ellipse((xx,yy+1,xx+9,yy+5),OAK)
        d.line([(xx+1,yy+2),(xx+7,yy+2)],GOLD)
        d.rectangle((xx+4,yy+7,xx+5,yy+9),INK)
    if kind=='full':
        stool(x+2,y+4)
        stool(x+46,y+4)
    d.ellipse((x+7,y+24,x+52,y+31),SHADOW)
    for a in (x+11,x+41):
        d.rectangle((a,y+19,a+5,y+29),INK)
        d.rectangle((a+1,y+20,a+3,y+28),WOOD)
        d.line([(a+1,y+23),(a+1,y+27)],OAK)
    d.rectangle((x+10,y+17,x+46,y+23),INK)
    d.rectangle((x+11,y+18,x+45,y+21),WOOD)
    d.polygon([(x+10,y+10),(x+46,y+10),(x+50,y+18),(x+50,y+21),(x+6,y+21),(x+6,y+18)],INK)
    d.rectangle((x+7,y+18,x+49,y+19),WOOD)
    d.polygon([(x+11,y+11),(x+45,y+11),(x+48,y+17),(x+8,y+17)],OAK)
    d.line([(x+9,y+17),(x+48,y+17)],GOLD)
    d.line([(x+10,y+14),(x+46,y+14)],WOOD)
    # Oil lamp and a footed copper tray of pears.
    d.ellipse((x+13,y+10,x+24,y+16),INK)
    d.ellipse((x+14,y+11,x+23,y+14),GOLD)
    d.polygon([(x+15,y+11),(x+15,y+6),(x+20,y),(x+21,y+11)],WINE)
    d.ellipse((x+16,y+4,x+20,y+11),RED_L)
    d.ellipse((x+17,y+6,x+19,y+11),LIGHT)
    d.point((x+18,y+8),CREAM)
    if kind!='keep':
        d.ellipse((x+26,y+10,x+44,y+17),LINE)
        d.ellipse((x+27,y+11,x+43,y+15),LIGHT)
        for a,b in ((34,6),(30,10),(38,10)):
            xx,yy=x+a,y+b
            d.rectangle((xx,yy-4,xx+1,yy),LINE)
            d.ellipse((xx-3,yy-2,xx+3,yy+4),'#435431')
            d.ellipse((xx-2,yy-2,xx+2,yy+3),'#a0c937')
            d.line([(xx-1,yy),(xx,yy-1)],LIGHT)
    if kind=='full':
        stool(x,y+22)
        stool(x+48,y+22)
    return im


def ring(kind):
    im,d=canvas()
    x,y=846,602
    # Low relief in the cobbles. No lit runes, waymark or VFX in the first two stages.
    def oval(a,b,col,fill=True,w=1):
        d.ellipse((x-a,y-b,x+a,y+b),fill=col if fill else None,outline=col,width=w)
    def rim(a,b,start,end,col,width=1):
        d.arc((x-a,y-b,x+a,y+b),start,end,col,width)
    stone=kind=='stone'
    joined=kind=='joined'
    for a,b,c in ((32,14,DARK if stone else LINE),(31,13,STONE if stone else WOOD),(30,12,DUNE),(26,10,STONE),(24,9,DUNE)):
        oval(a,b,c)
    rim(31,13,10,173,DARK if stone else LINE,2)
    rim(30,12,184,310,CREAM)
    for i in range(8):
        angle=pi*(i+.5)/4
        d.line([(x+round(cos(angle)*a),y+round(sin(angle)*b)) for a,b in ((26,10),(31,13))],DARK)
    if stone:
        rim(22,8,12,149,CREAM)
        rim(18,6,221,359,STONE)
        for a,b in ((-9,-3),(-4,-4),(10,3),(7,4),(2,1)):
            d.line([(x+a,y+b),(x+a+2,y+b)],STONE)
        return im
    for a,b,c in ((27,11,LINE),(26,10,GOLD),(24,9,WOOD),(21,8,INK if joined else LINE),(20,7,SEA if joined else STONE),(18,6,JADE if joined else DUNE)):
        oval(a,b,c)
    rim(26,10,195,295,LIGHT)
    rim(24,9,8,170,OAK)
    for i in range(4):
        angle=pi*i/2
        xx,yy=x+round(cos(angle)*25),y+round(sin(angle)*10)
        d.polygon([(xx-4,yy),(xx,yy-3),(xx+4,yy),(xx,yy+3)],LINE)
        d.polygon([(xx-2,yy),(xx,yy-2),(xx+2,yy),(xx,yy+2)],JADE_L if joined else GOLD)
    if joined:
        oval(17,5,SEA)
        for side in (-1,1):
            d.line([(x+side*23,y),(x+side*13,y),(x+side*7,y-3),(x,y)],JADE_L,2)
            d.line([(x+side*7,y-2),(x+side*7,y+2),(x,y+4)],GOLD)
        d.polygon([(x-5,y),(x,y-4),(x+5,y),(x,y+4)],LIGHT)
        d.rectangle((x-1,y-1,x+1,y+1),CREAM)
    return im
