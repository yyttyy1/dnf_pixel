"""Sample the current C# digit renderer. Art proof only, not a player capture."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageChops
from functools import lru_cache
import hashlib, struct, json, subprocess

out=Path(__file__).resolve().parent
rel='overlay/Assets/Campaign/Runtime/Features/report'
old=out.parent/'PolishJoin03'/rel
new=out.parent/'PolishSpacing04'/rel
root=out.parents[3]/'tmp/polish-card04'

def capture(src, version):
    work=root/version
    work.mkdir(exist_ok=True, parents=True)
    files=[src/'ArtDigits.cs',old/'ArtDigitForms.cs']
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

    assert len(bank)==6*15
    return atlas,bank,sorted(sizes)

v3,a,first=capture(old,'before')
v4,b,last=capture(new,'after')
print('before',first,'after',last)

names = ['晷刻','霜棱','星裂','炽锋','珠露','街机']
accents = ['#FFC66D','#88ECFF','#D0AAFF','#FF9A59','#FFAADA','#AAF287']
canvas=Image.new('RGB',(1760,970),'#10131F')
d=ImageDraw.Draw(canvas)
@lru_cache(None)
def font(n,bold):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',n)
def text(x,y,s,n,col='#F4F1E8',bold=False,anchor='lm'):
    d.text((x,y),s,font=font(n,bold),fill=col,anchor=anchor)
def stamp(bank,idx,x,y,label,k=1):
    im=bank[idx,label,160]
    im=im.resize((im.width*k,im.height*k),Image.Resampling.NEAREST)
    left=x-im.width//2
    assert left>=edges[y]+8, (idx,label,left,edges[y])
    edges[y]=left+im.width
    canvas.paste(im,(left,y-im.height//2),im)
text(34,42,'暮铃镇',24,'#E7C187',True)
d.line((128,26,128,58),fill='#51576A',width=2)
text(148,40,'伤害数字  /  负字距对照',30,'#FFF8E9',True)
text(1723,42,'每行上方放大 3 倍，下方原大    ·    熔金双仪',18,'#BEC6D9',False,'rm')
for col,bank in enumerate([a,b]):
    x=130+col*802
    text(x+12,100,['调整前','调整后'][col],22,['#C3CDE2','#F9D59E'][col],True)
    text(x+778,100,['普通步进 14 px    /    破势 17 px','普通步进 11 px    /    破势 13 px'][col],17,'#C3CDE2',False,'rm')
    for idx in range(6):
        y=129+idx*130
        fill=['#1D2333','#1A2030'][idx%2]
        d.rounded_rectangle((x,y,x+790,y+121),radius=8,fill=fill)
        if not col:
            d.rectangle((33,y+33,36,y+89),fill=accents[idx])
            text(53,y+60,names[idx],22,accents[idx],True)
        edges={y+46:x,y+101:x}
        for pos,label in [(66,'88'),(182,'62'),(334,'230'),(528,'1286'),(706,'−48')]:
            stamp(bank,idx,x+pos,y+46,label,3)
        for pos,label in [(51,'11'),(117,'00'),(181,'88'),(246,'62'),(325,'230'),(420,'1286'),(499,'<1'),(570,'−48'),(695,'0123456789')]:
            stamp(bank,idx,x+pos,y+101,label)
        assert max(edges.values()) <= x+782
text(34,939,'普通 88、62、1286    /    破势 230    /    受伤 −48',16,'#C4CDE0')
text(1724,939,'原字形与字号保持一致    ·    绘制代码排样，非实机截图',16,'#AEBDD6',False,'rm')
card=out/'六套伤害数字-负字距对照.png'
canvas.save(card)

# Distinguish intended ink overlap from the leading dark stroke added to v4.
checks=overlaps=0
retained=1
for idx in range(6):
    y=idx*192
    for w,h,step in last:
        def masks(atlas):
            return [atlas.crop((i*20,y,i*20+20,y+24)).getchannel('A').resize((w,h),Image.Resampling.NEAREST) for i in range(12)]
        face,front=masks(v3),masks(v4)
        for i,ink in enumerate(face):
            assert ImageChops.subtract(ink,front[i]).getbbox() is None
            pixels=ink.histogram()[255]
            signatures=set()
            for j,cover in enumerate(front):
                checks+=1
                left=ink.crop((step,0,w,h))
                if ImageChops.multiply(left,face[j].crop((0,0,w-step,h))).getbbox(): overlaps+=1
                loss=ImageChops.multiply(left,cover.crop((0,0,w-step,h))).histogram()[255]
                retained=min(retained,1-loss/pixels)
                pair=Image.new('L',(w+step,h))
                pair.paste(ink,(0,0))
                pair.paste(face[j],(step,0),cover)
                signatures.add(pair.tobytes())
            assert len(signatures)==12
assert checks==6912 and overlaps>0 and retained>.65
files={'before':old/'ArtDigits.cs','after':new/'ArtDigits.cs','forms':old/'ArtDigitForms.cs','card':card}
report={'sha256':{k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in files.items()},
        'before':first,'after':last,'pairCount':checks,'overlapPairs':overlaps,'minRetainedFraction':retained}
(root/'check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(report)
