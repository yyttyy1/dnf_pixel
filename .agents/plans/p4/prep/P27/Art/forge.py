"""Original 128 px jointed figure. Clear source, native integer clusters, no image inputs."""
from math import cos, sin, pi, radians
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
INK = '#211d36'
# Deep Court inks, brass, ceramic, cinnabar and phosphor. Dark seams remain in the silhouette.
colors = dict(zip('knuvabcdrstwgijlpqezmhyx', (
    INK, '#14192b', '#352d52', '#574679', '#334870', '#4d7194', '#83adbd', '#c1dfdb',
    '#751f49', '#b6364c', '#ed5944', '#fff4d6', '#924e35', '#c27a38', '#eeb45c', '#ffe094',
    '#205069', '#217b87', '#4ec9be', '#8effdf', '#fffff6', '#61333b', '#9693bd', '#f48475')))


def draw(row, i):
    im = Image.new('RGBA', (128,128))
    brush = ImageDraw.Draw(im)

    def poly(tone, *pts):
        brush.polygon([(round(a), round(b)) for a,b in pts], fill=colors[tone])

    def line(tone, width, *pts):
        brush.line([(round(a), round(b)) for a,b in pts], fill=colors[tone], width=width, joint='curve')

    def oval(tone, x,y,rx,ry):
        brush.ellipse((x-rx, y-ry, x+rx, y+ry), fill=colors[tone])

    def jewel(x,y,r,tones):
        for n, c in enumerate(tones):
            k = r - n
            poly(c,(x-k,y),(x,y-k-1),(x+k,y),(x,y+k+1))
        line('m',1,(x-1,y-1),(x,y-2))

    def local(x,y):
        return lambda c,*pts: poly(c,*[(x+a,y+b) for a,b in pts])

    def brass(x,y,r,ry):
        # Light from upper left. Make the highlight travel around the turned bevel.
        oval('k', x,y,r+2,ry+2)
        oval('h', x+1,y+1,r,ry)
        for v in range(-ry,ry+1):
            for u in range(-r,r+1):
                if (u/r)**2+(v/ry)**2 > 1: continue
                l = -(u/r*.62 + v/ry*.78)
                c = 'w' if l>.965 else 'l' if l>.7 else 'j' if l>.3 else 'i' if l>-.2 else 'g'
                brush.point((x+u,y+v),colors[c])

    # Head and writing hand have independent keys. Wind up behind the head, then plant the stylus.
    lean = ([0,-1,-1,0,1,1,1,0], [0,1,2,3,4,5,5,5], [5,6,7,8,9,9,10,10],
            [-6,-8,-8,-7,-7,-6,-6,-5], [-5,-5,-4,-3,-2,-1,0,0], [-5,-7,-7,-7,-6,-6,-5,-5])[row][i]
    bow = ([0,-1,-2,-2,-1,0,1,1], [1,0,-1,-2,-3,-4,-4,-4], [-4,-5,-5,-5,-5,-4,-4,-3],
           [7,9,10,9,9,8,8,7], [7,6,5,3,2,1,0,0], [8,10,12,13,12,11,9,7])[row][i]
    hx,hy,angle = (
        [(32,75,14),(32,74,13),(33,73,12),(33,73,10),(33,74,9),(32,75,10),(31,76,11),(31,76,13)],
        [(31,75,14),(30,73,15),(30,70,16),(30,66,18),(31,63,20),(32,60,24),(32,56,27),(33,55,30)],
        [(33,55,31),(34,53,34),(35,51,38),(36,49,40),(37,48,42),(38,47,44),(39,46,44),(40,45,45)],
        [(24,82,-5),(24,82,-6),(25,82,-7),(25,82,-7),(26,82,-8),(26,82,-8),(27,82,-9),(27,82,-9)],
        [(27,82,-9),(28,81,-7),(28,80,-4),(29,79,1),(30,78,5),(31,77,8),(32,76,11),(32,75,14)],
        [(27,82,-9),(28,82,-10),(29,82,-12),(30,82,-13),(29,82,-12),(29,82,-11),(28,82,-10),(27,82,-9)]) [row][i]
    x,y = 62+lean,54+bow
    sway = round(4*sin(pi*i/4-row))
    light = 's' if row == 5 else 't' if row in (2,3) else 'e'
    bright = 'x' if row == 5 else 'l' if row in (2,3) else 'z'

    # Rear dial: dished brass with a split crown, four notches and two moving hands.
    cx,cy = x+18, y-3
    dial = local(cx,cy)
    dial('k',(-10,-31),(-14,-38),(-10,-43),(0,-39),(8,-43),(13,-38),(9,-31))
    dial('i',(-8,-33),(-11,-38),(-9,-40),(0,-36),(8,-40),(10,-38),(7,-33))
    dial('l',(-10,-38),(-9,-40),(-2,-37),(-4,-36))
    for j in range(8):
        a = pi*j/4
        def turn(u,v): return cx+round(.88*(u*cos(a)-v*sin(a))),cy+round(u*sin(a)+v*cos(a))
        for c,start,end,w in [('k',29,39,6),('i',29,36,4),('l',30,35,2)]:
            poly(c,turn(start,-w),turn(end,-w),turn(end,w),turn(start,w))
    brass(cx,cy,29,34)
    oval('i',cx,cy,26,31)
    oval('k',cx,cy,25,30)
    oval('u',cx,cy-1,23,27)
    oval('a',cx+2,cy+2,20,23)
    for j in range(12):
        a = pi*j/6
        def notch(u): return cx+round(u*.84*cos(a)), cy+round(u*sin(a))
        line('l' if j%3 == 0 else 'd',3 if j%3 == 0 else 2,notch(21 if j%3 == 0 else 24), notch(27))
    phase = (i*4,32+i*7,88+i*9,164+i*3,188+i*24,188)[row]
    if row == 5:
        # Splinter across the face and jam BOTH hands; a hit should read without colour.
        crack = [(cx+7,cy-32),(cx+14,cy-21),(cx+9,cy-16),(cx+18,cy-12),(cx+11,cy-3),(cx+18,cy+9),(cx+25,cy+10)]
        line('k',5,*crack)
        line('x',2,*crack)
    hands = (-54,35) if row == 5 else (phase-105, -16+phase*.09)
    for j,theta in enumerate(hands):
        a = radians(theta)
        end = cx+round((18 if j==0 else 15)*cos(a)),cy+round((21 if j==0 else 17)*sin(a))
        line('k',5,(cx,cy),end)
        line(bright if not j else 'l',2,(cx,cy),end)
    jewel(cx,cy,5,'kgjl')
    # A long sash slips through the rim, settling a beat behind the hand.
    tail = local(cx+19,cy+18)
    tail('k',(-6,1),(5,-4),(8,10),(5,20),(11+sway,31),(3+sway,28),(1+sway,33),(-5,25),(-3,14))
    tail('r',(-4,2),(4,0),(5,10),(3,21),(7+sway,28),(2+sway,26),(1+sway,30),(-2,24),(0,13))
    tail('s',(-3,3),(1,2),(2,11),(-1,20),(0,12))
    tail('j',(-2,21),(3,18),(4,21),(-2,24))
    jewel(cx+19,cy+17,6,'kgjst')

    # Planted sabatons: neither the breathing nor the strike moves the floor contact.
    for px in (78,54):
        shoe = local(px,115)
        shoe('k',(-7,-30),(7,-30),(7,-7),(9,-4),(8,0),(-14,0),(-13,-5),(-7,-9))
        shoe('u',(-5,-28),(5,-28),(5,-7),(-4,-7))
        shoe('v',(-5,-23),(-2,-22),(-1,-9),(-5,-10))
        shoe('h',(-6,-10),(5,-8),(6,-3),(-11,-3))
        shoe('i',(-5,-9),(2,-7),(0,-3),(-11,-2),(-10,-5))
        shoe('l',(-10,-4),(-6,-8),(-3,-7),(-7,-4))
    # Back skirt, pleated surcoat, belt and three hanging brass tablets.
    coat = local(64,79+bow//2)
    coat('k',(-18,-15),(14,-17),(19,0),(32+sway,17),(17,15),(17,21),(-4,24),(-26,19),(-18,6))
    coat('u',(-16,-12),(12,-13),(16,2),(26+sway,14),(10,10),(9,17),(-5,20),(-22,16))
    coat('a',(-16,-1),(-3,1),(-9,18),(-22,15))
    coat('b',(-15,0),(-10,1),(-18,14),(-21,14))
    coat('b',(1,1),(13,0),(14,16),(2,19),(-5,19))
    coat('c',(2,1),(7,0),(5,17),(-4,18))
    coat('g',(-23,13),(-7,17),(14,13),(15,17),(-6,22),(-23,18))
    coat('l',(-22,14),(-7,17),(9,14),(-6,19),(-23,16))
    coat('k',(-14,-3),(5,-3),(-4,18),(-14,21),(-18,14))
    coat('s',(-12,-1),(2,-1),(-6,16),(-13,18),(-16,14))
    coat('r',(-4,0),(2,0),(-6,16),(-13,18))
    coat('l',(-14,12),(-12,8),(-10,12),(-7,10),(-11,15))
    poly('k',(x-15,y+3),(x+17,y+3),(82,85+bow//2),(46,85+bow//2))
    poly('a',(x-12,y+6),(x+12,y+5),(79,81+bow//2),(49,81+bow//2))
    coat('h',(-17,-5),(15,-7),(16,1),(-16,5))
    coat('i',(-15,-5),(11,-6),(10,-2),(-16,1))
    jewel(57,78+bow//2,6,'kgjl')
    # Far sleeve bracing the clock.
    arm = local(x+14,y+12)
    arm('k',(-8,-7),(9,-9),(17,3),(11,16),(-2,19),(-9,11))
    arm('a',(-6,-5),(7,-6),(14,4),(9,13),(-1,16),(-6,11))
    arm('b',(0,-5),(7,-6),(11,3),(7,9),(2,9))
    arm('j',(-3,13),(6,10),(11,4),(12,7),(8,13),(-2,16))
    arm('k',(-11,12),(-8,7),(0,8),(5,15),(0,22),(-10,20))
    arm('b',(-8,12),(-6,10),(-1,10),(2,15),(-1,19),(-8,17))
    arm('d',(-8,12),(-4,10),(-3,13),(-8,15))
    # Beaked porcelain mask and official's cap; dark cutout eye beneath the brow.
    face = local(x,y)
    face('k',(-22,-20),(-15,-29),(-1,-31),(11,-27),(17,-16),(13,6),(5,16),(-5,19),(-21,8),(-29,4),(-24,-2))
    face('b',(-19,-19),(1,-23),(13,-16),(10,6),(3,13),(-6,16),(-18,6),(-25,4),(-20,-4))
    face('d',(-18,-14),(6,-16),(4,1),(-1,9),(-7,13),(-17,5),(-25,4))
    face('w',(-17,-3),(-9,2),(-16,6),(-25,4))
    face('c',(-16,6),(-10,6),(-6,13),(-12,10))
    face('n',(-22,-16),(5,-14),(-2,-4),(-9,2),(-19,-4))
    face(light,(-20,-10),(-7,-8),(-11,-3),(-17,-5))
    face(bright,(-18,-9),(-12,-8),(-14,-5),(-17,-6))
    face('k',(-30,-13),(-27,-20),(-21,-23),(-17,-32),(-8,-36),(6,-35),(14,-26),(17,-21),(21,-21),(17,-10),(-2,-10),(-11,-14),(-23,-11))
    face('r',(-22,-18),(-15,-30),(-7,-33),(5,-32),(14,-19),(9,-14))
    face('s',(-20,-19),(-14,-30),(-5,-32),(3,-31),(-4,-20))
    face('t',(-16,-22),(-13,-29),(-6,-30),(-11,-27))
    face('i',(-27,-15),(-25,-19),(-9,-24),(9,-18),(18,-19),(15,-13),(2,-13),(-11,-17),(-23,-14))
    face('l',(-26,-17),(-23,-20),(-10,-24),(5,-19),(-10,-21))
    jewel(x-12,y-21,7,'kgjl'+light+bright)
    jewel(x+10,y-10,6,'kgjl'+light)
    face('k',(6,-5),(13,-7),(15,8),(10,15),(4,8))
    face('d',(8,-4),(11,-4),(12,8),(10,11),(7,7))
    face('s',(8,-1),(12,-1),(12,2),(7,2))

    # Leading arm, antique split-point stylus and glove. The tip reaches the floor at impact.
    elbow = (x-11, y+20)
    for c,width in [('k',16),('a',12),('b',7)]:
        line(c,width,(x-4,y+13),elbow,(hx,hy))
    line('c',2,(elbow[0],elbow[1]-4),(hx+1,hy-4))
    angle = radians(angle)
    def pen(c,*pts):
        poly(c,*[(hx+u*cos(angle)-v*sin(angle), hy+u*sin(angle)+v*cos(angle)) for u,v in pts])
    pen('k',(-5,-17),(-9,-24),(0,-37),(9,-24),(5,-17),(3,11),(8,16),(0,33),(-8,16),(-4,11))
    pen('i',(-2,-19),(2,-19),(1,12),(-2,12))
    pen('l',(-2,-16),(0,-16),(0,11),(-2,11))
    pen('g',(-6,-24),(0,-33),(6,-24),(2,-18),(-3,-18))
    pen('l',(-6,-24),(0,-33),(-1,-24),(-3,-18))
    pen(light,(-3,-24),(0,-29),(3,-24),(0,-21))
    pen(bright,(-1,-25),(0,-28),(1,-24),(-1,-23))
    pen('j',(-5,14),(0,10),(5,15),(0,30))
    pen('w',(-5,15),(-1,14),(-1,25))
    pen('n',(-2,18),(0,15),(2,18),(0,27))
    pen(light,(-1,18),(0,16),(1,18),(0,23))
    hand = local(hx,hy)
    hand('k',(-8,-3),(-4,-8),(5,-7),(9,-3),(8,5),(3,9),(-6,7),(-8,4))
    hand('a',(-5,-3),(-3,-5),(5,-4),(6,3),(2,6),(-4,5))
    hand('b',(-6,-2),(-3,-5),(2,-5),(-1,3),(-5,4))
    hand('d',(-6,-2),(-3,-5),(0,-5),(-2,-2))
    hand('j',(4,-5),(7,-3),(6,3),(4,6),(2,6),(4,2))
    line('k',1,(hx-5,hy+1),(hx-1,hy))
    return im


def make():
    atlas = Image.new('RGBA',(1024,768))
    for row in range(6):
        for col in range(8):
            frame = draw(row,col)
            atlas.paste(frame,(128*col,128*row))
    return atlas


if __name__ == '__main__':
    make().save(HERE/'elite4.png', compress_level=9)
