"""S3: edit the old timber by rows; hand-pose the two loose ends independently.
Coordinates in the design are on the old 64×88 canvas. No rotation/resampling.
"""
from pathlib import Path
import csv, json, struct, zlib
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[3]
ART = ROOT / 'Assets/Art/Training'
H7 = ROOT / '.agents/art/swordsman/2026-12-25/H7'
DATA = json.loads((H7 / 'scale.json').read_text(encoding='utf8'))
with (H7 / 'palette.csv').open(encoding='utf-8-sig') as f:
    HUE = {r['key']: r['hex_srgb'] for r in csv.DictReader(f)}
POST = Image.open(ART/'TrainingDummy.png').convert('RGBA')
MASK=Image.new('1',POST.size)
for cx,cy,w,h in ((32,48,18,19),(28,48,15,16)):
    ImageDraw.Draw(MASK).ellipse((cx-w,cy-h,cx+w,cy+h),fill=1)
SIZE = (96,96)
ANCHOR = (48,96)
NEAREST = Image.Resampling.NEAREST

# Artist key poses: top, neck, centre, lower edge offsets; scarf shape; bright ring stage.
# Durations are in active play time; the 70ms hold comes from the skill ONLY.
HIT = [
    ('strike',  30, ( 6, 5, 4, 2), 'fold',   2),
    ('bend',    40, (11, 8, 6, 2), 'down',   1),
    ('release', 50, ( 7, 5, 3, 1), 'stream', 0),
    ('cross',   40, ( 1, 0, 0, 0), 'lift',   0),
    ('return',  50, (-4,-3,-2,-1), 'lift',   0),
    ('settle',  50, (-1,-1, 0, 0), 'stream', 0),
    ('breath',  60, ( 1, 1, 0, 0), 'down',   0),
    ('idle',   100, ( 0, 0, 0, 0), 'old',    0),
]
# Immediate readiness. No alpha ramp or spawn lock. The ribbon gives the reset its own read.
RESET = [
    ('reset_tuck',   40, (0,0,0,0), 'fold',   0),
    ('reset_lift',   50, (0,0,0,0), 'lift',   0),
    ('reset_catch',  60, (0,0,0,0), 'stream', 0),
    ('reset_drop',   70, (0,0,0,0), 'down',   0),
    ('idle',        100, (0,0,0,0), 'old',    0),
]
CLIPS = {'hit_right':(HIT,1), 'hit_left':(HIT,-1), 'reset':(RESET,1)}

def blank(): return Image.new('RGBA', SIZE)

def composite(layers):
    result = blank()
    for layer in layers: result.alpha_composite(layer)
    return result

# At the band's knot (45,13), in the original grid. Edges are authored as staircases.
# Top tail catches the wind; the underside is darker and trails a beat behind it.
TAILS = {
    'fold': (
        [(43,12),(47,4),(50,2),(55,1),(53,5),(56,7),(51,8),(48,14)],
        [(45,11),(48,5),(52,3),(51,5),(53,6),(50,6),(47,12)],
        [(45,10),(48,5),(51,4)],
        [(43,14),(49,14),(52,18),(53,26),(51,31),(48,27),(46,30),(46,21)],
        [(45,15),(48,16),(50,19),(51,26),(49,24),(48,26),(48,21)]),
    'down': (
        [(42,13),(49,9),(56,8),(64,10),(60,12),(63,16),(56,14),(49,14),(45,17)],
        [(44,13),(50,10),(56,10),(60,11),(57,12),(59,13),(55,12),(49,13),(45,15)],
        [(45,12),(50,10),(56,10)],
        [(43,14),(50,15),(56,21),(56,26),(53,32),(51,28),(48,30),(49,23)],
        [(45,15),(50,17),(54,22),(54,26),(53,28),(52,25),(50,26),(51,22)]),
    'stream': (
        [(42,13),(50,6),(60,6),(69,3),(66,8),(69,10),(60,12),(52,11),(45,16)],
        [(44,13),(51,8),(60,8),(66,6),(63,8),(65,9),(60,10),(52,9),(46,14)],
        [(45,12),(51,8),(60,8),(65,6)],
        [(43,14),(51,13),(59,16),(66,22),(61,21),(61,25),(54,21),(49,21)],
        [(45,15),(51,15),(58,18),(62,20),(59,19),(59,22),(54,19),(49,19)]),
    'lift': (
        [(41,13),(47,4),(52,1),(58,-1),(62,-4),(61,1),(65,2),(56,6),(52,7),(46,16)],
        [(44,12),(48,5),(53,2),(59,0),(58,2),(61,2),(54,4),(51,6),(46,14)],
        [(45,10),(49,5),(53,2),(59,0)],
        [(42,14),(53,11),(61,12),(66,9),(64,14),(68,16),(58,18),(51,16),(45,19)],
        [(45,15),(53,13),(61,14),(64,12),(62,15),(64,15),(58,16),(51,14),(47,17)])
}

