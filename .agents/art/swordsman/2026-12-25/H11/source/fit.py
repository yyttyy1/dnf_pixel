"""Local H11 fitting study. Read source poses only; all outputs relative to H11."""
from pathlib import Path
import sys, math
from PIL import Image, ImageDraw, ImageChops as C, ImageColor, ImageFilter

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parents[1]
BASE = OUT.parent
REC = BASE/'B1-recovery'
sys.path.insert(0, str(REC/'source'))
import recover as R

# Resolve B1's helper against its frozen layers, including the repaired H9.
R.P.update({i:REC/f'H{i}' for i in range(4,10)})
ROOT = {**R.P, 10:BASE/'H10/clean-b'}
DUR = {**R.DUR, 10:410}
S = R.S
N = Image.Resampling.NEAREST
SLOTS = R.PARTS
U,W = 'UpperBody','Weapon'
colors = {v['key']:ImageColor.getrgb(v['hex_srgb'])+(255,) for v in R.rows(BASE/'H7/v02/palette.csv')}
colors.update(a=(177,105,55,255), z=(251,203,116,255))

def poses(i):
    if i!=10: return R.poses(i)
    data=R.read(ROOT[i]/'anchors.json')
    return [dict(t=q['source_frame'],hold=q['hold_ms'],stop=0,points={**q['measured'],**q['art_anchors']})
            for q in data['frames']]

def files(i,t):
    d=ROOT[i]/'pixel'/R.tag(t)
    full=R.fileof(i,t) if i!=10 else d.with_suffix('.png')
    return d,full,OUT/'parts'/f'H{i}'/d.name

def slot(d,name):
    return R.load(d/f'{name}.png'),R.mask(R.load(d/'masks'/f'{name}.png'))

def composite(parts):
    im=Image.new('RGBA',S)
    for raw,mask in parts.values(): im.paste(raw,mask=mask)
    return im

def grips(i,p):
    return [tuple(p[k]) for k in (['Grip_Main'] if i in (5,6) else ['Grip_Main','Grip_Off'])]

def sleeve(i,p,raw):
    # Flared right sleeve. Local u runs towards the elbow; v spans a curved cuff.
    nx,ny=p['neck']; ex,ey=p['elbow.R']; sx,sy=p.get('shoulder.R',(ex-5,ey-9))
    cap=8 if i==4 else 6.5
    length=max(math.hypot(ex-sx,ey-sy),1)
    ux,uy=(ex-sx)/length,(ey-sy)/length
    ink={}; hands=grips(i,p)
    for y in range(min(sy,ey)-12,max(sy,ey)+13):
        for x in range(min(sx,ex)-12,max(sx,ex)+13):
            u=(x-sx)*ux+(y-sy)*uy; v=(y-sy)*ux-(x-sx)*uy
            radius=cap+(10.1-cap)*min(1,max(0,u/length))**1.5
            rim=length+.6-u-1.9*(v/radius)**2
            if rim<0 or abs(v)>radius or (u<0 and u*u+v*v>cap*cap): continue
            light=(uy*.66-ux*.74)*v-.53*max(-u,0)*(-uy-ux)
            # A linen facing and narrow brass piping wrap into a shaded gusset.
            if rim<1.8: key='fghl'[sum(light>n for n in (-4,0,4))]
            elif rim<2.7: key='a' if light<0 else 'z'
            elif rim<4.1: key='J'
            elif u>=0 and 1<abs(v)-u*.22<2.5: key='L' if light>0 else 'K'
            else: key='KLMNO'[sum(light>n for n in (-4,-1,2,4.6))]
            ink[x,y]=key
    out=raw.copy()
    for (x,y),key in ink.items():
        if any(abs(x-gx)<=5 and abs(y-gy)<=5 for gx,gy in hands): continue
        if (x-nx)**2+(y-ny)**2<=4: continue
        if raw.getpixel((x,y)) in [colors[k] for k in 'Q012345']: continue
        if any(a not in ink for a in ((x-1,y),(x+1,y),(x,y-1),(x,y+1))): key='J'
        out.putpixel((x,y),colors[key])
    return out

