"""Render actual cropped pages at native resolution and verify art anchors."""
import csv, sys, itertools, hashlib, shutil
from PIL import Image, ImageDraw, ImageFont, ImageOps
from build import HERE, Path, ART, RT, BASE, LAB, Book, P4, TEMP, J51, load, sha, save, require

INK='#0f192b'; PAPER='#eef5ff'; GOLD='#ffe0a2'; BLUE='#a7c9da'
def font(n): return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def label(draw,pos,text,size=16,color=PAPER): draw.text(pos,text,font=font(size),fill=color)
def bg(im,x,y,w,h):
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((x,y,x+w-1,y+h-1),9,'#24334a')
    d.line((x+9,y+h-33,x+w-10,y+h-33),'#40566b')

def show(spec,book,ticks):
    frames=book.clip[spec['id']]
    board=Image.new('RGB',(5*274+40,5*192+114),INK); d=ImageDraw.Draw(board)
    label(d,(26,14),spec['label']+'   /   '+('俯身压柄  ·  上挑  ·  收腕' if spec['book']==2 else '转腰  ·  横扫  ·  回剑'),26,GOLD)
    label(d,(26,56),f"{len(frames)} 帧     120 Hz      命中 {spec['hit']} ms      自然时长 {spec['duration']} ms      金线标记首次命中帧",17,BLUE)
    cols={int(r['slot']):int(r['tick']) for r in reversed(ticks)}
    renders=[]
    for i,f in enumerate(frames):
        x,y=24+i%5*274,95+i//5*192
        pic=book.render(f,2,1,2)
        renders.append(pic)
        bg(board,x,y,266,184)
        board.paste(pic,(x-184,y-29),pic)
        if f['ms']==spec['hit']: d.rounded_rectangle((x,y,x+265,y+183),9,outline=GOLD,width=2)
        label(d,(x+11,y+154),f"{i+1:02d}      {f['ms']:>3} ms",15,GOLD if f['ms']==spec['hit'] else BLUE)
        label(d,(x+193,y+154),f"第 {cols[i]} 拍",14)
    board.save(HERE/(spec['kind']+'.png'))
    return renders

def preview_loop(examples):
    frames=[]; delay=[]
    for title,images,ticks in examples:
        for key,pic in enumerate(images):
            head=next(int(t['tick']) for t in ticks if int(t['slot'])==key)
            hold=sum(1 for t in ticks if int(t['slot'])==key)
            im=Image.new('RGB',(344,202),INK); d=ImageDraw.Draw(im)
            bg(im,7,8,330,187)
            cut=pic.crop((154,30,448,184)); im.paste(cut,(20,12),cut)
            label(d,(25,166),f'{title}   /   第 {head} 拍',15,GOLD)
            label(d,(207,166),'¼ 速 · 含顿帧',15,BLUE)
            frames.append(im.resize((688,404),Image.Resampling.NEAREST))
            delay.append(round(hold*100/30)*10 + (450 if key==len(images)-1 else 0))
    frames[0].save(HERE/'review.gif',save_all=True,append_images=frames[1:],loop=0,duration=delay,disposal=2)

def evidence(job):
    # Replays can compare timestamps and RGBA without relying on a specific temp folder.
    for mode in ('release','development'):
        (HERE/f'{mode}.txt').write_text((job/mode/'run.log').read_text('utf8').replace('\n\n','\n'),'utf8',newline='\n')
    shutil.copyfile(job/'release/form-ticks.csv',HERE/'ticks.csv')
    inputs=[TEMP/f'p4-{p}/candidate.sha256' for p in ('j23','j25')]
    inputs+=[TEMP/'p4-j23/Project'/ART/'slash/skills.png']
    inputs+=[J51/m/'j51-output.sha256' for m in ('release','development')]
    inputs+=[P4/f for f in ('next/J47/index.json','prep/P09/index.json','prep/P10/index.json',
        'next/J51/check.py','next/J51/books.py','next/J51/proof.py','next/J51/Actions.cs','next/J50/check.py',
        'next/G08/check.py','prep/P23/check.py','prep/P23/SwordForms.patch','prep/P23/SoloCore.patch','prep/P23/SoloCheck.cs')]
    inputs+=sorted((P4/'prep/P23/Runtime').glob('*.cs*'))
    (HERE/'inputs.sha256').write_bytes(''.join(f'{sha(p)}  {p.relative_to(TEMP.parent.parent).as_posix()}\n' for p in inputs).encode())
    outputs=[p for p in HERE.rglob('*') if p.is_file() and p.name not in ('progress.md','outputs.sha256')]
    (HERE/'outputs.sha256').write_bytes(''.join(f'{sha(p)}  {p.relative_to(HERE).as_posix()}\n' for p in sorted(outputs)).encode())

