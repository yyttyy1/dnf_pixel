"""Read installed textures with the runtime's pivots; compose captured C# stamps offline."""
from functools import lru_cache
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont,ImageOps
from wire import HERE,ART,PAGES

NN=Image.Resampling.NEAREST
def label(im,x,y,text,size=17,color='#d6e8f4'):
    ImageDraw.Draw(im).text((x,y),text,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=color)

def proof(case):
    root=case/ART
    sheets={k:Image.open(root/f'p97/{k}.png').convert('RGBA') for k in PAGES}
    for k in ['near','far','string']:sheets[k]=Image.open(HERE/f'art/{k}.png').convert('RGBA')
    sizes={'line':(96,96),'edge':(128,16)}
    def cell(k,n):
        im=sheets[k];w,h=sizes.get(k,(64,64));x=n%8*w;y=n//8*h
        return im.crop((x,y,x+w,y+h))
    counts={}
    for k,p in sheets.items():
        w,h=sizes.get(k,(64,64)); n=p.height//h*8
        assert p.width==w*8 and p.height%h==0
        counts[k]=n
        for i in range(n):
            f=cell(k,i); x,y,u,v=f.getbbox(); assert min(x,y,w-u,h-v)>0,(k,i)
            assert ImageOps.mirror(ImageOps.mirror(f)).tobytes()==f.tobytes()
    rows=[]
    for i in range(24):
        f=cell('far',i)
        for k in ['near','string']:f.alpha_composite(cell(k,i))
        assert f.tobytes()==cell('hart',i).tobytes(),i
        if i<8: assert f.getbbox()[3]==56 and f.getpixel((16,55))[3]==255 and f.getpixel((39,55))[3]==255
        rows.append(dict(slot=i,rect=[i%8*64,i//8*64,64,64],bbox=f.getbbox()))
    assert len({cell('hart',i).tobytes() for i in range(24)})==24
    # World-space pixel centres, including round caps: no alpha beyond the advertised radius.
    checked=0
    for i in range(8,32):
        radius=42 if i<20 else 16
        ch=cell('line',i).getchannel('A')
        for y in range(96):
            for x in range(96):
                u=x-47.5;v=y-47.5
                inside=(u<0 and u*u+v*v<=radius**2) if i%2 else (abs(u)<=40 and abs(v)<=radius)
                assert (ch.getpixel((x,y))>0)==inside,(i,x,y)
                checked+=1
    info=dict(origin='topLeft',hz=120,cols=8,pages=counts,bodyLayers=['far','near','string'],runtimeStack=['ford','hart','crest'],
              actor=dict(size=64,foot=[32,56],ppu=64/3,facing='right',cells=rows),
              clips=dict(idle=[0,7,9],mark=[8,11,9],wave=[12,17,3],release=[18,23,3]),clipFields=['first','last','ticksPerCell'],
              chorus=dict(ember=[0,7,36],mist=[8,15,48],stone=[16,23,48],fields=['first','last','totalTicks']),
              line=dict(size=96,ppu=32,pivot=[48,48],strip=80,frame='8*phase+2*key+cap',phases=['invalid','ready','wave','echo'],radii=[42,16]),
              edge=dict(size=sizes['edge'],ppu=32,pivot=[64,8],strip=120,frame='2*family+locked',families=['rail','latch','field','gap']))
    (case/'atlas.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8',newline='\n')

    contact=Image.new('RGBA',(1144,816),'#172030')
    label(contact,30,15,'引潮鹿  /  渡口的潮尺',25,'#ffdf93')
    label(contact,804,25,'24 姿  ·  2×  ·  120 拍 / 秒',16)
    for row,cap in enumerate(['待机  ·  八相呼吸，角间悬珠','留印  ·  36 拍','踏浪  ·  着地']):
        y=60+row*156;label(contact,30,y,cap,16,'#a0d9d9')
        if row==1:label(contact,574,y,'踏浪  ·  前四格',16,'#a0d9d9')
        if row==2:label(contact,302,y,'退潮  ·  18 拍',16,'#a0d9d9')
        for j in range(8):
            slot=row*8+j; f=Image.new('RGBA',(64,64),'#32465b' if j%2 else '#29394f')
            for k in ['ford','hart','crest']: f.alpha_composite(cell(k,slot))
            contact.alpha_composite(f.resize((128,128),NN),(30+136*j,y+24))
    for ix,(k,caption) in enumerate(zip(['far','near','string','ford','crest','hart'],['远腿 / 双角','近身 / 铜铃','悬水线','蹄滩','前水花','合成鹿'])):
        x=30+ix*180;label(contact,x,546,caption,16,'#a0d9d9')
        f=Image.new('RGBA',(64,64),'#5e7185');f.alpha_composite(cell(k,14))
        contact.alpha_composite(f.resize((128,128),NN),(x,573))
    label(contact,30,733,'1×  左向剪影',16)
    for i in range(8):
        f=ImageOps.mirror(cell('hart',[0,8,10,11,12,14,16,20][i])); s=Image.new('RGBA',(64,64),'#192433')
        s.putalpha(f.getchannel('A'));bg=Image.new('RGBA',(64,64),'#cfddd6');bg.alpha_composite(s)
        contact.alpha_composite(bg,(160+70*i,720))
    label(contact,788,735,'脚点 (32,56)   /   64 × 64 px',16)
    contact.convert('RGB').save(case/'contact.png')

    book=root/'j52/summoner'; index=json.loads((book/'index.json').read_bytes())
    actor=Image.new('RGBA',(256,192)); data=index['clips'][0]['frames'][0]
    @lru_cache(None)
    def page(n):return Image.open(book/f'page{n}.png').convert('RGBA')
    for channel in ['body','back','weapon','front','hands']:
        n=data[channel][0]
        if n<1:continue
        c=index['cells'][n-1]; im=page(c['page']);x=c['x'];y=im.height-c['y']-c['h']
        actor.alpha_composite(im.crop((x,y,x+c['w'],y+c['h'])),(128+c['dx'],180-c['dy']-c['h']))
    assert actor.getbbox()[3]==180
    samples=json.loads((case/'samples.json').read_bytes())
    def compose(key,center,width=568,height=250,light=False):
        image=Image.new('RGBA',(width,height),'#9aa7a9' if light else '#243249')
        d=ImageDraw.Draw(image)
        for j in range(24,height,32):d.line((0,j,width,j),fill='#95a3a4' if light else '#2e4055')
        ox=width//2-center[0]; oy=height//2-center[1]
        sample=samples[key];x,y=sample['owner']
        draws=[(y*3+2,actor,round(x)+ox-128,round(y)+oy-180)]
        for stamp in sample['frames']:
            p=stamp['Page']; cellimage=cell(p,stamp['Slot'])
            if stamp['Left']:cellimage=ImageOps.mirror(cellimage)
            s=1 if p in sizes else 1.5
            w=max(1,round(cellimage.width*s*stamp['ScaleX']));h=round(cellimage.height*s)
            f=cellimage.resize((w,h),NN)
            if stamp['Angle']:f=f.rotate(stamp['Angle'],NN,expand=True)
            px=ox+round(stamp['X'])-f.width//2;py=oy+round(stamp['Y'])-(f.height//2 if p in sizes else 84)
            draws.append((stamp['Depth'],f,px,py))
        for _,f,x,y in sorted(draws,key=lambda item:item[0]):image.alpha_composite(f,(x,y))
        return image
    scenes=Image.new('RGBA',(1192,968),'#141e2d')
    label(scenes,22,14,'双岸  /  读回 P95 战斗坐标与 J52 体量',23,'#ffdf93')
    for ix,(key,caption,center) in enumerate([
        ('diagonal','首岸已定  ·  青线为主浪，金点标出窄线',(600,417)),
        ('diagonal-wave','踏浪  ·  锁定后主人可以离开水线',(600,457)),
        ('diagonal-echo','回响  ·  只剩窄线，鹿在对岸退场',(600,462)),
        ('left-wave','向左踏浪  ·  端帽按两岸原位旋转',(355,460)),
        ('timeout','超时  ·  原岸退场，不显示结算水线',(432,440)),
        ('far','超出 480 px  ·  失效虚线和叉记',(695,435))]):
        x=20+ix%2*584;y=61+ix//2*300
        label(scenes,x,y,caption,17)
        scenes.alpha_composite(compose(key,center,568,262,ix in (1,4)),(x,y+27))
    scenes.convert('RGB').save(case/'banks.png')
    variants=Image.new('RGBA',(1192,1148),'#141e2d')
    label(variants,22,14,'契灵三变  /  变招锁定与缺口',23,'#ffdf93')
    for i,(name,k,caption,a,b,center) in enumerate([
           ('离轨','ember','未出轨虚线 → 移出后实线','pet0-7','pet0-28',(620,440)),
           ('移灯','mist','可改落点 → 灯位锁定','pet1-7','pet1-28',(520,439)),
           ('留隙','stone','旧印中空 → 缺口锁定，穿过外缘','pet2-7','pet2-39',(460,440))]):
        y=63+358*i
        pet=Image.open(root/f'familiar/{k}.png').convert('RGBA').crop((0,0,64,64))
        variants.alpha_composite(pet,(15,y-12));label(variants,96,y,name,22,'#a0d9d9');label(variants,165,y+4,caption,16)
        for j in range(8):variants.alpha_composite(cell('chorus',8*i+j),(615+j*67,y-13))
        for j,key in enumerate((a,b)):variants.alpha_composite(compose(key,center,568,272),(20+584*j,y+57))
    variants.convert('RGB').save(case/'variants.png')
    stack=compose('ensemble',(640,445),768,320)
    stack.convert('RGB').save(case/'ensemble.png')
    # APNG preserves the genuine partial alpha in the forward frames without palette dither.
    anim=[]
    for i in [8,9,10,11,*range(8),*range(12,24),None]:
        f=Image.new('RGBA',(64,64),'#29394f')
        if i is not None:
            for k in ['ford','hart','crest']:f.alpha_composite(cell(k,i))
        anim.append(f.resize((256,256),NN))
    anim[0].save(case/'motion.png',save_all=True,append_images=anim[1:],duration=[225]*12+[75]*12+[300],loop=0)
    print('PNG: layer recomposition 24/24; 8 planted; 24 distinct; transparent bounds',sum(counts.values()),'; line pixel centres',checked)
    return ['atlas.json','contact.png','banks.png','variants.png','ensemble.png','motion.png']
