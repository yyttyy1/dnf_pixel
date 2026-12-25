"""E1 / Ridge striker. Original indexed pixel drawings, in local integer coordinates.

Native -X forward, world +Y down. All paths run directly on the 128x128 grid.
The local shear on helmet plates is a stepped side turn, never an image rotation.
"""
from PIL import Image, ImageDraw

COLORS = dict(zip('HIUT0abcde12345678xyzXYZ!+-*', '''
242333 2c3249 413f5d 585d71 3c3946
462839 6b3540 975043 bf7144 e49856
553041 804035 ab5838 d2753e e99848 f8bd60 ffde8a fff3e1
75283b bc3940 f15a41 164556 167377 3ecdb4 b3ffcb 0f181f 293741 465061
'''.split(), strict=True))
P = {i:bytes.fromhex(c) for i,c in COLORS.items()}
P = {i:tuple(c)+(255,) for i,c in P.items()}

class Ink:
    def __init__(self, image, x,y, tilt=0):
        self.im = image
        self.x,self.y,self.tilt = x,y,tilt
        self.draw = ImageDraw.Draw(image)
    def p(self,x,y):
        return self.x+x, self.y+y-round(x*self.tilt/20)
    def path(self,c,*xy):
        self.draw.polygon([self.p(x,y) for x,y in zip(*[iter(xy)]*2)], fill=P[c])
    def line(self,c,*xy):
        self.draw.line([self.p(x,y) for x,y in zip(*[iter(xy)]*2)], fill=P[c])
    def stamp(self,x,y,m):
        for j,row in enumerate(m.strip().split()):
            for i,k in enumerate(row):
                if k!='.': self.im.putpixel(self.p(x+i,y+j),P[k])

def crown(im, x, y, tilt, flap, eye):
    # Tie at the helmet's rear, then a short double pennon.
    q=Ink(im,x,y,tilt)
    u,v=q.p(17,-10)
    t=Ink(im,u,v,flap)
    t.path('H',-4,-2,2,-5,8,-7,13,-7,19,-5,24,-5,20,-2,15,-1,19,3,23,4,18,6,13,6,6,3,4,2,-3,3)
    t.path('x',0,-3,9,-6,14,-6,18,-4,12,-3,17,3,19,4,12,4,6,1,1,1)
    t.path('y',1,-2,9,-6,13,-6,19,-4,12,-4,7,-2,12,2,15,3,9,2)
    t.line('z',6,-4,9,-5,14,-5)
    t.line('z',6,-2,10,1,12,1)
    # Blackened wood cheeks, cutaway mask, jaw and two brass lower fangs.
    f,l,s=q.path,q.line,q.stamp
    f('H',-23,0,-21,8,-18,14,-12,17,0,19,12,16,19,8,21,-2)
    f('b',-19,5,-16,13,-9,16,-2,16,5,12,13,6)
    f('c',-17,6,-14,14,-11,15,-10,11,-7,11,-6,16,-3,16,-1,11,3,8)
    l('d',-13,11,-13,13,-12,13)
    l('a',-9,11,-8,16)
    l('a',-3,10,-3,13,-4,15)
    f('+',-21,-1,-20,7,-16,10,-4,11,6,7,11,1)
    if eye!='off':
        f('X',-20,1,-20,5,-18,8,-15,8,-15,3)
        f('X',-11,3,-10,8,-8,9,-3,9,2,5,3,0)
        if eye=='pin':
            l('Z',-19,6,-16,6); l('Z',-10,7,-6,7,-3,6)
        elif eye=='shut':
            l('U',-19,6,-16,7); l('U',-10,7,-5,7,-2,5)
        else:
            s(-19,3,'Z.. ZZ. Z!Z .ZZ')
            s(-10,2,'.......Z ....ZZZZ .ZZZ!!Z. Z!!!!Z.. .Z!!Z... ..ZZ....')
            if eye=='flare':
                s(-11,3,'....ZZZZ ZZZ!!!!Z Z!!!!!!Z .Z!!!!Z. ..ZZZZ..')
    # Near cheek: three overlapping staves and a copper hinge.
    f('H',5,1,19,-3,23,7,19,6,20,11,14,10,15,14,6,13,1,10)
    f('b',10,4,17,0,20,5,13,4,17,9,10,8,12,12,6,11,4,9)
    l('d',15,3,19,4); l('c',11,6,15,8);l('d',6,9,8,10,11,10)
    s(2,0,'''...HHHH... .HH6544HH. .H76bb33H. H75aHHb32H H63H65Ha2H H43H43Ha2H H33bHHb21H .H223321H. ..H1121H.. ...HHHH...''')
    # The bell-shaped dome. Highlights follow the seam rather than the silhouette.
    f('H',-24,-2,-21,-8,-18,-13,-13,-17,-8,-19,0,-20,7,-19,14,-16,18,-12,21,-6,22,-1,8,-1,-13,4)
    f('2',-22,-2,-19,-9,-12,-15,-7,-18,3,-18,11,-16,17,-11,20,-5,20,-2,-12,2)
    f('3',-20,-4,-17,-11,-13,-15,-7,-17,3,-18,12,-15,15,-12,17,-8,8,-8,4,-5,-12,-1)
    f('4',-18,-7,-15,-13,-9,-16,-5,-18,3,-18,11,-15,13,-12,6,-13,11,-10,-3,-9,-7,-5)
    f('5',-16,-9,-12,-14,-6,-17,2,-17,8,-15,1,-15,-6,-13,-11,-8)
    f('6',-13,-11,-10,-14,-3,-17,1,-17,-5,-15,-9,-11)
    l('7',-9,-14,-5,-16,-3,-16)
    l('6',-3,-11,1,-12,5,-12)
    l('5',13,-12,15,-10,15,-9)
    l('2',0,-17,4,-15,6,-13,8,-9)
    l('6',0,-18,4,-16,7,-13,9,-9)
    # Ridge cap and two small rivets.
    s(-6,-23,'''..HHHHHH... .H765543H.. H75433221H. H32111223H. .H344443HH. ..HHHHHH...''')
    f('H',-24,-5,-16,-4,-12,-3,-2,-6,12,-8,21,-7,24,-3,24,0,9,-1,2,0,-12,5,-22,2,-26,1)
    f('3',-24,-3,-13,-1,0,-5,12,-7,20,-6,22,-2,8,-2,1,-1,-12,3,-24,0)
    f('5',-23,-3,-13,-1,0,-5,12,-7,19,-6,20,-5,10,-5,2,-4,-12,1,-21,-1)
    l('7',-8,-2,0,-5,5,-6);l('6',8,-6,14,-6)
    l('2',-12,3,-1,0,5,-1)
    s(10,-5,'a66a a74a .aa.');s(17,-5,'65 32')
    # The projecting wedge is a blunt bell striker, its forward corner chipped.
    f('H',-31,-16,-27,-13,-23,-12,-19,-13,-15,-17,-11,-17,-9,-13,-7,-8,-10,0,-11,5,-15,7,-16,1,-26,-4,-30,-9)
    f('3',-29,-12,-23,-10,-19,-11,-15,-15,-12,-15,-9,-8,-12,1,-14,4,-15,-1,-25,-5)
    f('5',-28,-11,-23,-10,-18,-11,-15,-15,-13,-15,-14,-7,-16,-3,-24,-6)
    f('6',-28,-12,-23,-10,-18,-11,-16,-13,-18,-7,-24,-7)
    l('7',-28,-12,-24,-10,-21,-10);l('8',-19,-11,-16,-14)
    l('7',-15,-13,-15,-8,-17,-5);l('4',-12,-13,-11,-9,-13,-3)
    l('2',-25,-5,-15,-2,-14,3)
    s(-18,-8,'..a.. .a7a. a787a .a6a. ..a..')

