"""Original miniatures, drawn on the TownV02 pixel grid. Pillow; no runtime dependencies."""
from pathlib import Path
from PIL import Image,ImageDraw
import math

pkg=Path(__file__).resolve().parents[1]
out=pkg/'Assets/Resources/TownV02/Rumors'
out.mkdir(exist_ok=True,parents=True)
base=Image.open(pkg.parents[3]/'tmp/p4-j07/Project/Assets/Resources/TownV02/town_base.bytes').convert('RGBA')
plate=Image.new('RGB',(384,384),'#24172c')
ink='#2e1c34'; dark='#512735'; clay='#8a3f2c'; red='#bd5123'; amber='#e98a39'; gold='#ffc569'; cream='#fff5ad'
night='#263257'; slate='#42658b'; ice='#95e3ed'; mint='#acffdc'; white='#fffde2'; sea='#23888b'

def new():
    global image,pen
    image=Image.new('RGBA',(128,96)); pen=ImageDraw.Draw(image)
def line(c,*xy): pen.line(xy,c)
def box(c,x,y,w,h): pen.rectangle((x,y,x+w-1,y+h-1),c)
def shadow(x,y,w,h): pen.ellipse((x,y,x+w,y+h),(39,19,49,96))
def plank(x,y,w,h):
    box(ink,x,y,w,h);box(clay,x+1,y+1,w-2,h-2);box(amber,x+1,y+1,w-3,1)
    if w>h: box(dark,x+2,y+h-2,w-3,1)
    else: box(red,x+1,y+2,1,h-3);box(dark,x+w-2,y+2,1,h-3)

def stamp(x,y,data,palette):
    for row,s in enumerate(data.split()):
        for col,key in enumerate(s):
            if key!='.': pen.point((x+col,y+row),palette[key])

def light(x,y,r,rgb):
    # Diffuse coloured glass over the local relief and spill a soft pool onto the town below.
    glow=Image.new('RGBA', image.size)
    for j in range(max(y-r,0),min(y+r,96)):
        for i in range(max(x-r,0),min(x+r,128)):
            d=math.hypot(i-x,j-y)/r
            if d<1: glow.putpixel((i,j),(*rgb,8*round(16*(1-d*d)**3)))
    image.alpha_composite(glow)

def spark(x,y,col):
    stamp(x-3,y-4,'''
    ...i... ...i... ..ibi.. ..bwb.. ibwwwbi ..bwb.. ..ibi.. ...i... ...i...
    ''',{'i':col,'b':cream,'w':white})

def lantern(x,y,on,cold=False):
    if on: light(x,y,19,(80,255,238) if cold else (255,186,55))
    stamp(x-8,y-13,'''
    .......###.......
    .......#r#.......
    ......#ccr#......
    ....##bsssb##....
    ..##bwwbbssss##..
    ##bbbbbssssssss##
    #ggggggggggggrrr#
    .###############.
    ...#ryyyyyyyr#...
    ..#ryygggggyyr#..
    ..#rygxxxxggyr#..
    ..#rygxxxxggyr#..
    ..#rygxwwxxgyr#..
    ..#rygxwwxxgyr#..
    ..#rygxxxxggyr#..
    ..#ryggggggyyr#..
    ...#ryyyyyyyr#...
    ....#########....
    ....#grrrrrr#....
    .....#######.....
    .......#y#.......
    .......#g#.......
    .......#r#.......
    ........#........
    ''',dict({'#':ink},r=clay,c=amber,b=slate,s=night,w=white if on else red,
             g=(ice if cold else gold) if on else clay,y=(sea if cold else amber) if on else dark,
             x=(mint if cold else cream) if on else red))

def export(name):
    image.save(out/(name+'.bytes'),format='PNG')
def sample(row,col,x,y):
    bg=base.crop((x,y,x+128,y+96));bg.alpha_composite(image);plate.paste(bg,(128*col,96*row))

def shift(on):
    new();shadow(39,68,62,9)
    for x in (42,88): plank(x,44,6,30)
    plank(40,44,55,23);box(dark,42,47,51,18)
    for i in range(7):
        x=43+i*7
        box(ink,x,52,6,11);box(amber,x+2,50,2,2)
        if i==6 and not on: continue
        box(red,x,53,5,9);box(gold,x,53,4,7);box(cream,x,53,4,1)
        box(clay,x+2,55,1,4);box(amber,x+1,56,3,1)
    plank(36,42,63,6)
    for i in range(6):
        x=38+i; y=41-i; w=59-2*i
        box(ink,x,y,w,1); box(slate if i<4 else night,x+2,y,w-4,1)
        for j in range(6): box('#7698b5',x+3+round(j*(w-9)/5),y,2,1)
    plank(42,32,51,4)
    for i in range(4):plank(36+i*6,73,4,8)
    for y in (74,78):box(ink,34,y,26,2);box('#ada7a0',34,y,24,1)
    if not on:
        line(dark,40,73,45,76,41,80,36,77,40,73);box(gold,38,75,5,3);spark(40,73,amber)
    lantern(93,39,on)
    export('shift_lit' if on else 'shift');sample(0,int(on),659,95)

