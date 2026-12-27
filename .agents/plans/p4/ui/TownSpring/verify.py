"""Offline art review only, mirrors TownCanvas.Draw layer order, no live game or saves."""
from hashlib import sha256
from io import BytesIO
from PIL import Image, ImageChops
import json
import sys
from spring import HERE, ROOT, SIZE, ART


def diff_count(a,b):
    delta = ImageChops.difference(a.convert('RGB'),b.convert('RGB'))
    return SIZE[0]*SIZE[1]-delta.convert('L').histogram()[0]


def png(image):
    buf=BytesIO()
    image.save(buf, format='PNG')
    return buf.getvalue()


def save(path,data):
    if '--check' in sys.argv:
        assert path.read_bytes()==data,path
    else:
        path.write_bytes(data)


def proof(folder):
    file=folder/'town_base.png'
    image=Image.open(file)
    assert image.size==SIZE and image.mode=='RGB' and image.format=='PNG' and not image.is_animated
    base=image.convert('RGBA')
    report={'asset':sha256(file.read_bytes()).hexdigest(),'size':SIZE,'mode':image.mode}
    report['sourceSHA256']={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.glob('*.bytes'))}
    report['sourceTMX']=sha256((ART/'tiled/DuskTown.tmx').read_bytes()).hexdigest()
    report['changedLumaPixelsAgainstOriginal']=diff_count(image,Image.open(ROOT/'town_base.bytes'))
    keys='bridge_open clock_stopped clock_ringing lamp_gate_on lamps_all_on inn_open lamplighter_rescued'.split()
    layers={}
    for key in keys:
        layer=Image.open(ROOT/f'town_{key}.bytes')
        assert layer.size==SIZE and layer.mode=='RGBA'
        assert layer.tobytes()==Image.open(ART/f'exports/town_{key}.png').tobytes()
        layers[key]=layer
    report['stateLayerActivePixels']={key:diff_count(base, Image.alpha_composite(base,layer)) for key,layer in layers.items()}
    assert min(report['stateLayerActivePixels'].values())>0
    def render(indices):
        canvas=base.copy()
        for i in indices:
            canvas.alpha_composite(layers[keys[i]])
        return canvas.convert('RGB')
    initial=render([1]); bridge=render([0,1,3,4,5,6]); bell=render([2,3,4,5,6])
    report['compositeRGB']={name:sha256(page.tobytes()).hexdigest() for name,page in [('initial',initial),('openBridge',bridge),('ringingBell',bell)]}
    assert len(set(report['compositeRGB'].values()))==3
    preview=Image.new('RGB',(1284,724),(23,16,34))
    for box,(left,top,state) in enumerate([(400,504,initial),(385,220,initial),(0,296,bridge),(896,170,bell)]):
        preview.paste(state.crop((left,top,left+640,top+360)),(644*(box%2),364*(box//2)))
    save(folder/'preview.png',png(preview))
    strip=Image.new('RGB',(248,6*61),(23,16,34))
    for line,(x,y,page) in enumerate([(192,467,bridge),(1304,227,bell),(1100,545,bridge),(1386,564,bell),(657,753,bridge),(339,185,bell)]):
        for col,variant in enumerate((initial,page)):
            strip.paste(variant.crop((x-61,y-29,x+61,y+29)),(125*col,61*line))
    save(folder/'states.png',png(strip.resize((strip.width*4,strip.height*4),Image.Resampling.NEAREST)))
    atlas=Image.open(ROOT/'chapter_decor.bytes')
    assert atlas.size==(384,384)
    deco=base.copy()
    anchors=[(560,680,3),(816,74,2),(76,458,2),(808,498,2),(444,516,3),(798,554,3)]
    i=0
    visible=[]
    for x,y,n in anchors:
        for j in range(n):
            u,v=i%4*96,i//4*96
            original=deco.crop((x,y,x+96,y+96))
            changed=Image.alpha_composite(original,atlas.crop((u,v,u+96,v+96)))
            assert ImageChops.difference(original.convert('RGB'),changed.convert('RGB')).getbbox()
            visible.append(i)
            i+=1
    report['visibleChapterAtlasFrames']=visible
    report['evidenceSHA256']={p.name:sha256(p.read_bytes()).hexdigest() for p in [folder/'preview.png',folder/'states.png']}
    save(folder/'verification.json',(json.dumps(report,indent=2)+'\n').encode())
    print(folder.name, report['stateLayerActivePixels'],len(visible))


if __name__=='__main__':
    for folder in (HERE,HERE.parent/'TownLantern'):
        proof(folder)
