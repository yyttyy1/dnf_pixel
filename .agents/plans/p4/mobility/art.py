"""Native-pixel effects for wind step; import project painters read-only, never regenerate siblings."""
import importlib.util, math, sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
DEST=HERE/'Resources/P4/mobility'
DEST.mkdir(parents=True,exist_ok=True)

def source(name, file):
    spec=importlib.util.spec_from_file_location(name,HERE.parent/file)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

hero=source('b1','hero/build.py')
mage=source('bell','mageart/draw.py')
leap=[
    (-1,2,(11,46),(26,60),(38,60),(37,41),(45,24),'focus'),
    (0,-1,(14,51),(24,58),(38,60),(41,33),(47,16),'focus'),
    (1,-2,(12,52),(22,54),(40,57),(43,32),(51,16),'call'),
    (2,-1,(7,44),(22,51),(40,55),(44,34),(54,19),'call'),
    (2,0,(5,32),(23,50),(40,55),(44,36),(55,22),'call'),
    (0,0,(5,27),(25,53),(39,57),(42,39),(55,27),'run'),
    (-1,0,(8,27),(26,56),(38,59),(40,40),(53,29),'focus'),
    (-1,1,(10,35),(26,60),(38,60),(38,42),(51,31),'focus')]
blink=[
    (-2,1,(11,43),(25,60),(38,60),(35,41),(43,24),'focus'),
    (-1,2,(10,46),(24,60),(39,60),(38,35),(43,17),'focus'),
    (3,0,(5,37),(23,58),(41,56),(45,39),(56,25),'call'),
    (4,-1,(5,30),(23,55),(40,56),(46,40),(56,26),'call'),
    (4,-1,(4,33),(24,55),(41,57),(45,40),(57,27),'call'),
    (3,1,(4,32),(24,60),(41,60),(44,41),(57,29),'run'),
    (2,2,(6,35),(25,60),(40,60),(43,43),(56,32),'focus'),
    (1,0,(9,41),(26,60),(39,60),(42,42),(53,29),'idle')]

