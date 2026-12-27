"""Compare reconstructed RGBA, source rectangles and the real town's occupied pixels."""
import json
from PIL import Image, ImageChops, ImageFont, ImageDraw
from .paint import build, ART


def review(root, town, file):
    atlas = Image.open(file)
    expected,meta = build()
    assert atlas.mode=='RGBA' and expected.size==atlas.size and atlas.tobytes()==expected.tobytes()
    assert meta==json.loads((ART/'atlas.json').read_text('utf8'))
    records = ['J26 | contact sheet, not a Player screenshot', 'Atlas RGBA + source rebuild + frame index OK']
    parts = {}
    for key,(x,y,w,h) in meta['frames'].items():
        im = parts[key] = atlas.crop((x,y,x+w,y+h))
        assert im.getchannel('A').getextrema()==(0,255)
        records.append(f'{key}: {w} x {h}, alpha 0..255, {len(im.getcolors())} RGBA')
    lamp = parts['FerryLamp']
    x,y = meta['world']['FerryLamp']
    box = (x,y,x+lamp.width,y+lamp.height)
    def load(name): return Image.open(town/(name+'.bytes')).convert('RGBA')
    def clear(mask,why):
        assert not ImageChops.multiply(mask, lamp.getchannel('A')).getbbox(), why
    for nav in ('broken','repaired'):
        mask = Image.frombytes('L',(1536,864),(town/(nav+'.bytes')).read_bytes())
        clear(mask.crop(box),nav)
        assert mask.getpixel((228,584))==255
        records.append(nav+': zero overlap with walkable feet; (228,584) within pier radius')
    sheet = Image.new('RGBA',(1280,1120),'#16182e')
    def put(im,xy,k=1):
        sheet.alpha_composite(im.resize((im.width*k,im.height*k),Image.Resampling.NEAREST),xy)
    put(parts['MistSail'], (0,0),4)
    put(parts['MistSail'], (26,375),2)
    put(parts['MistSail'], (696,375))
    put(parts['FerryLamp'], (1044,375), 2)
    put(parts['FerryLamp'], (1168,375))
    put(parts['MirrorBadge'], (696,484),2)
    put(parts['MirrorBadge'], (872,494))
    put(parts['MirrorBadge'], (956,515),4)
    d = ImageDraw.Draw(sheet)
    d.text((768,507),'双影',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20),fill='#fff2d9',anchor='mm')
    d.text((1100,563),'双影',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',40),fill='#fff2d9',anchor='mm')
    d.text((26,581),'ATLAS  /  4x    +    2x    +    1x        |        PIER  /  BASE    +    FIRST VOYAGE  (east / west)',fill='#edc58d')
    base,decor = load('town_base'),load('chapter_decor')
    for sail in (5,6):
        tile = decor.crop((96*(sail%4),96,96*(sail%4+1),192))
        for i,id in enumerate(['ferry','ferry_rope','ferry_lit']):
            scene = base.copy()
            layer = Image.new('RGBA',base.size)
            layer.alpha_composite(tile,(76,458))
            layer.alpha_composite(load('Rumors/'+id),(88,510))
            clear(layer.getchannel('A').crop(box),id)
            records.append(f'sail {sail} + {id}: 0px overlap')
            scene.alpha_composite(layer)
            if sail==5:
                d.text((54+i*424,634),id,fill='#99dfd2')
                put(scene.crop((85,480,225,658)),(54+i*424,668))
            scene.alpha_composite(lamp,(x,y))
            if sail==5: put(scene.crop((85,480,225,658)),(216+i*424,668))
            else: put(scene.crop((75,532,235,658)),(54+i*424,854),2)
    sheet.save(root/'preview.png')
    (root/'images.txt').write_bytes(('\n'.join(records)+'\n').encode())
