"""Dusk Town, ring street. Native hand-authored pixel masks and placements.
All light/glow variants are deliberately left to the state artist.
"""
from pathlib import Path
from PIL import Image
import json
import grove as g

ROOT = Path(__file__).resolve().parent
S = (640,360)
LIGHTS = [(82,112),(177,117),(200,154),(458,144),(478,206),(606,124)]
LAYERS = ['06_ground_shadow','10_props_back','11_props_main','12_foliage',
          '13_lamps_and_lights','14_foreground_canopy']

def ramp(names):
    return [tuple(bytes.fromhex(c))+(255,) for c in names.split()]

WOOD = ramp('3b2530 542b2c 77372b 99462d ad5a32 cb743e de9052 eca95c f5c46c ffe49a')
IRON = ramp('24263f 353351 504466 686080 6b85a0 84a8bf afcee6')
SILK = ramp('411e31 702135 982431 b13632 ca4135 db5939 f57f42')
FOOT = [(39,28,54,n) for n in (31,56,86,120)]

def stamp(pic,x,y,rows,pal):
    px=pic.load()
    for j,row in enumerate(rows.split()):
        if 0<=y+j<pic.height:
            for i,v in enumerate(row):
                if v!='.' and 0<=x+i<pic.width:
                    px[x+i,y+j]=pal[int(v)]

def clear(size=S):
    return Image.new('RGBA',size)

def lantern():
    # Center (7,12): slate finial, pleated silk, bronze collar, lacquer, plinth.
    p=clear((15,34))
    stamp(p,5,0,'..0.. .0830 .0520 025310',WOOD)
    stamp(p,0,3,'''
    .....00000.....
    ....0645320....
    ...065442210...
    .0055433322100.
    065554443333210
    .0000000000000.
    ''',IRON)
    stamp(p,2,8,'''
    ..0111110..
    .034332210.
    03555442310
    04564542320
    04553442320
    03453432320
    02443332210
    .023322210.
    ..0111110..
    ''',SILK)
    stamp(p,3,17,'''
    .0785650.
    ..03210..
    ..06840..
    ..02210..
    ..05110..
    ..05110..
    ..05210..
    ..05210..
    ..05210..
    ..05210..
    .0785540.
    .0322210.
    ''',WOOD)
    stamp(p,0,29,'''
    ....0654430....
    ...052222210...
    ..06555443210..
    ..04232221110..
    ...000000000...
    ''',IRON)
    return p

def put(pack,idx,label,img,x=0,y=0):
    pack.append((idx,label,img,x,y))

def street(pack):
    post=lantern()
    shade=clear((21,6))
    stamp(shade,0,0,'''
    .....000000000.......
    ..011111111111110....
    .122333333333222110..
    012223333333322211110
    .011112222211111100..
    ....00000000000......
    ''',FOOT)
    for x,y in LIGHTS:
        put(pack,4,'bell-lamp',post,x-7,y-12)
        put(pack,0,'lamp-shadow',shade,x-8,y+18)

