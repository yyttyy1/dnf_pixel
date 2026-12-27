"""Pure offline reader for J52. Only already-advanced J21 state is an input."""
import json
from functools import lru_cache
from PIL import Image
from probe import OUT


def read(name): return json.loads((OUT/name).read_bytes())


BOOK=read('index.json')
PALETTE=read('palette.json')
BY_KEY={r['key']:r for r in BOOK['frames']}


def select(r):
    if r['Hp']<=0: return 'down-defeated',0
    if r['HurtMs']>0:
        return ('hurt-air' if r['IsJumping'] else 'hurt-ground'),round((360-r['HurtMs'])*.12)
    if r['Blink']>0: return 'blink-cast',26-r['Blink']
    if r['IsJumping']:
        wind=r['Windborne']
        return ('jump-wind' if wind else 'jump-normal'),round(r['HeroFlightMs']/560*(800 if wind else 560)*.12)-1
    return None,0


def pick(stem,side,tick):
    clip=stem+('-right' if side>0 else '-left')
    data=BOOK['clips'][clip]
    tick=min(max(0,tick),data['ticks']-1)
    return next(BY_KEY[key] for key in reversed(data['frames']) if BY_KEY[key]['tick']<=tick)


def snapshot(r):
    stem,tick=select(r)
    if stem is None: return None
    row=pick(stem,r['Facing'],tick)
    foot=(r['X'],r['Y'])
    jump=r['JumpHeight'] if r['IsJumping'] and r['Hp']>0 else 0
    portals=((r['FromX'],r['FromY']),(r['ToX'],r['ToY'])) if stem=='blink-cast' else ()
    return dict(run=r['RunId'],key=row['key'],tick=tick,visible=row['visible'],
                foot=foot,draw=(foot[0],foot[1]-jump),portals=portals)


@lru_cache(100)
def layer(path):
    file=OUT/path
    assert file.resolve().is_relative_to(OUT/'layers')
    with Image.open(file) as m: return m.copy()


@lru_cache(64)
def tint(path,tone):
    m=layer(path).copy()
    palette={tuple(bytes.fromhex(a[1:]))+(255,):tuple(bytes.fromhex(b[1:]))+(255,)
             for a,b in PALETTE['maps']['summoner'][tone].items()}
    spans=PALETTE['masks']['summoner']['P12/'+path]
    pix=m.load()
    for start,length in zip(spans[::2],spans[1::2]):
        for i in range(start,start+length):
            pt=(i%256,i//256)
            pix[pt]=palette[pix[pt]]
    return m


def compose(row,item,tone='original'):
    m=tint(row['body'],tone).copy()
    m.alpha_composite(layer(row['weapons'][item]['image']))
    m.alpha_composite(tint(row['hands'],tone))
    return m