def beam(im,a,b,r):
    x,y=a; u,v=b
    dx,dy=u-x,v-y
    d=max(1,(dx*dx+dy*dy)**.5)
    l=Ink(im,x,y).path
    def slat(c,i,j):
        a,b=round(dy*i/d),-round(dx*i/d)
        k,h=round(dy*j/d),-round(dx*j/d)
        l(c,a,b,k,h,dx+k,dy+h,dx+a,dy+b)
    slat('H',-r,r);slat('a',1-r,r-1); slat('c',1-r,0); slat('d',2-r,2-r)

def leg(im,hip,shoe,knee,far):
    x,y=shoe
    beam(im,hip,knee,7);beam(im,knee,(x,y-(8 if hip[1]>=99 else 6)),6)
    k=Ink(im,*knee)
    k.stamp(-7,-5,'''
    ...HHHHHH... ..HcdddcbHH. .HdbbaaabbH. HcbHUIIHaabH HcaITTIHaabH HbaIUIIHaabH
    HbaHHHHHaabH .HbbbaaaabH. ..HHHHHHHH..
    ''')
    q=Ink(im,x,y)
    f=q.path
    f('H',-10,-7,-6,-9,-5,-12,4,-12,7,-10,8,-2,6,-1,-11,-1,-12,-4)
    f('a',-10,-6,-4,-9,-4,-11,3,-11,5,-9,6,-3,-10,-3)
    f('c',-10,-5,-5,-8,-3,-8,0,-5,4,-5,4,-4,-10,-4)
    q.stamp(-10,-8,'...ddbb... .dedcbbba. ddcbbabbaa cbbaaaabba')
    q.stamp(-5,-11,'3455543322 2334322211 ..aaaaa...');q.line('I',-9,-2,5,-2)
    q.stamp(3,-7,'a4a 462 a2a')

