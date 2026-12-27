"""From D:/dnf: python -B .agents/plans/p4/next/J48/source/build.py"""
import json
import sys
from hashlib import sha256
from pathlib import Path

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parents[1]
J38 = OUT.parent/'J38'
sys.path.append(str(J38/'source'))
from poses import C, MS, ROOT, composite
from idle_layers import idle_frames
from clips import sequences
from staves import ITEMS, weapon


def write(name,data):
    (OUT/name).write_text(data+'\n',encoding='utf8',newline='\n')


def poses():
    yield 'idle',idle_frames()
    for name,frames in sequences().items():
        yield name,frames


def render(clip,i,data):
    layers,j,meta = data
    at = next(k for k,row in enumerate(layers) if row[0]=='focus')
    assert layers[at+1][0]=='palm' and tuple(j['nearHand'])==meta['grip']
    body = C.union(m for n,g,m in layers[:at])
    hands = C.union(m for n,g,m in layers[at+1:])
    focus = layers[at][2]
    arm = -1 if meta['weaponTurnDeg']<0 and clip!='idle' else 1
    keys = {item:weapon(item,arm,meta,focus) for item in ITEMS}
    assert C.union((body,focus,hands)).tobytes()==composite(data).tobytes()
    return body,hands,keys


def build():
    seen={}
    def save(name,image,clip,i):
        key=(name,sha256(image.tobytes()).digest())
        if key not in seen:
            rel=f'layers/{name}/{clip}-{i:02}.png' if name!='none' else 'layers/none.png'
            file=OUT/rel
            file.parent.mkdir(exist_ok=True,parents=True)
            image.save(file)
            seen[key]=rel
        return seen[key]

    base=dict(width=256,height=192,ground=ROOT,pivot=[128,192],
              weapons=[dict(id=k,name=v) for k,v in ITEMS.items()])
    atlas=json.loads((J38/'atlas.json').read_text(encoding='utf8'))
    main,bridge=[],[]
    for clip,frames in poses():
        action=clip.split('-')[0]
        side=-1 if clip.endswith('-left') else 1
        for i,(data,dx) in enumerate(frames):
            meta=data[2]
            ref=atlas['clips'][clip][i]
            assert ref['grip']==list(meta['grip']) and ref['weaponTurnDeg']==meta['weaponTurnDeg']
            body,hands,keys=render(clip,i,data)
            key=f'summoner/town/{clip}/{i:02}'
            row=dict(id=key,key=key,clip=clip,action=action,side=side,ms=i*MS,durationMs=MS,dx=dx,
                     gripMain=meta['grip'],gripOff=None,gesture=meta['gesture'],turn=meta['weaponTurnDeg'],
                     body=save('body',body,clip,i),hands=save('hands',hands,clip,i),
                     weapons={item:dict(image=save(item,m,clip,i),tip=t,bow=t,teeth=u)
                              for item,(m,t,u) in keys.items()})
            (main if action in ('idle','walk','run') else bridge).append(row)
        if action=='idle':
            main.extend([dict(row,id=row['id'].replace('/idle/','/idle-left/'),side=-1) for row in main])
    assert len(main)==152 and len(bridge)==sum(len(atlas['clips'][k]) for k in atlas['bridge'])
    for name,rows in [('index',main),('bridge',bridge)]:
        text=json.dumps(dict(**base,frames=rows),ensure_ascii=False,separators=(',',':'))
        write(name+'.json',text)
        if name=='index':
            write('index.js','window.J48 = '+text+';')
    print(len(main),'rows +',len(bridge),'bridge; PNGs:',len(seen))


if __name__=='__main__':
    build()
