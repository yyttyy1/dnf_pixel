"""Contact sheets only. No labels, slots, or presentation colour transforms in png/."""
from PIL import Image, ImageFont, ImageDraw, ImageOps
from check import check, config, OUT, PACK, UI
from runpy import run_path

ids = check()
U1 = PACK.parent/'U1'
nine = run_path(str(U1/'source/kit.py'))['nine']
P = UI['palette']
N = Image.Resampling.NEAREST
art = {k:Image.open(PACK/v['file']) for k,v in ids.items()}
groups = [[k for k,v in ids.items() if v['kind']==kind] for kind in ['skill','resource','route','status']]
groups = [groups[0],groups[1]+groups[2],groups[3][:5],groups[3][5:]]
rows = ['四招','资源与路线','七条规则 · 五种图形','战斗窗口与预警']
atlas = Image.new('RGB',(6*32,4*32),P['well'])
for y,group in enumerate(groups):
    for x,key in enumerate(group):
        im=art[key]
        d=(32-im.width)//2
        atlas.paste(im,(x*32+d,y*32+d),im)
atlas.save(OUT/'native.png')
ImageOps.grayscale(atlas).save(OUT/'gray.png')
atlas.resize((atlas.width*4,atlas.height*4),N).save(OUT/'pixels-4x.png')


def label(canvas,xy,text,color='text',size=16):
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
    ImageDraw.Draw(canvas).text(xy,text,font=font,anchor='mm',fill=P[color])


def big(source,n=2):
    return source.resize((source.width*n,source.height*n),N)


overview = Image.new('RGBA',(920,588),P['well'])
label(overview,(460,35),'暮铃镇   /   剑士图例     ·     I2', 'brass',26)
for i,group in enumerate(groups):
    y=60+i*128
    overview.alpha_composite(nine('panel',(880,120)),(20,y))
    label(overview,(128,y+60),rows[i],'aqua',17)
    for x,key in enumerate(group):
        cx=280+round(x*540/(len(group)-1))
        im=big(art[key],3 if i==0 else 4)
        overview.alpha_composite(im,(cx-im.width//2,y+46-im.height//2))
        label(overview,(cx,y+92),ids[key]['name'])
overview.convert('RGB').save(OUT/'legend.png')

lock=big(Image.open(U1/'png/lock.png'))
states = Image.new('RGBA',(1264,696),P['well'])
for i,(key,name) in enumerate(zip(('normal','focus','pressed','disabled'),('常态','聚焦','按下','禁用'))):
    y=24+168*i
    label(states,(62,y+76),name,'brass',20)
    for j,icon in enumerate([k for g in groups for k in g]):
        im=big(art[icon])
        x=112+112*(j%10)
        top=y+80*(j//10)
        states.alpha_composite(nine('button-'+key,(104,72)),(x,top))
        if i==1:
            states.alpha_composite(nine('focus',(112,80)),(x-4,top-4))
        if i==3:
            states.alpha_composite(lock,(x+68,top+24))
            im=ImageOps.grayscale(im).convert('RGBA')
            im.putalpha(big(art[icon]).getchannel('A'))
        cx=x+(40 if i==3 else 52)
        states.alpha_composite(im,(cx-im.width//2,top+36-im.height//2+(i==2)*2))
states.convert('RGB').save(OUT/'states.png')
paper = Image.new('RGB',atlas.size,P['text'])
for y,group in enumerate(groups):
    for x,key in enumerate(group):
        im=art[key]
        d=(32-im.width)//2
        paper.paste(im,(x*32+d,y*32+d),im)
big(paper,4).save(OUT/'light-4x.png')

# Real route names and descriptions; all three are listed on an audit sheet only.
routes = Image.new('RGBA',(1056,444),P['well'])
label(routes,(528,30),'路线文案校样    /    两条修复路线互斥', 'brass',22)
for i,(key,row) in enumerate(config('WorldRoute').items()):
    y=54+126*i
    routes.alpha_composite(nine('panel',(1008,116)),(24,y))
    routes.alpha_composite(big(art[key]),(56,y+42))
    for text,top,size in ((row['Name'],y+36,22),(row['Description'],y+76,18)):
        f=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
        assert f.getlength(text) < 884
        ImageDraw.Draw(routes).text((110,top),text,anchor='lm',font=f,fill=P['text' if size==22 else 'muted'])
routes.convert('RGB').save(OUT/'route-text.png')