def redraw_tail(dst, style, displacement):
    def xy(vertices): return [(x+16+displacement,y+8) for x,y in vertices]
    d = ImageDraw.Draw(dst)
    a,b,c,e,f = TAILS[style]
    d.polygon(xy(e),'#201425'); d.polygon(xy(f),'#ac1b35')
    d.polygon(xy(a),'#201425'); d.polygon(xy(b),'#cd2135')
    d.line(xy(c),'#ff7841')

def offsets(keys):
    points = list(zip((0,27,48,61,67), (*keys,0)))
    ys = [0]*88
    for (y0,x0),(y1,x1) in zip(points,points[1:]):
        for y in range(y0,y1): ys[y] = round(x0+(y-y0)*(x1-x0)/(y1-y0))
    return ys

def tint(c,stage):
    if not stage: return c
    red = {2:{'e73526':'ffac49','a32235':'f64029','a72235':'f43821','f43821':HUE['5'],
              'ffdc84':HUE['l'],'ffdd89':HUE['5'],'ee9237':'ffe988','ffac49':HUE['5']},
           1:{'e73526':'f64029','ffdc84':'fff4a5','ffdd89':HUE['v'],'f43821':'ffac49'}}
    col = bytes(c[:3]).hex()
    return (*bytes.fromhex(red[stage].get(col,col).lstrip('#')),255)

def behind(x,y):
    # Restore only the wood occluded by the old circular plaque, so it can slide intact.
    if y<=33 and 17<=x<=46:
        return POST.getpixel((19+(x-19)%4,y))
    if 35<=y<=49:
        return POST.getpixel((12,y))
    if y>=50 and 24<=x<=40:
        return POST.getpixel((x,66)) if x in (24,25,39,40) else (*bytes.fromhex('bb5c31' if x<36 else '703536'),255)
    return (0,0,0,0)

def make(clip,i):
    sequence,sign = CLIPS[clip]
    name,ms,keys,cloth,stage = sequence[i]
    if sign < 0 and cloth != 'old':
        cloth = ['stream','lift','down','fold','fold','down','stream'][i]
    dx = offsets([k*sign for k in keys])
    base,ribbon,body,target = (blank() for _ in range(4))
    if cloth != 'old': redraw_tail(ribbon,cloth,dx[12])
    for (x,y),pixel in pixels():
        if not pixel[3]: continue
        if y>=68: dst=base
        elif y<=28 and x>=(48 if 7<=y<=16 else 46):
            if cloth!='old': continue
            dst=ribbon
        elif MASK.getpixel((x,y)):
            target.putpixel((x+16+dx[48],y+8),tint(pixel,stage))
            dst=body
            pixel=behind(x,y)
        else: dst=body
        dst.putpixel((x+16+dx[y],y+8),pixel)
    return base,ribbon,body,target

def pixels():
    for y in range(88):
        for x in range(64): yield (x,y),POST.getpixel((x,y))

def aseprite(path,frames,delays):
    # Four full canvas zlib cels per exposure. Layout follows the project's
    # Tools/art/make_dusk_town_assets.py writer, extended to animation.
    pack = struct.pack
    def chunk(kind,data): return pack('<IH',len(data)+6,kind)+data
    payload=bytearray()
    for num,(layers,ms) in enumerate(zip(frames,delays,strict=True)):
        chunks=[]
        if num==0:
            for name in (b'01 Fixed base',b'02 Sash',b'03 Timber',b'04 Target face'):
                chunks.append(chunk(0x2004,pack('<6HB3xH',3,0,0,0,0,0,255,len(name))+name))
        for i,layer in enumerate(layers):
            data=pack('<HhhBHh5xHH',i,0,0,255,2,0,*SIZE)+zlib.compress(layer.tobytes(),9)
            chunks.append(chunk(0x2005,data))
        body = b''.join(chunks)
        payload += pack('<IHHH2xI',16+len(body),0xF1FA,len(chunks),ms,len(chunks))+body
    header=pack('<IHHHHHIHIIB3xHBBhhHH84x',128+len(payload),0xA5E0,len(frames),*SIZE,32,1,100,0,0,0,0,1,1,0,0,8,8)
    path.write_bytes(header+payload)

def generate():
    rows=[]
    for clip,(seq,direction) in CLIPS.items():
        folder=OUT/'frames'/clip
        folder.mkdir(parents=True,exist_ok=True)
        cels=[]
        time=0
        for i,(name,ms,keys,_,_) in enumerate(seq):
            layers=make(clip,i)
            png=folder/f'{i:02d}_{name}.png'
            composite(layers).save(png)
            rows.append([clip,i,name,time,ms,*ANCHOR,44+keys[2]*direction,56,png.relative_to(OUT).as_posix()])
            cels.append(layers)
            time+=ms
        aseprite(OUT/'source'/f'{clip}.aseprite',cels,[s[1] for s in seq])
    with (OUT/'timing.csv').open('w',encoding='utf8',newline='') as f:
        csv.writer(f).writerows([['clip','frame','pose','start_ms','hold_ms','root_x','root_y','aim_x','aim_y','path'],*rows])

if __name__=='__main__': generate()