def riverside(pack):
    bench=clear((26,17))
    stamp(bench,0,0,'''
    ...00................00...
    ..0880000000000000000880..
    ..0988877788888888877880..
    ..0677666665666766665660..
    ..0365533544445554444350..
    ..0111111111111111111110..
    ..0520..............0520..
    ..0788887778788887778760..
    .065666556665555666655540.
    .043333333332333443323320.
    08777778887777777877776640
    07666555666556666655655530
    03444443444333333343333310
    .011111111111111111111110.
    ..05310.............05210.
    ..04210.............04210.
    ...000...............000..
    ''',WOOD)
    stamp(bench,1,6,'..32.... ........ 655310.. 233210.. ...32... ...31...',IRON)
    stamp(bench,19,6,'..32... ....... .655310 .233210 ....32. ....31.',IRON)
    shade=clear((31,7))
    stamp(shade,0,0,'''
    ....0000000000000000000000.....
    ..011111111111111111111111110..
    .01222222222222222222222222210.
    0123333333332222222333333322210
    0123333322222222222223333332210
    .01122221111111111111222221110.
    ...0000000000000000000000000...
    ''',FOOT)
    put(pack,2,'river-seat',bench,0,205)
    put(pack,0,'seat-shadow',shade,0,217)

    # Split oak, two end-grain patterns and braided cord along the lowered rail.
    pier=clear((28,23))
    stamp(pier,0,9,'''
    ....788888888887778888....
    ....665556666665556666....
    ....435544333444445544....
    ....111111111111111111....
    ....023333333333333332....
    ....034333322233333342....
    ....011111111111111110....
    ''',WOOD)
    stamp(pier,0,3,'''
    ...00000...
    .088988770.
    08655555670
    07577667660
    07576656640
    06876556730
    03788887620
    05433323210
    06542343210
    04878776730
    03665545520
    05432343210
    04532443210
    05542433310
    04232532310
    04232432210
    .023113210.
    ...00000...
    ''',WOOD)
    stamp(pier,15,0,'''
    ....00000....
    ..087988770..
    .08655556670.
    0857788775660
    0757655565650
    0657767565750
    0765555556730
    0577888886420
    0433334323320
    0653442335210
    0654233433210
    0387877777540
    0576676565420
    0534332223220
    0424633423210
    0553633353210
    0423523242210
    0432432232210
    0442553243310
    .034411223110
    .01123221110.
    ....00000....
    ''',WOOD)
    put(pack,1,'split-oak-rail',pier,0,271)
    put(pack,0,'seat-shadow',shade,0,289)

def puff(sheet,x,y,k,flip,light,colors):
    rows=g.LEAVES[k].split()
    px=sheet.load()
    for j,row in enumerate(rows):
        for i,v in enumerate(row[::-1] if flip else row):
            if v=='.' or not(0<=x+i<sheet.width and 0<=y+j<sheet.height):continue
            side=1 if i<len(row)*.23 else -1 if i>=len(row)*.80 else 0
            index=max(1,min(9,int(v)+light+side)) if v!='0' else 0
            if v=='0' and px[x+i,y+j][3]:index=max(1,min(5,2+light+int(j<4)))
            px[x+i,y+j]=colors[index]

