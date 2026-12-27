"""Pixel drawings in local part coordinates. Facing left; the two axles always touch y=115."""
from math import sin, cos, pi
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
COLORS = '''19182c 2c243d 493247 734047 b9553a e17e3c ffaf46 ffdb72 fff2bf
            192638 263956 385175 557693 83acb8 b9dbd4 254452 22626b 268786
            42beb0 82f1cd e8ffe2 7b283c ce3641 ff6350 ffa669 fffff1'''.split()
PALETTE = [tuple(bytes.fromhex(c)) for c in COLORS]


class Part:
    def __init__(self, canvas, x=0, y=0):
        self.d = ImageDraw.Draw(canvas)
        self.x, self.y = x, y

    def at(self, pts):
        return [(self.x + x, self.y + y) for x, y in zip(pts[::2], pts[1::2])]

    def p(self, c, *pts):
        self.d.polygon(self.at(pts), fill=PALETTE[c])

    def line(self, c, *pts, w=1):
        self.d.line(self.at(pts), fill=PALETTE[c], width=w)

    def r(self, c, x, y, x1, y1):
        self.d.rectangle(self.at([x,y,x1,y1]), fill=PALETTE[c])

    def disk(self, c, x, y, r):
        self.d.ellipse(self.at([x-r,y-r,x+r,y+r]), fill=PALETTE[c])

    def bolt(self, x, y):
        self.disk(0, x,y,2)
        self.disk(5, x,y,1)
        self.r(8, x-1,y-1,x,y-1)


