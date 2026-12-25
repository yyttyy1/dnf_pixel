import io,json,subprocess,struct,zlib
from PIL import Image,ImageDraw,ImageOps,ImageFont
from anchors import OUT,ROOT,H,produce,save,table

CHECK=OUT/'review'
SIZE=256,192
PICKS=dict(X=(215,249,285,315,340),A=(90,120,128.5,161,188),S=(294,317,334,343,369),D=(0,40,80,150,310))

def compose(frame,on=True):
    actor,back,front=frame
    return Image.alpha_composite(Image.alpha_composite(back,actor),front) if on else actor

def build():
    CHECK.mkdir(exist_ok=True)
    specs=produce()
    raw=io.BytesIO(subprocess.run(['node',OUT/'source/light.mjs'],input=json.dumps(specs).encode(),stdout=subprocess.PIPE,check=True).stdout)
    frames={}
    grid=Image.new('RGB',(5*192,4*154),'#222937')
    for j,(k,s) in enumerate(specs.items()):
        for r in s['poses']:
            t=r['ms']
            actor=Image.open(ROOT/r['image']).convert('RGBA')
            if k=='X': actor=actor.resize(SIZE,Image.Resampling.BOX)
            back,front=[Image.frombytes('RGBA',SIZE,raw.read(256*192*4)) for _ in range(2)]
            for x,y in [r['main'],r['off']]:
                ImageDraw.Draw(front).ellipse((x-9,y-9,x+9,y+9),fill=0)
            frames[k,t]=(actor,back,front)
            if t in PICKS[k]:
                c=compose(frames[k,t]).crop((56,39,248,192))
                pos=PICKS[k].index(t)*192,j*154
                grid.paste(c,pos,c)
    assert not raw.read()
    grid.resize((1920,1232),Image.Resampling.NEAREST).save(CHECK/'poses.png')
    return specs,frames

