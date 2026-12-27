"""Original lantern procession pixel poses; Pillow, no external assets."""
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageDraw
import sys

OUT = Path(__file__).resolve().parent
check = '--check' in sys.argv
INK, NAVY, BLUE, IRIS, LILAC = '#201932', '#292543', '#414274', '#62609b', '#9695bb'
JADE, MOSS, TEAL, MINT, ICE = '#17394b', '#1d5c62', '#329186', '#65c7a0', '#abefd0'
CORD, BARK, OCHRE, BRASS, HONEY, IVORY = '#522638', '#874230', '#bf662f', '#ed9a38', '#ffd777', '#fff3bf'
WINE, RED, TOMATO, FIRE, GLOW = '#862743', '#b6353d', '#ee5741', '#ff8838', '#fff866'


class Ink:
    def __init__(self):
        self.img = Image.new('RGBA', (80, 80))
        self.draw = ImageDraw.Draw(self.img)

    def part(self, x, y):
        def path(points):
            return [(a+x, b+y) for a, b in points]

        def fill(color, *points, edge=None):
            self.draw.polygon(path(points), color, edge)

        def rect(color, a, b, c, d):
            self.draw.rectangle((a+x, b+y, c+x, d+y), color)

        def line(color, width, *points):
            self.draw.line(path(points), color, width, 'curve')
        return fill, rect, line

    def flame(self, x, y, flick):
        f, r, l = self.part(x, y)
        f(FIRE, (-5,-1),(-6,-8),(-4,-6),(-3,-12),(flick,-17),(2,-10),(4,-11),(6,-5),(4,0),(0,1),edge=RED)
        f(GLOW, (-4,-3),(-3,-7),(-2,-5),(flick,-12),(1,-7),(3,-8),(4,-3),(2,-1),(-2,-1))
        f(IVORY, (-2,-2),(0,-7),(2,-3),(1,0),(-1,0))

    def paw(self, hip, toe, far):
        _, _, limb = self.part(0, 0)
        x, y = toe
        fold = (hip[0]-4, min(y-4,hip[1]+5))
        limb(INK, 7, hip, fold, (x, y-4))
        limb(NAVY if far else BLUE, 5, hip, fold, (x, y-4))
        f, r, l = self.part(x, y)
        f(NAVY, (-3,-5),(1,-5),(6,-2),(6,0),(-3,0),edge=INK)
        r(BARK if far else OCHRE, -2, -4, 1, -3)
        r(BRASS if far else HONEY, 2,-2,4,-1)

    def sack(self, x, y, full, flick):
        f, r, l = self.part(x, y)
        w = 10 if full else 8
        f(RED, (-4,0),(-w,8),(-w,14),(-5,18),(5,18),(w,14),(w,8),(4,0),edge=INK)
        f(WINE, (-w+1,9),(-5,4),(-5,11),(-2,15),(5,15),(w-1,12),(w-1,14),(4,17),(-4,17),(-w+1,14))
        f(TOMATO, (-4,6),(-2,2),(3,2),(w-1,9),(w-2,12),(4,13),(-1,12))
        l(FIRE, 2, (3,4),(w-2,9),(w-2,11))
        f(WINE, (-4,1),(-7,-4),(-5,-5),(-2,-4),(1,-6),(5,-5),(6,-3),(3,1),edge=INK)
        r(HONEY, -5,0,5,1)
        if full:
            self.flame(x+1,y+15,flick)
        else:
            l(HONEY, 1, (1,6),(5,10),(1,14),(-3,10),(1,6))
            r(BRASS, 0,9,2,11)

    def thief(self, row, i):
        posing = row == 1
        stagger = row == 3 and i > 3
        crouch = row == 3 and i < 4
        d = [0,-1,-3,-2,0,-1,-3,-2][i]
        if posing: d = [2,3,2,0,-2,-2,-1,1][i]
        if row == 3: d = [1,3,5,6,3,5,4,2][i]
        x = 34 + ([0,-2,-3,-4,-5,-5,-3,-1][i] if row == 3 else 0)
        y = 49+d
        f, r, l = self.part(x,y)
        # Paired dark and pale bands follow the arc to a swept ivory tip.
        sway = [1,-2,-4,-3,0,2,4,3][i]
        knots = [(-9,6),(-16,3),(-20,-2+sway//2),(-21,-8+sway),(-20,-14+sway),(-17,-19+sway),(-11,-22+sway)]
        l(INK, 13, *knots)
        for j, color in enumerate((BLUE, IRIS, NAVY, LILAC, BLUE, IVORY)):
            l(color,11,*knots[j:j+2])
        f(IVORY,(-16,-22+sway),(-8,-28+sway),(-9,-24+sway),(-5,-26+sway),(-10,-18+sway),(-15,-17+sway),edge=INK)
        l(LILAC,2,(-25,-4+sway),(-25,-11+sway),(-23,-15+sway))
        run = row < 3 and not posing
        a = [0,4,8,4,0,-4,-8,-4][i] if run else 0
        self.paw((x+7,y+9),(x+11-a,71-max(0,a)),True)
        self.paw((x-7,y+8),(x-7+a,71-max(0,-a)),False)
        f(BLUE,(-15,5),(-12,-4),(-3,-9),(9,-10),(16,-4),(13,8),(8,14),(-4,15),(-12,11),edge=INK)
        f(NAVY,(-13,6),(-6,10),(1,9),(7,5),(10,7),(7,13),(-2,14),(-10,10))
        f(IRIS,(-13,1),(-10,-4),(-3,-7),(1,-4),(-5,2))
        f(IVORY,(6,1),(12,1),(11,9),(7,11),(3,9))
        # The leaf collar streams behind instead of hiding the moving feet.
        f(TEAL,(2,-6),(-11,-11+sway//2),(-15,-10+sway//2),(-12,-7),(-17,-6),(-7,-4),(2,-1),edge=JADE)
        l(MINT,2,(-13,-9+sway//2),(-7,-8),(0,-4))
        hx = x + (5 if stagger else 10 if crouch else 8)
        hy = y - (12 if stagger else 6 if crouch else 10)
        g, b, s = self.part(hx,hy)
        g(BLUE,(-13,-5),(-14,-17),(-5,-11),(4,-11),(12,-16),(13,-5),(16,2),(13,8),(6,11),(-5,11),(-14,6),edge=INK)
        g(WINE,(-12,-13),(-7,-10),(-11,-6))
        g(WINE,(8,-10),(11,-13),(11,-7))
        g(IRIS,(-11,-7),(-6,-10),(3,-10),(10,-7),(5,-4),(-5,-4))
        g(IVORY,(-12,0),(-9,-5),(-2,-4),(4,-1),(10,-5),(14,-3),(14,1),(18,3),(16,6),(9,9),(3,10),(-7,8),(-13,4),(-9,4))
        g(NAVY,(-9,-2),(-3,-2),(3,1),(-1,6),(-8,5),(-11,2))
        g(NAVY,(6,1),(11,-3),(14,0),(12,4),(8,5))
        if stagger:
            s(HONEY,2,(-6,1),(-2,3),(-6,4)); s(HONEY,2,(11,0),(9,2),(12,3))
        else:
            b(HONEY,-5,0,-2,3); b(HONEY,10,0,11,2); b(IVORY,-4,0,-3,1)
        b(INK,12,4,15,5)
        s(BARK,1,(11,7),(8,7),(7,6))
        g(HONEY,(-2,-7),(1,-10),(5,-7),(2,-4))
        s(MOSS,5,(-9,9),(-1,12),(7,11)); s(MINT,2,(-8,8),(-1,11),(7,10))
        b(BRASS,0,12,4,16); b(IVORY,1,12,3,13); b(BARK,2,15,3,16)
        bx = x + ([12,16,20,23,25,27,28,27][i] if posing else 27 + a//3 if row == 2 else 23 + a//3)
        by = min(52,y + ([1,-3,-6,-8,-8,-6,-4,-1][i] if posing else -8 if row == 2 else -3 if row == 3 else -1))
        self.sack(bx,by,row==2,sway//2)
        l(INK,7,(0,5),(6,8),(bx-x-3,by-y+3))
        l(IRIS,5,(0,5),(6,8),(bx-x-3,by-y+3))
        r(IVORY,bx-x-6,by-y+1,bx-x-3,by-y+4)

    def puppet(self, row, i):
        k, full = i % 4, i >= 4
        pose = row - 4
        dx, dy, hood_x, hood_y = [
            [(0,0,0,0),(0,-2,1,-2),(0,0,-1,1),(0,1,1,2)],
            [(0,2,0,-3),(-1,0,-2,-8),(-3,-2,-5,-14),(-4,-3,-8,-18)],
            [(-2,-1,3,-16),(1,0,11,-9),(4,3,16,6),(3,4,15,10)],
            [(0,2,6,-14),(1,3,7,-12),(0,2,6,-13),(-1,1,5,-15)]
        ][pose][k]
        x, y = 39+dx, 49+dy
        f, r, l = self.part(x, y)
        for side in (1, -1):
            a = side*11 + ([-3,0,3,0][k] if pose == 0 else 0)
            h = 71-y - (2 if pose == 0 and side == (-1 if k == 1 else 1 if k == 3 else 0) else 0)
            l(INK,8,(side*8,6),(a,13),(a,h-4))
            l(BARK,5,(side*8,6),(a,13),(a,h-4))
            r(BRASS,a-3,h-9,a+3,h-7)
            f(JADE,(a-5,h),(a-5,h-5),(a-2,h-7),(a+4,h-7),(a+8,h-3),(a+8,h),edge=INK)
            r(TEAL,a-3,h-5,a+4,h-3); r(MINT,a+2,h-5,a+4,h-4)
        f(MOSS,(-15,-11),(-10,-16),(11,-15),(16,-9),(13,7),(7,12),(-9,12),(-15,6),edge=INK)
        f(TEAL,(-1,-12),(10,-13),(14,-9),(12,6),(6,10),(0,9))
        f(JADE,(-14,-8),(-10,-12),(-7,-9),(-8,8),(-13,5))
        r(BARK,-12,5,13,9); r(BRASS,-12,5,13,6); r(HONEY,4,5,10,6)
        r(INK,-10,-18,12,-4); r(BRASS,-9,-18,11,-15)
        r(BLUE,-6,-14,11,-12); r(HONEY,1,-12,5,-9); r(HONEY,10,-12,12,-9)
        r(IVORY,3,-12,5,-11); r(IVORY,10,-12,11,-11)
        f(BRASS,(4,-7),(7,-10),(10,-7),(7,-3),edge=BARK)
        u, v = 39+hood_x, 42+hood_y
        for side in (-1, 1):
            elbow = (x+side*20, y-1)
            top = (u+side*14,v+2)
            p, q, z = self.part(0,0)
            z(INK,8,(x+side*9,y+1),elbow,top)
            z(BARK,6,(x+side*9,y+1),elbow,top)
            z(BRASS,2,(x+side*9,y),elbow,top)
            ex,ey = elbow
            p(MOSS,(ex-4,ey),(ex,ey-4),(ex+4,ey),(ex,ey+4),edge=INK)
            q(MINT,ex-1,ey-1,ex+1,ey+1)
        # Exterior wick socket is behind the closed shade and exposed on the upswing.
        offset = -16 if pose == 0 else -21
        r(INK,offset-5,-6,offset+5,6); r(CORD,offset-4,-5,offset+4,3); r(OCHRE,offset-4,3,offset+4,7)
        r(HONEY,offset-5,2,offset+5,3); r(BRASS,offset-2,4,offset+1,6)
        if full: self.flame(x+offset,y+1,[-1,1,2,0][k])
        else: r(BLUE,offset-2,-3,offset+2,0)
        h, b, s = self.part(u,v)
        for t in (-15,15):
            end = t + ([-1,0,1,0][k] if pose != 2 else -4)
            s(BARK,2,(t,2),(end,11)); b(BRASS,end-1,9,end+1,12); b(RED,end-2,13,end+2,16)
        h(BRASS,(-7,-14),(-7,-19),(-4,-22),(4,-22),(7,-19),(7,-14),edge=INK)
        b(INK,-4,-18,4,-14); b(HONEY,-3,-21,3,-20)
        h(RED,(-20,4),(-17,-8),(-9,-15),(8,-15),(17,-9),(20,4),(13,9),(-12,9),edge=INK)
        h(WINE,(-19,2),(-16,-7),(-11,-11),(-14,3),(-10,7),(-13,7))
        h(TOMATO,(-7,-13),(8,-13),(15,-8),(16,1),(8,5),(-7,4),(-10,-2))
        h(FIRE,(6,-11),(11,-9),(13,-3),(9,-1),(6,-4))
        for a in (-13,-6,6,13): s(BARK,1,(a*2//3,-13),(a,-6),(a+(-2 if a<0 else 2),4))
        s(CORD,4,(-19,1),(-10,5),(10,5),(19,1))
        s(BRASS,2,(-19,0),(-10,4),(10,4),(19,0))
        b(HONEY,-7,-15,8,-14); b(BRASS,-10,-13,9,-12)
        h(BARK,(-5,-5),(0,-10),(5,-5),(0,1),edge=CORD)
        h(GLOW if full else MINT,(-3,-5),(0,-8),(3,-5),(0,-2))
        b(IVORY,-1,-6,0,-5)
        sway = [-1,1,2,0][k] if pose != 2 else -4
        end = min(23,13+sway if pose == 2 else 21+sway)
        s(BARK,3,(17,-3),(21,-1),(end,12))
        s(HONEY,1,(18,-3),(21,-1),(end,12))
        b(BRASS,end-2,9,end+2,11); b(RED,end-2,12,end+2,17); b(TOMATO,end,12,end+1,16)
        b(HONEY,end-1,17,end,18)


def publish(name, data):
    path = OUT/name
    if check:
        if not path.is_file() or path.read_bytes() != data: raise ValueError(f'diff: {name}')
    else: path.write_bytes(data)


def save(name, image):
    data = BytesIO()
    image.save(data, format='PNG')
    publish(name, data.getvalue())


sheet = Image.new('RGBA', (640,640))
guide = Image.new('RGB',(640,640),'#182337')
shapes = Image.new('RGB',(640,640),'#e2ded0')
names = ['approach','grab','flee','pounce','lure','raise','swing','open']
seen = set()
index = ['index,subject,pose,frame,flame,x,y,w,h,anchorX,anchorY,facing']
for row, name in enumerate(names):
    for col in range(8):
        pose = Ink()
        if row < 4: pose.thief(row,col)
        else: pose.puppet(row,col)
        im = pose.img
        alpha = im.getchannel('A')
        left,top,right,bottom = alpha.getbbox()
        if left == 0 or top == 0 or right == 80 or bottom > 72: raise ValueError((row,col,alpha.getbbox()))
        seen.add(im.tobytes())
        x,y = col*80,row*80
        sheet.paste(im,(x,y))
        if (row+col)%2: guide.paste('#22304b',(x,y,x+80,y+80))
        guide.paste(im,(x,y),alpha)
        shapes.paste('#241e2d',(x,y,x+80,y+80),alpha)
        subject = 'thief' if row < 4 else 'puppet'
        phase = 'stun' if row == 3 and col >= 4 else name
        frame = col if row < 3 else col%4
        lit = row == 2 or row >= 4 and col >= 4
        index.append(f'{row*8+col},{subject},{phase},{frame},{int(lit)},{x},{y},80,80,40,72,right')
save('masks.png',sheet)
if len(seen) != 64: raise ValueError('duplicate pose')
save('guide.png',guide)
save('shapes.png',shapes)
publish('masks.csv', ('\n'.join(index)+'\n').encode('utf-8'))
print(f'P47 64 RGBA cells, {len(seen)} distinct, {len(sheet.getcolors(256)) - 1} colors, 40:72 anchor')
