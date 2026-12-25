"""Compose original F1 strokes with the B1 clean artwork and its actual visible masks."""
import csv,io,json,subprocess,sys
import struct,zlib
from PIL import Image,ImageChops,ImageDraw,ImageFont,ImageOps
from read_frames import OUT,V1,H,ROOT,SIZE,load,parse,write,read

REVIEW=OUT/'review'
BG='#283448'
HITS={'X':249,'A':128.5,'S':343,'D':80}
LIGHT=V1/'source/light.mjs'

def clip(front,body,r):
    # Bias one pixel inward from exposed skin/cloth edges. Original art is never modified.
    unseen=body.point(lambda v:255 if v else 0)
    d=ImageDraw.Draw(unseen)
    for x,y in [r['main'],r['off']]: d.ellipse((x-8,y-8,x+8,y+8),fill=255)
    f=front.copy(); f.putalpha(ImageChops.subtract(front.getchannel('A'),unseen))
    return f,unseen

def actors(specs):
    stamp=H/'H7/v02/B1/pixel/315.png'
    ref=Image.open(stamp).convert('RGBA')
    r315=next(r for r in specs['X']['poses'] if r['ms']==315)
    assert all(read(H/'H7/v02/B1/poses/anchors.json')['measured'][a]==v for a,v in r315['measured'].items())
    raw=io.BytesIO(subprocess.run(['node',LIGHT],input=json.dumps(specs).encode(),capture_output=True,check=True).stdout)
    out={}
    report={}
    for k,s in specs.items():
        n=0
        for r in s['poses']:
            back,front=[Image.frombytes('RGBA',SIZE,raw.read(256*192*4)) for _ in range(2)]
            if not r['available']: continue
            actor=Image.open(ROOT/r['image']).convert('RGBA')
            if k=='X' and r['ms']==315:
                assert actor.tobytes()==ref.tobytes(),'B1 315 ms changed; compare before substituting'
            body=Image.new('L',SIZE)
            for mask in r['masks']:
                body=ImageChops.lighter(body,Image.open(ROOT/mask).convert('RGBA').getchannel('A'))
            front,blocked=clip(front,body,r)
            assert not ImageChops.multiply(front.getchannel('A'),blocked).getbbox()
            out[k,r['ms']]=(actor,back,front,body)
            n+=1
        report[k]=dict(ready=n,total=len(s['poses']),missing=[r['image'] for r in s['poses'] if not r['available']])
    assert not raw.read()
    return out,report

def compose(stack, left=False):
    actor,back,front,_=stack
    if left: actor,back,front=(ImageOps.mirror(x) for x in (actor,back,front))
    return Image.alpha_composite(Image.alpha_composite(back,actor),front)

def animate(path,images,durations):
    def chunk(tag,body):
        import binascii
        return struct.pack('>I',len(body))+tag+body+struct.pack('>I',binascii.crc32(tag+body)&0xffffffff)
    w,h=images[0].size
    out=bytearray(b'\x89PNG\r\n\x1a\n')
    out+=chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))
    out+=chunk(b'acTL',struct.pack('>II',len(images),0))
    seq=0
    for im,ms in zip(images,durations,strict=True):
        out+=chunk(b'fcTL',struct.pack('>IIIIIHHBB',seq,w,h,0,0,int(round(ms*2)),2000,0,0))
        seq+=1
        rgb=im.convert('RGB').tobytes()
        data=zlib.compress(b''.join(b'\0'+rgb[i:i+w*3] for i in range(0,len(rgb),w*3)),4)
        if seq==1: out+=chunk(b'IDAT',data)
        else:
            out+=chunk(b'fdAT',struct.pack('>I',seq)+data);seq+=1
    out+=chunk(b'IEND',b'')
    path.write_bytes(out)

def stamp(stack,which='Full'):
    # A double image exposes both skin/cloth occlusion and blade edge without rebuilding body pixels.
    actor,back,front,_=stack
    page=Image.new('RGB',(512,192),BG)
    page.paste(actor,(0,0),actor)
    page.paste(compose(stack),(256,0),compose(stack))
    return page

def export_layers(specs,frames):
    # Untrimmed cells use the same bottom-center pivot as the original poses.
    folder=OUT/"layers"
    folder.mkdir(exist_ok=True)
    w,h=SIZE
    for key,action in specs.items():
        timed=[r for r in action["poses"] if r["hold"]>0]
        cols=6
        size=(w*cols,h*((len(timed)+cols-1)//cols))
        sheets={name:Image.new("RGBA",size) for name in ("back","front")}
        action["layers"]={name:f"layers/{key}-{name}.png" for name in sheets}
        i=0
        for pose in action["poses"]:
            pose["rect"]=None
            if not pose["hold"]: continue
            x,y=w*(i%cols),h*(i//cols)
            i+=1
            if not pose["available"]: continue
            actor,back,front,body=frames[key,pose["ms"]]
            pose["rect"]=[x,y,w,h]
            # Direct copy preserves straight alpha, including dim translucent strokes.
            sheets["back"].paste(back,(x,y))
            sheets["front"].paste(front,(x,y))
        for name,image in sheets.items(): image.save(OUT/action["layers"][name])

def render():
    REVIEW.mkdir(parents=True,exist_ok=True)
    specs=load(record_inputs=True)
    frames,report=actors(specs)
    with (OUT/'timing.csv').open('w',encoding='utf-8',newline='') as f:
        cols=['action','pose_id','ms','hold_ms','segment','segment_ms','event_ms','image','main','off','guard','tip','available']
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
        for k,s in specs.items():
            for r in s['poses']:
                w.writerow(dict(action=k,pose_id=r['pose_id'],ms=r['ms'],hold_ms=r['hold'],segment=r['segment'],
                    segment_ms=r['segment_ms'],event_ms=s['event'],image=r['image'],main=r['measured']['Grip_Main'],
                    off=r['measured']['Grip_Off'],guard=r['measured']['Guard'],tip=r['measured']['Tip'],available=r['available']))
    export_layers(specs,frames)
    write('timing.json',dict(version='v02-side-b1',size=SIZE,pivot=[128,192],ppu=32,actions=specs))
    rows=[]
    for k,t in [('X',249),('X',315),('A',128.5),('S',343),('D',80),('D',270),('D',310)]:
        if (k,t) not in frames: continue
        rows.append(stamp(frames[k,t]))
    sheet=Image.new('RGB',(512,len(rows)*192),'#152033')
    for i,im in enumerate(rows): sheet.paste(im,(0,i*192))
    sheet.save(REVIEW/'switch.png')
    for k,s in specs.items():
        seq=[];clock=[];hit=[]
        for r in s['poses']:
            if not r['hold'] or (k,r['ms']) not in frames: continue
            seq.append(stamp(frames[k,r['ms']]))
            clock.append(r['hold'])
            hit.append(r['hold']+(s['stop'] if r['ms']==s['event'] else 0))
        if not seq: continue
        animate(REVIEW/f'{k}-native.apng',seq,clock)
        animate(REVIEW/f'{k}-slow.apng',seq,[4*t for t in clock])
        if s['stop']: animate(REVIEW/f'{k}-hit.apng',seq,hit)
    write('available.json',report)
    return specs,frames,report

if __name__=='__main__': render()
