"""F2 review only. The game never receives backdrop, check marks, text, or motion ghosts."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

F2=Path(__file__).resolve().parents[1]
ROOT=F2.parents[3]
ART=F2/'render'
CHECK=F2/'review'
CHECK.mkdir(exist_ok=True)
data=json.loads((ART/'index.json').read_text(encoding='utf8'))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',12)
dark='#172137'; pale='#F1DDBC'
peaks=[0,0,1,1,1,2,2,3,3,2,2]
cache={}
for spec in data:
    bank=[Image.open(ART/spec['id']/f).convert('RGBA') for f in spec['files']]
    cache[spec['id']]=bank

def draw_sequence():
    page=Image.new('RGB',(14*128+104,128*len(data)),'#0E1523')
    pen=ImageDraw.Draw(page)
    for i,spec in enumerate(data):
        y=i*128
        pen.text((10,y+38),spec['name'],font=font,fill='white')
        pen.text((10,y+63),str(spec['play_ms'])+' ms',font=small,fill='#A1CBFA')
        for j,im in enumerate(cache[spec['id']]):
            x=104+j*128
            pen.rectangle((x,y,x+126,y+126),fill=dark)
            page.paste(im,(x,y),im)
            pen.text((x+5,y+4),str(j),font=small,fill='#7796BC')
    page.save(CHECK/'sequence.png')

    page.crop((0,896,1640,1024)).save(CHECK/'vanish-check.png')
    page.crop((0,1152,1000,1408)).resize((2000,512),Image.Resampling.NEAREST).save(CHECK/'dust-check.png')

def scenes():
    files=ROOT/'Assets/Art/World/DuskTown'
    grounds=[Image.open(files/f'battle_{name}.png').convert('RGB') for name in ['mountain','tower']]
    headers=['原尺寸 · 1×','暗底','亮底','山道','钟楼旧门','去色','邻帧叠图']
    board=Image.new('RGB',(144*7,100*len(data)+54),'#101929')
    pen=ImageDraw.Draw(board)
    for j,label in enumerate(headers):pen.text((j*144+16,15),label,font=font,fill='white')
    for i,(s,f) in enumerate(zip(data,peaks)):
        y=i*100+44
        bank=cache[s['id']]
        pen.text((16,y+20),s['name'],font=font,fill='white')
        pen.text((16,y+44),f"{s['id']}  /  F{f:02}",font=small,fill='#A1CBFA')
        covers=[Image.new('RGB',(140,96),c) for c in [dark,pale]]
        covers += [im.crop((512,430,652,526)) for im in grounds]
        covers += [covers[0].copy(),covers[0].copy()]
        point=(6,{'phase':-3,'vanish':-13,'land':-43,'launch':-43}.get(s['id'],-16))
        for j,bg in enumerate(covers):
            if j==5:
                mid=max(1,f)
                for k,col in [(mid-1,'#40DDFB'),(mid+1,'#F96F91'),(mid,'#FFFFFF')]:
                    bg.paste(col,(*point,point[0]+128,point[1]+128),bank[k].getchannel('A').point(lambda a:a*.85))
            else:
                bg.paste(bank[f],point,bank[f]);
                if j==4:bg=ImageOps.grayscale(bg)
            board.paste(bg,((j+1)*144,y))
    board.save(CHECK/'compare.png')

def animations():
    for spec in data:
        bank=cache[spec['id']]+[Image.new('RGBA',(128,128))]
        for name,factor in [('normal',1),('slow',4)]:
            path=CHECK/name
            path.mkdir(exist_ok=True)
            filename=path/(spec['id']+'.apng')
            bank[0].save(filename,format='PNG',save_all=True,append_images=bank[1:],
                         duration=spec['frame_ms']*factor,loop=1,disposal=0,blend=0)
            with Image.open(filename) as im:
                assert im.n_frames==len(bank)
                for f,frame in enumerate(bank):
                    im.seek(f)
                    assert im.info['duration']==spec['frame_ms']*factor
                    assert im.convert('RGBA').tobytes()==frame.tobytes(),(filename,f)

def playback():
    # GIF only for easy replay of all clips on backgrounds. Sample at the union
    # of frame changes (40 or 50 ms, stagger by row); never quantise the source.
    rows=sorted(data,key=lambda s:s['frame_ms'])
    timing=[]
    for row in range(3):
        items=rows[row*4:row*4+4]
        events={j*spec['frame_ms'] for spec in items for j in range(len(spec['files'])+1)}
        timing.extend((row,t) for t in sorted(events))
    frames=[]; holds=[]
    for m,(row,t) in enumerate(timing):
        board=Image.new('RGB',(648,510),'#0E1523')
        pen=ImageDraw.Draw(board)
        for i,spec in enumerate(rows):
            x,y=(i%4)*160+8,(i//4)*168+7
            bank=cache[spec['id']]
            pen.rectangle((x,y,x+150,y+156),fill=dark)
            pen.text((x+11,y+8),spec['name'],font=font,fill='#F9DA96' if row==i//4 else '#9EB8D3')
            pen.text((x+94,y+11),str(spec['play_ms'])+' ms',font=small,fill='#9EB8D3')
            if row==i//4 and t<spec['play_ms']:
                im=bank[t//spec['frame_ms']]
                board.paste(im,(x+11,y+29),im)
        frames.append(board)
        holds.append(timing[m+1][1]-t if m+1<len(timing) and timing[m+1][0]==row else 340)
    for name,factor in [('normal',1),('slow',4)]:
        frames[0].save(CHECK/(name+'.gif'),save_all=True,append_images=frames[1:],loop=0,
             duration=[d*factor if d<340 else d for d in holds],optimize=False,disposal=2)

draw_sequence()
scenes()
animations()
playback()
