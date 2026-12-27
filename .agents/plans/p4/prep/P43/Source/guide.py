from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv,sys

here=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1])
page=Image.new('RGB',(1260,872),'#10202c')
d=ImageDraw.Draw(page)
ivory='#f9efcd'; gold='#f9bb69'; mint='#85e2cd'
def label(x,y,s,sz=18,c=ivory):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',sz)
    d.text((x,y),s,c,font=font)
def paste(x,y,im,k=1):
    im=im.resize((k*im.width,k*im.height),Image.Resampling.NEAREST)
    page.paste(im,(x,y),im)
label(38,22,'雾渡夜航    /    沿岸生灵',31)
label(1016,35,'暮铃镇志     ·     异闻  13',17,gold)
props=Image.open(here/'Art/crew-props.png')
for k,(route,key,name,signal,tip) in enumerate([('Cable','cable-crab','缆爪蟹','西侧缆桥  ·  短闪','看准绳结，朝蟹出手。'),('Reed','lantern-moth','罩灯蛾','东侧苇滩  ·  长照','点亮苇灯，闪出扑点。')]):
    y=83+k*373
    atlas=Image.open(here/'Art'/(key+'.png'))
    def frame(p):return atlas.crop((p%8*128,p//8*128,p%8*128+128,p//8*128+128))
    d.rounded_rectangle((28,y,1232,y+353),16,'#1b3342')
    label(54,y+15,name,30);label(54,y+62,signal,19,gold)
    paste(40,y+(64 if k else 42),frame(19),2)
    label(54,y+298,tip,19,mint)
    data=list(csv.DictReader((src/('swordsman,'+route+',False,True.csv')).open()))
    for j,t in enumerate([98,150,252]):
        record=data[t-1];x=302+j*305
        def n(key):return round(float(record[key]))
        def X(value):return x+149+value-540
        def Y(value):return y+173+value-500
        d.rectangle((x,y+22,x+291,y+245),'#112634')
        label(x+16,y+34,['虚框追踪','实框落锁','破绽反击'][j],20)
        label(x+220,y+39,f'{t} 拍',15,gold)
        for h in range(3):d.line((x+12,y+147+32*h,x+279,y+147+32*h),'#2a4149')
        paste(X(n('foeX'))-64,Y(n('foeY'))-116,frame(n('pose')))
        if k:paste(X(486)-24,Y(500)-43,props.crop((48,0,96,48)))
        if record['warning']=='True':
            dx,dy=(76,32) if k else (64,24);ax,ay=X(n('aimX')),Y(n('aimY'))
            for z in [-1,1]:
                for a in range(-dx,dx,14):d.line((ax+a,ay+z*dy,ax+min(dx,a+(14 if j else 7)),ay+z*dy),'#fc7655' if j else gold,3)
                for a in range(-dy,dy,14):d.line((ax+z*dx,ay+a,ax+z*dx,ay+min(dy,a+(14 if j else 7))),'#fc7655' if j else gold,3)
            if j==1 and not k:
                d.line((ax,ay-8,X(597),Y(500)-42),gold,3)
                paste(ax+36,ay-43,props.crop((96,0,144,48)))
        hx,hy=X(n('x')),Y(n('y'));d.ellipse((hx-6,hy-6,hx+6,hy+6),mint,'#142033',2)
        label(x+9,y+259,(['诱它横举双钳','绳结出现，普攻切断','断缆后可追击'] if not k else ['灯亮后飞蛾转向','离开实框，别守在灯边','扑空后贴近反击'])[j],17)
    label(312,y+298,'也可在锁定后向纵深移开，再用普通攻击打完。胜出即获本航次信号。',17,'#b3cbd2')
label(41,835,'青点为主人脚点    /    120 拍每秒    /    剑士原配，首轮输入回放',16,mint)
page.save(here/'Review/guide.png')
