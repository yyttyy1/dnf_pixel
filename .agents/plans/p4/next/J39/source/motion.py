"""J39 costume mapping, pivots in pixel centres, and hand-keyed pose tracks."""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
AG = OUT.parents[3]
REF = AG / 'art/production-v1/npc-v01'
TMP = AG / 'tmp/p4-j39/volume'
COUNT = 24
TICK = 120
CAST = {
    '01A': ('smith','严砧',903,220,'肩扛换力', [0,5,10,14,18,22]),
    '02B': ('bard','栖笛',790,465,'三弦轻拨', [0,4,7,9,13,17]),
    '03B': ('granny','桂婆婆',600,608,'扶杖荐药', [0,5,8,12,16,20]),
    '04A': ('mage','璃灯',1244,327,'腕转弦月', [0,4,8,12,15,19]),
    '05B': ('mayor','庄伯',603,399,'垂首阅簿', [0,4,7,11,14,18]),
    '06B': ('guard','青棠',756,676,'按鞘巡街', [0,4,8,12,16,20]),
}

# top to bottom. A costume can replace geometry independently of action channels.
# slot, ORA layer (0 = front), bone name, pivot x/y, optional pixel-selection mask
def boots(layer, midpoint):
    return [('boot.L', layer, 'foot.L', midpoint-6, 55, lambda x,y:x<midpoint),
            ('boot.R', layer, 'foot.R', midpoint+6, 55, lambda x,y:x>=midpoint)]

def braid(x,y):
    if y<30:return True
    if y>53:return False
    return x >= (41,41,41,42,42,43,43,44,44,45,45,45,46,46,47,47,47,48,48,47,48,49,50,51)[y-30]

def curls(x,y):
    if y<33:return True
    if y>=42:return False
    return x < 25-(y-33)//2 or x > min(34,27+(y-33)*2)

SLOTS = {
    '01A': [('glove',0,'load',21,34),('beard',1,'head',32,35),('apron',2,'torso',32,46),
            *boots(3,32), ('hammer',4,'load',21,34)],
    '02B': [('pluck',0,'hand',37,40), ('lyre',1,'instrument',6,40),('bob',2,'head',32,32),
            ('jacket',3,'torso',33,46), *boots(4,31),
            ('braid',5,'plait',40,25,braid),
            ('cape',5,'torso',33,46,lambda x,y:not braid(x,y))],
    '03B': [('bottle',0,'wrist',12,39,lambda x,y:x<30),('cane',0,'cane',45,57,lambda x,y:x>=30),
            ('scarf',1,'head',31,36),('fringe',2,'head',31,36),
            ('sleeve',3,'offer',22,42,lambda x,y:x<=21 and y<=47),
            ('dress',3,'torso',32,48,lambda x,y:x>21 or y>47),
            ('pack',4,'pack',40,42),*boots(5,32)],
    '04A': [('staff',0,'wrist',48,40,lambda x,y:x>=40), ('pin',0,'torso',32,47,lambda x,y:x<40),
            ('hat',1,'hat',26,21), ('locks',2,'head',31,33), ('velvet',3,'torso',32,47),
            *boots(4,32),('curls',5,'curls',30,25,curls),
            ('train',5,'torso',32,47,lambda x,y:not curls(x,y))],
    '05B': [('ledger',0,'read',40,40), ('key',1,'key',14,40),('temples',2,'head',31,33),
            ('sash',3,'torso',32,46),*boots(4,31)],
    '06B': [('forearm',0,'press',28,43), ('sword',1,'press',28,43),('temples',2,'head',31,32),
            ('coat',3,'torso',32,46), *boots(4,32), ('tie',5,'ribbon',38,13)],
}
# slot, contact / tip on an occupied pixel. For the staff and blade both hands are explicit.
SOCKETS = {
    '01A': {'grip':('glove',21,34),'haft':('hammer',24,33),'tip':('hammer',7,24)},
    '02B': {'grip':('lyre',6,40),'pluck':('pluck',20,37),'tip':('pluck',19,36)},
    '03B': {'grip':('bottle',12,39),'support':('cane',39,44),'tip':('bottle',11,29),'ground':('cane',45,57)},
    '04A': {'grip':('staff',48,40),'tip':('staff',56,23)},
    '05B': {'grip':('ledger',34,46),'ring':('key',15,40),'tip':('key',8,54)},
    '06B': {'grip':('forearm',28,43),'support':('sword',17,42),'tip':('sword',57,42)},
}

def tween(frame, *keys):
    points = [(0,0), *keys, (24,0)]
    for (start,a), (end,b) in zip(points,points[1:]):
        if start <= frame <= end:
            return a + (b-a) * (frame-start)/(end-start)
    raise ValueError(frame)