shift(False);shift(True)
new();shadow(59,74,24,6)
for x,y in [(61,69),(68,71),(60,65),(66,67),(63,62)]:
    stamp(x,y,'...######.. ..#llllll#. .#hmmmmmrr# #lrrrrrrr#. #rdddddd#.. .#######...',
          {'#':ink,'l':gold,'h':cream,'m':amber,'r':red,'d':dark})
export('copper');image.alpha_composite(Image.open(out/'shift_lit.bytes'));sample(0,2,659,95)

def ferry(step):
    new()
    # Deck, jetty and mooring post.
    for i in range(5):plank(64+i*7,54+(i%3==0),8,17-(i%2))
    for x in (64,92):
        for y in (49,64):
            plank(x,y,6,9);box(gold,x+1,y+1,4,2)
    if step:
        # Hull and its reflection in the narrow channel, bow facing upstream.
        for i,(x,w) in enumerate([(26,35),(22,43),(19,49),(17,51),(17,49),(20,42),(23,35)]):
            box('#296675',x,60+i,min(w,64-x),1)
        for y,w in enumerate([16,25,33,39,44,48,50,52,52,51,50,48,46,42,38,30],44):
            x=41-w//2;box(ink,x,y,w,1);box(dark if y>53 else clay,x+2,y,w-4,1)
            if y==51:box(gold,x+1,y,w-3,1)
            if y==54:box(amber,x+1,y,w-4,1)
        for x in (27,35,43,51):plank(x,46,5,5)
        for x in (32,47):plank(x,35,4,14)
        for i,w in enumerate([14,17,19,21,23,25,25,25,23,23]):
            x=41-w//2;box(ink,x,32+i,w,1);box('#3ea5aa' if i<6 else '#186178',x+1,32+i,w-2,1)
            for col in (35,41,47):box(ice if i<5 else slate,col,32+i,2,1)
        line(ink,57,48,67,56,74,57,94,51);line(gold,57,47,67,55,74,56,94,50)
        for x,y,w in ((19,65,13),(32,69,18),(48,67,8),(14,59,5)):box(ice,x,y,w,1)
    plank(87,32,5,26);plank(74,30,21,5)
    lantern(77,46,step==2,True)
    if step==2:
        for x,y,w in ((55,73,7),(60,75,9),(55,78,6)):box(mint,x,y,w,1)
        spark(56,71,ice)
    export(['ferry','ferry_rope','ferry_lit'][step]);sample(1,step,88,510)

for step in range(3):ferry(step)

def well(on):
    new()
    # Keep the original roof and bucket visible. The star chart is a raised reflection.
    pen.ellipse((51,66,77,74),night);line(ice,52,70,57,70,58,69,61,69)
    pen.ellipse((40,15,88,50),(42,30,75,166),night)
    pen.ellipse((41,16,87,49),outline='#aa91d9')
    line(slate,46,34,53,41,63,28,71,36,79,24)
    for x,y in ((46,34),(53,41),(63,28),(71,36),(58,22)):
        line(ice,x-2,y,x+2,y);line(ice,x,y-2,x,y+2);box(white,x,y,1,1)
    if on:
        light(79,24,17,(124,220,255));light(65,69,22,(97,203,255))
        spark(79,24,mint);spark(67,69,ice)
        box(mint,70,71,5,1);box(mint,55,72,7,1)
    else:
        pen.ellipse((75,20,83,28),ink,gold)
    export('well_lit' if on else 'well');sample(2,int(on),488,468)

well(False);well(True)
new()
for x in (17,110):
    shadow(x-10,75,22,5);plank(x-3,42,7,35);plank(x-6,70,13,6)
    lantern(x,41,True,True)
for x,y,w in ((52,43,25),(48,45,33),(47,47,35),(48,49,33),(52,51,25)):
    box(night,x,y,w,2);box(gold,x+2,y,w-4,1)
light(64,47,23,(255,207,66));spark(64,46,cream)
for y in (59,68,77):
    for k in range(5):box(dark,55+2*k,y+k,19-4*k,3)
    for k in range(5):box(gold,56+2*k,y+k,17-4*k,2)
export('gate');sample(3,1,656,680)
new();sample(3,0,656,680);sample(2,2,488,468);sample(3,2,88,510)
plate.resize((1152,1152),Image.Resampling.NEAREST).save(pkg/'Art/preview.png')
