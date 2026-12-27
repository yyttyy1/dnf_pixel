"""python -B .agents/plans/p4/prep/P12/source/build.py"""
import json
from hashlib import sha256
from PIL import Image
from keys import CLIPS
from probe import NEXT,OUT
from rig import C,ROOT,ITEMS,render,slit


def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8',newline='\n')


class Parts:
    """Keep the uncut C3 rig editable, including limbs occluded by hair and clothes."""
    def __init__(self):
        self.sheet=Image.new('RGBA',(2048,2048))
        self.x=self.y=self.height=0
        self.info=[]
        self.ids={}

    def add(self,name,m):
        box=m.getbbox()
        piece=m.crop(box)
        key=name,box,sha256(piece.tobytes()).digest()
        if key not in self.ids:
            if self.x+piece.width>2048:
                self.x,self.y,self.height=0,self.y+self.height+1,0
            self.height=max(self.height,piece.height)
            assert self.y+self.height<=2048
            self.sheet.paste(piece,(self.x,self.y))
            slot={'locks':'Head','crown':'Head','expression':'Expression','focus':'Weapon',
                  'farBoot':'LowerBody','nearBoot':'LowerBody','hem':'LowerBody'}.get(name,'UpperBody')
            self.ids[key]=len(self.info)
            self.info.append(dict(slot=slot,name=name,xy=box[:2],rect=[self.x,self.y,*piece.size]))
            self.x+=piece.width+1
        return self.ids[key]

    def save(self):
        self.sheet.crop((0,0,2048,self.y+self.height)).save(OUT/'parts.png')
        write('parts.json',dict(image='parts.png',pieces=self.info))


def skin(m,expr):
    colors={bytes.fromhex(C.col['k'+str(i)][1:]) for i in range(1,7)}
    spans=[]
    a,b,c,d=m.getbbox() or (0,0,0,0)
    pix=m.load()
    exp=expr.load() if expr else None
    for y in range(b,d):
        for x in range(a,c):
            p=pix[x,y]
            if p[3]==255 and bytes(p[:3]) in colors and not (exp and exp[x,y][3]):
                pos=y*256+x
                if spans and spans[-2]+spans[-1]==pos: spans[-1]+=1
                else: spans.extend((pos,1))
    return spans


def cue(action,outcome):
    if action=='jump':
        return dict(clock='HeroFlightMs',kind='summon.command.jump',windborne=outcome=='wind',
                    active='IsJumping',normalizedMs=560,firstSample=1)
    if action=='blink':
        return dict(clock='26-Blink',kind='summon.command.blink',active='Blink>0',phased=[5,12],
                    transferTick=7,worldFrom=['FromX','FromY'],worldTo=['ToX','ToY'])
    if action=='hurt':
        return dict(clock='360-HurtMs',kind='PlayerHurt',active='HurtMs>0',airborne=outcome=='air')
    return dict(clock='hold',kind='Defeated',active='Hp<=0')


def build():
    parts=Parts()
    palette=json.loads((NEXT/'J55/palette.json').read_bytes())
    masks,files,clips,frames={},{},{},[]
    def save(channel,m,expr=None):
        spans=skin(m,expr) if channel in ('body','hands') else None
        token=channel,sha256(m.tobytes()).digest(),tuple(spans or ())
        if token not in files:
            path='layers/none.png' if channel=='none' else f'layers/{channel}/{clip}-{i:02}.png'
            (OUT/path).parent.mkdir(exist_ok=True,parents=True)
            m.save(OUT/path)
            files[token]=path
            if spans is not None: masks['P12/'+path]=spans
        return files[token]
    for name,(seq,ticks,ms) in CLIPS.items():
        action,outcome=name.split('-')
        for side,direction in ((1,'right'),(-1,'left')):
            clip=f'{name}-{direction}'
            ids=[]
            clips[clip]=dict(side=side,action=action,outcome=outcome,ticks=ticks,logicalMs=ms,
                             cue=cue(action,outcome),frames=ids)
            for i,k in enumerate(seq):
                end=seq[i+1].tick if i+1<len(seq) else ticks
                b,h,gear,stack,j,meta=render(name,k,side)
                ident=f'summoner/battle/{clip}/{i:02}'
                ids.append(ident)
                effect=dict(gesture=j['farHand'],guard=(128+side*31,147),ground=ROOT,
                            impact=j['neck'],wind=j['pelvis'],star=j['star'],
                            byWeapon={item:bow or j['farHand'] for item,(_,bow,_) in gear.items()},
                            attachedVisible=k.cut==0)
                if action=='blink': effect.update(portalFrom=['Summon.FromX','Summon.FromY'],
                                                  portalTo=['Summon.ToX','Summon.ToY'],
                                                  portalPivot=ROOT,owner='From' if k.tick<7 else 'To')
                frames.append(dict(id=ident,key=ident,clip=clip,action=action,outcome=outcome,side=side,
                    tick=k.tick,durationTicks=end-k.tick,ms=k.tick*1000/120,durationMs=(end-k.tick)*1000/120,
                    dx=0,dy=0,gripMain=j['nearHand'],gripOff=None,gesture=j['farHand'],turn=meta['weaponTurnDeg'],
                    body=save('body',b),hands=save('hands',h,stack[-1][1]),
                    weapons={item:dict(image=save(item,m),tip=bow,bow=bow,teeth=u) for item,(m,bow,u) in gear.items()},
                    joints=j,expression=k.face,phase=k.phase,effect=effect,visible=k.cut<3,
                    aperture=save('aperture',Image.merge('RGBA',(slit(side,k.cut),)*4)) if k.cut else None,
                    stack=[parts.add(*part) for part in stack]))
    parts.save()
    write('palette.json',dict(width=256,height=192,tones=palette['tones'],
                              maps={'summoner':palette['maps']['summoner']},masks={'summoner':masks}))
    write('index.json',dict(width=256,height=192,ground=ROOT,pivot=[128,192],ticksPerSecond=120,ppu=32,
                            weapons=[dict(id=item,name=label) for item,label in ITEMS.items()],clips=clips,frames=frames))
    print(len(clips),'clips',len(frames),'drawings',len(files),'layers',len(parts.info),'pieces')


if __name__=='__main__': build()