def export(specs,frames):
    (OUT/'layers').mkdir(exist_ok=True)
    for k,s in specs.items():
        poses=s['poses']
        used=[]
        for r in poses:
            a,b,f=frames[k,r['ms']]
            if b.getbbox() or f.getbbox():
                idx=len(used)
                used.append((b,f))
                r['rect']=[idx%4*256,idx//4*192,256,192]
            else: r['rect']=None
        for layer,name in enumerate(['back','front']):
            sheet=Image.new('RGBA',(4*256,((len(used)+3)//4)*192))
            for i,pair in enumerate(used): sheet.paste(pair[layer],(i%4*256,i//4*192))
            s[name]=f'layers/{k}-{name}.png'
            sheet.save(OUT/s[name])
        print(k,len(used),'lit samples')
        s.pop('sweep',None)
    save('timing.json',dict(size=SIZE,pivot=[128,192],ppu=32,actions=specs))

def animate(path,images,durations):
    # APNG with 1/2000-s timebase; preserve the 8.5 + 9.5 ms split in H8.
    def chunk(tag,body):
        return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body))
    w,h=images[0].size
    output=bytearray(b'\x89PNG\r\n\x1a\n')
    output.extend(chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0)))
    output.extend(chunk(b'acTL',struct.pack('>II',len(images),0)))
    seq=0
    for im,ms in zip(images,durations,strict=True):
        output.extend(chunk(b'fcTL',struct.pack('>IIIIIHHBB',seq,w,h,0,0,int(ms*2),2000,0,0)))
        seq+=1
        raw=im.convert('RGB').tobytes()
        body=zlib.compress(b''.join(b'\0'+raw[i:i+3*w] for i in range(0,len(raw),3*w)),4)
        if seq==1: output.extend(chunk(b'IDAT',body))
        else:
            output.extend(chunk(b'fdAT',struct.pack('>I',seq)+body))
            seq+=1
    output.extend(chunk(b'IEND',b''))
    path.write_bytes(output)

def sheet(specs,frames):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    grid=Image.new('RGB',(1000,860),'#141c2d')
    draw=ImageDraw.Draw(grid)
    for i,title in enumerate(['关 · 源姿势','开 · 右向','开 · 左向','仅后层','仅前层']):
        draw.text((i*200+16,18),title,font=font,fill='#b3d7ee')
    demos=[('X',249,'普攻'),('A',128.5,'追斩'),('S',343,'破势'),('D',80,'回风守'),('X',315,'H7 旧视向试稿')]
    for j,(k,t,name) in enumerate(demos):
        fr=frames[k,t]
        if j==4: fr=(Image.open(H/'H7/pixel/315.png').convert('RGBA'),*fr[1:])
        for i,c in enumerate([fr[0],compose(fr),ImageOps.mirror(compose(fr)),fr[1],fr[2]]):
            x,y=i*200,j*162+46
            bg='#222e42' if j%2==0 else '#29364b'
            draw.rectangle((x+2,y,x+197,y+158),fill=bg)
            c=c.crop((6 if i==2 else 70,40,186 if i==2 else 250,190))
            grid.paste(c,(x+9,y+7),c)
            if i==0: draw.text((x+9,y+5),f'{name}   {t} ms',font=font,fill='#d4e5ff')
    grid.save(CHECK/'switch.png')
    onion=Image.new('RGB',(4*256,2*192),'#27354a')
    for j,(k,t,_) in enumerate(demos[:4]):
        rows=specs[k]['poses']
        i=next(idx for idx,r in enumerate(rows) if r['ms']==t)
        for idx in (i-1,i+1,i):
            layer=compose(frames[k,rows[idx]['ms']])
            alpha=layer.getchannel('A')
            if idx!=i:
                alpha=alpha.point(lambda x:x*.46)
                layer=Image.new('RGB',SIZE,'#ec9478' if idx<i else '#45bbf8')
            onion.paste(layer,(j*256,0),alpha)
            onion.paste(ImageOps.mirror(layer),(j*256,192),ImageOps.mirror(alpha))
    onion.save(CHECK/'onion.png')

def playbacks(specs,frames):
    for k,s in specs.items():
        images=[]; times=[]; stopped=[]
        for r in s['poses']:
            if not r['hold']: continue
            t=r['ms']; frame=frames[k,t]
            bg=Image.new('RGB',(512,192),'#263043')
            for i in (0,1):
                layer=compose(frame,bool(i))
                bg.paste(layer,(i*256,0),layer)
            images.append(bg); times.append(r['hold'])
            stopped.append(r['hold']+(s['stop'] if t==s['event'] else 0))
        animate(CHECK/f'{k}-native.apng',images,times)
        animate(CHECK/f'{k}-slow.apng',images,[ms*4 for ms in times])
        if s['stop']: animate(CHECK/f'{k}-hit.apng',images,stopped)

def combo(frames):
    seq=table(H/'H8/v02/playback.csv')
    images=[]; times=[]
    for r in seq:
        ms=float(r['review_hold_ms'])
        if not ms: continue
        layer=compose(frames[r['action'],float(r['time_ms'])])
        page=Image.new('RGB',(680,456),'#283346')
        for row,col in enumerate(['field_x','wall_x','pinned_x']):
            shift=int(r[col])-int(seq[0][col])
            x=115+shift
            panel=Image.new('RGB',(340,152),'#202a3c' if row!=1 else '#2a3649')
            if row: ImageDraw.Draw(panel).line((115+(14 if row==1 else 0),0,115+(14 if row==1 else 0),152),fill='#40536c')
            panel.paste(layer,(x-128,-38),layer)
            page.paste(panel,(0,row*152)); page.paste(ImageOps.mirror(panel),(340,row*152))
        images.append(page); times.append(ms)
    assert sum(times)==570
    animate(CHECK/'combo.apng',images,times)
    animate(CHECK/'combo-slow.apng',images,[4*t for t in times])
    images[16].save(CHECK/'combo.png')

def turn(frames):
    # Freeze the same source index; feed a fresh Facing input to the entire stack.
    shots=[]
    for left in [False,True]:
        board=Image.new('RGB',(512,384),'#233046')
        for idx,(k,t) in enumerate([('X',249),('A',128.5),('S',343),('D',80)]):
            stack=frames[k,t]
            layer=compose(tuple(ImageOps.mirror(c) for c in stack)) if left else compose(stack)
            if left: assert layer.tobytes()==ImageOps.mirror(compose(stack)).tobytes()
            board.paste(layer,(idx%2*256,idx//2*192),layer)
        shots.append(board)
    animate(CHECK/'turn.apng',shots,[600,600])

if __name__=='__main__':
    data,images=build()
    export(data,images)
    sheet(data,images)
    playbacks(data,images)
    combo(images)
    turn(images)