def star(d,x,y,r,c):
    d.polygon([(x,y-r),(x+1,y-1),(x+r//2,y),(x+1,y+1),(x,y+r),(x-1,y+1),(x-r//2,y),(x-1,y-1)],fill=c)
    d.line((x,y-1,x,y+1),fill='#ffffef')

def cast_sheet():
    sheet=Image.new('RGBA',(512,128))
    for row,clip in enumerate((leap,blink)):
        for i,pose in enumerate(clip):
            pic,_=mage.render(pose)
            if row and 1<=i<=5:
                strength=[0,.25,.7,.9,.6,.25][i]
                mask=pic.getchannel('A')
                pic=Image.blend(pic,Image.new('RGBA',pic.size,'#dbb6ff'),strength)
                pic.putalpha(mask.point(lambda v: round(v*(1-strength*.73))))
                for y in range(10,59,4):
                    r=pic.crop((0,y,64,y+2))
                    pic.paste((0,0,0,0),(0,y,64,y+2))
                    pic.paste(r,(-int((y%7+1)*strength),y))
            star(ImageDraw.Draw(pic),*pose[6], [3,4,5,6,5,4,3,2][i], '#c9a8ff' if row else '#78fdd8')
            sheet.paste(pic,(i*64,row*64))
    sheet.save(DEST/'mage.png')
    return sheet

def wind_sheet():
    sheet=Image.new('RGBA',(640,400))
    for row in range(5):
        for i in range(8):
            cell=Image.new('RGBA',(80,80)); d=ImageDraw.Draw(cell)
            if row in (0,3,4):
                air=row==3
                phase=i*math.tau/8
                for n in range(3):
                    points=[]
                    for step in range(24):
                        a=phase+math.tau*n/3+step*.067
                        x=round(40+(25 if air else 23)*math.cos(a))
                        y=round(67+4*math.sin(a)-(step/24)**2*(20 if air else 5))
                        if row==4: y-=12
                        points.append((x,y))
                    d.line(points,fill=(51,194,212,110),width=3)
                    d.line(points[5:],fill='#75f4cb')
                    d.line(points[-6:],fill='#efffd1')
                    star(d,*points[-1],3 if air else 2,'#a8fff5')
                for k in range(5):
                    t=(i+3*k)%8; x=round(40+math.sin(k*1.7+phase*.0)*26)
                    y=67-t*(6 if air else 3)
                    if row==4: y-=12
                    d.line((x,y,x+2,y-2), fill=(123,255,220,225-20*t),width=1)
            else:
                pulse=[.48,.85,1,.9,.7,.49,.25,0][i] if row==1 else [0,.24,.5,1,.9,.7,.5,.2][i]
                if pulse:
                    sx=round(3+20*pulse); sy=round(17+17*pulse)
                    for n,col in enumerate(((140,77,229,95),(237,166,255,255),(240,229,255,200))):
                        rx=sx+n*2; ry=sy+n
                        d.polygon(((40,40-ry),(40+rx,40),(40,40+ry),(40-rx,40)),outline=col,width=1)
                    for k in range(6):
                        a=math.tau*k/6+.24*i
                        star(d,40+round((sx+8)*math.cos(a)),40+round(31*math.sin(a)),round(2+4*pulse),'#d9a2ff')
                    d.line((40,40-sy,40,40+sy),fill=(255,251,236,round(180*pulse)),width=2)
            sheet.paste(cell,(i*80,row*80))
    sheet.save(DEST/'wind.png')
    return sheet

def cuts():
    actions=[(8,[0,62,90,110,128.5,161,216,310]),(7,[128,190,205,225,249,285,350,420]),(9,[65,215,280,317,343,383,420,526])]
    atlas=[Image.new('RGBA',(2048,576)) for _ in range(4)]
    for j,(group,times) in enumerate(actions):
        color=[(97,224,255),(122,245,210),(255,191,81)][j]
        for i,ms in enumerate(times):
            body=hero.body(group,ms)
            fx=Image.new('RGBA',(256,192)); d=ImageDraw.Draw(fx)
            if 1<=i<=6:
                for n in range(9):
                    x=6+(13*n+7*i)%58; y=89+n*10+(i%3)*2
                    d.polygon([(x,y),(118,y-2),(130,y+1)],fill=(*color,90+12*n))
                    d.line((x+11,y,111,y-1),fill=(*color,175))
                d.line((20,180,135,177),fill=(*color,200),width=2)
                for n in range(4):
                    star(d,25+((19*n+9*i)%64),174-(n*i*5)%42,3,'#fff8d8')
            if 2<=i<=6:
                # Sweeps have deliberately different center lines: skim, return, overhead.
                points=[]
                for k in range(45):
                    a=k/44
                    x=int(141+98*math.sin(a*1.75))
                    y=int([164-26*math.sin(a*2.5),115+40*math.sin(a*2.5),43+129*a*a][j])
                    points.append((x,y))
                count=[0,0,12,31,45,45,45][i]; first=[0,0,0,0,0,13,32][i]
                path=points[first:count]
                for w,alpha in [(10,45),(6,95),(3,235)]:
                    d.line(path,fill=(*color,alpha),width=w)
                d.line(path[3:],fill='#fffde3',width=1)
                star(d,*path[-1],8 if i==4 else 4,color)
            for ix,b in enumerate(body):
                fxbody=fx.copy()
                if i in (2,3,4,5):
                    shadow=Image.new('RGBA',b.size,color)
                    shadow.putalpha(b.getchannel('A').point(lambda a: a*46//255))
                    fxbody.alpha_composite(shadow,(-25,0))
                fxbody.alpha_composite(b)
                atlas[ix].paste(fxbody,(i*256,j*192))
    for name, sheet in zip(hero.LOOKS,atlas): sheet.save(DEST/('cut-'+name+'.png'))
    return atlas[0]

def review():
    actors=cast_sheet(); effects=wind_sheet(); sword=cuts()
    pic=Image.new('RGB',(1024,704),'#25243e')
    for row in range(3):
        for j,i in enumerate((1,3,4,6)):
            c=sword.crop((i*256,row*192,(i+1)*256,(row+1)*192))
            pic.paste(c,(j*256,row*145-42),c)
    for j in range(2):
        for i in range(8):
            body=actors.crop((i*64,j*64,i*64+64,j*64+64))
            row=3 if j==0 else 1 if i<3 else 2
            fx=effects.crop((i*80,row*80,i*80+80,row*80+80))
            fx.alpha_composite(body,(8,8)); fx=fx.resize((128,128),Image.Resampling.NEAREST)
            pic.paste(fx,(128*i,445+128*j),fx)
    pic.save(HERE/'preview.png')

if __name__=='__main__':review()
