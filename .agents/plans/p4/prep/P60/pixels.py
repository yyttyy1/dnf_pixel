"""Read back the installed pages through the J52 rect convention; proofs and offline flipbook."""
from functools import lru_cache
import json,sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
from wire import HERE,ART,BOOK,LAB,read,encode

NN=Image.Resampling.NEAREST
sys.path.insert(0,str(HERE/'source'))
from hands import keys,SCORES,draw,C,skin,pose,NEXT

@lru_cache(None)
def font(px): return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',px)
def text(im,x,y,label,size=18,color='#c0cfdf'):
    ImageDraw.Draw(im).text((x,y),label,font=font(size),fill=color)

def verify(project):
    base=read(HERE/'art/index.json')
    index=read(project/BOOK/'index.json')
    lab=read(project/LAB)['clips'][-6:]
    palette=read(NEXT/'J55/palette.json')['maps']['summoner']
    pages=[Image.open(project/BOOK/f'page{i}.png').convert('RGBA') for i in range(len(index['pages']))]
    action,stride=[c['frames'] for c in index['clips']]
    assert len(action)==432 and len(stride)==2496
    @lru_cache(None)
    def layer(n):
        im=C.blank()
        if n==-1: return im
        c=index['cells'][n-1]; page=pages[c['page']]
        x,y=c['x'],page.height-c['y']-c['h']
        im.paste(page.crop((x,y,x+c['w'],y+c['h'])),(128+c['dx'],180-c['dy']-c['h']))
        return im
    def figure(row,tone,w):
        return C.union(layer(row[k][w if k=='weapon' else tone]) for k in ('body','back','weapon','front','hands'))
    def equal(a,b): return a.tobytes()==b.tobytes()
    def tint(im,face,tone):
        result=im.copy(); px=result.load()
        spans=skin(im,face)
        for first,n in zip(spans[::2],spans[1::2]):
            for pos in range(first,first+n):
                xy=pos%256,pos//256
                value=palette[tone].get('#'+bytes(px[xy][:3]).hex())
                if value: px[xy]=tuple(bytes.fromhex(value[1:]))+(255,)
        return result
    minimum=[100000]*4
    grips=layers=steps=0
    for clip,debug in zip(base['clips'],lab):
        side=clip['side']
        boots=[C.union(m for name,_,m in pose('run',side,j)[0] if name.endswith('Boot')) for j in range(8)]
        assert len(clip['frames'])==len(debug['frames'])
        for k,f,proof in zip(keys(SCORES[clip['signal']][2]),clip['frames'],debug['frames']):
            stack,at,gear,j=draw(k,side)
            grip=tuple(f['grip']); gesture=tuple(f['gesture']); i=f['slot']
            assert j['nearHand']==grip and proof['grip']==f['grip'] and proof['summonCell']==377+i
            row=action[376+i]; walking=stride[2048+8*i:2056+8*i]
            assert row['ms']==proof['ms']==f['tick']*1000/120
            assert not row['behind'] and row['weapon'][4]==-1
            for phase,step in enumerate(walking):
                assert step['hands']==row['hands'] and step['weapon']==row['weapon'] and step['back']==walking[0]['back']
                assert len(set(step['body']))==1 and equal(layer(step['body'][0]),boots[phase])
                steps+=1
            for w,item in enumerate(index['weapons']):
                assert equal(gear[item][0],layer(row['weapon'][w])); layers+=1
            for t,tone in enumerate(index['tones']):
                body=layer(row['body'][t]); top=layer(row['hands'][t]); upper=layer(walking[0]['back'][t])
                assert equal(body,tint(C.union(m for _,_,m in stack[:at]),None,tone))
                assert equal(top,tint(C.union(m for _,_,m in stack[at+1:]),stack[-1][2],tone))
                assert equal(upper,tint(C.union(m for name,_,m in stack[:at] if not name.endswith('Boot')),None,tone))
                assert body.getbbox()[3]==180 and top.getpixel(grip)[3]==255
                layers+=3
                for w in range(4):
                    staff=layer(row['weapon'][w]); visible=ImageChops.subtract(staff.getchannel('A'),top.getchannel('A'))
                    assert staff.getpixel(grip)[3]==255 and not visible.getpixel(grip) and not visible.getpixel(gesture)
                    minimum[w]=min(minimum[w],visible.histogram()[255]); grips+=1
    assert min(minimum)>35,minimum
    sheets={k:Image.open(project/ART/f'p60/{k}.png').convert('RGBA') for k in ('ember','stone','wall')}
    def frame(k,n):
        s=128 if k=='wall' else 64
        p=sheets[k]; x=n%(p.width//s)*s; y=n//(p.width//s)*s
        return p.crop((x,y,x+s,y+s))
    for key in sheets:
        for i in range(20 if key=='wall' else 16):
            m=frame(key,i); x,y,r,d=m.getbbox()
            assert x>0 and y>0 and r<m.width and d<m.height and m.getpixel((0,0))[3]==0
    result=dict(poses=len(action)-376,stride=steps,handChecks=grips,minStaffPixels=minimum,
                layerChecks=layers,companionFrames=32,fxFrames=20,offsetError=0,actionSlots=[376,431],strideSlots=[2048,2495])
    (project/'pixels.json').write_bytes(encode(result)+b'\n'); print('PASS pixels',result,flush=True)
    def hero(clip,t,tone,w):
        c=base['clips'][clip]
        f=next(f for f in reversed(c['frames']) if f['tick']<=t)
        return figure(action[376+f['slot']],tone,w)
    grid=Image.new('RGB',(1340,1550),'#141c2e')
    text(grid,32,18,'星钥手令   /   肤色与握杖',32,'#f9d38f')
    text(grid,865,32,'折返放令向右  ·  踏垒向左  ·  2×',20,'#8be0cd')
    for w,name in enumerate(('练习短杖','巡林短杖','暮铁杖','断门杖','卸下')):
        text(grid,175+w*232,86,name,20,'#8be0cd')
    for t,tone in enumerate(('原色','瓷白','桃色','蜜色','古铜','栗色')):
        y=122+t*235
        text(grid,30,y+96,tone,20)
        for w in range(5):
            x=131+w*232
            art=hero(0 if (t+w)%2==0 else 5,18 if (t+w)%2==0 else 24,t,w).crop((72,77,184,189)).resize((224,224),NN)
            pen=ImageDraw.Draw(grid); pen.rounded_rectangle((x,y,x+224,y+224),8,'#243249')
            pen.line((x+12,y+206,x+212,y+206),'#44536b')
            grid.paste(art,(x,y),art)
    grid.save(project/'six-tones.png')
    sheet=Image.new('RGB',(1500,1160),'#121b2b')
    text(sheet,38,21,'契灵换阵   /   烬钩与铜鳞',34,'#ffda99')
    text(sheet,1100,35,'暮铃镇   ·   召唤师手令',21,'#8ae4cf')
    for r,(label,clip,times) in enumerate([('折返 · 放',0,[0,9,13,18,24,42]),('折返 · 收',4,[0,3,7,11,16,26]),('踏垒',2,[0,12,21,24,35,43])]):
        y=90+r*232
        text(sheet,27,y+85,label,19,'#ffcb81')
        for n,t in enumerate(times):
            x=148+n*222
            art=hero(clip,t,(r+1)%6,r+1).crop((75,82,181,185)).resize((212,206),NN)
            pen=ImageDraw.Draw(sheet); pen.rounded_rectangle((x,y,x+214,y+217),8,'#243249')
            pen.line((x+12,y+196,x+202,y+196),'#44536b');sheet.paste(art,(x,y),art)
            text(sheet,x+8,y+5,f'{t:02}',16,'#8ae4cf')
    for j,(label,key,slots) in enumerate([('火狐','ember',[0,2,4,6,8,10,12,14]),('矿甲犰','stone',[0,2,4,6,8,10,12,14]),('护垒','wall',[0,1,2,4,8,9,10,11])]):
        y=780+124*j
        text(sheet,27,y+49,label,19,'#ffcb81')
        for n,s in enumerate(slots):
            m=frame(key,s).resize((128,128),NN)
            if key=='ember' and n>=4: m=m.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            sheet.paste(m,(170+n*165,y),m)
    sheet.save(project/'contact.png')
    flipbook(project,hero,frame)


def flipbook(project,hero,frame):
    # An isolated animation study, with a slower second press to read the diagonal.
    anim=[]
    for t in range(0,160,4):
        im=Image.new('RGB',(460,294),'#192336'); pen=ImageDraw.Draw(im)
        for y in (112,257): pen.line((20,y,435,y),'#37485f')
        def paste(m,x,y,ox,oy): im.paste(m,(round(x)-ox,round(y)-oy),m)
        y=90+min(max(0,t-24),32)
        if t<18:
            u=max(0,t-6)/12; x=175+125*u; fy=90-8*(1-u)-40*u*(1-u);slot=t//3
        elif t<64: x=300;fy=90;slot=6+(t-18)//5 if t<28 else 8+(t-28)//9%4
        else:
            u=min(1,max(0,t-68)/12); x=100+75*u;fy=y-8*u;slot=min(15,12+(t-64)//4)
            if t<76:
                for j in (1,2,3):
                    m=frame('wall',16+(t-64)//3).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    paste(m,300-50*j,90+8*j-20,64,88)
        m=frame('ember',slot).resize((96,96),NN)
        if 28<=t<80:m=m.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        paste(m,x,fy,48,84)
        paste(hero(0,t,1,1) if t<64 else hero(1,t-64,1,1),100,y,128,180)
        if 24<=t<112: paste(frame('wall',12+(t-24)//8%4),190,253,64,88)
        if t<24:
            u=max(0,t-8)/16; x=100+138*u;fy=253+16*(1-u)-64*u*(1-u);slot=t//4
        else:
            u=min(1,max(0,t-56)/16);x=238-138*u;fy=253+16*u;slot=6+(t-24)//4 if t<32 else 8+(t-32)//6 if t<56 else min(15,12+(t-56)//4)
        paste(frame('stone',slot).resize((96,96),NN),x,fy,48,84)
        paste(hero(2,t,4,2),158,253,128,180)
        if 24<=t<128:
            v=(t-24)//4 if t<40 else 4+(t-40)//8%4 if t<112 else 8+(t-112)//4
            paste(frame('wall',v),238,253,64,88)
        text(im,345,48,'折返令',20,'#ffce98');text(im,345,74,'放' if t<18 else '待收' if t<64 else '收',15)
        text(im,345,190,'踏垒令',20,'#86e7d6');text(im,345,216,'短冲' if t<24 else '护垒' if t<112 else '已拦截',15)
        anim.append(im.resize((920,588),NN).quantize(colors=256,dither=Image.Dither.NONE))
    anim[0].save(project/'motion.gif',save_all=True,append_images=anim[1:],loop=0,duration=100,disposal=2)

if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    if not root.is_relative_to(HERE.parents[3]/'tmp/p4-prep-p60'): raise ValueError(root)
    verify(root)
