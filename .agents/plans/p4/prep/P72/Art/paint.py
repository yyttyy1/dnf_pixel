"""Draw three original keepsakes at native resolution. Inputs: no external images."""
from pathlib import Path
from random import Random
import json
from PIL import Image, ImageDraw

ART = Path(__file__).resolve().parent
INK, NIGHT, WATER = '#17162e', '#20213a', '#263359'
GOLD, CREAM, WHITE = '#eda860', '#ffdf96', '#fffbd1'
TEAL, JADE = '#369395', '#94e3d4'


def stamp(im, x, y, palette, rows):
    brush = ImageDraw.Draw(im)
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != '.':
                brush.point((x+i, y+j), fill=palette[c])


def tile(w, h):
    im = Image.new('RGBA', (w,h))
    return im, ImageDraw.Draw(im)


def beacon():
    im, d = tile(48,64)
    # River side of the hook. Mooring post stays on the grassy bank.
    d.ellipse((31,43,46,48), fill='#351a397e')
    d.polygon([(20,27),(38,10),(39,15),(23,29)], fill=INK)
    d.line([(24,25),(36,13)], '#c07851', 2)
    d.line([(25,26),(36,15)], '#844149', 2)
    d.rectangle((34,5,41,45), fill='#7e3f38', outline=INK)
    d.rectangle((35,6,36,43), fill='#b55f3c')
    d.line((35,10,35,39), '#e29852')
    d.line((39,15,39,43), '#512c32')
    for y in (14,36,39):
        d.rectangle((33,y,42,y+3), fill='#6c4843', outline=INK)
        d.rectangle((34,y+1,36,y+1), fill=GOLD)
    for x,y,w,h in ((13,9,29,5),(33,4,10,4),(35,2,6,2)):
        d.rectangle((x,y,x+w-1,y+h-1), fill='#814139', outline=INK)
        d.line((x+1,y+1,x+w-2,y+1), GOLD)
    d.rectangle((16,8,19,14), fill='#af633b', outline=INK)
    d.line((17,9,17,12), CREAM)
    d.line((17,14,17,19), INK, 2)
    d.line((30,10,30,13), INK, 2)
    d.line((33,9,33,13), '#e27445', 2)
    # Crossbars, brass crown, turquoise enamel rim and clear amber glazing.
    stamp(im, 7, 16, dict(k=INK,b='#73403b',g=GOLD,h=CREAM,w=WHITE,t=TEAL,
                           j=JADE,u='#24506a',o='#ec6a26',a='#ffae2f',r='#b84023'), [
        '.........kkk.........',
        '........kghbk........',
        '........kbbbk........',
        '.......kkgggkk.......',
        '......ktjjtttuk......',
        '....kkjjtttttuukk....',
        '..kkjjtttttuuuuuukk..',
        '.kttttuuuuuuuuuuuuuk.',
        'kghhhhhgggggggggbbbbk',
        'kkkkkkkkkkkkkkkkkkkkk',
        '..kgbbooaaaaaoobbbk..',
        '..kboraahhhhhaaroobk.',
        '..kboraahwwwhhaorobk.',
        '..kbahaahwwwhhaohobk.',
        '..kbahahwwwwwhhahobk.',
        '..kbahahwwwwwhhahobk.',
        '..kbahaahwwwhhaohobk.',
        '..kboraahhhhhharoobk.',
        '...kbboaaaaaaaoobbk..',
        '...kkggggggggggbbkk..',
        '....kuuttjjtttuuk....',
        '.....kkbbbbbbbkk.....',
        '.......kkgggkk.......',
        '.........kbk.........',
        '.........kkk.........'])
    for x,y,w,c in [(7,46,19,'#ffc569ab'), (13,46,8,WHITE), (11,49,12,CREAM),
                    (6,52,9,GOLD), (18,52,8,CREAM), (11,55,9,'#ffdc75b0'),
                    (16,58,6,'#ffe6aba0')]:
        d.line((x,y,x+w-1,y), c)
    return im


def badge():
    im, d = tile(72,24)
    d.polygon([(3,12),(13,2),(58,2),(68,12),(58,21),(13,21)], fill=INK)
    for a,b,c in [(3,20,'#ae6356'),(4,19,CREAM),(5,18,'#644461'),(6,17,'#27213e')]:
        d.rectangle((13,a,58,b),fill=c)
    d.rectangle((18,7,53,16),fill=NIGHT)
    for flip, ramp in [(False, ['#2b4266','#367ca0','#61ccca','#d5ffed']),
                       (True, ['#4e3766','#7558a0','#bb9ce3','#ffdfed'])]:
        def facet(p, c):
            d.polygon([(71-x if flip else x,y) for x,y in p],fill=c)
        facet([(0,5),(15,9),(22,4),(18,12),(23,18),(10,17),(4,20),(4,16),(0,16),(4,11)],INK)
        facet([(1,6),(10,9),(7,12)],ramp[2])
        facet([(1,16),(7,11),(11,14)],ramp[1])
        facet([(13,14),(21,5),(17,12)],ramp[2])
        facet([(14,13),(21,17),(16,17)],ramp[1])
        facet([(5,12),(12,0),(19,12),(12,23)],INK)
        facet([(6,12),(12,2),(18,12),(12,21)],GOLD)
        facet([(7,12),(12,4),(17,12),(12,19)],ramp[0])
        facet([(8,12),(12,5),(12,12)],ramp[3])
        facet([(12,5),(16,12),(12,12)],ramp[1])
        facet([(8,12),(12,12),(12,17)],ramp[1])
        facet([(12,12),(16,12),(12,17)],ramp[2])
        facet([(10,12),(12,9),(14,12),(12,14)],WHITE)
    return im


