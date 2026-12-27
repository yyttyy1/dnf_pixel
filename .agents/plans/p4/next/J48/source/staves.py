"""Original C3 replacement keys. Local (0,0) is always the shaft under the palm."""
from PIL import ImageColor
from poses import C, NN

ITEMS = dict(worn_staff='练习短杖', watchman_staff='巡林短杖',
             tempered_staff='暮铁杖', gatebreaker_staff='断门杖', none='卸下')
BOW = dict(worn_staff=(-7,11), watchman_staff=(-9,9),
           tempered_staff=(-10,10), gatebreaker_staff=(-9,10))

# A cool accent confined to the cut stone; keep C3's shared palette intact.
BLUE={ImageColor.getcolor(C.col['a'+n],'RGBA'):ImageColor.getcolor('#'+value,'RGBA')
      for n,value in zip('0246',('142350','2258ae','41b4ee','b3f6ff'))}


def keeper(p):
    # A cut brass ring, leaves lashed around the shaft and a living mint star.
    p.shape('z0 z3 z5', '4 -6 3 -11 6 -15 6 -11 9 -14 11 -14 10 -10 7 -7',
            '5 -8 4 -11 5 -13 6 -10 10 -13 9 -10 7 -8', '5 -9 6 -10 9 -12 7 -9')
    p.l('g5', '3 -7 6 -6', 2)
    p.shape('z0 z3 z5', '-6 7 -11 6 -13 1 -9 2 -7 5 -6 1 -4 3 -4 6',
            '-6 6 -10 5 -12 2 -9 3 -7 6 -6 3 -5 5', '-7 6 -10 4 -11 2 -8 4')
    q=p.sub(*BOW['watchman_staff'])
    for c,w in [('g0',5),('g4',3),('g6',1)]:
        q.l(c, '-7 -3 -8 1 -6 5 -2 7 3 6 6 3 7 -1 5 -6',w)
    q.shape('z0 z4 z6', '-1 -8 2 -3 7 -2 3 1 3 6 -1 4 -6 6 -5 1 -9 -3 -3 -4',
            '-1 -6 1 -2 5 -2 2 1 2 4 -1 2 -5 4 -4 0 -7 -2 -2 -3',
            '-1 -5 0 -2 3 -2 0 0 -4 2 -3 0 -6 -2 -2 -2')
    q.gem(-1,0,3)


def crescent(p):
    # Two deep teeth. The moon opens to the shaft and cradles a sapphire.
    p.shape('j0 j3 j6', '3 -6 5 -15 8 -16 7 -11 13 -13 12 -10 6 -5',
            '4 -7 6 -14 7 -15 6 -9 11 -11 6 -6', '5 -8 6 -13 6 -9 9 -10')
    p.l('g5','2 -7 6 -5',2)
    q=p.sub(*BOW['tempered_staff'])
    q.shape('j0 j3 j5 j7', '1 -10 -6 -8 -10 -3 -10 3 -6 8 1 9 7 5 9 0 3 3 -2 2 -4 -2 -3 -6',
            '-1 -9 -6 -7 -9 -3 -9 3 -5 7 1 8 7 4 7 2 3 4 -3 3 -6 -1 -4 -6',
            '-3 -8 -7 -5 -8 2 -5 6 0 7 4 5 -2 5 -7 2 -7 -3',
            '-3 -8 -7 -5 -8 0 -6 -4')
    q.l('a0','-8 3 1 0 5 -4',3)
    q.l('g4','-8 3 0 0 5 -4')
    q.shape('a0 a2 a4 a6','0 -8 2 -3 8 -2 3 1 1 6 -2 2 -6 1 -3 -3',
            '0 -6 1 -2 6 -2 2 0 1 4 -1 1 -5 1 -2 -2',
            '0 -5 1 -2 4 -2 1 0 0 2 -2 0 -4 0 -1 -2', '0 -4 0 -1 -3 0')
    q.r('w7',-1,-2,0,-1)


def gate(p):
    # Stepped gate lintel, concentric bands and a garnet with a four-point cut.
    p.shape('g0 g3 g5', '2 -7 4 -12 8 -15 12 -13 11 -10 13 -8 11 -5 8 -7 6 -4',
            '3 -7 5 -11 8 -14 11 -13 9 -10 12 -8 11 -6 8 -8 5 -6',
            '4 -8 5 -11 8 -13 10 -12 7 -11 8 -9 6 -9')
    p.gem(6,-10,3,'h')
    q=p.sub(*BOW['gatebreaker_staff'])
    q.shape('g0 g3 g5', '-10 -4 -10 -8 -6 -7 -2 -10 0 -6 6 -8 7 -4 4 -1 -8 -1',
            '-9 -4 -9 -7 -6 -6 -2 -8 -1 -5 5 -7 6 -4 3 -2 -8 -3',
            '-9 -5 -6 -4 -2 -7 -2 -4 5 -6 3 -3 -5 -2')
    q.e('g0',-10,-7,9,9); q.e('g3',-9,-6,8,8); q.e('h0',-7,-5,6,7)
    q.l('g6','-9 2 -9 -1 -6 -5 -3 -6',2); q.l('g5','1 7 4 6 7 3')
    q.e('g5',-6,-4,5,6); q.e('h1',-5,-3,4,5)
    q.shape('g0 g5 h3 h5','-1 -8 2 -2 10 -1 3 3 1 8 -3 4 -9 3 -5 -2',
            '-1 -6 1 -1 7 -1 2 2 1 6 -2 3 -7 2 -4 -1',
            '-1 -5 0 0 4 0 1 2 0 4 -2 2 -5 2 -3 -1', '-1 -4 0 0 -4 1 -2 -1')
    q.r('w7',-2,-1,-1,0)


def weapon(item, side, meta, original):
    if item=='none':
        return C.blank(),None,None
    x,y = meta['grip']
    angle = meta['weaponTurnDeg']
    if item=='worn_staff':
        return original,meta['weaponBow'],meta['weaponTip']
    m=C.blank()
    p=C.Pen(m,x-128,y,side)
    metal, wrap, draw = {
        'watchman_staff': ('g','z',keeper),
        'tempered_staff': ('j','a',crescent),
        'gatebreaker_staff': ('g','h',gate),
    }[item]
    a,b=BOW[item]
    for c,w in [(0,5),(3,3),(6,1)]:
        p.l(metal+str(c),[a,b,-4,6,6,-10],w)
    p.l(wrap+'0','-3 5 3 -5',4); p.l(wrap+'4','-3 5 3 -5',2)
    draw(p)
    if item=='tempered_staff':
        box=m.getbbox()
        crop=m.crop(box)
        crop.putdata([BLUE.get(c,c) for c in crop.get_flattened_data()])
        m.paste(crop,box)
    p.gem(-4,5,3)
    return (m.rotate(-angle,NN,center=(x,y)), C.rot((x+a*side,y+b),(x,y),angle),
            C.rot((x+6*side,y-10),(x,y),angle))