def verify(job):
    project=job/'release/Project'
    dev=job/'development/Project'
    stats=dict(frames=0,grips=0,tips=0,feet=0,compositions=0,mirrors=0,bare=0)
    doc=load(HERE/'index.json'); checksum=hashlib.sha256()
    ticks=list(csv.DictReader((job/'release/form-ticks.csv').open(encoding='utf8')))
    require(sha(job/'release/form-ticks.csv')==sha(job/'development/form-ticks.csv'),'clock mismatch')
    board=Image.new('RGB',(1810,924),INK); d=ImageDraw.Draw(board); examples=[]
    label(d,(32,19),'挑星    /    远岫',31,GOLD)
    label(d,(38,68),'战斗换装     ·     两套衣袖    /    六档肤色    /    四剑和空手                                         双握与遮挡   2×',18,BLUE)
    # Two contact strips, a common foot baseline; end cells include an unarmed pair.
    for r,spec in enumerate(doc['clips']):
        name=spec['id']; rel=ART/spec['group']
        for p in (project/rel).glob('*'):
            require(sha(p)==sha(dev/rel/p.name),p)
        book=Book(project/rel); source=Book(BASE/rel)
        samples=[v for v in ticks if v['skill']==name and v['face']=='1' and v['inRange']=='True']
        frames=book.clip[name]
        for f,v in zip(frames,spec['frames'],strict=True):
            old=source.clip[v['action']][v['slot']]
            for key in ('body','hands','back','front','weapon','behind'): require(old[key]==f[key],key)
            stats['frames']+=1
            for w in range(4):
                im,(x,y)=book.tile(f['weapon'][w]); alpha=im.getchannel('A')
                for a,b in [v['grip'],v['off']]:
                    require(alpha.getpixel((a-x,b-y))>0,v['source']); stats['grips']+=1
                a,b=v['tips'][w]; require(b<=179 and 0<=a<256,(v['source'],a,b))
                require(alpha.crop((a-x-1,b-y-1,a-x+2,b-y+2)).getbbox(),v['source'])
                if 'glints' in f:
                    gl,(gx,gy)=book.tile(f['glints'][w]); require(gl.getpixel((a-gx,b-gy))[3]>0,v['source'])
                stats['tips']+=1
            bare=book.render(f,4,0,0)
            require(bare.getbbox()[3]==180 and f['weapon'][4]==-1,v['source'])
            stats['feet']+=1
            for key in ('rearByWeapon','glints'):
                if key in f: require(f[key][4]==-1 and min(f[key][:4])>0,v['source'])
            for w,s,t in itertools.product(range(5),range(2),range(6)):
                a=book.render(f,w,s,t); b=book.render(f,w,s,t,True)
                require(ImageOps.mirror(a).tobytes()==b.tobytes(),v['source'])
                if w==4:
                    require(a.tobytes()==source.render({k:old[k] for k in ('body','hands','back','front','weapon','behind')},w,s,t).tobytes(),v['source'])
                    stats['bare']+=2
                checksum.update(a.tobytes()); checksum.update(b.tobytes())
                stats['compositions']+=2; stats['mirrors']+=1
        examples.append((spec['label'],show(spec,book,samples),samples))
        f=next(f for f in frames if f['ms']==spec['hit'])
        label(d,(32,105+410*r),spec['label']+'      '+str(spec['hit'])+' ms',20,GOLD)
        for w in range(5):
            x,y=28+w*354,146+410*r
            bg(board,x,y,342,344)
            s=(r+w)%2; t=(w+3*r)%6
            pic=book.render(f,w,s,t,bool(r)).crop((40,32,440,183))
            # Crop around the character and grip; full arcs are on the frame boards.
            pic=pic.crop((84 if r else 145,0,255 if r else 316,150)).resize((342,300),Image.Resampling.NEAREST)
            board.paste(pic,(x,y+15),pic)
            line=['旧制短剑','巡林短刃','暮铁长剑','断门锋','空手'][w]+'  /  '+('阔袖' if s else '束袖')+'  /  '+['原色','瓷白','蜜桃','浅麦','古铜','深栗'][t]
            label(d,(x+18,y+315),line,16)
    board.save(HERE/'contacts.png')
    preview_loop(examples)
    stats['rgba']=checksum.hexdigest()
    save(HERE/'verified.json',stats)
    evidence(job)
    print(stats)

if __name__=='__main__': verify(Path(sys.argv[1]))