def blade(i,p,raw):
    # Guard, pommel, both grips and tip are locked. Never stretch the entire weapon.
    gx,gy=p['Guard']; tx,ty=p['Tip']; size=math.hypot(tx-gx,ty-gy)
    out=raw.copy()
    if size<12: return out
    ux,uy=(tx-gx)/size,(ty-gy)/size
    # Retain edge-on posture when drawing through the strike.
    peak=2.55 if i in (7,8) else 5.15
    for y in range(min(gy,ty)-7,max(gy,ty)+8):
        for x in range(min(gx,tx)-7,max(gx,tx)+8):
            u=(x-gx)*ux+(y-gy)*uy
            if not 5<u<size: continue
            v=(y-gy)*ux-(x-gx)*uy
            if ux<0: v=-v
            end=size-u
            radius=peak*min(1,(u+3)/11,(end+.7)/min(size*.4,peak*3.6))
            if abs(v)>radius: continue
            if any(abs(x-a)<=5 and abs(y-b)<=5 for a,b in grips(i,p)): continue
            if radius-abs(v)<.85: k='0'
            elif v<-.55*radius: k='5'
            elif v<-.1*radius: k='4' if u<size*.6 else '5'
            elif abs(v)<.85 and 9<u<min(25,size*.6): k='z' if u<15 else 'a'
            elif v<.3*radius: k='2'
            else: k='1'
            out.putpixel((x,y),colors[k])
    return out

def fit(i,q):
    d,f,dst=files(i,q['t']); p=q['points']
    orig={k:slot(d,k) for k in SLOTS}
    full=R.load(f).convert('RGBA')
    assert R.diff(composite(orig),full)==0, f
    # Additions only over free background. If two edges meet, the blade owns it.
    # This way an unchanged visible mask never has to sacrifice a cheek or a hand.
    free=C.invert(R.mask(full)); updated={}
    for k,fn in [(W,blade),(U,sleeve)]:
        raw,m=orig[k]; mod=fn(i,p,raw)
        # At a handful of tight crossings leave the original one-pixel air gap.
        # Preserve the artwork on the inside of the rim, clipping growth only.
        clearances={(5,520,U):(106,129,113,136),(6,150,U):(114,122,122,130),
                    (8,310,U):(139,136,149,143),(10,180,U):(130,139,139,151),
                    (5,620,W):(120,162,133,177),(5,680,W):(120,162,133,177),
                    (8,62,W):(130,148,140,158)}
        trim=Image.new('L',S)
        if (i,q['t'],k) in clearances:
            ImageDraw.Draw(trim).rectangle(clearances[i,q['t'],k],fill=255)
        if k==W and i in (9,10):
            trim=C.lighter(trim,orig['Head'][1].filter(ImageFilter.MaxFilter(3)))
        mod.paste(raw,mask=C.subtract(trim,R.mask(raw)))
        extra=C.multiply(C.subtract(R.mask(mod),R.mask(raw)),free)
        free=C.subtract(free,extra); revised=C.lighter(m,extra)
        updated[k]=(mod,revised)
    return orig,updated,full,dst

def write(i,q):
    orig,updated,full,dst=fit(i,q)
    (dst/'masks').mkdir(parents=True,exist_ok=True)
    for k,(raw,mask) in updated.items():
        raw.save(dst/f'{k}.png')
        alpha=Image.new('RGBA',S); alpha.paste((255,255,255,255),mask=mask)
        alpha.save(dst/'masks'/f'{k}.png')
    composite({**orig,**updated}).save(dst/'Full.png')

if __name__=='__main__':
    for i in (4,7,5,6,8,9,10):
        for q in poses(i): write(i,q)
        print('H%d: %d fitted poses'%(i,len(poses(i))),flush=True)