def grove(pack):
    def woodland(label,layer,layout,saplings=()):
        crown=clear()
        for i,(x,y,key,tint) in enumerate(layout):
            colors=ramp(g.FOREST[tint])
            stamp(crown,x+11,y+21,g.BARK,WOOD)
            for u,v,k,flip,sun in g.TREES[key]:
                puff(crown,x+u,y+v,k,flip,sun-1 if i%7==3 else sun,colors)
        for x,y,k,tint,flip in saplings:
            puff(crown,x,y,k,flip,0,ramp(g.FOREST[tint]))
        put(pack,layer,label,crown)
    woodland('north-grove',3,[
        (58,-23,0,1),(83,-22,1,0),(108,-19,2,1),(131,-19,1,1),
        (160,-15,0,0),(190,-20,1,1),(224,-15,2,0),(255,-23,0,2),
        (284,-13,2,1),(315,-20,0,0),(337,-22,1,1),(361,-14,2,2),
        (398,-18,0,0),(429,-21,2,1),(459,-23,1,0),(483,-16,0,1),
        (509,-20,1,2),(543,-15,0,0),(574,-19,1,2),(604,-15,2,1),
        (64,-6,0,2),(96,-10,1,0),(123,-8,2,1),(151,-5,0,2),
        (177,-12,2,0),(205,-9,1,1),(234,-11,0,0),(260,-6,2,2),
        (294,-10,1,0),(325,-5,0,1),(354,-9,1,0),(383,-6,2,2),
        (409,-10,0,1),(432,-12,2,0),(463,-9,1,2),(493,-7,0,1),
        (522,-11,2,0),(549,-9,1,1),(582,-6,0,0),(607,-3,1,1)],
        [(58,12,1,1,0),(73,20,3,0,0),(100,16,2,2,1),(114,13,1,0,0),
         (133,21,3,1,1),(155,17,2,0,0),(175,14,1,1,0),(189,15,2,2,1),
         (211,16,3,1,1),(230,17,3,0,0),(250,14,1,1,0),(268,16,2,0,0),
         (287,15,0,2,0),(304,15,2,0,0),(324,17,1,0,0),(339,16,2,1,0),
         (356,15,1,2,1),(372,17,2,0,0),(385,18,2,1,0),(402,16,1,0,0),
         (418,17,3,0,0),(439,17,2,2,0),(462,13,3,1,0),(472,12,2,0,1),
         (489,18,1,1,0),(519,12,0,2,1),(537,18,1,0,1),(559,15,2,1,0),
         (571,18,3,0,1),(590,15,1,0,0),(607,17,2,2,0)])
    woodland('western-bank',3,[
        (-20,-7,0,1),(-29,21,2,0),(-25,46,1,0),(-30,68,2,1),
        (-34,101,1,2),(-27,121,0,1),(-29,149,2,0),(-24,164,0,0),
        (-28,301,1,2),(-24,318,2,1),(-20,343,1,0)],
        [(-6,9,1,0,1),(-4,81,3,2,1),(-5,141,3,1,1),
         (-7,189,1,0,0),(7,193,3,1,1),(-8,297,1,0,1)])
    woodland('east-canopy',5,[
        (616,3,1,2),(620,26,0,1),(624,67,2,0),(618,89,0,1),
        (627,115,1,2),(617,144,2,0),(624,171,0,2),(614,194,1,1),
        (623,224,2,0),(620,252,0,2),(614,274,1,1),(616,298,2,0)],
        [(619,29,3,1,1),(625,53,2,0,0),(618,112,2,2,1),(620,134,1,0,0),
         (619,168,1,0,1),(623,220,3,1,0),(619,260,2,2,0),(621,289,2,1,1)])
    woodland('southwest-canopy',5,[
        (48,331,1,1),(75,327,0,2),(103,333,2,1),(127,330,1,0),
        (161,341,2,2),(187,331,1,0),(218,335,2,1),(241,331,0,0),
        (56,350,2,2),(91,345,1,1),(127,354,2,0),(206,353,1,2),
        (234,348,2,0),(254,352,1,1)],
        [(56,327,2,2,0),(83,347,3,1,0),(122,344,1,2,0),(142,350,1,1,1),
         (175,354,1,0,0),(192,348,2,0,1),(236,346,1,0,1),(262,348,1,1,0)])
    woodland('southeast-canopy',5,[
        (363,345,2,0),(392,334,1,1),(420,331,0,2),(450,339,2,0),
        (475,333,2,1),(498,330,1,0),(527,336,2,2),(556,329,1,1),
        (581,327,0,0),(612,320,1,1),(398,347,0,2),(426,353,2,1),
        (463,348,1,2),(507,351,0,0),(541,342,0,1),(576,346,2,0),
        (601,337,1,0),(618,350,2,2)],
        [(362,342,1,0,1),(382,342,3,2,1),(415,351,1,0,0),(448,344,2,0,1),
         (488,347,0,2,1),(535,344,2,2,0),(568,344,2,0,1),(605,336,1,1,0)])

