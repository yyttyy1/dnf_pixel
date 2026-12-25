"""Quarry lynx | original 1px character. Screen coordinates, integer cut paper + hand-placed glints.
The hood, basket and boots are drawn in their own spaces, not warped with the torso.
"""
import csv
from pathlib import Path
from math import hypot
from PIL import Image, ImageDraw, ImageColor

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[3]
H7 = BASE.parents[1] / 'swordsman/2026-12-25/H7'
ink = {v['key']:v['hex_srgb'] for v in csv.DictReader((H7/'palette.csv').read_text('utf-8-sig').splitlines())}
ink.update(dict(zip('acnoqwxz', '#142439 #14394b #185265 #247575 #369d8d #61c8a5 #a5ebc0 #d4f9ca'.split())))
ink.update(dict(zip('ABCEFKNY', '#412339 #75353a #a55437 #d27c3a #edab4f #ffdb7b #ffefb0 #ff6d36'.split())))
ink.update(dict(zip('LMOQ', '#281b30 #553043 #985141 #ce7e50'.split())))
C = {k:ImageColor.getrgb(v)+(255,) for k,v in ink.items()}


class Art:
    def __init__(self, im, x=0,y=0):
        self.im,self.dr,self.x,self.y=im,ImageDraw.Draw(im),x,y
    def xy(self, coords):
        return [(self.x+x,self.y+y) for x,y in zip(coords[::2],coords[1::2])]
    def p(self,k,*a,edge=None):
        self.dr.polygon(self.xy(a),C[k],None if not edge else C[edge])
    def l(self,k,*a,w=1):
        self.dr.line(self.xy(a),C[k],w)
    def b(self,k,*a):
        self.dr.rectangle(self.xy(a),C[k])
    def e(self,k,*a):
        self.dr.ellipse(self.xy(a),C[k])


def pivot(im,x,y,r=5,dark=False):
    a=Art(im,x,y)
    a.e('L',-r,-r,r,r); a.e('C',1-r,1-r,r-1,r-1)
    a.e('E' if dark else 'F',1-r,1-r,r-2,r-2)
    a.b('A',-1,-1,1,1); a.l('K' if dark else 'N',2-r,3-r,3-r,2-r,1,2-r)
    a.l('E',-1,0,0,-1)


def hood(im,x,y,bend=0,eyes='open',swing=0):
    # Fired celadon ridge, chipped high ear, brass piercings and a tied quarry tag.
    a=Art(im,x,y); b=bend
    a.p('H',-17,-6,-21,-15,-20,-23,-18,-24,-8,-17,-6,-8)
    a.p('q',-16,-7,-19,-16,-19,-22,-10,-15,-9,-10)
    a.p('c',-17,-11,-18,-19,-12,-15,-10,-12); a.l('x',-20,-17,-20,-22,-19,-22,-15,-19)
    a.p('H',-21,2,-20,-6,-16,-12,-10,-16,0,-18,10,-16,18,-12,21,-6,22,4,19,12,13,17,4,19,-9,17,-18,11)
    a.p('n',-19,0,-18,-6,-13,-12,-6,-15,1,-16,12,-13,18,-8,20,-1,19,8,13,15,6,17,-9,15,-17,9)
    a.p('o',-18,-4,-12,-12,-4,-15,6,-15,16,-10,18,-4,18,1,12,9,0,14,-9,15,-18,8)
    a.p('q',-17,-4,-11,-12,-5,-14,3,-15,10,-12,10,-6,5,-1,-7,3,-17,1)
    a.p('w',-16,-7,-11,-12,-5,-14,1,-14,5,-13,-4,-11,-10,-7,-12,-5)
    a.l('x',-13,-11,-8,-14,-4,-15,1,-15); a.b('z',-10,-13,-8,-13)
    a.p('c',12,-4,14,0,10,7,4,11,1,16,11,13,16,7,18,2)
    a.p('H',2,-10,9+b,-22,20+b,-29,22+b,-29,22+b,-19,20,-12,15,-6,13,-3)
    a.p('w',4,-10,11+b,-22,20+b,-27,19+b,-18,16,-11,12,-6)
    a.p('c',7,-10,12+b,-20,19+b,-25,17+b,-17,13,-9)
    a.p('o',10,-9,14+b,-17,17+b,-21,15+b,-14,13,-10)
    a.l('x',6,-14,11+b,-22,19+b,-27); a.l('z',11+b,-22,14+b,-24)
    a.l('A',17+b,-12,22+b,-15,22+b,-18,20+b,-18,w=2)
    a.l('F',17+b,-13,21+b,-16,21+b,-17,w=2); a.l('N',16+b,-14,19+b,-16)
    # Recessed dark face, sculpted upper lip and split amber pupils.
    a.p('a',-21,0,-18,-5,-12,-8,-5,-7,0,-8,6,-6,10,-2,10,4,5,11,-3,14,-11,13,-17,10,-21,5)
    a.p('I',-19,0,-15,-5,-8,-5,-4,-2,3,-5,7,-3,8,2,5,8,-3,11,-11,10,-17,8)
    a.p('Z',-19,-1,-14,-5,-10,-5,-5,-3,2,-5,7,-3,5,3,0,6,-10,8,-18,5)
    a.l('w',-19,-6,-14,-9,-11,-9,-6,-7,-3,-8); a.l('x',-15,-9,-12,-9)
    a.p('H',-10,-10,-6,-15,-2,-10,-6,-4); a.p('F',-9,-10,-6,-13,-4,-10,-6,-6)
    a.l('N',-8,-10,-6,-12,-6,-10); a.b('C',-6,-9,-6,-8)
    if eyes=='open' or eyes=='aim':
        for u,v,wide in [(-15,1,3),(-3,0,5)]:
            a.e('B',u-1,v,u+wide,v+7); a.e('Y',u,v,u+wide,v+6)
            a.e('K',u,v,u+wide-1,v+5); a.b('N',u+1,v+1,u+2,v+3)
        if eyes=='aim':
            a.p('Z',-17,-1,-10,1,-10,3,-16,1); a.p('Z',-5,-2,5,-2,-5,3)
            a.l('F',-4,3,1,0,3,0); a.l('E',-16,1,-12,3)
    elif eyes=='dazed':
        a.l('F',-15,2,-12,5,-15,6,w=2); a.l('K',1,1,-3,4,1,6,w=2)
    elif eyes!='dead':
        a.l('F',-16,4,-13,5,-11,4); a.l('K',-4,4,0,5,3,3)
    a.l('q',-17,10,-13,13,-7,15,-1,15,4,13,9,8)
    a.b('w',-13,13,-10,13); a.l('w',5,10,8,7,9,3); a.l('x',9,0,9,2)
    a.p('o',9,9,12,5,15,6,14,9,9,13,4,14); a.l('w',6,13,10,10,11,8)
    # Ear hinge and a swinging split ribbon, no warning markers.
    a.p('A',16,3,20,5,25+swing,13,24+swing,18,21+swing,16,19+swing,20,17+swing,13)
    a.p('C',17,4,20,7,23+swing,13,23+swing,16,20+swing,14,19+swing,17)
    a.l('F',19,7,21+swing,12,21+swing,13,w=2)
    pivot(im,x+16,y+1,6)
    a.l('K',16,-1,18,1,16,3,14,1,16,-1)


