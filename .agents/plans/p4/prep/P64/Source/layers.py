"""Mirror Hall: original 1:1 cells, all coordinates measured from the top left."""
from PIL import Image, ImageDraw, ImageOps

INK = '#171731'
BRONZE = ['#44253b', '#753847', '#a8553e', '#dc8542', '#ffca6c', '#fff2b0']
ICE = ['#202744', '#214c65', '#257993', '#35becb', '#80f5ef', '#e7ffff']
NAMES = ['mark', 'locked', 'dial', 'turned', 'screen', 'cracked', 'broken', 'echo']


def cell():
    im = Image.new('RGBA', (96, 96))
    return im, ImageDraw.Draw(im)


def glint(d, x, y, size, col):
    d.polygon([(x-size,y),(x-1,y-1),(x,y-size-1),(x+1,y-1),
               (x+size,y),(x+1,y+1),(x,y+size+1),(x-1,y+1)],col)


def gem(d, x, y, size, ramp):
    d.polygon([(x-size,y),(x,y-size),(x+size,y),(x,y+size)], INK)
    s = size-1
    d.polygon([(x-s,y),(x,y-s),(x+s,y),(x,y+s)], ramp[2])
    d.polygon([(x-s,y),(x,y-s),(x+s,y)],ramp[4])
    d.line((x-s+1,y,x,y-s+1),ramp[5])


def mark(locked):
    im,d = cell()
    d.ellipse((24,68,71,91),'#193a5b88' if locked else '#f5ffff24')
    d.ellipse((27,70,68,89),outline='#66dae18a' if locked else '#bee1ff90')
    for sx in (-1,1):
        for sy in (-1,1):
            x,y = 48+24*sx, 80+12*sy
            path=[(x-sx*10,y),(x,y),(x,y-sy*6)]
            d.line(path,INK,5)
            d.line(path,ICE[4] if locked else '#ffffff',3)
            if locked:
                d.line((x,y,x+sx*4,y+sy*2),ICE[5])
    if locked:
        d.line((35,68,60,68),ICE[3]); d.line((35,92,60,92),ICE[4])
        gem(d,48,69,5,ICE)
    for x,y in ((42,79),(51,76)):
        d.polygon([(x,y),(x-1,y-3),(x+2,y-4),(x+5,y-3),(x+4,y),(x+2,y+1)],ICE[4] if locked else ICE[5])
        d.rectangle((x,y+3,x+2,y+4),ICE[4] if locked else ICE[5])
    # Not a gameplay direction: the inward cut marks the *target* orientation.
    d.line([(77,75),(82,80),(77,85)],INK,5)
    d.line([(77,75),(82,80),(77,85)],ICE[4] if locked else ICE[5],3)
    return im


def screen(stage):
    im,d = cell()
    a,b = BRONZE,ICE
    d.ellipse((25,74,71,88),'#17152fa0')
    d.polygon([(31,77),(39,70),(56,70),(64,77),(64,82),(31,82)],INK)
    d.polygon([(33,77),(41,71),(54,71),(62,77)],a[2])
    d.line((33,78,62,78),a[4],2)
    d.line((33,81,62,81),a[1])
    for x in [36,59]:
        gem(d,x,74,5,a)
    if stage<2:
        # Chased metal crest, fluted side jambs and a tapered plane of silver.
        d.polygon([(30,15),(41,17),(48,8),(55,17),(65,14),(61,26),(61,69),
                   (56,76),(39,76),(34,69),(34,25)],INK)
        d.polygon([(32,18),(42,20),(48,12),(54,20),(63,17),(60,23),(36,23)],a[3])
        d.line([(34,19),(41,21),(55,21),(61,19)],a[5])
        d.polygon([(38,26),(48,20),(57,26),(57,65),(48,72),(38,66)],'#173850eb')
        d.polygon([(40,28),(48,23),(55,27),(55,64),(48,69),(40,65)],'#2da4b598')
        for y in [28,37,56]:
            d.line((40,y+8,55,y-2), '#a2f6ef99', 2 if y==37 else 4)
        for x in (36,59):
            d.line((x,26,x,69),a[3],2)
            d.line((x,26,x,47),a[5]); d.line((x,59,x,67),a[4])
            for y in (26,65): gem(d,x,y,4,a)
        for y in (17,73): gem(d,48,y,6,b)
        d.ellipse((40,37,55,52),b[0],b[4],1)
        d.ellipse((42,39,53,50),b[2])
        d.ellipse((47,39,53,47),b[0])
        d.arc((42,39,53,50),70,235,b[5],2)
        if stage==1:
            for pts in [[(48,43),(45,36),(47,32),(39,26)],[(48,43),(52,40),(53,33),(59,29)],
                        [(48,43),(42,47),(45,51),(37,60)],[(48,43),(52,50),(50,56),(55,66)],
                        [(52,50),(58,52)],[(47,32),(50,26)]]:
                d.line(pts,INK,3); d.line(pts,b[5])
            glint(d,48,43,7,b[5]); glint(d,26,37,3,b[4]); glint(d,68,49,3,b[4])
    else:
        # Open space on the ray; no intact outline around the loose glass.
        for pts in [[(30,72),(35,55),(42,69)],[(51,72),(60,61),(59,72)],
                    [(20,37),(29,41),(26,54)],[(32,19),(41,24),(40,32)],
                    [(57,20),(62,12),(66,17)],[(66,38),(79,30),(76,43)],
                    [(63,53),(72,49),(68,60)],[(12,71),(26,74),(18,78)],
                    [(62,79),(79,72),(70,81)],[(38,85),(48,83),(51,87)]]:
            d.polygon(pts,b[2],INK); d.line(pts[:2],b[5],2); d.line(pts[1:],b[3])
        for x,y in [(48,15),(16,56),(74,64),(58,34),(32,47),(88,49)]:
            glint(d,x,y,3,b[4])
    return im


