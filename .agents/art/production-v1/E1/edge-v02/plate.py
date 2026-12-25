"""E1 folded brow. Native coordinates on guard.py's local head grid."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
from PIL import Image
import guard as g
from poses import clips

# 15 columns (-22..-8), y=-24..+3. Brass flower on the folding pin,
# broad stop with an ivory bevel. The face beneath is still E1's mask.
PLATE = '''
...........HH..
.........HH33H.
........H3452H.
.......H34552H.
......H345562H.
......H355562HH
.....H355542HHH
.....H35532H322
....H35532H3455
....H3532H35576
...H3332H355766
...H222H3567665
..HHHHHH4566554
.HH66543HH65444
.H77665543HH444
H87655443332H44
H8755433aaa2H44
H865432a676aH44
H865432a757aH34
H765432a676aH33
H7654322aaa2H33
H65543222222H33
H65433333333HH5
H54322233333H53
H43221112233H33
H322HHHH1223H33
.HHHHHHHH112H22
..HXZZXXHH1HHHH
'''.split()
assert {len(row) for row in PLATE} == {15}

def brow(x, y, tilt, flap, eye, active):
    im = Image.new('RGBA', (128, 128))
    g.crown(im, x,y,tilt,flap,eye)
    q = g.Ink(im, x,y,tilt)
    for dx in range(-31,-7):
        for dy in range(-24,4):
            im.putpixel(q.p(dx,dy), (0,0,0,0))
    if not active:
        # As the plate unlatches the facing edge is dull, not luminous.
        rows = [row.translate(str.maketrans('876','654')) for row in PLATE]
    else:
        rows = PLATE
    q.stamp(-22,-24,' '.join(rows))
    return im, q.p(-22,-9), q.p(-11,-24)

# The helmet folds in while the watcher winds up. It springs back up on release.
# Replace only the poses between those two transitions.
HEAD = {'warning': [None, None, 68, 66, 64, 63],
        'active': [62] * 10,
        'recover': [63, 64, 65, 66, 64, None, None, None]}

def render(key, i, pose):
    x = HEAD.get(key, [None]*len(clips[key]))[i]
    if x is None:
        return g.draw(pose), None, None
    (_,y,tilt,flap),hip,far,near,left,right,eye = pose
    img = Image.new('RGBA',(128,128))
    active = key == 'active'
    def leg(part, distant):
        shoe,(kx,ky) = part
        # On the four forward contacts the square knee guard tucks in one pixel.
        g.leg(img,hip,shoe,(max(47,kx) if active else kx,ky),distant)
    leg(far, True)
    fx,fy = left[2]
    fx = 51 + (fx-35)//2 if active else fx + (x-pose[0][0])*2//3
    if key == 'recover':
        fx = (51,50,48,45,42)[i]
    if key == 'warning':
        fx = (0,0,43,44,47,49)[i]
    shoulder = x-10,y+18
    g.hand(img,shoulder,((shoulder[0]+fx)//2+6,(shoulder[1]+fy)//2+3),(fx,fy),True)
    img.putdata([g.FAR.get(c,c) for c in img.get_flattened_data()])
    leg(near,False)
    g.breast(img,hip,(round((hip[0]+2*x)/3),min(y+18,99)))
    helmet, face, bud = brow(x,y,tilt,flap,eye,active)
    img.alpha_composite(helmet)
    if active:
        # Brace against the helmet and pull the shoulder back: keep the
        # hinge, jaw and scarf visible while the near arm swings behind it.
        (sx,sy),(ex,ey),fist = right
        right = ((sx+6,sy-2),(ex+4,ey-2),fist)
    g.hand(img,*right,False)
    g.pauldron(img,*right[0])
    return img, face, bud
