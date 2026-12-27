"""Native hand, staff, expression, and boot layers. Local P11/C3 rig; all scores here are new."""
import json
import sys
from hashlib import sha256
from pathlib import Path
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ART = HERE/'art'
NEXT = HERE.parents[1]/'next'
sys.path.insert(0, str(HERE.parent/'P11/source'))
from rig import C, draw, pose, FINGERS, ITEMS
from build import skin
from score import Key

FINGERS['hook'] = '''
     .....000000..
     ...004333330.
     ..0433320020.
     .043330..00..
     0433320000...
     0332333320...
     .02222220....
     ..000000.....'''

# tick, head advance, sink, nod, drag, key hand x/y, key turn, signal hand x/y, fingers, face
SCORES = {
    'ReturnArc': ('折返令 · 放', 60, '''
 0  0  1  3  2  -14 151  32  18 150 hook aim
 4 -2  2  5 -1  -18 147  66  19 146 hook aim
 9 -1  0 -4 -2  -21 142  92  22 138 hook call
13  3 -2 -7  5  -20 143 100  26 134 open call
16  6  0 -3 11  -21 148  92  29 139 point strike
18  7  2  5 13  -21 152  81  32 145 point strike
24  6  3  8 10  -20 155  71  31 150 point aim
32  4  1  4  7  -17 155  51  27 148 hook aim
42  1 -1 -2  1  -14 153  31  20 148 hook blink
52  1  0  0  2  -13 154  16  15 155 rest soft'''),
    'ReturnHook': ('折返令 · 收', 30, '''
 0  4 -1 -5  8  -18 152  49  28 140 hook call
 3  3 -2 -7  9  -19 150  68  26 137 hook strike
 7 -1 -1 -3  3  -20 147  85  21 141 fist strike
11 -3  2  4 -3  -18 148  80  16 147 fist shut
16 -2  3  6 -2  -16 151  57  15 149 fist aim
21  0  1  2  1  -15 153  31  16 151 fold soft
26  1  0  0  2  -13 154  16  15 155 rest soft'''),
    'StepWall': ('踏垒令', 60, '''
 0  1  1  2  2  -15 150  39  19 151 fold aim
 6  0 -1 -4  1  -18 146  59  23 145 open aim
12 -1 -3 -8 -1  -19 142  72  24 136 ward call
17  1 -2 -5  2  -21 141  94  25 138 seal call
21  4  2  5  8  -20 143 105  26 151 seal strike
24  6  5 11 11  -20 147  98  27 164 seal strike
29  5  4  9  8  -19 150  81  27 161 seal aim
35  3  2  4  5  -18 151  66  26 153 ward aim
43  1  0 -1  2  -16 151  45  23 146 ward aim
51  1  1  2  1  -14 154  27  19 151 open blink
56  1  0  0  2  -13 154  16  15 155 rest soft''')}


def save(name,data):
    (ART/name).write_bytes((json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode())


class Atlas:
    def __init__(self):
        self.key = {}
        self.tiles = []

    def put(self,im):
        box = im.getbbox()
        if not box: return -1
        assert min(box[:2])>0 and box[2]<256 and box[3]<=180, box
        cut = im.crop(box)
        key = (box,sha256(cut.tobytes()).digest())
        if key not in self.key:
            self.tiles.append((box,cut))
            self.key[key] = len(self.tiles)
        return self.key[key]

    def pack(self):
        pages, cells = [], [None]*len(self.tiles)
        x=y=h=0
        sheet = Image.new('RGBA',(2048,2048))
        def flush():
            sheet.crop((0,0,2048,y+h+1)).save(ART/f'page{len(pages)}.png')
            pages.append(dict(w=2048,h=y+h+1))
        for i,((a,b,c,d),im) in sorted(enumerate(self.tiles), key=lambda item:-item[1][1].height):
            w,t = im.size
            if x+w+2>2048: x,y,h = 0,y+h,0
            if y+t+2>2048:
                flush(); x=y=h=0
                sheet = Image.new('RGBA',(2048,2048))
            sheet.paste(im,(x+1,y+1))
            cells[i] = dict(page=len(pages),x=x+1,y=y+1,w=w,h=t,dx=a-128,dy=180-d)
            h=max(h,t+1); x+=w+1
        flush()
        for c in cells: c['y']=pages[c['page']]['h']-c['y']-c['h']
        return pages,cells


def keys(score):
    for line in score.strip().splitlines():
        *nums,gesture,mood = line.split()
        yield Key(*map(int,nums),gesture,mood)


def build():
    atlas=Atlas()
    palette=json.loads((NEXT/'J55/palette.json').read_bytes())
    tones=[t['id'] for t in palette['tones']]
    maps=[{bytes.fromhex(k[1:]):tuple(bytes.fromhex(v[1:])) for k,v in palette['maps']['summoner'][t].items()} for t in tones]
    def colored(im,face=None):
        mask=skin(im,face)
        indices=[(i%256,i//256) for start,n in zip(mask[::2],mask[1::2]) for i in range(start,start+n)]
        result=[]
        for tint in maps:
            m=im.copy(); px=m.load()
            for xy in indices:
                rgb=px[xy][:3]
                px[xy]=tint.get(bytes(rgb),rgb)+(255,)
            result.append(atlas.put(m))
        return result

    action=[]; stride=[]; clips=[]
    for side,tag,cn in [(1,'right','右'),(-1,'left','左')]:
        boots=[atlas.put(C.union(m for name,_,m in pose('run',side,j)[0] if name.endswith('Boot'))) for j in range(8)]
        for key,(label,duration,score) in SCORES.items():
            frames=[]
            for i,k in enumerate(keys(score)):
                layers,at,gear,j=draw(k,side)
                assert layers[-1][0]=='face' and layers[at+1][0]=='palm'
                body=C.union(m for _,_,m in layers[:at])
                upper=C.union(m for name,_,m in layers[:at] if not name.endswith('Boot'))
                front=C.union(m for _,_,m in layers[at+1:])
                gloves=colored(front,layers[-1][2])
                weapons=[atlas.put(m) for m,tip,teeth in gear.values()]
                row=dict(ms=k.at*1000/120,body=colored(body),back=[-1]*6,front=[-1]*6,
                         weapon=weapons,hands=gloves,behind=False)
                frames.append(dict(key=f'summoner/battle/{key}-{tag}/{i:02}',tick=k.at,slot=len(action),
                    grip=j['nearHand'],gesture=j['farHand'],turn=k.turn*side,fingers=k.fingers,
                    tips=[t for _,t,_ in gear.values()]))
                action.append(row)
                walking=colored(upper)
                stride.extend(dict(row,body=[boot]*6,back=walking) for boot in boots)
            clips.append(dict(signal=key,label=label+' · '+cn,side=side,duration=duration,frames=frames))
    pages,cells=atlas.pack()
    save('index.json',dict(actor='summoner',ticksPerSecond=120,size=[256,192],origin=[128,180],ppu=32,
         weapons=list(ITEMS),tones=tones,pages=pages,cells=cells,clips=clips,action=action,stride=stride))
    print('hands',len(action),len(stride),'poses,',len(cells),'cells,',pages)


if __name__=='__main__': build()
