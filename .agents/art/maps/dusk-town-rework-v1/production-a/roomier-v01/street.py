"""Own native masks for a florist's handcart, tubs and bankside reeds."""
from PIL import Image
from paint import g, stamp, ramp, IRON, WOOD

DAMASK = ramp('402538 682337 933044 bc3945 d84b42 f46542 f98a53 ffa867 ffc481 ffdf94')
LINEN = ramp('432b35 874632 b87245 d79050 e4aa65 f0c77b f4d98e f7e5a6 fff2c6 fff6d9')
GREEN = ramp('192c32 1d4738 266352 388567 47a47a 67bf82 8ccc81 a4d77f cce789 e9ed9e')
LEAVES = [ramp(line) for line in g.FOREST]
PETALS = [ramp(line) for line in g.PETALS]


def cart():
    art = Image.new('RGBA',(58,46))
    # Umbrella post, handle, two feet, and a scalloped canvas with stitched folds.
    for x,y in ((10,7),(40,6)):
        stamp(art,x,y,('07820 06720 04510 05620 06630 05520 04410 04510 '*3),WOOD)
    stamp(art,15,33,'''
        06620...............06770
        05410...............05620
        04510...............05520
        04410...............04510
        05410...............05510
        04310...............04310
        02110...............03210
        00000...............00000''',WOOD)
    stamp(art,41,27,'''
        ...........00000.
        ........000897760
        .....000765432210
        ...0077642100000.
        00077422000......
        07632100.........
        032110...........
        00000............''',WOOD)
    stamp(art,7,0,'''
        ....0000000000000000000000000000000000...
        ...087889877777777887777777777788888760..
        ..07443334333223333343333323333333332310.
        .000000000000000000000000000000000000000.''',WOOD)
    for i in range(6):
        cloth = (DAMASK, LINEN, GREEN, LINEN, DAMASK, LINEN)[i]
        stamp(art,4+7*i,3,'''
            ......577773
            .....6787663
            ....6787763.
            ....5777653.
            ...5787653..
            ..6777763...
            .6888763....
            6776653.....
            8988765.....
            6644432.....
            5444332.....
            2333221.....
            .12210......
            ..000.......''',cloth)
    stamp(art,3,2,'.......00 ......06 .....06 ....06 ...06 ..06 .06 06 0 0 0 0 0 .0',WOOD)
    for y,edge in enumerate((46,46,46,46,46,46,46,45,45,45,45,45,45,45,44),2):
        art.paste((0,0,0,0),(edge,y,58,y+1))
        art.putpixel((edge,y),WOOD[0])
    for x,y,k in ((8,22,1),(20,21,0),(31,22,2)):
        stamp(art,x,y,g.LEAF_FANS[k],LEAVES[k])
    for x,y,b,h in ((9,19,2,1),(15,18,4,0),(24,20,1,2),(32,19,0,1),
                    (40,20,2,0),(8,24,2,2),(19,23,3,1),(29,24,2,0),(36,23,2,2)):
        stamp(art,x,y,g.FLOWERS[b],PETALS[h])
    stamp(art,5,29,'''
        .0000000000000000000000000000000000000000.
        089988888788887777888888888877778888888770
        076665666566565556666665565666666556556640
        034433333433443333333334333334333433334320
        022111111111111111111111111111111111111110
        .0766555666665655566656556555656655556540.
        .0544444434444544433444444434444434444320.
        .0122111111111111111122111111111111111110.
        ..00000000000000000000000000000000000000..''',WOOD)
    for x in [9,39]:
        stamp(art,x,29,'5664 3342 3532 3232 3132 3232 3532 2121 1111',IRON)
    stamp(art,17,30,'''
        .....000000.....
        ...0089988700...
        ..087663456670..
        .08640043000460.
        .07603043030040.
        0864032423023540
        0764035541032450
        0755558985444340
        0752216733222240
        0640033323000340
        0540320430300310
        .05330043000310.
        .04654434444210.
        ..033455553320..
        ...0011221100...
        .....000000.....''',WOOD)
    stamp(art,23,36,'.64. 6542 4321 .11.',IRON)
    return art


