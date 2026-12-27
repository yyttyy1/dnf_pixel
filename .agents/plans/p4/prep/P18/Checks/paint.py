"""Rasterize the unmodified C# command stream with point sampling and a local CJK font."""
from pathlib import Path
import json, functools
from PIL import Image, ImageFont, ImageDraw, ImageChops

@functools.lru_cache(None)
def font(size, bold):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)

@functools.lru_cache(None)
def sheet(path):
    return Image.open(path).convert('RGBA')

def render(path):
    scene = json.loads(path.read_text(encoding='utf8'))
    surface = Image.new('RGBA',(scene['width'],scene['height']))
    draw = ImageDraw.Draw(surface)
    labels, smallest = [], 1000
    for c in scene['commands']:
        x,y,w,h = (c[k] for k in ('X','Y','Width','Height'))
        assert x>=0 and y>=0 and x+w<=surface.width and y+h<=surface.height,(path,c)
        color = tuple(c['Color'].to_bytes(4,'big'))
        if c['Kind']==0:
            surface.alpha_composite(Image.new('RGBA',(w,h),color),(x,y))
        elif c['Kind']==1:
            size = c['Size']
            while size>0:
                face = font(size,c['Bold'])
                l,t,r,b=face.getbbox(c['Value'])
                if r-l<=w and b-t<=h: break
                size-=1
            assert size>=min(9,c['Size']), (path,c['Value'],size)
            smallest = min(smallest,size)
            a=x+(w-r+l)//2; btm=y+(h-b+t)//2
            assert all(a+r-l<=lx or a>=rx or btm+b-t<=ty or btm>=by for lx,ty,rx,by in labels), (path,c['Value'])
            labels.append((a,btm,a+r-l,btm+b-t))
            draw.text((a-l,btm-t),c['Value'],fill=color,font=face)
        else:
            atlas=sheet(path.parent/'Assets/Resources'/(c['Value']+'.png'))
            a,b,sw,sh=(c[k] for k in ('SourceX','SourceY','SourceW','SourceH'))
            assert a>=0 and b>=0 and a+sw<=atlas.width and b+sh<=atlas.height
            piece=atlas.crop((a,b,a+sw,b+sh)).resize((w,h),Image.Resampling.NEAREST)
            if c['Flip']: piece=piece.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if c['Color']!=0xffffffff: piece=ImageChops.multiply(piece,Image.new('RGBA',(w,h),color))
            surface.alpha_composite(piece,(x,y))
    surface.convert('RGB').save(path.with_suffix('.png'))
    return len(labels),smallest

def proof(case):
    report=[]
    for scene in sorted(case.glob('hud-*.json')):
        count,smallest=render(scene)
        report.append(f'{scene.stem},{count},{smallest}')
    assert report
    (case/'geometry.csv').write_text('frame,labels,minimumFontPx\n'+'\n'.join(report)+'\n',encoding='utf8')
    print('PASS',len(report),'rasterized frames; in bounds and no overlapping glyph boxes')