def dial(turned):
    im,d = cell()
    a = BRONZE
    d.ellipse((13,73,71,91),'#170f2780')
    d.ellipse((23,69,73,90),'#c6582635',INK,4)
    d.ellipse((24,70,72,89),outline=a[4] if turned else a[3],width=2)
    d.arc((27,73,69,86),20,140,a[5] if turned else a[2])
    for x,y in ((48,69),(48,89),(73,80)):
        gem(d,x,y,4,a)
    # Offset the hinge to the outside of the pad, clear even with a pawn on it.
    d.polygon([(9,83),(9,79),(16,75),(18,47),(25,48),(27,74),(34,79),(34,83),(24,85),(15,85)], INK)
    d.polygon([(11,81),(20,73),(20,53),(24,53),(24,74),(31,81)], a[2])
    d.line([(11,81),(20,74),(20,54)],a[4],2)
    d.line((11,82,31,82),a[3]); d.line((14,80,26,80),a[4]); gem(d,21,76,4,ICE)
    def at(u,v):
        return (21+u+(v//3 if turned else -v//4),48+v)
    def kite(w,h,c):
        d.polygon([at(-w,0),at(-w+3,-h+6),at(0,-h),at(w-3,-h+6),at(w,0),
                   at(w-3,h-5),at(0,h),at(-w+3,h-5)],c)
    for w,h,c in [(13,24,INK),(11,22,a[3]),(10,20,a[5]),(9,19,a[1]),(8,17,ICE[3] if turned else ICE[1])]:
        kite(w,h,c)
    d.polygon([at(-6,4),at(-5,-9),at(0,-15),at(5,-10)],ICE[5] if turned else ICE[3])
    d.line([at(-5,8),at(6,-6)], ICE[5] if turned else ICE[4],2)
    gem(d,*at(0,-20),5,a)
    gem(d,*at(0,18),5,a)
    d.line([(10,22),(15,17),(23,15),(29,16),(33,19)],INK,4)
    d.line([(10,22),(15,17),(23,15),(29,16),(33,19)],a[5] if turned else a[3],2)
    d.polygon([(34,13),(37,23),(27,22)],a[5] if turned else a[4])
    if turned:
        glint(d,9,34,5,ICE[5]); glint(d,34,56,4,a[5]); glint(d,31,30,3,a[4])
    return im


def echo():
    im,d = cell()
    line = '#b3fffae3'
    shade = '#225777ab'
    rim = '#4ae0e4bb'
    d.polygon([(25,65),(33,51),(20,57),(32,47),(39,41),(53,40),(62,44),
               (72,40),(65,52),(57,53),(63,73),(53,69),(48,76),(43,68),
               (36,73),(38,61)], shade,rim)
    d.polygon([(35,35),(36,26),(42,20),(53,19),(60,24),(62,28),(59,30),
               (60,36),(55,43),(43,43)],shade,rim)
    d.polygon([(41,25),(47,21),(55,22),(60,26),(52,25)],line)
    d.polygon([(42,29),(56,27),(58,33),(53,40),(47,40)],'#6ae3e099')
    d.line([(43,43),(54,51),(57,64)],line,2)
    d.line([(52,45),(47,55),(45,63)],rim,2)
    d.line([(55,43),(62,46),(71,41)],line)
    for x,y,w in [(30,31,10),(23,36,8),(20,48,15),(52,56,15),(33,59,11),(37,69,15),(49,73,12)]:
        d.line((x,y,x+w,y),line)
        d.line((x+4,y+1,x+w+3,y+1),'#00000000')
    glint(d,30,23,3,line)
    return im


def sheet():
    cells = (mark(False), mark(True), dial(False), dial(True), screen(0), screen(1), screen(2), echo())
    atlas = Image.new('RGBA', (768,192))
    for i,frame in enumerate(cells):
        atlas.paste(frame, (i*96,0))
        atlas.paste(ImageOps.mirror(frame),(i*96,96))
    return atlas