def mist():
    im,d = tile(320,88)
    rng = Random(713)
    def ridge(points,c): d.polygon(points+[(319,51),(0,51)],fill=c)
    def bar(x,y,w,c): d.line((x,y,x+w-1,y),fill=c)
    def wave(x1,x2,y1,y2,count,colors,wmax):
        for _ in range(count):
            bar(rng.randrange(x1,x2),rng.randrange(y1,y2),rng.randrange(3,wmax),rng.choice(colors))
    for y,c in [(0,'#292948'),(9,'#34375d'),(20,'#494a74'),(31,'#69618a'),(39,'#b48a9a')]:
        d.rectangle((0,y,319,51),fill=c)
    for x,y,w,c in [(48,19,28,'#525079'),(63,18,19,'#525079'),(142,10,43,'#424665'),
                    (122,24,33,'#58547d'),(135,23,9,'#58547d'),(23,31,46,'#817697')]: bar(x,y,w,c)
    for x,y in [(53,8),(39,15),(134,17),(165,6),(245,12),(271,19),(286,8)]:
        d.line((x-1,y,x+1,y),'#888caf'); d.line((x,y-1,x,y+1),CREAM)
    for r,c in [(20,'#806b8c'),(18,'#c5908d'),(16,CREAM),(14,'#fff2c8')]:
        d.ellipse((99-r,28-r,99+r,28+r),fill=c)
    ridge([(0,22),(44,22),(68,37),(79,34),(99,45),(141,31),(154,37),(186,25),(210,34),(254,21),(319,25)], '#756f91')
    ridge([(0,19),(37,34),(55,31),(80,44),(89,43),(99,48),(132,40),(155,41),(173,34),(197,39),(286,27),(319,19)], '#515779')
    for x,y,w,c in [(65,32,37,'#e2b3a0'),(45,33,39,'#a88292'),(113,37,57,'#b693a0'),
                    (106,38,48,'#d4a1a2'),(82,40,37,'#ebb69a'),(9,41,58,'#8e809b'),(65,45,77,'#8e809b')]: bar(x,y,w,c)
    for x,y in [(120,21),(130,19),(135,24)]:
        d.line([(x-4,y-1),(x-2,y-1),(x,y+1),(x+2,y-1),(x+4,y-2)],NIGHT)
    ridge([(0,34),(25,37),(46,41),(56,46),(80,49),(111,50),(141,47),(177,47),(249,42),(319,29)], WATER)
    for y,c in [(51,'#ab91a1'),(53,'#717198'),(56,'#535b86'),(61,'#43587a'),(69,'#314065'),(77,WATER)]:
        d.rectangle((0,y,319,87),fill=c)
    wave(0,316,53,83,168,[WATER,'#4a6a86','#6b8da1'],14)
    for y in range(51,81):
        spread = 4 + (y-48)//2
        if y%4 != 0:
            x = rng.randint(97-spread,104)
            bar(x,y,rng.randint(4,spread+10), rng.choice([CREAM,'#f5b085','#ffa777'] if y<68 else ['#b88a8a','#e6ac8a']))
    wave(74,123,51,67,14,['#d69a89','#ffd59a'],11)
    # Sea fog breaks apart between the near, darker banks and the lit sail.
    for x,y,w,c in [(5,49,57,'#8093a7'),(14,47,24,'#8093a7'),(116,53,73,'#d9b1ad'),
                    (138,52,34,'#d9b1ad'),(203,49,74,'#899ab3'),(248,48,47,'#899ab3'),(254,51,65,'#cbb1b1')]: bar(x,y,w,c)
    for x,y in [(30,24),(46,35),(58,40),(282,29),(294,21),(309,16),(268,34)]:
        for j in range(3):
            w = 4+2*j; top = y+j*5
            d.polygon([(x,top),(x-w,top+8),(x+w,top+8)],fill=NIGHT)
        d.rectangle((x-1,y+14,x+1,y+24),fill=NIGHT)
    d.polygon([(0,22),(22,32),(38,47),(49,49),(59,54),(69,55),(74,59),(26,59),(0,66)],fill=NIGHT)
    d.polygon([(253,53),(268,47),(278,48),(297,38),(319,31),(319,57)],fill=NIGHT)
    # A scarlet streamer and a broad, wind-bent lugsail. Its three battens
    # slightly change angle with the curve, and a smaller triangular jib fills aft.
    d.line([(130,60),(186,15),(252,60)],NIGHT,1)
    d.line((189,8,184,64),INK,3); d.line((188,8,183,61),GOLD)
    d.polygon([(188,11),(179,8),(163,10),(152,7),(159,13),(151,14),(164,16),(180,13),(188,15)],'#b03844')
    d.line([(154,8),(163,11),(181,9),(188,11)],'#ff8e61')
    d.polygon([(179,24),(176,53),(143,53),(155,46)],fill='#b16552',outline=INK)
    d.polygon([(177,27),(168,48),(147,51)],fill=CREAM)
    d.polygon([(176,31),(174,50),(158,51),(168,48)],fill=GOLD)
    d.polygon([(191,15),(215,20),(229,31),(237,44),(240,54),(188,52)],fill='#f8c07c',outline=INK)
    for i,(top,base,end) in enumerate([(16,26,223),(27,38,232),(39,51,238)]):
        x = 192-i
        d.polygon([(x,top),(end-10,top+5),(end,base+2),(x,base)],fill='#fff1c2')
        d.polygon([(end-14,top+4),(end-8,top+5),(end,base+2),(end-12,base+1)],fill='#d67856')
        d.polygon([(x,base-2),(end-11,base),(end,base+2),(x,base)],fill=GOLD)
        d.line([(x-3,base),(end+1,base+3)],'#743c46')
    d.line((189,15,217,20),INK,2)
    d.line((189,50,238,53),'#177b86',4); d.line((189,48,237,51),JADE)
    for x,y in [(141,57),(246,54)]:
        d.line((x,y-9,x,y+5),INK,2); d.rectangle((x-5,y-8,x-1,y-3),fill='#ff762a'); d.rectangle((x-4,y-7,x-2,y-4),fill=WHITE)
        bar(x-6,y-9,8,INK); bar(x-5,y-2,6,INK)
        for j in range(3): bar(x-5+j*2,67+4*j,6-j,'#eb9569')
    d.polygon([(124,54),(148,59),(217,58),(258,52),(245,63),(230,68),(148,68),(134,64)], fill=INK)
    d.line([(125,54),(148,59),(218,58),(257,52)], GOLD,2)
    d.line([(135,59),(148,62),(218,62),(247,57)], '#a74f45',2)
    d.line([(146,65),(232,65),(240,63)],'#4c3450')
    wave(131,238,68,75,35,[INK,NIGHT,'#6c5867'],12)
    for x,y,w in [(118,64,16),(126,66,31),(156,69,29),(224,68,31),(244,66,30),(255,62,8)]: bar(x,y,w,JADE)
    # Near banks and reeds frame the reflection, leaving the silhouette unobstructed.
    d.polygon([(0,58),(26,66),(34,76),(68,80),(94,87),(0,87)],INK)
    d.polygon([(225,87),(257,79),(282,76),(297,60),(319,56),(319,87)],INK)
    for x,y,s in [(7,43,1),(15,55,1),(28,57,1),(38,63,1),(46,68,1),(61,72,1),(258,71,-1),(273,66,-1),(293,51,-1),(304,48,-1),(314,56,-1)]:
        d.polygon([(x,y),(x+6*s,y+6),(x+8*s,84),(x+4*s,83),(x+3*s,y+7)],fill=INK)
        d.line((x,y,x+5*s,y+6),'#996473')
    for x,y in [(21,54),(45,64),(286,56),(297,46)]:
        d.line((x,y,x+3,80), INK,2);d.line((x,y-4,x+1,y+4),'#b0715c',3)
    for x,y,s,t in [(2,2,1,1),(317,2,-1,1),(2,85,1,-1),(317,85,-1,-1)]:
        d.line([(x+36*s,y),(x,y),(x,y+14*t)],GOLD)
        d.line([(x+14*s,y),(x,y+10*t)],CREAM)
        d.line([(x+3*s,y+4*t),(x+6*s,y+4*t)],GOLD,2)
    for x in (0,319):
        for y in (0,87):
            d.rectangle((min(x,317),min(y,85),max(x,2),max(y,2)),fill='#00000000')
    return im


def build():
    out = Image.new('RGBA',(320,160))
    index = dict(size=list(out.size),origin='upper-left',filter='Point',frames={})
    for name,x,y,part in [('MistSail',0,0,mist()),('FerryLamp',0,92,beacon()),('MirrorBadge',56,92,badge())]:
        index['frames'][name]=[x,y,*part.size]
        out.alpha_composite(part,(x,y))
    index['world']={'FerryLamp':[144,584]}
    return out,index


if __name__ == '__main__':
    image, index = build()
    image.save(ART/'keepsakes.png')
    (ART/'atlas.json').write_text(json.dumps(index,indent=2)+'\n',encoding='utf-8',newline='\n')
