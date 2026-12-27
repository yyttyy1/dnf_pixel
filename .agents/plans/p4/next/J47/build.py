"""Sprite slot study: python -B build.py; independent of the current working directory."""
from pathlib import Path
import sys, json, csv
from functools import lru_cache
from PIL import Image, ImageColor, ImageDraw, ImageChops as C

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
ART=OUT.parents[3]/'art'
DAY=ART/'swordsman/2026-12-25'
TOWN=DAY/'outfit-motion-v01'
H7=DAY/'B1-recovery/H7'
H11=DAY/'H11/parts/H7'
I1=ART/'production-v1/I1/rework-v02/blades'
sys.path.insert(0,str(DAY/'H7/clean-b/source'))
import body as rig
from blades import strike

def read(path):return json.loads(path.read_text('utf-8-sig'))
def load(path):
    with Image.open(path) as im:return im.copy()
SIZE=(256,192)
IDLE=read(TOWN/'manifest.json')['frames']['i00']
POSES=sorted(read(H7/'poses/anchors.json')['frames'].values(),key=lambda r:r['time_ms'])
NAMES={r['Id']:r['Name'] for r in csv.DictReader((I1/'manifest.csv').read_text('utf-8-sig').splitlines())}
SLEEVES={'base':'原装短衫','sleeve':'镶金宽袖'}
IDLE_AXES={
    'worn_sword':([142,181],[100,141]),'watchman_blade':([154,161],[103,143]),
    'tempered_blade':([159,171],[104,140]),'gatebreaker_edge':([156,183],[102,140])}

def rgba():return Image.new('RGBA',SIZE)
def alpha(im):return im.getchannel('A')
def cut(im,m):
    out=rgba();out.paste(im,mask=m);return out
def box(coords):
    mask=Image.new('L',SIZE);ImageDraw.Draw(mask).rectangle(coords,255);return mask
def diff(a,b):
    d=C.difference(a,b);r,g,b,t=d.split()
    return C.lighter(C.lighter(r,g),C.lighter(b,t)).point([0]+[255]*255)
def stack(*layers):
    out=rgba()
    for im in layers:out.alpha_composite(im)
    return out

@lru_cache(None)
def cell(name):
    x=IDLE['slot']%8*256;y=IDLE['slot']//8*192
    return load(TOWN/(name+'.png')).crop((x,y,x+256,y+192))

def idle_body():
    looks={}
    for key,upper in [('base','UpperBody'),('sleeve','UpperBody-wide')]:
        bare=rgba()
        for k in ('Head','Expression',upper,'LowerBody'):
            bare.paste(cell('parts/'+k),mask=cell('masks/'+k))
        looks[key]=stack(bare,load(I1/'parts/reveal.png'))
    hand=C.multiply(box((104,143,116,154)),cell('masks/UpperBody'))
    cuff=C.multiply(box((104,138,116,142)),cell('masks/UpperBody'))
    return looks,hand,cuff

def attack_body(p):
    t=p['time_ms'];src=H7/f'pixel/{t:03}';alt=H11/f'{t:03}'
    base=load(src/'Body.png');wide=base.copy()
    wide.paste(load(alt/'UpperBody.png'),mask=alpha(load(alt/'masks/UpperBody.png')))
    # Use the original unflattened fingers. When the edge turns towards the viewer
    # the guard passes in front of both hands, then behind the off hand only.
    *_,rebuilt,full,witness=rig.create(p)
    assert not diff(base,rebuilt).getbbox(),t
    left,right=(alpha(witness['hand'+s]) for s in 'LR')
    # H11's piping can catch the outermost outline of a curled thumb. The hand
    # takes priority, including its dark keyline and the one-pixel folds.
    fingers=C.lighter(left,right)
    wide.paste(base,mask=fingers)
    hand=fingers if t<=328 else left if t>=392 else C.subtract(fingers,box((0,p['measured']['Guard'][1]-6,255,191)))
    change=diff(base,wide)
    assert not C.multiply(change,hand).getbbox(),t
    # Upper edge of the sleeve, in front of the grip plane, above the blade.
    cuff=C.multiply(change,box((0,0,255,p['measured']['Guard'][1]-7)))
    return {'base':base,'sleeve':wide},hand,cuff

def parts(looks,hand,cuff):
    a,b=looks.values();panel=C.lighter(diff(a,b),cuff)
    assert not C.multiply(hand,panel).getbbox()
    body=cut(a,C.invert(C.lighter(panel,hand)))
    hands=cut(a,hand)
    sleeves={k:{'back':cut(im,C.subtract(panel,cuff)),'front':cut(im,cuff)} for k,im in looks.items()}
    for k,pair in sleeves.items():
        assert not diff(stack(body,*pair.values(),hands),looks[k]).getbbox()
    return body,sleeves,hands

def save(folder,k,im):
    path=folder/(k+'.png');im.save(path)
    return path.relative_to(OUT).as_posix()

def frame(p=None):
    idle=p is None
    t=0 if idle else p['time_ms'];code='i00' if idle else f'x{t:03}'
    target=OUT/'parts'/code;target.mkdir(parents=True,exist_ok=True)
    a=IDLE['anchors'] if idle else {**p['joints'],**p['measured']}
    body,sleeves,hands=parts(*(idle_body() if idle else attack_body(p)))
    garments={k:{tag:save(target,k+'-'+tag,im) for tag,im in pair.items()} for k,pair in sleeves.items()}
    swords={}
    for k in NAMES:
        if idle:
            im=load(I1/f'parts/{k}.png');tip,pommel=IDLE_AXES[k]
        else:
            im,tip=strike(k,a,t);pommel=a['Pommel']
        swords[k]=dict(image=save(target,k,im),guard=a['Guard'],tip=tip,pommel=pommel)
    swords['none']=dict(image='parts/none.png',guard=None,tip=None,pommel=None)
    return dict(id=code,key='swordsman/town/i00' if idle else f'swordsman/hero/X/{t}',
                name='斜侧待机' if idle else f'双手横斩 · {t} ms',ms=t,holdMs=(IDLE if idle else p)['hold_ms'],
                hitstopMs=70 if t==249 else 0,weaponBehind=not idle and t<=205,
                gripMain=a['Grip_Main'],gripOff=a['Grip_Off'],
                feet={k:a[k] for k in ('heel.R','ball.R','heel.L','ball.L')},
                body=save(target,'body',body),sleeves=garments,weapons=swords,hands=save(target,'hands',hands))

def build(keys=False):
    (OUT/'parts').mkdir(exist_ok=True);save(OUT/'parts','none',rgba())
    data=dict(width=256,height=192,ppu=32,ground=[128,179.5],pivot=[128,192],
              weapons=[dict(id=k,name=v) for k,v in {**NAMES,'none':'空手'}.items()],
              sleeves=[dict(id=k,name=v) for k,v in SLEEVES.items()],
              frames=[frame()]+[frame(p) for p in POSES if not keys or p['time_ms']==249])
    serialized=json.dumps(data,ensure_ascii=False,indent=2)
    (OUT/'index.json').write_text(serialized+'\n','utf-8')
    (OUT/'index.js').write_text('window.J47 = '+serialized+';\n','utf-8')
    print('Published',len(data['frames']),'source poses')

if __name__=='__main__':build('--keys' in sys.argv)
