"""1:1 positional and legibility proofs only. Never loaded as sprites."""
from export import OUT, ROOT, PACK, SITES, STATES
from PIL import Image, ImageDraw, ImageFont, ImageOps

PROOF = PACK / 'preview'
PROOF.mkdir(exist_ok=True)
RES = ROOT / 'Assets/Resources'
TOWN = RES / 'TownV02'
BG,INK,J,A,T = '#272738','#1d1c2b','#82f2ca','#ffd67e','#fff5d8'
N = Image.Resampling.NEAREST

def put(im, pos, text, size=15, fill=T, anchor='lm'):
    f = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', size)
    ImageDraw.Draw(im).text(pos,text,fill=fill,font=f,anchor=anchor)

def sprite(name, size=24, state='idle'):
    return Image.open(OUT / str(size) / f'{name}_{state}.png').convert('RGBA')

def stamp(im, icon, x, y):
    im.paste(icon,(x-icon.width//2,y-icon.height//2),icon)

def card():
    a = Image.new('RGB',(1120,610),BG)
    dr = ImageDraw.Draw(a)
    put(a,(24,33),'候钟埠    /    五门与往返',23,A)
    put(a,(1086,32),'静置    ·    近身       /       两套独立刻面',17,J,'rm')
    for idx,(name,label,_,_,link,*_) in enumerate(SITES):
        x = 176 + idx*144
        put(a,(x,91),label,18,T,'mm')
        put(a,(x,118),('C1-04','C2-04','C3-04','C4-04','终局','向镇门','向栈桥')[idx],14,J,'mm')
        for k,state in enumerate(STATES):
            im = sprite(name,24,state)
            stamp(a,im.resize((120,120),N),x,197+136*k)
            for s,y in [(24,437),(16,475)]:
                icon=sprite(name,s,state)
                stamp(a,icon,x-20+40*k,y)
                gray=ImageOps.grayscale(icon).convert('RGBA')
                gray.putalpha(icon.getchannel('A'))
                stamp(a,gray,x-20+40*k,y+68)
            if state=='idle':
                stamp(a,im.resize((12,12),N),x-20,581)
                mask=Image.new('RGBA',im.size,T)
                mask.putalpha(im.getchannel('A'))
                stamp(a,mask,x+20,581)
    dr.line((24,405,1095,405),'#695761')
    for y,caption in [(195,'常态 ×5'),(332,'近身 ×5'),(437,'24 px'),(475,'16 px'),(505,'24 去色'),(543,'16 去色'),(581,'半尺 / 形')]:
        put(a,(22,y),caption,14,A)
    a.save(PROOF / 'index.png')

def town():
    im=Image.open(TOWN/'town_base.bytes').convert('RGBA')
    for item in ('bridge_open','clock_stopped','lamp_gate_on'):
        im.alpha_composite(Image.open(TOWN/f'town_{item}.bytes').convert('RGBA'))
    return im

def hero():
    # TownMotion.Idle(0) is slot 38, page 0.
    frame = Image.open(TOWN/'Hero/base.bytes').crop((1536,768,1792,960))
    return frame.convert('RGBA').resize((112,84),N)

def player(im,x,y):
    figure=hero()
    im.paste(figure,(x-56,y-79),figure)

def street():
    full=town()
    name,_,_,_,_,(x,y),(dx,dy),_=SITES[-1]
    a=Image.new('RGB',(640,720))
    for i,(px,py) in enumerate(((782,602),(846,602))):
        ox,oy=px-320,py-180
        b=full.crop((ox,oy,ox+640,oy+360))
        player(b,320,180)
        stamp(b,sprite(name,24,STATES[i]),x-ox+dx,y-oy+dy)
        a.paste(b,(0,i*360))
    a.save(PROOF/'street.png')

def quay():
    a=Image.new('RGB',(640,1080),BG)
    for i,(px,py) in enumerate(((320,224),(524,112),(320,292))):
        b=Image.new('RGB',(640,360),('#746258','#534759','#425462')[i])
        d=ImageDraw.Draw(b)
        for v in (112,220):
            d.line((116,v,524,v),'#93807a')
        for u in (116,524):
            d.line((u,112,u,220),'#93807a')
        d.line((320,92,320,280),'#93807a')
        for name,title,_,_,_,(x,y),(dx,dy),_ in SITES[:-1]:
            u,v=x+dx,y+dy
            active = (px-x)**2+(py-y)**2 < 32**2
            d.line((u,v,x,y),'#ac9181')
            d.ellipse((x-3,y-3,x+3,y+3),fill=A)
            stamp(b,sprite(name,24,STATES[int(active)]),u,v)
            if active: put(b,(u,v+25),title,12,T,'mm')
        player(b,px,py)
        d.rectangle((0,0,639,41),fill=INK)
        top=47 if py>286 else 310
        d.rectangle((0,top,639,top+41),fill=INK)
        put(b,(16,20),'候钟埠   /   图心与交互点定位纸     ·     640 × 360     ·     非底图',14)
        put(b,(16,top+20),('单人落点    (320,224)','近门   /   月镜窗    (524,112)','南缘   /   回暮铃镇    (320,292)')[i],14,J)
        a.paste(b,(0,i*360))
    a.save(PROOF/'quay.png')

def maps():
    a=Image.new('RGB',(1008,898),INK)
    b=town().convert('RGB').resize((960,540),N)
    b=Image.blend(b, Image.new('RGB',b.size,(22,29,42)),91/255)
    dr=ImageDraw.Draw(b)
    labels=[('道场',408,207),('公告栏',635,351),('工坊',850,195),('仓库',1052,213),
            ('旅馆',1100,586),('南门',720,764),('断桥',228,466),('钟楼',1304,303),
            ('裂墙',1385,567),('班次牌',724,168),('西河渡口',203,584),('星井',552,539),
            ('去候钟埠',846,602)]
    for title,x,y in labels:
        x,y=round(x*.625),round(y*.625)
        top=y-(85 if title=='班次牌' else 46)
        dr.rectangle((x-58,top,x+57,top+37),INK)
        if title=='去候钟埠': stamp(b,sprite('south_ring'),x-40,top+19)
        put(b,(x+(-22 if title=='去候钟埠' else -47),top+18),title,17)
        dr.rectangle((x-4,y-4,x+4,y+4),A)
    dr.rectangle((479,366,499,386),INK)
    dr.rectangle((482,369,496,383),J)
    put(a,(24,26),'街区图    /    960 × 540     ·     南街为第十三处，三处传闻原址与其他地点同页',18,A)
    a.paste(b,(24,52))
    x,y=846*448//1536,602*252//864
    for i,(variant,px,py) in enumerate([('broken',720,728),('repaired',846,602)]):
        b=Image.open(RES/'P4/guide'/f'{variant}.png').convert('RGB')
        dr=ImageDraw.Draw(b)
        u,v=px*448//1536,py*252//864
        if not i:
            for c,w in [(INK,7),(A,3)]:
                dr.line([(u,v),(u,y),(x,y)],c,w)
        dr.rectangle((x-2,y-24,x+2,y),INK)
        dr.rectangle((x,y-23,x+18,y-10),INK)
        dr.rectangle((x,y-22,x+1,y-1),A)
        dr.rectangle((x+2,y-21,x+16,y-12),A)
        dr.rectangle((u-8,v-8,u+8,v+8),INK)
        dr.rectangle((u-5,v-5,u+5,v+5),J)
        stamp(b,sprite('south_ring',16,STATES[i]),x+28,y-16)
        put(a,(24+i*512,617),['指南   /   未修桥 · 从南门出发','指南   /   已修桥 · 站在阵心'][i],17,J)
        a.paste(b,(24+i*512,638))
    a.save(PROOF/'maps.png')

if __name__=='__main__':
    card()
    street()
    quay()
    maps()
