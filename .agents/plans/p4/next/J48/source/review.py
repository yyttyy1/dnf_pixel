"""Export five editable pose examples, native and town comparisons, a crop and a loop."""
import io
import json
import xml.etree.ElementTree as ET
from functools import lru_cache
from math import lcm
from zipfile import ZipFile,ZipInfo
from PIL import Image,ImageDraw
from build import C, ITEMS, MS, OUT, poses, render

NN=Image.Resampling.NEAREST
PRE=OUT/'review'
SAMPLES={'idle':0,'walk-right':0,'walk-left':4,'run-right':3,'run-left':7}


def model(name,i,data):
    layers=data[0]
    body,hands,keys=render(name,i,data)
    active='worn_staff'
    stack=[]
    for n,k,m in layers:
        if n=='focus':
            for item,(picture,_,_) in keys.items():
                if item!='none':stack.append((ITEMS[item]+' / '+item,picture,item==active))
        else:stack.append((C.names[k]+' / '+n,m,True))
    root=ET.Element('image',name=name,w='256',h='192',version='0.0.3')
    children=ET.SubElement(root,'stack')
    raw=OUT/'source/models'
    raw.mkdir(exist_ok=True,parents=True)
    file=raw/f'{name}-{i:02}.ora'
    with ZipFile(file,'w') as z:
        def blob(path,bytes_):
            z.writestr(ZipInfo(path,(2026,12,26,0,0,0)),bytes_)
        def png(path,m):
            stream=io.BytesIO();m.save(stream,format='PNG');blob(path,stream.getvalue())
        blob('mimetype','image/openraster')
        for index,(label,m,show) in enumerate(reversed(stack)):
            src=f'data/{index:02}.png'
            png(src,m)
            ET.SubElement(children,'layer',name=label,src=src,x='0',y='0',opacity='1.0',
                          visibility='visible' if show else 'hidden',**{'composite-op':'svg:src-over'})
        blob('stack.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True))
        full=C.union((body,keys[active][0],hands))
        png('mergedimage.png',full);png('Thumbnails/thumbnail.png',full)
    with ZipFile(file) as z:
        rows=ET.fromstring(z.read('stack.xml')).findall('stack/layer')
        unpacked=[(row.get('name').split(' / ')[-1],Image.open(io.BytesIO(z.read(row.get('src')))))
                  for row in reversed(rows)]
        for item,(m,_,_) in keys.items():
            restored=C.union(pic for n,pic in unpacked if n not in ITEMS or n==item)
            assert restored.tobytes()==C.union((body,m,hands)).tobytes(),(name,item)


def background(cols,rows,width,height,ground):
    sheet=Image.new('RGBA',(cols*width,rows*height))
    d=ImageDraw.Draw(sheet)
    for j in range(rows):
        for i in range(cols):
            x,y=width*i,height*j
            d.rectangle((x,y,x+width-1,y+height-1),['#27364d','#2d4059'][(i+j)%2])
            d.line((x+6,y+ground,x+width-7,y+ground),'#465a70')
    return sheet


def pictures():
    book=json.loads((OUT/'index.json').read_text(encoding='utf8'))
    clips={name:[f for f in book['frames'] if f['clip']==name and '/idle-left/' not in f['id']]
           for name in SAMPLES}

    @lru_cache(maxsize=80)
    def png(path):
        with Image.open(OUT/path) as m:return m.copy()

    @lru_cache(maxsize=500)
    def sprite(name,i,item):
        row=clips[name][i]
        return C.union(png(p) for p in (row['body'],row['weapons'][item]['image'],row['hands']))

    native=background(5,5,144,100,92)
    town=background(5,5,78,54,46)
    detail=background(5,5,60,52,49)
    for j,(name,i) in enumerate(SAMPLES.items()):
        for col,item in enumerate(ITEMS):
            m=sprite(name,i,item)
            native.alpha_composite(m.crop((56,88,200,188)),(144*col,100*j))
            town.alpha_composite(m.resize((112,84),NN).crop((17,33,95,87)),(78*col,54*j))
            x,y=clips[name][i]['gripMain']
            detail.alpha_composite(m.crop((x-30,y-26,x+30,y+26)),(60*col,52*j))
    native.save(PRE/'native.png');town.save(PRE/'town.png');C.scaled(detail,4).save(PRE/'grip-4x.png')

    cycle=('idle','walk-right','run-left')
    count=lcm(*(len(clips[name]) for name in cycle))
    def composite(t):
        m=background(5,3,144,100,92)
        for j,name in enumerate(cycle):
            for col,item in enumerate(ITEMS):
                frame=sprite(name,t%len(clips[name]),item)
                m.alpha_composite(frame.crop((56,88,200,188)),(144*col,100*j))
        return m.convert('RGB')
    frames=[composite(t) for t in range(count)]
    assert frames[0].tobytes()==composite(count).tobytes()
    colors=sorted({c for image in frames for _,c in image.getcolors(512)})
    assert len(colors)<=256
    # The eye's navy and the blue key's darkest facet fall into one bucket
    # with a nearest-colour quantizer. Write the precise RGB index instead.
    palette=[v for c in colors for v in c]
    lookup={c:i for i,c in enumerate(colors)}
    indexed=[]
    for frame in frames:
        pixels=bytes(map(lookup.__getitem__,frame.get_flattened_data()))
        image=Image.frombytes('P',frame.size,pixels)
        image.putpalette(palette)
        indexed.append(image)
    file=PRE/'staves.gif'
    indexed[0].save(file,save_all=True,append_images=indexed[1:],optimize=False,duration=MS,loop=0)
    with Image.open(file) as gif:
        assert gif.n_frames==count
        for i,m in enumerate(frames):
            gif.seek(i)
            assert gif.info['duration']==MS and gif.convert('RGB').tobytes()==m.tobytes()
    print(count,'GIF frames,',len(colors),'palette entries, pixel exact; 5 ORA x 5 states')


if __name__=='__main__':
    PRE.mkdir(exist_ok=True)
    for clip,rows in poses():
        if clip in SAMPLES:
            i=SAMPLES[clip]
            model(clip,i,rows[i][0])
    pictures()
