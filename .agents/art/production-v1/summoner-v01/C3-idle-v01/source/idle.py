"""C3 street loop. Run python -B source/idle.py, optionally --frames-only."""
from pathlib import Path
import io,sys,json,zipfile,math,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageChops
S=Path(__file__).resolve().parent
O=S.parent
REV=O/'review'
A=O.parents[2]
K=json.loads((S/'keys.json').read_text(encoding='utf-8-sig'));N=K['count']
J=json.loads((S/'anchors.json').read_text(encoding='utf8'))['joints']
NN=Image.Resampling.NEAREST
INK='#2a1430';GOLD='#fbc353';WHITE='#fffff1';ROSE='#ff9280'
def blank():return Image.new('RGBA',(256,192))
def merge(*images):
    t=blank()
    for m in images:t.alpha_composite(m)
    return t
with zipfile.ZipFile(S/'C3.ora') as z:
    layers=ET.fromstring(z.read('stack.xml')).findall('stack/layer')
    P={el.get('name').split(' / ')[1]:Image.open(io.BytesIO(z.read(el.get('src')))).convert('RGBA') for el in reversed(layers)}
    original=Image.open(io.BytesIO(z.read('mergedimage.png'))).convert('RGBA')

def track(name,i):
    i=i%N
    seq=K['tracks'][name]
    for (a,v),(b,w) in zip(seq,seq[1:]):
        if a<=i<=b:
            return round(v+(w-v)*(.5-.5*math.cos(math.pi*(i-a)/(b-a))))
    raise ValueError(name)

def move(im,x=0,y=0,deg=0,pivot='neck'):
    if deg:im=im.rotate(-deg,NN,center=tuple(J[pivot]))
    return ImageChops.offset(im,x,y) if x or y else im

def expression(i):
    m=P['face'].copy();d=ImageDraw.Draw(m)
    wink=i in K['wink'];blink=i in K['blink']
    if not (wink or blink):return m
    half=(i in [K['wink'][0],K['wink'][-1]] or blink and (i-1 not in K['blink'] or i+1 not in K['blink']))
    for far,x,y in [(False,128,129),(True,143,127)]:
        if not far and wink:continue
        w=3 if far else 4
        d.rectangle((x-w-1,y-5,x+w,y+4),fill=(0,0,0,0))
        if half:
            d.line((x-w,y-1,x+w-1,y-1),INK,2);d.rectangle((x-2,y+1,x+2,y+2),fill='#193453');d.line((x-1,y+3,x+1,y+3),'#42d9b0')
        elif wink:
            d.line([(x+2,y-2),(x-3,y+1),(x+3,y+2)],INK,2);d.line((x-1,y+4,x+3,y+4),ROSE)
        else:d.line([(x-w,y),(x-1,y+2),(x+2,y+2),(x+w,y+1)],INK,2)
    if wink and not half:
        d.rectangle((133,131,139,136),fill=(0,0,0,0));d.line([(133,132),(134,134),(138,134),(140,131)],'#602340',2);d.line((135,135,137,135),'#f57070',2)
    return m

def rabbit(i):
    m=P['spirit'].copy();d=ImageDraw.Draw(m)
    if i in K['reply'] or i==19:
        for x in [163,169]:
            d.rectangle((x-1,143,x,145),'#ffffff');d.line([(x-2,145),(x,143),(x+1,145)],INK)
    if i in [24,25,41,42,43,47]:
        d.polygon([(157,134),(161,134),(164,139),(160,140),(157,138)],(0,0,0,0))
        d.polygon([(161,141),(155,138),(155,136),(159,136),(164,139)],'#eaffec','#121e37');d.line((157,137,161,139),'#12a299')
    return m

def sparkle(d,x,y,size):
    if size<1:return
    d.polygon([(x,y-size-1),(x+1,y-1),(x+size,y),(x+1,y+1),(x,y+size+1),(x-1,y+1),(x-size,y),(x-1,y-1)],GOLD)
    d.line((x,y-1,x,y+1),WHITE)

def glints(i,rx,ry):
    if i in (0,1,59):return P['fx']
    m=blank();d=ImageDraw.Draw(m)
    for x,y,t in [(156,155,0),(176,132,6)]:
        n=(i+t)%20
        sparkle(d,x+rx,y+ry,2 if n<=6 or n>=18 else 1 if n<11 or n>=15 else 0)
    if 43<=i<=49:
        sparkle(d,184+rx+(i-43),145+ry-(i-43),[1,2,3,3,2,1,0][i-43])
    return m