def reeds():
    pic = Image.new('RGBA',(16,20))
    stamp(pic,0,2,'''
        ......8.........
        ......7.........
        ..7...6....7....
        ..75..65...6....
        ...6..55..65..7.
        ...65.54..55.6..
        .7.54.54.65.65..
        ..655545.54.5...
        7..544454445...7
        66.544434344..65
        .6644344334.66..
        ..65433433365...
        ...653233255...7
        ...34432324..76.
        ..2223233225432.
        .2322112112211..
        .1111...111.....''',LEAVES[0])
    stamp(pic,8,0,'.77 .65 .54 .44 .33 .33 .2. .2. .2.',WOOD)
    return pic


def tub(style):
    pic = Image.new('RGBA',(21,21))
    stamp(pic,2,9,'''
        ..0000000000000..
        .088876667778760.
        08965432223334650
        07788887778888760
        06565554454454320
        .034323322321210.
        .066557666554430.
        .065445555443320.
        .054344344343220.
        ..0443222221210..
        ..0122111111110..
        ...00000000000...''',WOOD)
    stamp(pic,1,4,g.LEAF_FANS[style],LEAVES[style])
    for i,(x,y) in enumerate([(2,3),(10,0),(13,6),(5,7)]):
        stamp(pic,x,y,g.FLOWERS[(i+style)%5],PETALS[(style+i//3)%3])
    return pic


def plaza_border():
    # A wider course around the original bellflower. Each row is the outer stone's
    # half-width measured in art px. Narrow brass joins catch the light at diagonals.
    face = [109,109,109,109,109,109,108,108,108,107,107,107,106,106,105,105,
            104,104,103,102,101,100,99,98,97,96,95,94,92,91,89,88,86,85,83,
            81,79,77,75,72,70,67,64,61,58,54,50,46,41,35,29,22,13]
    rim = [105,105,105,105,105,105,104,104,104,103,103,103,102,102,101,100,
           100,99,98,97,96,95,94,93,92,91,90,88,87,85,84,82,80,78,76,74,
           72,70,68,65,62,59,56,52,48,44,39,34,28,21,12]
    ivory = ramp('ac8c5f b99c6b c3a572 cfaf79 debf86 e6ca91 ecd19b f3dca6 f9e4af fbeaba')
    bronze = ramp('967344 ad8855 bb945e c59e63 d5af71 dbbf7e e3cd90 efd198 eed9a3 fce3ac')
    art = Image.new('RGBA',(224,112))
    joins = [[0,11,24,40,56,74,97,128,172,244,370,710],
             [6,16,26,38,51,68,89,116,150,198,259,354,542,1090]]
    def seam(x,y):
        u,v = abs(x),abs(y)
        if v >= len(face) or u > face[v]:
            return None
        band = int(v >= len(rim) or u > rim[v])
        key = sum(u*50 > v*pos for pos in joins[band])
        if x <= 0:
            key = -key
        if y < 0:
            key = 100-key
        return band,key
    course = {(x,y): seam(x,y) for x in range(-110,111) for y in range(-54,55)}
    for (x,y),cell in course.items():
        if not cell:
            if course.get((x-1,y-2)):
                art.putpixel((x+111,y+55),ivory[2])
            continue
        band,key = cell
        palette = bronze if band else ivory
        value = [6,6,5,6,7,6,5,6,5][(key+y//81)%9] - band
        if course.get((x-1,y))!=cell or course.get((x,y-1))!=cell:
            value = 1
        elif course.get((x-2,y))!=cell or course.get((x,y-2))!=cell:
            value = min(9,value+2)
        elif course.get((x+1,y))!=cell or course.get((x,y+1))!=cell:
            value -= 1
        art.putpixel((x+111,y+55),palette[value])
    for x,y in ((111,8),(111,102),(15,55),(207,55)):
        stamp(art,x-6,y-3,'''
            .....000.....
            ...0077600...
            .00779965500.
            0366988854430
            .00457754400.
            ...0044300...
            .....000.....''',bronze)
    return art
