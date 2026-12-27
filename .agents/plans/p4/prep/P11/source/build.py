"""python -B .agents/plans/p4/prep/P11/source/build.py from the repository root."""
import json
from hashlib import sha256
from rig import C, ROOT, NEXT, OUT, Image, ITEMS, draw
from score import SCORE


def write(name,data):
    text=json.dumps(data,ensure_ascii=False,separators=(',',':'))
    (OUT/name).write_text(text+'\n',encoding='utf8',newline='\n')


class Parts:
    """Native editable channels. One compact, exact crop per unique piece."""
    def __init__(self):
        self.sheet=Image.new('RGBA',(2048,2048))
        self.x=self.y=self.h=0
        self.info=[]
        self.ids={}

    def put(self,name,group,m):
        a,b,c,d=m.getbbox()
        crop=m.crop((a,b,c,d))
        key=(name,a,b,c,d,sha256(crop.tobytes()).digest())
        if key not in self.ids:
            if self.x+crop.width>self.sheet.width:
                self.x=0
                self.y+=self.h+1
                self.h=0
            self.h=max(self.h,crop.height)
            assert self.y+self.h<=self.sheet.height
            self.sheet.paste(crop,(self.x,self.y))
            self.ids[key]=len(self.info)
            self.info.append(dict(slot=C.names[group],name=name,xy=[a,b],
                                  rect=[self.x,self.y,crop.width,crop.height]))
            self.x+=crop.width+1
        return self.ids[key]

    def publish(self):
        self.sheet.crop((0,0,self.sheet.width,self.y+self.h)).save(OUT/'parts.png')
        write('parts.json',dict(image='parts.png',pieces=self.info))


def skin(m,face):
    # Only the semantic C3 skin ramp. Expression paint such as blush and lids
    # shares some of these colours. It sits on top of the front composite.
    colors={bytes.fromhex(C.col[f'k{i}'][1:]) for i in range(1,7)}
    a,b,c,d=m.getbbox()
    spans=[]
    pixels=m.load()
    protected=face.load() if face is not None else None
    for y in range(b,d):
        for x in range(a,c):
            pixel=pixels[x,y]
            if pixel[3] and bytes(pixel[:3]) in colors and not (protected and protected[x,y][3]):
                pos=y*256+x
                if spans and spans[-2]+spans[-1]==pos: spans[-1]+=1
                else: spans.extend([pos,1])
    return spans


def cue(action,outcome):
    if outcome=='hold':
        return dict(clock='armedAgeMinusOne',kind=None,outcome=None,fireTick=None,
                    stopOn=['released','cancelled','expired','confirmed'])
    if action=='guard':
        return dict(clock='sinceReceipt',kind='summon.guard.success',outcome=outcome,
                    fireTick=0,clipToWardRemaining=True,resume='ward-cast@currentAge')
    hit={'basic':'summon.hit.basic','rally':'summon.combo.success'}.get(action)
    if outcome in ('pursuit','cast_and_summon','intercept','bash'): hit='summon.hit.'+action
    return dict(clock='sinceOrder',kind='summon.command.'+action,outcome=outcome,
                fireTick=0,optionalReceipt=hit,optionalReceiptTick=0 if hit else None)


def build():
    parts=Parts()
    seen={}
    palette=json.loads((NEXT/'J55/palette.json').read_bytes())
    masks={}
    frames=[]
    clips={}

    def save(name,m,face=None):
        key=(name,sha256(m.tobytes()).digest())
        if key not in seen:
            rel=f'layers/{name}/{clip}-{i:02}.png' if name!='none' else 'layers/none.png'
            (OUT/rel).parent.mkdir(exist_ok=True,parents=True)
            m.save(OUT/rel)
            if name in ('body','hands'):
                masks['P11/'+rel]=skin(m,face)
            seen[key]=rel
        return seen[key]

    for name,(end,keys) in SCORE.items():
        action,outcome=name.split('-')
        for side,direction in ((1,'right'),(-1,'left')):
            clip=name+'-'+direction
            ids=[]
            clips[clip]=dict(side=side,action=action,outcome=outcome,ticks=end,
                             cue=cue(action,outcome),frames=ids)
            for i,k in enumerate(keys):
                layers,at,gear,j=draw(k,side)
                duration=(keys[i+1].at if i+1<len(keys) else end)-k.at
                key=f'summoner/battle/{clip}/{i:02}'
                ids.append(key)
                back=C.union(m for _,_,m in layers[:at])
                front=C.union(m for _,_,m in layers[at+1:])
                assert layers[-1][0]=='face' and layers[at+1][0]=='palm'
                data=dict(id=key,key=key,clip=clip,action=action,outcome=outcome,side=side,
                          tick=k.at,durationTicks=duration,ms=k.at*1000/120,durationMs=duration*1000/120,dx=0,
                          gripMain=j['nearHand'],gripOff=None,gesture=j['farHand'],turn=k.turn*side,
                          body=save('body',back),hands=save('hands',front,layers[-1][2]),
                          weapons={item:dict(image=save(item,m),tip=t,bow=t,teeth=u)
                                   for item,(m,t,u) in gear.items()},
                          joints=j,fingers=k.fingers,expression=k.face,
                          effect=dict(gesture=j['farHand'],guard=(128+side*31,147),ground=ROOT,
                                      byWeapon={item:t or j['farHand'] for item,(_,t,u) in gear.items()}),
                          stack=[parts.put(*row) for row in layers])
                frames.append(data)
    parts.publish()
    write('palette.json',dict(width=256,height=192,tones=palette['tones'],
                              maps={'summoner':palette['maps']['summoner']},masks={'summoner':masks}))
    write('index.json',dict(width=256,height=192,ground=ROOT,pivot=[128,192],ticksPerSecond=120,ppu=32,
                            weapons=[dict(id=k,name=v) for k,v in ITEMS.items()],clips=clips,frames=frames))
    print(len(clips),'clips',len(frames),'frames',len(seen),'PNG layers',len(parts.info),'pieces')


if __name__=='__main__': build()
