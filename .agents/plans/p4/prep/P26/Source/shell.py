"""Original pixel poses. Local part coordinates are authored at output resolution."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


HERE = Path(__file__).resolve().parents[1]
INK = '#191838'
MID = '#312452'
V = '#51316a #754683 #af679b #ea99ae #ffd1b9 #fff3d1'.split()
S = '#262954 #36477b #42739e #529eb0 #88d6c8 #dbf4cd'.split()
G = '#61344b #a6543b #e48a3d #fbc65c #fff0a5'.split()
C = '#782d52 #b6385b #ee5b60 #ff9767 #ffdf91'.split()
W = '#223571 #20579a #148fc1 #26cde2 #88fff7 #edffff'.split()


class Brush:
    def __init__(self, dst, transform=lambda x, y: (x, y)):
        self.draw = ImageDraw.Draw(dst)
        self.transform = transform

    def points(self, coordinates):
        return [tuple(map(round, self.transform(x, y))) for x, y in zip(coordinates[::2], coordinates[1::2])]

    def patch(self, color, *coords):
        self.draw.polygon(self.points(coords), fill=color)

    def vein(self, color, width, *coords):
        self.draw.line(self.points(coords), fill=color, width=width, joint='curve')

    def oval(self, color, x, y, w, h):
        self.draw.ellipse(self.points((x-w, y-h, x+w, y+h)), fill=color)


def lid(dst, lift, tilt, locked):
    # The fan turns around the mooring at (96,81). Far ends travel farther.
    b = Brush(dst, lambda x, y: (x + (1-lift)*(96-x)*.075 + tilt*(81-y)/64,
                               81 - (81-y)*lift - (1-lift)*(96-x)*.095))
    p, l = b.patch, b.vein
    p(INK, 16,60, 12,50, 14,40, 21,35, 26,35, 28,27, 36,21, 49,19, 54,12, 63,10,
      73,11, 78,16, 81,20, 91,20, 96,24, 99,31, 99,37, 105,40, 110,49, 109,58,
      102,73, 97,85, 49,81, 27,72)
    # Irregular shell lobes. Copper lips ring the outer growth edge only.
    rim = C if locked else G
    lobes = [
        (17,59, 14,51, 16,42, 21,37, 28,37, 33,42, 56,66, 75,79, 34,71),
        (28,37, 30,28, 37,23, 48,21, 54,26, 73,65, 85,79, 56,63),
        (50,22, 56,14, 64,12, 73,14, 79,21, 79,30, 85,75, 71,58),
        (80,24, 86,22, 92,23, 97,30, 97,38, 88,76, 83,55),
        (98,39, 103,42, 108,50, 107,58, 96,78, 90,76),
    ]
    for i, edge in enumerate(lobes):
        p(S[2] if i < 3 else S[1], *edge)
        l(rim[1], 5, *edge[:10])
        l(rim[3], 3, *edge[:10])
        l(rim[4], 1, *edge[2:8])
    p(S[4], 16,48, 21,40, 26,40, 34,45, 27,44, 22,50, 20,56)
    p(S[3], 31,35, 34,29, 42,25, 50,26, 59,45, 52,41, 47,36, 40,36, 38,43)
    p(S[5], 33,33, 37,28, 44,26, 40,29, 35,35)
    p(S[3], 54,23, 60,17, 69,16, 76,20, 76,26, 72,37, 71,27, 64,24, 60,32)
    p(S[5], 55,23, 60,17, 68,17, 62,19, 58,25)
    p(S[3], 83,27, 88,25, 92,27, 95,33, 91,32, 88,30, 84,36)
    l(S[0], 2, 27,35, 32,42, 49,58, 65,72)
    l(S[1], 3, 49,22, 54,31, 61,48, 77,69)
    l(S[0], 2, 80,22, 80,38, 85,66)
    l(S[0], 2, 98,38, 94,49, 90,67)
    # Nacre lining recedes behind the face and the reservoir pearl.
    p(V[1], 17,55, 24,47, 37,47, 44,41, 55,43, 65,38, 77,39, 82,44, 91,44,
      99,49, 102,61, 96,81, 53,81, 26,70)
    p(V[2], 18,55, 25,48, 36,48, 45,42, 55,44, 65,39, 75,40, 81,45, 90,45,
      96,50, 87,48, 81,52, 72,46, 63,47, 57,52, 48,49, 40,53, 28,53, 23,60)
    p(MID, 23,61, 32,55, 44,56, 56,50, 72,51, 82,57, 91,55, 96,60, 93,81, 57,86, 29,72)
    l(V[4], 2, 17,55, 25,48, 36,48, 43,43, 50,43)
    l(V[4], 2, 58,43, 64,40, 71,40)
    # Ferry pennant tied through the center lobe.
    p(INK, 63,22, 70,16, 77,25, 72,42, 69,46, 65,39)
    p(rim[2], 65,23, 70,19, 75,25, 71,41, 68,36)
    p(rim[4], 65,23, 70,19, 73,23, 69,23, 66,29)
    p(C[1] if locked else S[0], 68,26, 70,23, 73,26, 71,35, 69,33)
    l(C[4] if locked else W[4], 2, 70,25, 71,29)


def base(b, sway):
    p, l = b.patch, b.vein
    # Feet are fixed against the bed. Rear fins and a broken mooring rope trail right.
    p(S[0], 38,101, 90,99, 100,105, 105,113, 98,114, 88,112, 85,115, 74,115,
      64,113, 55,115, 44,115, 39,112, 28,114, 21,111, 25,106)
    p(V[1], 23,110, 33,106, 44,107, 37,110, 28,112)
    p(V[2], 26,109, 32,107, 36,107, 31,109)
    l(V[1], 2, 44,112, 50,113, 56,112)
    l(S[2], 2, 88,109, 96,111, 100,111)
    p(S[1], 94,74, 102,70, 109,67+sway, 114,56+sway, 118,66+sway,
      117,75+sway, 112,81, 121,78+sway, 119,86, 111,92, 97,90)
    p(S[3], 104,73, 112,68+sway, 114,59+sway, 116,70+sway, 110,76, 99,82)
    l(S[4], 2, 107,71, 112,68+sway, 114,61+sway)
    p(S[2], 102,86, 109,84, 119,80+sway, 118,84, 112,88)
    l(G[0], 6, 97,91, 103,99, 112,100+sway, 116,96+sway, 116,91+sway)
    l(G[2], 3, 97,91, 103,99, 112,100+sway, 116,96+sway, 116,91+sway)
    l(G[4], 1, 103,98, 108,99+sway, 111,99+sway)
    b.oval(INK, 60, 85, 44, 14)
    b.oval(V[1], 59, 85, 41, 11)
    p(C[2], 19,82, 24,79, 41,76, 57,79, 69,76, 79,72, 92,77, 96,82, 86,80,
      79,77, 65,84, 51,85, 39,81, 28,81)
    l(C[4], 2, 23,80, 33,78, 40,78)


def lip(b, shut):
    p, l = b.patch, b.vein
    p(INK, 14,81, 20,81, 30,86, 39,84, 53,88, 66,85, 77,85, 85,81, 99,78,
      103,87, 97,97, 88,104, 73,110, 50,110, 33,105, 21,97)
    p(S[1], 17,85, 31,89, 40,87, 54,90, 67,88, 85,87, 92,95, 84,102,
      68,108, 54,108, 34,103, 23,96)
    p(S[2], 19,86, 28,89, 34,98, 42,104, 31,100, 24,95)
    p(S[3], 32,89, 39,88, 46,94, 57,106, 47,103, 40,98)
    p(S[2], 48,91, 53,91, 65,88, 65,97, 62,106, 59,105)
    p(S[2], 69,89, 79,86, 76,96, 68,104, 65,105)
    l(S[4], 2, 35,89, 41,95, 44,95)
    l(S[4], 2, 54,92, 57,97, 60,98)
    l(S[3], 2, 71,90, 71,94, 69,97)
    l(S[0], 2, 30,90, 36,99, 43,104)
    l(S[0], 2, 49,92, 53,100, 60,108)
    l(S[0], 2, 68,89, 65,101, 62,107)
    l(S[0], 2, 80,89, 76,99, 69,105)
    rim = C if shut else V
    l(rim[2], 4, 18,82, 28,87, 38,85, 51,89, 66,86, 77,86, 87,82, 95,82)
    l(rim[4], 2, 17,81, 28,86, 38,84, 51,88, 66,85, 77,85, 87,81)
    l(V[5], 1, 38,84, 47,87)
    # The broken brass cleat has a spiral bolt and two ribbon-shaped tails.
    p(INK, 83,91, 94,91, 96,101, 99,108, 91,106, 85,100, 76,109, 77,102)
    p(C[2], 85,92, 90,94, 82,99, 78,106, 79,99)
    p(C[1], 89,96, 93,96, 96,105, 91,103)
    for r, color in [(13, INK), (11, G[1]), (9, G[3]), (7, G[0]), (5, S[0])]:
        b.oval(color, 94, 84, r, r)
    l(G[4], 2, 85,83, 87,78, 91,76, 97,76)
    l(G[3], 2, 90,85, 90,82, 93,80, 97,80, 99,83, 98,87, 95,88, 93,86, 94,84)


def pearl(b, x, y, r, broken, blink, charging):
    if r < 5:
        return
    ramp = W if charging else V
    for color, dx, dy, size in ((INK,0,0,r+2), (ramp[1],0,0,r), (ramp[2],-1,-2,r-2),
                                 (ramp[3],-2,-3,r-4), (ramp[4],-3,-5,r-6)):
        b.oval(color, x+dx, y+dy, max(1,size), max(1,size))
    b.oval(W[5], x-5, y-r+4, 3, 2)
    b.oval(W[5], x, y-r+2, 1, 1)
    if r < 9:
        return
    for dx, sign in ((-9,1), (2,-1)):
        ox = x+dx
        if broken:
            b.vein(INK, 2, ox-sign, y-3, ox+sign*3, y, ox-sign, y+3)
        elif blink:
            b.vein(INK, 2, ox-2, y, ox+2, y+1)
        else:
            b.oval(INK, ox, y+1, 2, 4)
            b.oval(W[5], ox-1, y-1, 1, 1)
    if charging:
        b.oval(W[0], x-4, y+6, 2, 2)
        b.oval(W[5], x-4, y+6, 1, 1)
    elif r >= 11:
        b.vein(INK, 1, x-6, y+6, x-4, y+5, x-2, y+6)


def shine(b, x, y, s, color):
    b.patch(color, x, y-s, x+1, y-1, x+s-1, y, x+1, y+1, x, y+s, x-1, y+1, x-s+1, y, x-1, y-1)


def effects(b, row, i):
    if row == 1 and i >= 4:
        shine(b, 36, 54-(i-4)*3, i-1, G[4])
    if row == 2:
        # Paired crescent streams both pull toward the pearl.
        for step, sign in [(i, 1), ((i+4)%8, -1)]:
            x = 5 + step*2
            y = 69 + sign*(2+step//3)
            b.vein(W[1], 5, x,y+sign*6, x+5,y+sign*9, x+12,y+sign*8, x+19,y+sign*5, x+21,y)
            b.vein(W[3], 3, x,y+sign*6, x+5,y+sign*8, x+12,y+sign*8, x+19,y+sign*4, x+21,y)
            b.vein(W[5], 1, x+4,y+sign*7, x+11,y+sign*7, x+17,y+sign*5)
            b.oval(W[4], x+1, y+sign*2, 2, 1)
        shine(b, 67, 49, 3+abs(4-i), W[5])
    if row == 3 and i >= 3:
        # A cross-clasp covers the last glint of the pearl.
        for j in (-1, 1):
            x = 51 + (7-i)*2*j
            b.vein(C[0], 6, x-9,72-j*6, x+9,72+j*6)
            b.vein(C[2], 4, x-9,72-j*6, x+9,72+j*6)
            b.vein(C[4], 2, x-9,72-j*6, x+9,72+j*6)
        if i == 7:
            shine(b, 51, 72, 7, W[5])
    if row == 4 and i < 7:
        x = 42 - min(4, i)*9
        y = 82 - [4, 10, 15, 23, 28, 20, 9][i]
        h = [5, 9, 13, 17, 20, 13, 4][i]
        b.patch(W[1], x,y, x+6,y-h, x+18,y-h+3, x+13,y-h+5, x+12,y,
                x+40,y+9, x+47,y+h, x+16,y+h, x+4,y+8)
        b.patch(W[3], x+2,y, x+6,y-h, x+17,y-h+3, x+10,y-h+5, x+8,y,
                x+14,y+6, x+31,y+9, x+16,y+10, x+6,y+6)
        b.vein(W[5], 2, x+2,y, x+6,y-h, x+14,y-h+2)
        b.oval(W[4], x+23, y-h+2, 3, 2)
        b.oval(W[5], x+29, y-h-3, 2, 2)
    if row == 5 and i < 6:
        for j in (-1,1):
            x = 49+j*(20+i*4)
            y = 54-4*i+2*j
            b.oval(W[2], x, y, 4, 4)
            b.oval(W[4], x-1, y-1, 2, 2)
            shine(b, x+j*5, y-10, 7-i, G[4])


def pose(row, i):
    lift = [[54,55,56,58,59,58,56,55], [54,52,50,54,62,74,86,94],
            [98,99,100,100,99,97,96,97], [91,75,54,36,32,29,27,26],
            [39,68,86,91,84,75,62,56], [104,107,97,92,93,87,76,62]][row][i]/100
    y = [[78,78,77,76,76,77,78,78], [78,79,80,79,77,73,68,64],
         [63,62,60,60,61,62,63,63], [65,71,78,83,88,92,93,93],
         [80,76,73,71,69,71,73,76], [55,49,54,64,68,68,72,77]][row][i]
    tilt = [[0,0,0,1,1,1,0,0], [0,0,1,1,1,2,1,0],[-1,-1,-2,-2,-1,-1,0,0],
            [0,1,1,2,2,2,2,2],[-2,-5,-7,-5,-3,-2,-1,0],[8,8,4,2,3,2,0,0]][row][i]
    sway = [0,1,2,2,1,0,-2,-1][(i+row)%8]
    dst = Image.new('RGBA', (128,128))
    b = Brush(dst)
    base(b, sway)
    lid(dst, lift, tilt, row == 3)
    size = 13 + round((lift-.55)*6) if row != 3 else [16,14,11,8,5,3,0,0][i]
    pearl(b, 50+round(tilt/2), y, size, row==5 and i<6, row==0 and i==5, row==2 or row==4)
    lip(b, row==3)
    effects(b, row, i)
    border = Image.new('RGBA', dst.size, INK)
    border.putalpha(dst.getchannel('A').filter(ImageFilter.MaxFilter(3)))
    border.alpha_composite(dst)
    return border


def paint():
    sheet = Image.new('RGBA', (1024,768))
    for r in range(6):
        for c in range(8):
            cell = pose(r, c)
            sheet.paste(cell, (c*128, r*128))
    sheet.save(HERE/'Art/elite3.png')


if __name__ == '__main__':
    paint()