def hand(im,shoulder,elbow,fist,far):
    beam(im,shoulder,elbow,7);beam(im,elbow,fist,7)
    q=Ink(im,*fist)
    # Hewn wood cuff, warm band, three articulated knuckles.
    q.stamp(-11,-10,'''
    ......HHHHHHHHH...... .....HedddccccaHH.... ....HddcbbbbbbbbbH...
    ...HbaaaaaaaaabbbbH.. ..H7666555544321aaH.. ..H643333332221abbaH.
    ..H22221111111aabccaH ..HaaaaHHHaaaabcbccaH .HcdccHddcHccaacbcbaH
    HeddcbHddbHddcHaabaaH HddcbaHcbbHccbHaabbaH HcbbaaHbbaHbbaHaabaaH
    HbbbaaaaaaaaaaHaaaHH. HbaaaHbbbHHbbaHaaH... HaaaaHaaaHaaaaHaH....
    .HHHHHHHHHHHHHHH.....
    ''')
    if not far:
        q.stamp(2,-3,'..HHHH.. .HedddH. HdddbbcH HdcbaacH HcbaaaaH .HaaaaH. ..HHHH..')

FAR = {P[a]:P[b] for a,b in zip('edcba65432','dcbaa43211')}

def breast(im,hip,chest):
    x,y=hip; u,v=chest
    beam(im,hip,chest,14)
    d=Ink(im,x,y)
    f,l=d.path,d.line
    f('H',-14,-7,13,-7,19,4,14,6,11,5,5,8,-5,8,-12,6,-16,6,-18,3)
    f('b',-13,-6,12,-5,16,3,10,4,5,6,-6,6,-16,3)
    f('c',-12,-5,4,-5,5,4,-4,6,-14,3)
    l('d',-15,2,-6,4,5,3);l('a',-8,-3,-10,5);l('a',2,-3,3,5)
    l('H',8,-3,11,5);l('a',-3,-3,-4,5)
    f('H',-14,-10,13,-10,14,-4,4,-1,-10,-1,-15,-3)
    f('x',-13,-8,12,-8,12,-5,-4,-2,-13,-4)
    l('y',-13,-7,-6,-5,10,-7)
    d.stamp(-10,-8,'H65554H H6aab3H H43b32H H32221H .HHHHH.')
    q=Ink(im,u,v)
    q.path('H',-16,-7,12,-8,13,3,7,7,-6,10,-16,5,-18,1)
    q.path('x',-15,-5,10,-6,9,3,-5,8,-14,4,-16,0)
    q.line('y',-16,0,-11,3,-5,4,5,1)
    q.line('z',-14,0,-11,2,-8,2)

def pauldron(im,x,y):
    d=Ink(im,x,y)
    f,l=d.path,d.line
    f('H',-11,-6,-5,-11,5,-11,12,-6,15,4,10,4,12,8,7,9,-6,11,-11,7,-12,2)
    f('b',-10,-4,-4,-9,4,-9,11,-5,12,2,7,2,10,7,-4,9,-9,6)
    f('c',-8,-4,-4,-9,4,-9,9,-5,10,0,-7,3)
    f('d',-6,-7,4,-9,7,-6,2,-6,4,-4,-6,-2)
    l('a',-8,6,-4,5,10,2);l('d',1,3,9,1);l('c',1,7,7,6)
    l('e',-5,-8,4,-9); l('a',3,-8,7,-4,8,-1)
    d.stamp(-10,-6,'''
    .....HHHHH..... ...HH765544H... ..H76cbbba43H.. .H65bbaaaab32H.
    .H6baH765Hab2H. H65bH55a43Hbb2H H5caH4aHb2Hab2H H4baH3bc22Hab2H
    H3bbHa2221Hab1H H2bbaHHHHHabb1H .H3bbaaaaabb2H. .H22bbbbabb21H.
    ..H322222221H.. ...HH11111HH... .....HHHHH.....
    ''')

def draw(p):
    head,hip,far,near,left,right,eye=p
    x,y,tilt,flap=head
    chest=(round((hip[0]+x*2)/3),min(y+18,99))
    shoulder,elbow,fist=right
    img=Image.new('RGBA',(128,128))
    leg(img,hip,*far,True)
    if eye!='off' or y<85: hand(img,*left,True)
    img.putdata([FAR.get(c,c) for c in img.get_flattened_data()])
    leg(img,hip,*near,False)
    breast(img,hip,chest)
    crown(img,x,y,tilt,flap,eye)
    hand(img,*right,False)
    pauldron(img,*shoulder)
    return img

BASE = ((61,54,0,-3),(64,90),((51,115),(48,101)),((78,116),(73,101)),
        ((49,73),(40,80),(39,91)),((81,73),(87,83),(84,95)),'open')