def wheel(a, radius, angle, open_core=False):
    r = radius
    a.disk(0,0,0,r)
    a.disk(11,0,0,r-2)
    a.disk(13,-1,-1,r-3)
    a.disk(10,0,1,r-3)
    a.disk(0,0,0,r-5)
    for i in range(6):
        theta = angle + i*pi/3
        x, y = round((r-5)*cos(theta)), round((r-5)*sin(theta))
        a.line(12 if i%2 else 11, 0,0,x,y,w=3)
        a.line(13,x,y,x-1,y-1)
    a.disk(0,0,0,r//2)
    a.disk(17 if open_core else 5,0,0,r//2-1)
    a.disk(20 if open_core else 7,0,-1,r//2-2)
    a.disk(16 if open_core else 3,0,1,r//2-3)
    a.disk(0,0,0,2)
    a.r(19 if open_core else 6,-1,-1,0,0)


def hook(a):
    # A broken C hook, open on the right. Dark inner bevel distinguishes it from a coil.
    a.p(0,-4,0, 4,0, 4,5, 1,9, -3,11, -4,16, -1,19, 4,19, 8,15, 9,11, 13,14,
        13,21, 8,26, 1,28, -6,26, -12,20, -12,12, -8,7, -4,5)
    a.p(4,-2,2, 2,2, 2,5, -5,10, -6,17, -2,21, 5,21, 10,16, 11,20,
        7,24, 1,26, -5,24, -10,19, -10,12, -6,8, -2,6)
    a.p(6,-2,4, 0,5, -7,12, -8,18, -5,23, -10,18, -10,12, -7,9, -2,6)
    a.line(8,-9,15,-9,12,-6,9)
    a.line(7,0,22,5,22,10,17)
    a.r(0,-5,0,5,4)
    a.r(12,-4,1,4,3)
    a.r(14,-3,1,1,2)


def arm(a, tip):
    x,y = tip
    a.line(0,89,74,84,42,x,y,w=12)
    a.p(0,76,37,89,39,93,71,84,74)
    a.line(11,88,72,84,42,x,y,w=8)
    a.line(12,81,42,x,y,w=4)
    a.line(14,83,39,x,y-3)
    a.line(5,81,44,x+1,y+2,w=2)
    a.disk(0,83,42,8)
    a.disk(4,83,42,6)
    a.disk(7,82,41,5)
    a.disk(0,83,42,4)
    a.disk(12,83,42,2)
    a.r(14,82,41,83,41)
    a.disk(0,x,y,6)
    a.disk(12,x,y,4)
    a.disk(9,x,y,2)


def ore(a, x, y, w, h, cool):
    lo, mid, light, shine = (15,17,18,19) if cool else (3,4,6,8)
    a.p(0,x-w,y+h,x-w+1,y+6,x+2,y,x+w,y+5,x+w,y+h)
    a.p(lo,x-w+2,y+h,x-w+3,y+7,x+2,y+2,x+w-2,y+6,x+w-2,y+h)
    a.p(mid,x-w+2,y+h,x-w+3,y+7,x+2,y+2,x+4,y+7,x,y+h)
    a.p(light,x-w+3,y+7,x+2,y+2,x+w-2,y+6,x+2,y+5,x-1,y+9)
    a.line(shine,x-4,y+6,x+1,y+3)


def tub(a):
    a.p(0,29,61,105,59,99,86,83,94,44,89)
    a.p(3,33,64,102,62,96,84,84,89,43,87)
    a.p(4,49,64,101,62,97,72,54,78)
    a.p(5,58,66,95,64,93,68,57,73)
    a.p(0,28,59,100,56,108,58,106,66,60,70,30,68)
    a.p(4,30,61,99,58,106,59,104,64,60,68,32,66)
    a.p(6,30,61,99,58,106,59,100,61,57,64,33,64)
    a.line(8,32,61,77,59,w=2)
    a.line(7,83,59,99,58)
    for x in (68,86):
        a.p(0,x-1,61,x+6,60,x+3,78,x-4,79)
        a.p(5,x,62,x+4,61,x+2,76,x-2,77)
        a.line(7,x,62,x-2,74)
        a.bolt(x+2,64)
    a.p(0,56,80,102,74,99,82,58,90)
    a.p(12,58,81,99,76,98,80,59,87)
    a.line(13,63,81,97,76)


def plow(a, bright):
    a.p(0,18,89,27,72,58,72,62,87,54,101,26,103,15,101)
    a.p(11,20,89,28,75,56,75,60,86,53,98,26,101,18,99)
    a.p(9,25,88,53,86,51,96,21,99)
    a.p(4,18,94,33,93,30,99,17,100)
    a.p(7,18,94,31,93,29,95,18,97)
    a.line(13,38,93,52,92,w=2)
    for x in (35,42,49):
        a.line(0,x,93,x-3,98,w=3)
    a.p(0,22,67,31,60,50,60,62,67,59,84,45,90,24,92,19,87)
    a.p(3,24,68,32,62,49,62,60,68,57,82,43,88,25,90,21,86)
    a.p(5,24,68,32,62,49,62,60,68,45,74,23,74)
    a.p(7,24,68,32,62,43,62,36,68,48,70,45,72,24,72)
    a.line(8,25,68,32,63,39,63,w=2)
    a.p(0,23,73,44,74,58,68,56,80,44,85,23,86)
    a.p(9,25,75,44,76,56,71,54,79,43,84,24,84)
    for x in (26,35):
        a.line(23 if bright else 6,x+6,76,x+1,79,x+6,83,w=3)
        a.line(25 if bright else 8,x+5,76,x+1,79,x+5,82)
    a.p(22 if bright else 17,46,77,54,73,53,78,46,81)
    a.line(8 if bright else 19,46,77,53,74)
    a.bolt(54,66)


def frame(index):
    im = Image.new('RGBA', (128,128))
    stage,i = divmod(index,4)
    shift = (0,1,2,3, 2,1,0,1, 3,4,5,6, -1,-2,-2,-1, -1,5,3,1, 0,0,0,0)[index]
    bounce = (1,0,-2,-3, -2,0,1,0, 0,2,4,5, 1,0,-1,0, 4,-5,-3,-1, 0,-1,-2,-1)[index]
    lift = (0,3,7,10, 11,10,8,9, 8,5,2,0, 0,0,0,0, 3,14,21,24, 22,21,22,23)[index]
    arm_x = (51,50,48,46, 47,48,48,47, 49,51,53,54, 55,53,54,55, 44,41,43,46, 47,46,45,46)[index]
    swing = (0,-2,-4,-4, -1,1,3,1, 0,-2,-4,-6, 7,9,8,6, -8,-10,-7,-4, -2,2,4,1)[index]
    cap = (0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 8,17,24,26, 23,22,23,24)[index]
    a = Part(im)
    body = Part(im,shift,bounce)
    arm_x -= 20
    hook_y = 24 - lift//2 + max(-1,bounce)
    hook_x = arm_x + shift
    arm(body,(arm_x,hook_y-bounce))
    for j in range(1,4):
        x,y = hook_x + round(swing*j/3), hook_y + j*4
        a.disk(0,x,y,3)
        a.disk(13 if j%2 else 11,x,y,2)
        a.disk(0,x,y,1)
    hook(Part(im,hook_x+swing,hook_y+13))
    for params in ((71,40-lift//4,9,27,True), (95,42-lift//3,10,24,False), (82,46,9,18,True),
                   (58,50,8,17,False), (103,51,7,12,True)):
        ore(body,*params)
    tub(body)
    body.r(0,28,82,103,99)
    body.r(11,33,85,102,96)
    body.r(13,34,85,101,86)
    body.r(9,34,90,103,95)
    body.p(0,100,84,108,84,111,88,111,94,101,95)
    body.r(4,104,86,108,92)
    body.r(6,104,86,108,88)
    angle = -index*pi/12 if stage in (1,3) else (.15 if stage != 4 else .3*i)
    wheel(Part(im,42,104),11,angle)
    wheel(Part(im,84,99),16,angle*.8)
    # Copper connecting rod joins the eccentric bushes; wheel contact stays on row 115.
    x,y = round(42+5*cos(angle)),round(104+5*sin(angle))
    u,v = round(84+8*cos(angle*.8)),round(99+8*sin(angle*.8))
    a.line(0,x,y,u,v,w=7)
    a.line(4,x,y,u,v,w=4)
    a.line(7,x,y-1,u,v-1)
    a.bolt(x,y)
    a.bolt(u,v)
    if cap:
        wheel(Part(im,40+shift,79+bounce),14,i*pi/12,True)
    if cap:
        body.line(0,50,83,67,82,65,66-cap//2,w=8)
        body.line(12,50,83,65,81,65,66-cap//2,w=5)
        body.bolt(65,80)
    plow(Part(im,shift - (5 if stage==3 else 0)+cap*2//3,bounce-cap-cap//3),stage in (2,3))
    if stage == 3:
        for x0,y0,d in [(91,109,11),(98,102,17),(100,98,10)]:
            jump = (i*3+y0)%7
            a.line(6,x0+jump,y0,x0+d+jump,y0-2-jump,w=2)
            a.line(8,x0+jump,y0,x0+d//2+jump,y0-1-jump//2)
        a.line(7,102,79+i*2,117+i*2,79+i*2,w=2)
    if stage == 4 and i < 3:
        for n in range(3):
            x0,y0 = 18 - 3*i, 88 + 8*n
            a.line(6,x0,y0,x0-7,y0+7*(n-1),w=3)
            a.line(8,x0,y0,x0-6,y0+6*(n-1))
    if stage == 5:
        for x0,y0 in [(19,78),(58,79)]:
            a.line(19,x0,y0+i,x0,y0+4+i,w=2)
            a.line(20,x0-2,y0+2+i,x0+2,y0+2+i)
    return im


def shield():
    im = Image.new('RGBA',(24,40))
    a = Part(im)
    a.p(0,0,37,8,19,4,3,16,0,23,4,23,29,17,39,1,39)
    a.p(11,2,37,9,23,8,37)
    a.p(5,6,5,15,2,21,5,21,29,16,37,8,36)
    a.p(7,6,5,15,2,21,5,20,9,14,6,8,9)
    a.p(9,9,10,15,8,19,10,19,28,15,33,10,31)
    for y in (12,19):
        a.line(18,12,y,16,y+3,12,y+6,w=3)
        a.line(20,12,y,16,y+3,12,y+6)
    a.bolt(14,28)
    a.line(8,21,10,21,27)
    return im


def build():
    sheet = Image.new('RGBA',(1024,384))
    for index in range(24):
        f = frame(index)
        sheet.paste(f,(index%8*128,index//8*128))
    sheet.save(OUT/'elite2.png')
    shield().save(OUT/'railshield.png')


if __name__ == '__main__':
    build()