def stone(index=0):
    im=Image.new('RGBA',(28,28)); a=Art(im)
    a.p('H',3,10,8,5,13,4,18,4,24,10,24,17,19,23,10,23,3,18)
    a.p('1',4,11,9,6,17,5,23,10,23,16,18,22,10,22,4,17)
    a.p('2',4,11,9,6,17,5,22,10,16,17,8,18,4,15)
    a.p('3',5,11,9,6,16,5,18,8,13,13,7,14)
    a.p('4',7,10,10,6,15,6,12,9); a.l('5',9,8,11,6,14,6)
    a.p('0',16,21,19,17,23,14,22,17,18,21)
    a.l('3',22,11,22,13); a.l('1',6,15,9,15,12,12,12,10,16,7)
    a.l('F',4,14,8,14,11,11,11,10,15,6); a.l('N',8,14,11,11,11,10)
    a.l('0',9,21,14,21); a.l('2',16,18,19,15); a.l('4',6,12,6,11)
    return im.rotate(-45*index,Image.Resampling.NEAREST) if index else im


def basket(im,x,y):
    a=Art(im,x,y)
    a.p('L',-13,-7,-5,-13,0,-12,6,-16,12,-16,16,-10,15,-6,11,17,-5,22,-13,14)
    a.p('1',1,-9,7,-15,11,-15,15,-10,15,-6,3,-3)
    a.p('3',4,-11,7,-14,11,-14,13,-11,11,-8,7,-8);a.l('4',6,-12,8,-14,10,-14)
    a.p('C',-11,-3,14,-6,10,16,-3,20,-10,17)
    a.p('E',-9,-3,8,-6,6,16,-6,19)
    for dy in (2,7,12):
        a.l('B',-5,dy+5,6,dy+2,12,dy-2,w=2);a.l('F',-4,dy+4,6,dy+1,11,dy-2)
    for xx in (-4,3,10):
        a.l('A',xx,0,xx-3,18-xx//4,w=3); a.l('E',xx,-1,xx-3,17-xx//4)
    a.p('L',-11,-6,7,-8,16,-12,17,-5,7,1,-11,3)
    a.p('E',-10,-4,7,-6,15,-10,15,-6,7,-1,-10,1)
    a.l('K',-8,-4,7,-6,15,-10);a.l('F',-5,-3,6,-4,13,-8)
    a.l('A',-4,19,6,17,11,13,w=3);a.l('F',-4,18,6,16,10,13)
    a.b('N',5,-6,7,-5)


def rod(im,start,end,width,near):
    # Split dark core, barrel, edge and worn streak.
    a=Art(im); x,y=start; dx,dy=end[0]-x,end[1]-y
    d=max(hypot(dx,dy),1); ox,oy=round(-dy*2/d),round(dx*2/d)
    if ox+oy>0:ox,oy=-ox,-oy
    for k,w in [('L',width+2),('M',width),('O' if near else 'B',width-3)]:
        a.l(k,*start,*end,w=w)
        for u,v in (start,end):a.e(k,u-w//2,v-w//2,u+w//2,v+w//2)
    a.l('Q' if near else 'C',x+ox,y+oy,end[0]+ox,end[1]+oy,w=2)


def leg(im,hip,foot,near):
    x,y=foot; knee=(round((hip[0]+x)/2)-4,(hip[1]+y-5)//2)
    rod(im,hip,knee,10,near);rod(im,knee,(x,y-7),9,near);pivot(im,*knee,4,not near)
    a=Art(im,x,y-1)
    a.p('H',-11,-1,-11,-5,-7,-8,-5,-11,5,-11,6,-2,5,0,-8,0)
    a.p('U',-10,-3,-7,-6,-4,-8,4,-8,5,-3,3,-2,-8,-2)
    a.p('T' if near else 'U',-10,-4,-7,-7,-3,-6,-4,-3,-10,-3)
    a.l('R' if near else 'T',-9,-5,-7,-6,-5,-6);a.l('C',-8,-1,3,-1)
    a.b('C',-4,-10,4,-8);a.l('F' if near else 'E',-4,-10,3,-10);a.b('K' if near else 'F',-3,-9,-2,-8)


def coat(im,x,y):
    a=Art(im,x,y)
    a.p('H',-16,-8,-12,-15,9,-15,15,-8,12,4,16,12,10,16,-6,16,-16,13,-14,3)
    a.p('c',-14,-7,-11,-12,11,-12,12,6,14,11,10,14,-8,14,-14,11,-11,0)
    a.p('o',-13,-7,1,-10,-6,3,-6,12,-13,10,-11,2)
    a.p('n',0,4,8,4,11,12,3,14)
    a.l('w',-13,11,-5,13,8,13); a.l('q',-12,9,-5,11,7,11)
    a.l('A',-12,-6,9,5,w=6);a.l('C',-12,-7,9,4,w=4);a.l('F',-11,-8,8,2)
    a.l('L',-11,4,11,4,w=5);a.l('O',-11,3,11,3,w=2);pivot(im,x-5,y+4,4)
    a.p('L',-19,-9,-17,-15,13,-17,16,-9,8,-6,-8,-2)
    a.p('C',-17,-10,-16,-14,12,-15,12,-10,4,-7,-8,-4)
    a.p('F',-16,-9,-14,-12,5,-11,-8,-6); a.l('K',-16,-10,-8,-7,1,-9)


def arm(im,s,e,g,near,opened=False):
    rod(im,s,e,9,near);rod(im,e,g,10,near);pivot(im,*s,6,not near);pivot(im,*e,5,not near)
    x,y=g;a=Art(im,x,y)
    a.e('L',-7,-7,7,6);a.e('C' if near else 'B',-6,-6,6,5);a.e('E' if near else 'C',-6,-5,4,3)
    a.l('F',-6,-2,-4,-5,2,-5,w=2);a.b('K',-4,-5,-2,-4)
    if opened:
        for yy,xx in [(-4,-10),(0,-11),(4,-8)]:
            a.l('L',-3,yy,xx,yy-2,w=5);a.l('F',-3,yy,xx,yy-2,w=3);a.l('K',xx,yy-3,xx+3,yy-2)
    else:
        a.l('A',-6,0,-2,0,-1,-1);a.l('B',-6,3,-2,3)
        a.l('F',-5,1,-3,1);a.l('E',-4,4,-2,4)


def actor(body=(64,83),head=(60,62),far=(40,93),elbow=(86,91),hand=(70,98),
          feet=((54,116),(75,116)),eyes='open',swing=0,bend=0,pack=0,openhand=False,rock=None):
    im=Image.new('RGBA',(128,128)); x,y=body
    leg(im,(x-6,y+7),feet[0],False);leg(im,(x+6,y+7),feet[1],True)
    arm(im,(x-10,y-4),((x+far[0])//2-7,(far[1]+y)//2-4),far,False)
    basket(im,x+23,y-4+pack);coat(im,x,y)
    hood(im,*head,bend,eyes,swing)
    arm(im,(x+10,y-4),elbow,hand,True,openhand)
    thumb=Image.new('RGBA',im.size)
    if rock:
        a=Art(thumb,*hand)
        a.p('L',-6,2,-9,-3,-8,-6,-5,-6,-3,-3,0,-4,3,-6,5,-5,4,1,1,3)
        a.p('E',-5,1,-8,-3,-7,-5,-6,-5,-3,-2,0,-2,3,-5,4,-4,3,0,0,2)
        a.l('K',-7,-4,-5,-2,-4,-2);a.l('F',0,-2,3,-4)
    return im,thumb


if __name__=='__main__':
    for folder in ('props','frames','review'): (BASE/folder).mkdir(exist_ok=True)
    for i in range(8):stone(i).save(BASE/f'props/stone_{i:02}.png')
    im,_=actor(); im.save(BASE/'frames/idle_00.png')
    im.resize((512,512),Image.Resampling.NEAREST).save(BASE/'review/idle-4x.png')
