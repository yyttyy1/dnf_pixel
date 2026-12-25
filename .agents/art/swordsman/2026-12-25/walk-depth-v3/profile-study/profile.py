"""H4 one-pose silhouette & facing study. No edit to animation, 3-D assets or camera."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageColor
import json,hashlib,csv,math

OUT=Path(__file__).resolve().parent
BASE=OUT.parent.parent
ROOT=next(p for p in OUT.parents if (p/'AGENTS.md').exists())
H7=BASE/'H7'
WALK=BASE/'walk-v3'
IDLE=ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
with (H7/'palette.csv').open() as f:
    C={row['key']:ImageColor.getrgb(row['hex_srgb'])+(255,) for row in csv.DictReader(f)}
def empty():return Image.new('RGBA',(256,192))
def stamp(p,x,y,text):
    for dy,row in enumerate(text.strip().splitlines()):
        for dx,key in enumerate(row.strip()):
            if key!='.': p.putpixel((x+dx,y+dy),C[key])
def poly(p,color,points):ImageDraw.Draw(p).polygon(points,fill=C[color])
def line(p,color,points,w=1):ImageDraw.Draw(p).line(points,C[color],w)
def over(*layers):
    out=empty()
    for layer in layers:out.alpha_composite(layer)
    return out

# The trailing toe is at the lower exclusive edge (104,179); keep the heel lifted.
far=empty()
stamp(far,102,157,'''
.........kkkkkkkkkk
.......kkmrrrrssrrmk
......kmrrssttttssrk
.....kmrrssttttttsrk
...kkmrrssttttttsrmk
..krrssttttptttssrmk
.krssstttppptssrrmk
kmrssttttttssrrrmk
kmrrsssttssrrmmkk
.kmmrrrssrrmmkk
..kkmmrrrrmkk
....kkkkkkk
''')
stamp(far,93,162,'''
.............ff
...........ffghf
.........HHghhhgf
........HIUghhlhgf
......HHIUTThhlhhf
.....HIUTTTTThhhgf
....HIUURRTTTUggfH
...HIIUTTTRTUUIIH
..HIIUUTTTUUUIHH
.HIIIUUTUUUIHH
HIIUTTTUITRHH
HIIUTUUIURTRHH
.HHIIUUUURTTPPH
...HHIIUUTTRRPH
.....HHIIUTTTH
.......HHIIIIH
.........HHHH
''')
# Far shorts and rolled hem, shadowed behind the nearer thigh.
poly(far,'Z',[(120,150),(129,150),(132,157),(125,163),(120,168),(109,161),(109,158)])
poly(far,'X',[(120,151),(127,154),(126,160),(119,165),(111,160)])
poly(far,'Y',[(120,151),(126,152),(119,162),(111,158)])
poly(far,'C',[(119,151),(123,151),(115,160),(111,158)])
line(far,'B',[(111,158),(113,161),(118,164),(120,165)],2)
line(far,'V',[(111,158),(113,160),(115,161)])
near=empty()
stamp(near,140,155,'''
....kkkkkkkk
..kkmrrrsssmk
.kmrssstpppsmk
.kmrstpuuuptsmk
kmrsstppuuuptsk
krrsstttppuptsk
kmrrsttttppptsmk
.kmrrssttttttsrk
..kkmrrsstttssrk
....kmrrsssssrmk
.....kmmrrrmmkk
.......kkkkkk
''')
stamp(near,145,161,'''
.........ff
.......ffhhf
......fhhllhf
....ffhlllhhfH
..ffghllhhgfITH
.HghhhhhhgfITTRH
.HfghhhggfITTTRH
..HffggfIIUTTRRH
...HIIUITTUTRTTRH
....HIUUTTURTTTTHHHHH
....HIIUTTTTRTTTRRPPPH
.....HIUUTTTTRTTRPWWPH
......HIIUTTTTRRRPPRTH
.......HIUUUTTTRRTTIH
........HIUUUUTTTUIH
.........HIIIUUIIHH
.........HHIIIIHH
..........HHIIH
...........HHH
''')
poly(near,'Z',[(118,151),(127,147),(140,150),(149,153),(147,162),(144,165),(133,163),(124,162),(118,159)])
poly(near,'X',[(119,151),(135,150),(148,154),(144,163),(123,160),(119,158)])
poly(near,'Y',[(120,151),(134,150),(146,154),(144,161),(129,159),(121,158)])
poly(near,'C',[(121,152),(132,151),(145,154),(142,159),(128,157),(122,157)])
poly(near,'B',[(130,151),(142,153),(139,156),(126,154)])
line(near,'C',[(144,153),(142,158),(141,162)],3)
line(near,'V',[(146,153),(145,157),(143,161)],2)
line(near,'B',[(143,161),(142,163)])

back=empty()
# Far elbow has its own dark outline and a warm highlight above the hilt.
stamp(back,132,127,'''
..kkkk
.kmrrrkk
kmrsssrrk
kmrssstsrk
kmrrstttsrk
.kmrsttttsrk
..kmrstpttsrk
...kmrstpttsrk
....kmrstpttsrk
.....kmrsstttsrk
......kmrrstttsrk
.......kmrrsttssrk
........kmrssstssrk
.........kmrrsssrk
.........kmrrssrrk
..........kmrrrmk
...........kkkkk
''')
coat=empty()
stamp(coat,118,124,'''
.........kkkkkkkkk
.......kkmmrrssrrmk
.......JLLkmrrssttsk
......JKMMOkmrrsttsk
.....JKMMNOOkmrrrsgJ
.....JKMMNNOOKkggflJ
....JKLMNNNNOOKghhlJ
....JKLMMNNNNOOKhhlJ
....JKLMMNNNNOOKhhlJ
...JKLMMMNNNNOOKghhJ
...JKLMMMMNNNOOKghhJ
...JKLMMMMNNNNOKghhJ
...JKLMMMMNNNNOKghhJ
..JKLLMMMNMMMNOKghhJ
..JKLMMMNNMMMNOKghgJ
..JKLMMNNMMMMNOKghgJ
.JKLMMNNMMMMMNOKghfJ
.JKLMMNMMMMMMNOKggfJ
.JKLMMNMMMMMMNOKggfJ
JKLMMNNMMMMMMLKgggfJ
JKKLLLMMMMMLLKggggfJ
.JKKKKLLLLKKKghhggfJ
..JfggggggggghhhggfJ
..JghhllllllllhhggfJ
..JhhlllllllllhhggfJ
..JghhhlllllllhhggfJ
..JJggggggggggggffJJ
''')
stamp(coat,118,148,'''
.ZZZZZZZZZZZZZZZZZZ
Z77XXXXXXXXXXXX0220Z
Z7YYYYYYYYYYYYX1540Z
Z7YYCCCCYYYYYYX2P30Z
Z77XXXXXXXXXXXX0220Z
.ZZZZZZZZZZZZZZZZZZ
''')
stamp(coat,137,126,'''
mkk
kkmkk
Jmrrk
Jrrssrk
''')
arm=empty()
stamp(arm,122,128,'''
....kkkkkk
..kkmrrssrkk
.kmrstppptsrmk
.krstpuuupttsk
kmrstpuuuuptsk
kmrstppuuupttsk
kmrrstppuuuptsk
.kmrssttppuptsmk
..kkrrssttppptsk
...kkmrssttpptsk
....kmrssttppptsk
.....kmrsttppuptsk
.....kmrsstppuptsk
......kmrstpppptsk
......kmrsstppptssk
.......kmrstpppuuptsk
.......kmrstpppuuppptsk
.......kmrsstpppppttssk
........kmrssttttssrrmk
.........kmrrssssrrmmk
..........kkmrrrrmmkk
............kkkkkk
''')
weapon=empty()
for key,width in [('0',7),('2',5),('4',3)]:
    line(weapon,key,[(155,149),(203,162)],width)
poly(weapon,'0',[(201,158),(210,164),(202,165),(199,164)])
poly(weapon,'3',[(156,146),(201,159),(208,163),(199,163),(156,152)])
poly(weapon,'2',[(156,149),(208,163),(201,164),(156,152)])
line(weapon,'5',[(157,146),(201,159),(207,162)])
line(weapon,'4',[(157,147),(199,159),(206,162)])
line(weapon,'1',[(157,152),(199,164),(207,164)])
line(weapon,'0',[(137,144),(155,149)],5)
line(weapon,'6',[(138,144),(154,148)],3)
line(weapon,'9',[(138,143),(154,147)])
stamp(weapon,136,141,'''
.000
04320
05P30
02420
.010
''')
stamp(weapon,151,141,'''
.....00
....0450
....0430
....0310
...04310
...0430
..04430
..05310
..03210
.04310
.0430
.0320
04310
0430
.00
''')
palm=empty()
stamp(palm,138,139,'''
..0000...000
.053340.04340
.043230043220
0043230043420
043210kkmrrmk
03220kpptrsstk
01220ktptkpttk
.010.kstrkttsk
.....kmrmkssrk
......kk.krrmk
..........kkk
''')
stamp(palm,140,140,'''
...kkkk
..krttsk
.kpuuptk
.kptptsk
.ktstsrk
.ktsrrmk
.kmrrmk
..kkk
''')
stamp(palm,147,143,'''
..kkk
.kptsk
kpuuptk
kptptsk
ktpttsk
ktstsrk
ksrsrmk
.krrmk
..kkk
''')
stamp(arm,137,140,'''
..000
.05330
.05430
.04320
043220
032210
01210
.000
''')
stamp(palm,145,144,'''
..6
.k8
.k9
..7
..6
''')
stamp(palm,137,141,'''
.000
04320
05320
04320
03210
0210
.00
''')
stamp(back,146,136,'''
sk
tsk
stsk
sttsk
rstsk
.rsrk
.rmk
..k
''')
# Separate the rear elbow from the two foreground fist shapes. The tucked forearm
# turns inward to the off grip; blue wrap shows in the one-pixel interstice.
stamp(back,145,138,'''
.sstsk
rstptsk
mrsttsk
kmrrsrk
.kmmrk
..kkk
''')
for yy in range(139,144):
    for xx in range(147,152):
        if back.getpixel((xx,yy))[3]:palm.putpixel((xx,yy),(0,0,0,0))
stamp(palm,144,139,'''
00
030
0420
0320
0210
.00
''')
stamp(palm,146,143,'''
.kkk
.6kt
.8kp
.9kt
.7kt
.6kt
''')

def load_head(folder=None):
    crop=(108,67,165,122)
    head=empty()
    if folder is None:folder=OUT/'head-A'
    for name in ['Head','Expression']:
        path=folder/(name+'.png')
        part=Image.open(path).convert('RGBA')
        if part.size==(256,192):part=part.crop(crop)
        assert part.size==(57,55)
        head.alpha_composite(part,(103,74))
    return head

body=over(far,near,back,coat,arm,weapon,palm)

if __name__=='__main__':
    body.save(OUT/'body.png')
    head=load_head()
    full=over(body,head)
    full.save(OUT/'profile.png')
