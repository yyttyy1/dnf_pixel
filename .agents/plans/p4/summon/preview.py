"""Offline layout sample, not a Unity screenshot. Check resource contracts and staging."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

base = Path(__file__).resolve().parent
def art(team, name, size):
    p = base.parent / team / 'Resources/P4' / team / (name + '.png')
    src = Image.open(p).convert('RGBA')
    assert src.size == size, p
    return src
for n, frames in [('hero',4),('cast',6),('walk',6),('hurt',3)]:
    art('mageart',n,(frames*64,64))

gold, ivory, sky, jade, red = '#ffd67e','#fff5d8','#89d2ff','#82f2ca','#fc7a6f'
dark, soft, dim = '#17172b','#34334f','#b7b2ce'
scene = Image.new('RGBA',(900,450),dark)
def fill(x,y,w,h,c):
    scene.alpha_composite(Image.new('RGBA',(w,h),c),(x,y))
def label(x,y,w,h,txt,size,c):
    draw=ImageDraw.Draw(scene)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
    assert font.getlength(txt) < w, txt
    draw.text((x+w//2,y+h//2),txt,font=font,fill=c,anchor='mm')
def draw(src,box,x,y,w,h):
    scene.alpha_composite(src.crop(box).resize((w,h),Image.Resampling.NEAREST),(x,y))

for x,w,name,v,m,tone in [(12,131,'生命',100,100,jade),(155,131,'魔力',57,100,sky),
                         (298,131,'共鸣',100,100,gold),(542,346,'守钟铸像',1654,2100,red)]:
    label(x,5,w,30,name+'  '+str(v),19,tone)
    fill(x,39,w,7,soft); fill(x,39,w*v//m,7,tone)
label(435,5,101,42,'53 秒',24,ivory)
draw(art('summon','dojo',(600,246)),(0,0,600,246),0,56,900,264)
fill(0,56,900,264,(39,24,64,40))
fill(70,234,197,80,(244,49,48,112))
fill(70,234,197,4,red); fill(70,310,197,4,red); fill(70,305,115,5,gold)
fill(243,69,414,36,dark); label(243,69,414,36,'落锤 · 离开红区   0.5 秒',21,red)
shadow=(32,22,48,120)
fill(675,260,157,12,shadow)
draw(art('summon','keeper',(2048,1344)),(768,224,1024,448),624,56,256,224)
for name,x,y,col,row in [('mist',419,204,1,0),('stone',384,268,2,0),('ember',638,282,4,1)]:
    fill(x-26,y-4,52,8,shadow)
    draw(art('familiar',name,(512,128)),(col*64,row*64,col*64+64,row*64+64),x-48,y-84,96,96)
fill(262,287,68,10,shadow)
draw(art('mageart','cast',(384,64)),(192,0,256,64),232,172,128,128)
label(4,320,892,40,'追踪落锤！左右移动离开红区，或开启护阵。',19,gold)
for i,(name,status,c,m) in enumerate([
    ('A  炉火狐','强攻 · 6 秒','#ff9e5e',66),('S  雾铃鸮','远射 · 6 秒',sky,66),('D  矿甲犰','减伤 · 9 秒',jade,100),
    ('X  合击','伤害 135',gold,144),('C  护阵','无敌 0.9 秒',sky,144),('R  重开','重置试炼',dim,0)]):
    x=3+i*150
    fill(x,363,144,82,'#222238' if i<3 else soft); fill(x,363,144,3,c)
    if m: fill(x,440,m,5,c)
    label(x,369,144,32,name,19,ivory if i<3 else c)
    label(x,402,144,29,status,17,dim if i<3 else ivory)
scene.save(base/'preview.png')
