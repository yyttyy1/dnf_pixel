"""Sample the current C# digit renderer. Art proof only, not a player capture."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageChops
from functools import lru_cache
import hashlib, struct, json, subprocess

out=Path(__file__).resolve().parent
src=out.parent/'PolishDigits03/overlay/Assets/Campaign/Runtime/Features/report'
work=out.parents[3]/'tmp/polish-digitcard'
work.mkdir(exist_ok=True, parents=True)
files=[src/'ArtDigits.cs',src/'ArtDigitForms.cs']
compiler=Path('D:/Unity/2022.3.62f3/Editor/Data/DotNetSdkRoslyn/csc.dll')
ref=Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319')
cmd=['dotnet',compiler,'-nologo','-noconfig','-nostdlib',f'-r:{ref}/mscorlib.dll','-out:sample.exe',out/'Sample.cs',*files]
subprocess.run(cmd,cwd=work,check=True)
with (work/'draw.csv').open('wb') as f:
    subprocess.run([work/'sample.exe'],cwd=work,check=True,stdout=f)
buf=(work/'atlas.rgba').read_bytes()
w,h=struct.unpack('<ii',buf[:8]);assert (w,h)==(240,1152)
source=Image.frombytes('RGBA',(w,h),buf[8:])
atlas=Image.new('RGBA',(w,h))
for y in range(0,h,24):
    atlas.paste(source.crop((0,y,w,y+24)).transpose(Image.Transpose.FLIP_TOP_BOTTOM),(0,y))
atlas.save(work/'atlas.png')

bank={}; sizes=set()
for row in (work/'draw.csv').read_text(encoding='utf-8-sig').split('@')[1:]:
    head,*draws=row.strip().splitlines()
    style,hud,label,ms,half=head.split(',');style,hud,ms,half=map(int,(style,hud,ms,half))
    assert len(draws)==len(label)*2
    dest=Image.new('RGBA',(256,112))
    for i,draw in enumerate(draws):
        *coords,aa=draw.split(',');x,y,cw,ch,u,v,a,b=map(int,coords);alpha=float(aa)
        assert 128-half<=x and x+cw<=128+half and y>=0 and y+ch<=112
        assert v//24==style*8+(7 if i<len(label) else 6 if label[0]=='−' else hud+(3 if label in ('230','303') else 0))
        assert u//20=='0123456789−<'.index(label[i%len(label)])
        assert (a,b)==(20,24)
        glyph=atlas.crop((u,v,u+a,v+b)).resize((cw,ch),Image.Resampling.NEAREST)
        if alpha<1: glyph.putalpha(glyph.getchannel('A').point(lambda p:round(p*alpha)))
        dest.alpha_composite(glyph,(x,y))
        if i==0: x0=x
        if i==1: sizes.add((cw,ch,x-x0))
    assert abs(x+cw+x0-256)<=1
    if hud==0 and ms in (160,-1):
        bank[style,label,ms]=dest.crop(dest.getbbox())

# Check every possible adjacent character pair across recorded scales.
checks=0;mingap=100; details=[]
for style in range(6):
    for cw,ch,pitch in sorted(sizes):
        pair=[]
        for i in range(12):
            ytop=style*8*24
            mask=atlas.crop((i*20,ytop,(i+1)*20,ytop+24)).getchannel('A').resize((cw,ch),Image.Resampling.NEAREST)
            assert mask.getbbox()
            pair.append([mask.crop((0,y,cw,y+1)).getbbox() for y in range(ch)])
        for i,lft in enumerate(pair):
            for j,rgt in enumerate(pair):
                gap=min(pitch+r[0]-l[2] for l,r in zip(lft,rgt) if l and r)
                if gap<1:details.append((style,cw,ch,i,j,gap))
                mingap=min(gap,mingap);checks+=1
    assert len({atlas.crop((i*20,style*192,(i+1)*20,style*192+24)).getchannel('A').tobytes() for i in range(12)})==12
    assert ImageChops.difference(bank[style,'1286',-1],bank[style,'1286',160].resize(bank[style,'1286',-1].size,Image.Resampling.NEAREST)).getbbox() is None
assert len({bank[style,'0123456789',160].getchannel('A').tobytes() for style in range(6)})==6
print('states',len((work/'draw.csv').read_text(encoding='utf8').split('@'))-1,'sizes',sizes,'pairs',checks,'min_gap',mingap, 'crowding',len(details),details[:6])
assert mingap>=1

# A 3 x 2 specimen, in the order and the default combat theme used by the shop.
NAMES=['晷刻','霜棱','星裂','炽锋','珠露','街机']
ACCENTS=['#FFC66D','#88ECFF','#D0AAFF','#FF9A59','#FFAADA','#AAF287']
PIXELS=[
['.....x.....','...xxxxx...','..x..x..x..','.x...x...x.','.x...x..x..','xx...xxx.xx','.x...x...x.','.x.......x.','..x.....x..','...xxxxx...','.....x.....'],
['.....x.....','.x.x.x.x.x.','..x..x..x..','.xxx.x.xxx.','....xxx....','xxxxxxxxxxx','....xxx....','.xxx.x.xxx.','..x..x..x..','.x.x.x.x.x.','.....x.....'],
['.....x.....','.....x...x.','....xxx.xxx','....xxx..x.','...xx.xx...','xxxx...xxxx','...xx.xx...','.x..xxx....','xxx.xxx....','.x...x.....','.....x.....'],
['.....x.....','....xxx....','....xxxx...','.x.xxx.x.x.','.xxxx..xxx.','xxxx...xxx.','xxx...x.xxx','xx...xx..xx','.xx.xxxx.x.','..xxxxxxx..','....xxx....'],
['.....x.....','....xxx....','...xx.xx...','..xx...xx..','.xx..x..xx.','.x..x....x.','xx.x.....xx','.x......xx.','.xx....xxx.','..xxxxxxx..','....xxx....'],
['.....x.....','....xx.....','....x......','.xxxxxxxxx.','x.........x','x.x.....x.x','xxxx..x...x','x.x.......x','x..xxxxx..x','xxx.....xxx','...........']]
canvas=Image.new('RGB',(1604,774),'#10131F'); d=ImageDraw.Draw(canvas)
@lru_cache(None)
def font(n,bold):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',n)
def text(x,y,s,n,col='#F4F1E8',bold=False,anchor='lm'):d.text((x,y),s,font=font(n,bold),fill=col,anchor=anchor)
def blend(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))
def icon(x,y,id,colour):
    for j,row in enumerate(PIXELS[id]):
        for k,bit in enumerate(row):
            if bit=='x':
                px=x+3*k;py=y+3*j
                d.rectangle((px,py,px+2,py+2),fill=blend(colour,'#FFFFFF',.38*(10-j)/10))
def stamp(x,y,s,k=1):
    im=bank[idx,s,160]
    im=im.resize((im.width*k,im.height*k),Image.Resampling.NEAREST)
    canvas.paste(im,(x-im.width//2,y-im.height//2),im)
def cap(x,y,label,fill):
    d.rounded_rectangle((x,y,x+91,y+30),radius=5,fill=blend('#1B2231',fill,.115))
    text(x+46,y+15,label,15,fill,True,'mm')
text(37,50,'暮铃镇',24,'#E7C187',True)
d.line((127,35,127,65),fill='#51576A',width=2)
text(149,49,'伤害数字外观',32,'#FFF8E9',True)
text(1566,52,'设计预览    /    A · 熔金双仪    /    非实机截图',17,'#BAC2D3',False,'rm')
for idx in range(6):
    x=34+518*(idx%3);y=97+296*(idx//3);accent=ACCENTS[idx]
    d.rounded_rectangle((x,y,x+500,y+278),radius=12,fill=blend('#1C2233',accent,.035),outline=blend('#272F41',accent,.2),width=1)
    d.rounded_rectangle((x+1,y+1,x+499,y+61),radius=11,fill=blend('#1D2333',accent,.11))
    d.rectangle((x+1,y+40,x+499,y+61),fill=blend('#1D2333',accent,.11))
    icon(x+21,y+15,idx,accent)
    text(x+68,y+30,NAMES[idx],23,accent,True)
    cap(x+389,y+16,'初始免费' if idx<2 else '随机礼包','#99E9CB' if idx<2 else '#FFD288')
    for col,s,label in [(71,'62','普通'),(228,'230','破势'),(405,'−48','受伤')]:
        stamp(x+col,y+125,s,3)
        text(x+col,y+188,label,16,'#C3CCDF',False,'mm')
    # Check the actual rasterized negative space, including shadows.
    bg=canvas.getpixel((x+4,y+90))
    for start,stop in [(121,142),(314,335)]:
        assert all(canvas.getpixel((x+j,y+k))==bg for j in range(start,stop+1) for k in range(70,175))
    d.line((x+19,y+214,x+481,y+214),fill=blend('#252D3F',accent,.13))
    text(x+38,y+245,'原大',15,'#B1BBD2')
    stamp(x+208,y+246,'0123456789')
    stamp(x+349,y+246,'<1')
    stamp(x+430,y+246,'−48')
text(35,727,'伤害数字随机礼包',19,'#FFD395',True)
text(201,727,'20 金币 / 包，每次获得 1 套未拥有的外观。',18,'#ECEDF4')
text(1567,727,'每套上方放大 3 倍    ·    下方原大',16,'#AFBCD5',False,'rm')
canvas.save(out/'六套伤害数字.png')
checksums={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [*files,out/'六套伤害数字.png']}
(work/'check.json').write_text(json.dumps({'files':checksums,'sizes':sorted(sizes),'pairs':checks,'minGap':mingap,'issues':details},ensure_ascii=False,indent=2),encoding='utf8')
print(checksums)