def hair(i):
    # Delay only the curled tips; the roots stay locked to the crown.
    lag=track('tilt',i-2)-track('tilt',i)
    lift=track('breathe',i-2)-track('breathe',i)
    l=P['locks']
    if not (lag or lift):return l
    t=blank()
    for y in range(100,148):
        f=min(1,max(0,(y-120)/26));dx=round(lag*f/6);dy=round(lift*f*.65)
        t.paste(l.crop((92,y,164,y+1)),(92+dx,y+dy))
        if dy>0:t.paste(l.crop((92,y,164,y+1)),(92+dx,y+dy-1))
    return t

def render(i,small=False):
    i=i%N
    x,y,a,ka,rx,ry,ra=[track(k,i) for k in ('weight','breathe','tilt','key','rabbitX','rabbitY','rabbitTilt')]
    hx=round(x*.5);hy=track('breathe',i-1)
    if i in (0,1,59):hy=0
    armx=round(track('weight',i-1)*.6);army=track('breathe',i-2)
    if i==N-1:army=0
    c={}
    for name,m in P.items():
        if name in ['locks','crown','face']:
            v=hair(i) if name=='locks' else expression(i) if name=='face' else m
            c[name]=move(v,x-round(a*.36),y,a)
        elif name=='hem':c[name]=move(m,hx,hy)
        elif name=='dress':c[name]=move(m,hx,y)
        elif name in ('nearSleeve','farSleeve','rest','palm'):c[name]=move(m,armx,army)
        elif name=='focus':c[name]=move(m,armx,army,ka,'nearHand')
        elif name=='spirit':c[name]=move(rabbit(i),rx,ry,ra,'spirit')
        elif name=='fx':c[name]=glints(i,rx,ry)
        else:c[name]=m
    if small:
        # Translate already sampled pieces in whole town pixels. Keep face/ears on their own grid.
        out=Image.new('RGBA',(112,84))
        for name,m in c.items():
            dx=dy=0
            if name in ('locks','face','crown'):dx=x-round(a*.36);dy=y
            if name in ('rest','palm','nearSleeve','farSleeve','focus'):dx=armx;dy=army
            if name=='dress':dx=hx;dy=y
            if name=='hem':dx=hx;dy=hy
            if name in ('spirit','fx'):dx=rx;dy=ry
            tile=move(m,-dx,-dy).resize((112,84),NN)
            tx,ty=round(dx*7/16),round(dy*7/16)
            if name in ('locks','face','crown','dress','nearSleeve','farSleeve','rest','palm','focus','hem'):
                ty=int(dy>0)
            if name=='spirit':
                tile=Image.new('RGBA',(112,84));d=ImageDraw.Draw(tile)
                d.polygon([(75,63),(78,62),(77,64),(78,65),(75,65)],GOLD,'#8d4431')
                d.polygon([(70,63),(68,59),(69,59),(72,61),(74,61),(76,59),(77,59),(76,62)],'#eaffec','#165e69')
                d.line((69,60,71,62),'#acf5cf');d.line((75,61,76,60),'#acf5cf')
                d.ellipse((69,60,76,66),'#42d9b0','#132239');d.ellipse((69,61,75,65),'#fffff1')
                for u in (71,74):
                    if i in K['reply'] or i==19:d.line((u-1,63,u,62),INK)
                    else:d.line((u,62,u,63),INK)
                d.line((72,64,73,64),'#cf2538');d.point((72,61),GOLD);d.point((70,64),ROSE);d.point((75,64),ROSE)
                if ra:tile=tile.rotate(-ra,NN,center=(73,63))
            out.alpha_composite(tile,(tx,ty))
        return out
    body=merge(*(m for n,m in c.items() if n not in ('spirit','fx')))
    g=(116+armx,157+army)
    assert c['focus'].getpixel(g)[3] and c['palm'].getpixel(g)[3]
    return (body,c['spirit'],c['fx']),dict(grip=g,left=[141+armx,156+army],rabbit=[167+rx,145+ry],tilt=a)