def garden(pack):
    # Explicit placements. Each group is a low fan of leaves, 0–3 blossoms.
    # R, P and G = scarlet, pink, gold; smaller letters are half in leaf.
    fans=[ramp(p) for p in g.FOREST]
    petals=[ramp(p) for p in g.PETALS]
    sizes=[[(2,1,2),(7,-1,0),(12,3,3)],[(2,0,3),(7,1,1)],
           [(4,1,4),(11,-1,2)],[(2,0,0),(9,1,4)],[(5,0,0),(12,0,2)]]
    def border(name,groups):
        patch=clear()
        under=clear()
        for x,y,code in groups:
            for i,style in enumerate(code):
                m=(x*3+y+2*i+i*i)%5
                k=(2*y+x+2*i)%3
                row=g.LEAF_FANS[k]
                if (x+y+i)%2:row=' '.join(r[::-1] for r in row.split())
                a,b=x,y+(-1,1,0,1,-1)[m]
                stamp(under,a,b,g.MOSS[(k+i)%2],fans[(m+k)%3])
                stamp(patch,a,b,row,fans[(m+k)%3])
                if style!='-':
                    hue='RPG'.index(style.upper())
                    for u,v,kind in sizes[m][:1 if style.islower() else None]:
                        stamp(patch,a+u,b+v,g.FLOWERS[kind],petals[hue])
                x+=(12,14,13,12,15)[m]
        under.alpha_composite(patch)
        put(pack,3,name,under)
    border('dojo-garden',[
        (193,27,'-gGG-g'),(187,34,'gGGGgg'),(198,41,'GgGGR'),
        (190,50,'-p-GPg'),(193,58,'pPPPP'),(205,65,'P-pg'),
        (196,70,'-pP--'),(203,75,'-'),(224,77,'-p-'),(212,80,'-')])
    border('forge-garden',[
        (396,27,'-r--rRr-'),(407,34,'RrRRRRRr'),(398,41,'rRRRRRR'),
        (407,48,'RRRR-Rr'),(411,55,'grGGRg'),(420,62,'-GGgG-'),
        (415,69,'-g-Gg-'),(430,76,'--g-'),(470,73,'-')])
    border('west-bank-bloom',[
        (78,165,'--'),(77,171,'-p'),(69,178,'pPP'),(74,185,'PpR'),
        (72,192,'rRR'),(68,200,'-Rr'),(73,206,'pPp'),(83,213,'p-'),(74,210,'-')])
    border('southwest-bloom',[
        (95,281,'-gG-'),(81,289,'ggGGGg-'),(105,295,'GrgR-g'),
        (89,302,'rRRRRRr-'),(112,309,'RrRRRRP'),(123,316,'-pRrPp'),
        (134,323,'pPPP-p'),(160,330,'p-p-'),(207,323,'-')])
    border('southeast-bloom',[
        (412,269,'gG-'),(404,276,'GGGRg'),(424,282,'RgRr'),
        (418,289,'-r--r-'),(424,296,'-rRRP-r'),(428,303,'pPRRRrR'),
        (443,312,'prRPPrr-'),(460,319,'-pPGGg-'),(472,326,'-ggG-'),
        (554,309,'-pR'),(544,315,'-pRr'),(538,322,'--Ppg-')])
    border('waterside-herbs',[(614,183,'p-'),(616,190,'Rp'),(613,198,'-'),
                              (1,199,'g-'),(4,293,'r-'),(0,300,'-')])

def compose():
    pack=[]
    street(pack)
    riverside(pack)
    grove(pack)
    garden(pack)
    contacts=clear()
    for idx,label,img,x,y in pack:
        if idx not in (3,5):continue
        shade=Image.new('RGBA',S,(38,37,44,0))
        shade.putalpha(img.getchannel('A').point(lambda a:56 if a else 0))
        contacts.alpha_composite(shade,(1,2))
    put(pack,0,'leaf-shadow',contacts)
    return sorted(pack,key=lambda p:p[0])

def save():
    (ROOT/'parts').mkdir(exist_ok=True)
    rows=[]
    unique={}
    for idx,label,img,x,y in compose():
        box=img.getbbox()
        assert box and x+box[0]>=0 and y+box[1]>=0 and x+box[2]<=640 and y+box[3]<=360,label
        path='parts/'+label+'.png'
        cropped=img.crop(box)
        if path in unique:
            assert unique[path]==cropped.tobytes(),path
        else:
            unique[path]=cropped.tobytes()
            cropped.save(ROOT/path)
        rows.append(dict(file=path,layer=LAYERS[idx],x=x+box[0],y=y+box[1]))
    (ROOT/'placement.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
    print(f'{len(rows)} placements, {len(unique)} parts')

if __name__=='__main__':
    save()
