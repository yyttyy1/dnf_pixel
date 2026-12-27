"""TownV02 native planes, deterministic light and urban detail for the two coastal seasons."""
from pathlib import Path
from xml.etree import ElementTree as ET
from math import sin, cos, pi, sqrt, atan2, hypot, tau
from random import Random
from PIL import Image, ImageDraw, ImageChops, ImageFilter
import sys

HERE = Path(__file__).resolve().parent
ART = HERE.parents[3]/'art/maps/dusk-town-rework-v1/production-a/layers-v02/tiled'
TOWN = HERE.parents[3]/'tmp/p4-j34/Project/Assets/Resources/TownV02'
W,H = SIZE = (1536,864)
HOUSES = [(242,61,88),(653,77,104),(967,43,70),(1171,82,109),(1421,203,230),(385,293,320),
          (864,293,320),(386,507,534),(895,486,513),(1038,629,656),(1402,675,702)]
def sheet(): return Image.new('RGBA',SIZE)
def mask(): return Image.new('L',SIZE)
def stack(*pages):
    dst=sheet()
    for im in pages: dst.alpha_composite(im)
    return dst


def tiled():
    source=ET.parse(ART/'DuskTown.tmx')
    atlas=[None]
    for ref in source.findall('tileset'):
        file=ART/ref.get('source')
        assert int(ref.get('firstgid'))==len(atlas)
        tiles=Image.open(file.parent/ET.parse(file).find('image').get('source')).convert('RGBA')
        atlas.extend(tiles.crop((x,y,x+8,y+8)) for y in range(0,tiles.height,8) for x in range(0,tiles.width,8))
    result=[]
    for layer in source.findall('layer')[:15]:
        im=sheet()
        for i,num in enumerate(map(int,layer.find('data').text.split(','))):
            if num: im.paste(atlas[num],((i%192)*8,(i//192)*8))
        result.append(im)
    assert stack(*result).tobytes()==Image.open(TOWN/'town_base.bytes').tobytes()
    return result


def palette(s): return [tuple(bytes.fromhex(c)) for c in s.split()]
def mix(a,b,t): return tuple(round(c+(d-c)*t) for c,d in zip(a,b))
def tone(im,ramp,steps):
    rgb=palette(ramp)
    assert len(rgb)==len(steps) and steps[0]==0 and steps[-1]==255
    colours=[mix(a,b,n/(v-u)) for a,b,u,v in zip(rgb,rgb[1:],steps,steps[1:]) for n in range(v-u)]+[rgb[-1]]
    lum=im.convert('L')
    return Image.merge('RGBA', [lum.point(channel) for channel in zip(*colours)]+[im.getchannel('A')])


def falloff(im, x,y,rx,ry,c,strength):
    px=im.load()
    for dx in range(-rx,rx+1):
        for dy in range(-ry,ry+1):
            if not (0<=x+dx<W and 0<=y+dy<H): continue
            radius=hypot(dx/rx,dy/ry)
            if radius>=1: continue
            original=px[x+dx,y+dy]
            if original[-1] and len(original)==4:
                px[x+dx,y+dy]=(*mix(original,c,round(strength*(1-radius)**2*32)/32),original[-1])


def plaza(im, snow):
    d=ImageDraw.Draw(im)
    p=palette('466789 7098b7 96c0d3 bddded dceef5 fbfef6' if snow else '2d4f60 547880 70a0a2 babb9b f0d593 fff3c5')
    x,y=704,448
    def ring(radius,colour,width=1):
        d.ellipse((x-radius,y-radius//2,x+radius,y+radius//2),outline=colour,width=width)
    def pt(a,r): return x+round(cos(a)*r),y+round(sin(a)*r/2)
    for j in range(3): ring(69-j,p[j+1])
    d.ellipse((x-64,y-32,x+64,y+32),p[2],p[4])
    for i in range(72):
        a=i*tau/72
        d.line((*pt(a,73),*pt(a,78 if i%3 else 82)),p[1] if i%3 else p[0],1 if i%3 else 2)
    for i in range(6 if snow else 8):
        a=i*tau/(6 if snow else 8)
        if snow:
            for n in (26,43):
                for side in (-1,1): d.line((*pt(a,n),*pt(a+side*.3,n+13)),p[4],3)
            d.line((*pt(a,0),*pt(a,61)),p[5],3)
        else:
            tip=95 if not i%2 else 59
            for s in (-1,1):
                d.polygon([pt(a,0),pt(a+s*tau/16,18),pt(a,tip)],p[4] if s==-1 else p[0],p[0])
    d.ellipse((x-9,y-5,x+9,y+5),p[3],p[0])
    d.ellipse((x-5,y-4,x+4,y+1),p[5])


def finish(folder, im):
    target=folder/'town_base.png'
    assert im.getchannel('A').getextrema()==(255,255)
    out=im.convert('RGB')
    if '--check' in sys.argv:
        assert Image.open(target).tobytes()==out.tobytes()
    else:
        out.save(target)
    review=HERE.parents[3]/('tmp/p4-ui-'+folder.name.lower())
    review.mkdir(exist_ok=True)
    preview=stack(im,Image.open(TOWN/'town_clock_stopped.bytes'))
    preview.save(review/'review.png')
    preview.crop((400,504,1040,864)).resize((1280,720),Image.Resampling.NEAREST).save(review/'entry.png')
    print('PASS',target,out.mode,out.size,flush=True)


layers=tiled()
lanes=ImageChops.lighter(*[Image.frombytes('L',SIZE,(TOWN/f'{k}.bytes').read_bytes()) for k in ('broken','repaired')])
