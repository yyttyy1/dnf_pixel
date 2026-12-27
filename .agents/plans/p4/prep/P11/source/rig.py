"""Original C3 command poses. Only local art inputs; no reference to mageart."""
import sys
from pathlib import Path
from functools import lru_cache
from PIL import Image

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parents[1]
NEXT = OUT.parents[1]/'next'
sys.path.extend(str(NEXT/x/'source') for x in ('J38','J48'))
from poses import C, ROOT, NN, lean_rows, key_axis, pose
from staves import ITEMS, weapon

# Independent left-hand pixel clusters; never scaled, even on a wind-up.
FINGERS = {
    'point': '''
      ....0000000000
      ...04333333320
      .0043322220000
      0433333330....
      0333322320....
      .03233320.....
      ..022220......
      ...0000.......''',
    'open': '''
      ....00........
      ...0430.....00
      ...03230..0430
      .0044333003320
      0433333333320.
      033222233220..
      .0222222200...
      ..0000000.....''',
    'wing': '''
      ....00...00..
      ...0430.0430.
      ...03300320..
      ...0320320...
      ...032320.00.
      .00433330030.
      04333333320..
      0333322220...
      .03233320....
      ..022220.....
      ...0000......''',
    'ward': '''
      .....00....
      ...00430...
      ..043330...
      ..033320...
      ..033320.00
      ..033320430
      .043333320.
      043333320..
      03322220...
      .022220....
      ..0000.....''',
    'seal': '''
      ....00000....
      ..004333300..
      .04333333330.
      033322222330.
      032233330020.
      .02200020.00.
      ..00...00....''',
    'fist': '''
      ...000000..
      .004433330.
      0433333220.
      0333223430.
      0323322220.
      .032333320.
      ..0222220..
      ...00000...''',
}


def gesture(p, kind):
    if kind == 'rest': C.resting_hand(p)
    elif kind == 'fold': C.palm(p)
    else:
        p.art(-3, -7 if kind in ('wing','ward') else -4 if kind != 'seal' else -2,
              ['k0','k2','k4','k5','k6'], FINGERS[kind])


@lru_cache(None)
def native_head(side):
    # J38 already places the hair clip and bounce highlights differently by side.
    layers, j, _ = pose('walk', side, 0)
    return j['head'], {n:m for n,g,m in layers if g in (0,1)}


def expression(face, side, xy, mood):
    x,y = xy
    f = C.Pen(face, x-128, y, side)
    if mood in ('aim','call','strike'):
        f.d.rectangle(f.box(8,20,21,24), 0)
        f.l('h1', '10 22 13 22 18 24', 2)
        f.l('k3', '12 23 15 24')
    if mood in ('call','strike'):
        f.d.rectangle(f.box(16,35,22,39), 0)
        f.art(16,36,['k0','h1','w7','u4','u5'], '''
        00000
        02210
        01110
        0340.''' if mood=='call' else '''
        .0000
        02220
        0330.
        .00..''')
    if mood in ('shut','blink'):
        f.d.rectangle(f.box(8,25,22,33), 0)
        f.d.rectangle(f.box(14,34,19,34), 0)
        f.l('u0', '10 29 13 31 17 31 19 30', 2)
        if mood=='blink':
            f.l('e2', '12 32 16 32')
            f.r('w7',13,31,13,31)


def head(k, side, dest):
    xy, layers = native_head(side)
    centre = xy[0], xy[1]+26
    for name in ('locks','crown','face'):
        m = layers[name].copy()
        if name=='face': expression(m, side, xy, k.face)
        if name=='locks': m=lean_rows(m,xy[0],118,147,(k.drag-2)*side)
        m=m.rotate(-k.nod*side, NN, center=centre)
        result=C.blank()
        result.paste(m, (dest[0]-xy[0],dest[1]-xy[1]))
        yield name,1 if name=='face' else 0,result


def draw(k, side):
    lean, sink = k.lead, k.sink
    neck, hip = round(lean*.55), round(lean*.25)
    reach = k.lx + max(0, min(4, 143-k.ly))
    j = dict(root=(0,ROOT[1]), head=(lean,98+sink), neck=(neck,139+sink),
             pelvis=(hip,153+sink), nearHand=(k.rx,k.ry), farHand=(reach,k.ly),
             nearShoulder=(neck-4,144+sink), farShoulder=(neck+4,143+sink),
             nearElbow=(round((neck-4+k.rx)*.5)-3,round((144+sink+k.ry)*.5)+3),
             farElbow=(round((neck+4+reach)*.5)+1,round((143+sink+k.ly)*.5)+4))
    for i,limb in enumerate(('near','far')):
        foot = 9 if i else -8
        j[limb+'Hip'] = (hip+4*i-2,155+sink)
        j[limb+'Knee'] = (round(foot*.55)+hip+max(0,sink//2),165-i+sink//2)
        j[limb+'Ankle'] = (foot-2,174-i)
        j[limb+'Sole'] = (foot,180-i)
    absolute = {name:(128+x*side,y) for name,(x,y) in j.items()}
    locks, crown, face = head(k,side,absolute['head'])
    layers = [locks]

    def add(name, group, anchor=(0,0)):
        m=C.blank()
        layers.append((name,group,m))
        return C.Pen(m,anchor[0]*side,anchor[1],side)

    def update(image): layers[-1]=(*layers[-1][:2],image)

    for limb in ('far','near'):
        p = add(limb+'Boot',3)
        C.boot(p,j,limb,'side')
        x,y = absolute[limb+'Ankle']
        update(lean_rows(p.im,x,y,y+1,0,.81))

    def arm():
        C.sleeve(add('nearSleeve',2),j,'near')
        p=add('focus',4,j['nearHand'])
        C.key(p)
        update(p.im.rotate(-k.turn*side,NN,center=p.xy(0,0)))
        C.palm(add('palm',2,j['nearHand']))

    def signal():
        C.sleeve(add('farSleeve',2),j,'far')
        gesture(add('gesture',2,j['farHand']),k.fingers)

    (arm if side<0 else signal)()
    p=add('hem',3,j['pelvis'])
    C.skirt(p,'side')
    update(lean_rows(p.im,absolute['pelvis'][0],151+sink,166+sink,round(k.drag*.4)*side,.75))
    p=add('dress',2,j['neck'])
    C.dress(p,'side')
    x,y=p.xy(0,0)
    update(p.im.transform((256,192),Image.Transform.AFFINE,(1.25,0,-x*.25,0,1/1.16,y-y/1.16),NN))
    (signal if side<0 else arm)()
    layers.extend((crown,face))
    meta=key_axis(absolute,side,k.turn)
    at=next(i for i,(name,g,m) in enumerate(layers) if g==4)
    gear={item:weapon(item,side,meta,layers[at][2]) for item in ITEMS}
    return layers,at,gear,absolute
