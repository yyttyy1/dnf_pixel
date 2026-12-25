"""Pose study for the offline comparison. Read our own B1 parts; do not export game frames."""
from pathlib import Path
import math, json, sys
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp/sword-motion-runtime'
ART = HERE.parents[2] / 'art/swordsman/2026-12-25/motion-v06'
sys.path.insert(0, str(ART / 'walk'))
from walk import (head, expr, vest, belt, leg, moved, arm, fist, stroke, xy,
                  line, over, empty, C)

# grip x/y; sword pitch (positive down); shoulder lean and sink; support; free arm.
# All figures use the 256x192 actor board and the same sole line, never the tip as origin.
KEYS = {
    'rest': (134,145,24,0,0,'norm','ready'),
    'set': (137,134,-13,2,1,'norm','ready'),
    'brace': (130,141,11,1,5,'wide','guard'),
    'coil': (120,141,170,-5,4,'wide','guard'),
    'wait': (117,143,175,-7,5,'wide','guard'),
    'turn': (143,135,173,3,3,'wide','guard'),
    'edge': (158,133,0,8,1,'wide','back'),
    'carry': (162,130,-16,10,1,'wide','back'),
    'back': (143,143,165,6,5,'wide','back'),
    'pull': (130,145,154,1,3,'wide','back'),
    'low': (151,152,22,7,7,'wide','back'),
    'dip': (136,153,19,2,9,'wide','guard'),
    'up': (166,120,-53,5,-1,'norm','back'),
    'high': (165,110,-71,-2,-3,'norm','back'),
    'block': (156,133,-68,-2,4,'wide','guard'),
    'resist': (153,136,-63,-5,6,'wide','guard'),
    'point': (129,132,0,-3,1,'norm','guard'),
    'jab': (158,132,0,6,2,'norm','back'),
    'thrust': (171,137,-2,14,6,'rush','back'),
    'rush': (122,145,164,12,6,'rush','guard'),
    'run': (120,142,177,11,4,'step','guard'),
    'spring': (131,150,163,5,9,'wide','guard'),
    'float': (143,132,9,1,0,'air','back'),
    'tuck': (130,131,179,-4,3,'tuck','guard'),
    'fall': (166,119,70,4,2,'air','guard'),
    'plant': (161,117,86,3,5,'wide','guard'),
    'land': (158,145,30,11,10,'wide','back'),
    'over': (165,101,-76,-2,0,'tuck','guard'),
    'cut': (163,122,-28,8,0,'air','back'),
    'slash': (155,139,23,4,1,'tuck','back'),
    'rise': (166,109,-67,1,-1,'air','back'),
    'reach': (117,143,165,3,3,'wide','reach'),
    'grip': (116,140,172,9,4,'wide','grab'),
    'burst': (122,138,176,11,2,'rush','burst'),
    'mark': (159,117,84,-2,2,'norm','guard'),
    'seal': (153,125,-42,0,1,'norm','guard'),
    'focus': (149,137,-28,-3,4,'norm','guard'),
    'lean': (147,141,5,-5,1,'tuck','guard'),
}


def steel(hand, deg):
    """Finite tapered blade projected on the pixel grid for arbitrary swings."""
    a = math.radians(deg)
    dx, dy = math.cos(a), math.sin(a)
    def p(s, n=0):
        return xy((hand[0] + dx*s - dy*n, hand[1] + dy*s + dx*n))
    blade = empty()
    for k,w in [('0',5),('6',3),('9',1)]:
        line(blade, k, p(-13), p(6), w)
    for n in range(-4,5):
        for s in range(8,128):
            x,y = p(s/2, n)
            u = (x-hand[0])*dx + (y-hand[1])*dy
            v = (y-hand[1])*dx - (x-hand[0])*dy
            width = min(3.7, (64-u)*.36)
            if 4 <= u <= 63.4 and abs(v) < width:
                key='0' if abs(v) > width-.95 else '0543210'[min(6,max(0,round(v)+3))]
                blade.putpixel((x,y), C[key])
    blade.putpixel(p(63), C['0'])
    for key,r in [('0',2),('2',1),('4',0)]:
        stroke(blade, p(6,-7), p(6,7), r, key)
    return blade, p(63)


def pose(gx, gy, angle, lean, sink, stance, free):
    hipx = 128 + round(lean*.38)
    hipy = 143 + sink
    # Heel support differs on lunges. Air poses fold one shin without shortening the trunk.
    offsets = {
        'norm': ((-14,0), (10,0)), 'wide': ((-22,0), (16,0)),
        'rush': ((-27,3), (24,0)), 'step': ((-20,12), (13,0)),
        'air': ((-15,13), (6,3)), 'tuck': ((-18,8), (10,17)),
    }[stance]
    legs = []
    for side, (dx, lift) in zip(('R','L'), offsets):
        heel = 128 + dx, (180 if side=='R' else 179) - lift
        ball = heel[0] + 11, heel[1]
        hip = (hipx+(-4 if side=='R' else 4),hipy+4)
        knee = (round((hip[0]+heel[0])/2)+4+sink//2+lift//2,
                161+sink//3-lift)
        legs.append(leg(side,heel,ball,knee,hip)[0])
    offhand = {'ready':(146,144),'back':(113,138),'guard':(144,128),
               'reach':(153,135),'grab':(162,130),'burst':(169,124)}[free]
    offhand = (offhand[0]+lean,offhand[1]+sink)
    left = (136+lean,125+sink)
    right = (123+lean,125+sink)
    def limb(start, end, front):
        elbow = (round((start[0]+end[0])/2)-(4 if front else 1),
                 round((start[1]+end[1])/2)+ (8 if end[1] < 138 else 5))
        if elbow == end: elbow=(elbow[0]-2,elbow[1])
        return arm(start,elbow,end,front)
    torso = empty()
    for y in range(116,146):
        t = min(1,max(0,(y-124)/18))
        torso.paste(vest.crop((0,y,256,y+1)),(round((1-t)*lean+t*(hipx-128)),y+sink))
    hand = (gx,gy)
    blade,tip=steel(hand,angle)
    face=over(moved(head,lean,sink),moved(expr,lean,sink))
    body=over(limb(left,offhand,False),fist(offhand,False),legs[1],legs[0],torso,
              moved(belt,hipx-128,sink),limb(right,hand,True))
    # Keep the upward guard in front of the body, but behind the cheek.
    art=over(body,blade,face,fist(hand,True)) if gy>=122 else over(body,face,blade,fist(hand,True))
    return art, hand, tip


def collect():
    bank={key:pose(*args) for key,args in KEYS.items()}
    grand=[]
    data=json.loads((ART/'grand/anchors.json').read_text('utf8'))['frames']
    for row in data:
        t=row['t_ms']
        name=f'g{t}'
        j=row['joints_px']
        path=ART/'grand/frames'/f'{t:04}.png'
        bank[name]=(Image.open(path).convert('RGBA'),j['Grip_Main'],j['Tip'])
        grand.append((t,name,0,0))
    return bank,grand


def contact_sheet(bank):
    TMP.mkdir(exist_ok=True,parents=True)
    page=Image.new('RGB',(6*214, 162*((len(KEYS)+5)//6)),'#354d62')
    d=ImageDraw.Draw(page)
    for i,key in enumerate(KEYS):
        im,grip,tip=bank[key]
        x,y=214*(i%6),162*(i//6)
        d.line((x,y+146,x+213,y+146),'#71919c')
        page.paste(im,(x-21,y-34),im)
        d.text((x+3,y+3),key,'white')
    page.save(TMP/'poses.png')


if __name__=='__main__':
    contact_sheet(collect()[0])