def pose(tag, f):
    """dx, dy (integer px), clockwise roll, yaw, out-of-plane travel."""
    def k(*pts): return tween(f,*pts)
    def p(x=0,y=0,r=0,yaw=0,z=0): return round(x),round(y),round(r,2),round(yaw,2),round(z,2)
    if tag=='01A':
        # The head leads; the weight stalls over the trailing shoulder then drops twice.
        h=k((2,0),(5,-1),(7,-1),(10,2),(12,2),(14,0),(16,1),(19,0),(22,0))
        body=k((3,0),(6,-1),(8,-1),(11,1),(13,1),(15,0),(17,1),(20,0))
        tilt=k((3,0),(6,3),(7,3),(10,-4),(12,-4),(15,2),(17,-1.5),(20,0))
        return dict(load=p(max(h,0)*.5,h,tilt,tilt*.6,-h*.25),torso=p(body*.8,body),
                    head=p(body*.8,k((2,0),(4,-1),(7,-1),(10,1),(13,1),(14,0),(17,1),(20,0)),0,body*3))
    if tag=='02B':
        reach=k((2,0),(4,2),(7,-3),(8,-3),(10,1),(11,1),(13,-2),(15,-2),(18,0),(21,0))
        sweep=k((2,0),(5,6),(8,-6),(10,3),(13,-5),(15,-4),(18,0),(22,0))
        nod=k((3,0),(7,1),(8,1),(11,0),(13,1),(15,1),(18,-1),(20,-1),(23,0))
        sway=k((5,0),(9,5),(11,3),(12,-2),(15,4),(17,4),(20,-3),(23,0))
        return dict(instrument=p(),hand=p(reach,0,sweep,-sweep*.7,-reach*.3),
                    torso=p(0,nod*.6),head=p(0,nod,0,2*nod),plait=p(0,nod*.6,sway,sway*.4))
    if tag=='03B':
        show=k((2,0),(4,-3),(8,18),(10,18),(12,15),(14,18),(16,16),(20,0),(21,-2))
        nod=k((3,0),(6,1),(8,-1),(12,-1),(14,0),(16,-1),(20,0))
        return dict(cane=p(),offer=p(-show*.055,0,show,show*.24,show*.035),wrist=p(0,-show*.17,show*.18,show*.14,show*.035),
                    head=p(-show*.05,nod,0,-show*.18),torso=p(-show*.05,0),pack=p(0,nod*.65))
    if tag=='04A':
        twist=k((1,0),(4,3),(8,-8),(10,-8),(13,-3),(15,3),(18,-4),(20,-2),(23,0))
        drift=k((3,0),(6,-1),(8,-1),(11,0),(14,1),(16,1),(18,0),(22,0))
        hat=k((5,0),(9,-3),(11,-3),(15,2),(17,2),(20,-1),(22,0))
        curls=k((4,0),(7,3),(11,5),(14,0),(17,-5),(19,-3),(22,0))
        return dict(wrist=p(0,min(0,drift),twist,-twist*1.5,twist*.2),torso=p(0,drift),head=p(0,drift,0,-drift*2),
                    hat=p(0,min(1,max(0,drift)),hat,-hat),curls=p(0,drift,curls,curls*.4))
    if tag=='05B':
        read=k((2,0),(5,2),(7,3),(12,3),(14,2),(17,0),(21,0))
        glance=k((2,0),(5,1),(7,2),(11,2),(13,1),(14,0),(16,-1),(18,-1),(20,0))
        swing=k((3,0),(7,8),(10,-5),(13,3),(16,-7),(19,4),(22,-2))
        return dict(read=p(-read*.33,-read,read*1.2,-read),head=p(-glance*.55,glance,-glance*1.3,-2*glance),
                    torso=p(0,glance*.4),key=p(0,-1 if swing <= -4 else 0,swing,swing*.5))
    if tag=='06B':
        lean=k((2,0),(5,-1),(8,-1),(11,0),(15,1),(18,1),(22,0))
        watch=k((1,0),(4,-2),(7,-2),(9,-1),(12,0),(14,2),(17,2),(19,1),(22,0))
        press=k((3,0),(5,2),(8,2),(10,1),(12,0),(15,0),(17,1),(20,0))
        lag=k((3,0),(7,-5),(11,0),(16,6),(19,3),(22,-2))
        return dict(press=p(lean,press,-1.7*press,lean*2),head=p(watch,lean*.6,0,watch*3.5),
                    torso=p(lean,press*.4),ribbon=p(lean,lean*.6,lag,lag))
    raise KeyError(tag)
