"""Export from source; run `python -B export.py`. Needs Pillow."""
import json, sys, hashlib
from PIL import Image, ImageDraw, ImageFilter
from forge import ROOT, RES, ROWS, Brush, cart, slinger


def draw(source,stage,state,n):
    w,h=(256,224) if stage else (128,128)
    # Render overscan so accidentally cropped weapon tips cannot go undetected.
    canvas=Image.new('RGBA',(w+128,h+128))
    b=Brush(canvas,w//2+64,h-12+64)
    if stage: source(b,state,n,stage)
    else: source(b,state,n)
    alpha=canvas.getchannel('A')
    # One-pixel external ink, preserving the original inside strokes on highlights.
    back=Image.new('RGBA',canvas.size,'#211e30')
    back.putalpha(alpha.filter(ImageFilter.MaxFilter(3)))
    canvas=Image.alpha_composite(back,canvas)
    l,t,r,d=canvas.getbbox()
    assert l>64 and t>64 and r<w+64 and d<h+64, (state,n,(l-64,t-64,r-64,d-64))
    return canvas.crop((64,64,w+64,h+64))


def export(key,source,stage,timing):
    sheet=Image.new('RGBA',(8*(256 if stage else 128),6*(224 if stage else 128)))
    result=[]
    cells=[]
    for j,state in enumerate(ROWS):
        samples=[]
        hashes=set()
        for i in range(8):
            frame=draw(source,stage,state,i)
            x,y,w,h=frame.getbbox()
            assert 0<x<w<frame.width and 0<y<h<frame.height
            assert {value for count,value in frame.getchannel('A').getcolors()}=={0,255}
            samples.append([x,y,w,h])
            hashes.add(hashlib.sha256(frame.tobytes()).digest())
            sheet.paste(frame,(i*frame.width,j*frame.height))
            cells.append(frame)
        assert len(hashes)>=3, (key,state,len(hashes))
        result.append({'row':state,'unique':len(hashes),'bounds':samples})
    target=RES/(key+'.png')
    sheet.save(target)
    return {'name':key,'sheet':sheet.size,'rows':result,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()},cells,timing


def preview(packs):
    # Each clip runs on the original combat clock (10ms GIF granularity).
    def group(ts):
        out=[]
        now=0
        for row,ms in zip((0,1,2,3,4,5),ts):
            for k in range(8):out.append((now+round((k+1)*ms/80)*10,row*8+k))
            now+=ms
        return out
    timelines=[group(timing) for _,_,timing in packs]
    starts=sorted({0}|{end for row in timelines for end,_ in row})
    frames=[]
    secs=[]
    w,h=(728,224) if len(packs)==4 else (264,120)
    for ts,until in zip(starts,starts[1:]):
        pic=Image.new('RGB',(w,h),'#34374b')
        d=ImageDraw.Draw(pic)
        d.rectangle((0,h-20,w,h),'#46495b')
        for idx,(line,(_,cells,_)) in enumerate(zip(timelines,packs)):
            cell=next((i for end,i in line if end>ts),0)
            frame=cells[cell]
            foot=(54,180,368,610)[idx]
            d.ellipse((foot-28,h-21,foot+28,h-11),'#28283c')
            pic.paste(frame,(foot-frame.width//2,h-frame.height-4),frame)
        frames.append(pic.resize((w*2,h*2),Image.Resampling.NEAREST))
        secs.append(until-ts)
    frames[0].save(ROOT/'motions.gif',save_all=True,append_images=frames[1:],loop=0,duration=secs,disposal=2)
    contact=Image.new('RGB',(8*226,4*212),'#35374b')
    for j,(_,cells,_) in enumerate(packs):
        for i,k in enumerate([0,11,18,22,23,24,34,42]):
            frame=cells[k]
            x=i*226;y=j*212
            d=ImageDraw.Draw(contact)
            d.rectangle((x+1,y+1,x+224,y+210),'#424358' if i%2 else '#4a4c60')
            d.ellipse((x+99,y+191,x+159,y+199),'#28283c')
            contact.paste(frame,(x+129-frame.width//2,y+208-frame.height),frame)
    contact.save(ROOT/'poses.png')


if __name__=='__main__':
    RES.mkdir(parents=True,exist_ok=True)
    packs=[export('mine_shield',cart,0,(800,640,880,500,1050,900)),
           export('mine_slinger',slinger,0,(800,640,920,100,740,900))]
    if '--small' not in sys.argv:
        from forge import overseer
        for p in [1,2]:
            packs.append(export('mine_overseer'+('_p2' if p==2 else ''),overseer,p,(800,640,1020,150,1580,900)))
    preview(packs)
    report=[info for info,_,_ in packs]
    (ROOT/'verification.json').write_text(json.dumps(report,separators=(',',':')),encoding='utf8')
    for info in report: print(info['name'],info['sheet'],[r['unique'] for r in info['rows']])