def build():
    for d in [REV,*[O/'frames'/v for v in ('body','spirit','fx')]]:d.mkdir(exist_ok=True,parents=True)
    frames=[];meta=[];width=[]
    for i in range(N):
        parts,j=render(i);b,s,f=parts
        for a,c in [(b,s),(b,f),(s,f)]:assert not ImageChops.multiply(a.getchannel(3),c.getchannel(3)).getbbox(),i
        for m,label in zip(parts,['body','spirit','fx']):
            assert sum(m.getchannel(3).histogram()[1:255])==0
            m.save(O/'frames'/label/f'{i:02}.png')
        for x,y in (J['nearSole'],J['farSole']):assert b.getpixel((x,y-1))[3] and not b.getpixel((x,y))[3]
        x,y,r,h=b.getbbox();width.append(r-x)
        frames.append(merge(*parts));meta.append(dict(frame=i,width=r-x,**j))
    print('Width',min(width),max(width),'frame 0',ImageChops.difference(frames[0],original).getbbox(alpha_only=False))
    assert frames[0].tobytes()==original.tobytes() and frames[0].tobytes()==merge(*render(N)[0]).tobytes()
    assert max(width)<=57
    (O/'frames'/'timing.json').write_text(json.dumps(dict(ms=K['ms'],loop=True,canvas=[256,192],pivot=[128,192],ground=J['root'],feet=[J['nearSole'],J['farSole']],frames=meta),indent=2),encoding='utf8')
    return frames

def size(im,k):return im.resize((im.width*k,im.height*k),NN)

def gif(frames,path):
    # Use one indexed palette and disable error diffusion so still areas never crawl.
    ref=Image.new('RGB',(frames[0].width*4,frames[0].height))
    for n,i in enumerate([0,13,36,44]):ref.paste(frames[i],(n*frames[0].width,0))
    palette=ref.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
    out=[m.convert('RGB').quantize(palette=palette,dither=Image.Dither.NONE) for m in frames]
    out[0].save(path,save_all=True,append_images=out[1:],loop=0,duration=K['ms'],optimize=False,disposal=1)
    with Image.open(path) as f:
        time=0
        for k in range(f.n_frames):
            f.seek(k);assert f.convert('RGB').tobytes()==out[time//K['ms']].convert('RGB').tobytes();time+=f.info['duration']
        assert time==N*K['ms'] and f.info['loop']==0

def show(m):
    bg=Image.new('RGBA',(122,109),'#2c3950');d=ImageDraw.Draw(bg)
    d.line((0,96,121,96),'#465572');d.ellipse((31,94,65,98),'#182439');bg.alpha_composite(m,(-80,-84));return bg

def preview(frames):
    p=[show(m) for m in frames];gif([size(m,5) for m in p],REV/'signal.gif')
    sheet=Image.new('RGB',(122*4,109),'#2c3950')
    for j,k in enumerate([0,28,36,44]):sheet.paste(p[k],(122*j,0))
    size(sheet,2).save(REV/'beats.png')
    frames[0].save(REV/'transparent.png',save_all=True,append_images=frames[1:],duration=K['ms'],loop=0,disposal=0,blend=0)
    if '--frames-only' in sys.argv:return
    world=Image.open(A/'maps/dusk-town-rework-v1/production-a/districts-v02/world.png').convert('RGBA')
    base=world.crop((598,385,810,491));town=[]
    sword=Image.open(A/'swordsman/2026-12-25/motion-link-v01/frames/i00.png').convert('RGBA')
    for x in [77,135]:
        for left,top,w,h in [(-10,-2,20,4),(-13,-1,26,2)]:base.alpha_composite(Image.new('RGBA',(w,h),'#37232552'),(x+left,78+top))
    base.alpha_composite(sword.resize((112,84),NN),(21,-1))
    for i in range(N):
        v=base.copy();v.alpha_composite(render(i,True),(79,-1));town.append(v)
    gif([size(m,4) for m in town],REV/'town.gif')
    sheet=Image.new('RGB',(4*70,2*55))
    for j,k in enumerate([0,13,25,32,36,41,44,48]):sheet.paste(town[k].crop((110,30,180,85)),((j%4)*70,(j//4)*55))
    size(sheet,4).save(REV/'town-poses.png')

if __name__=='__main__':preview(build())
