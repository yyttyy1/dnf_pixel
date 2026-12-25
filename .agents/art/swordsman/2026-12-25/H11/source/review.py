"""Render the saved parts. Original timing, point-sampled from the common pivot."""
from fit import *
from PIL import ImageFont, ImageOps
from functools import lru_cache

town_path=BASE.parents[1]/'maps/dusk-town-rework-v1/production-a/assembly/variants/initial.png'
town=R.load(town_path).convert('RGB')
BG='#151f33'; CARD='#2b3a51'; INK='#f2f2f8'; ACC='#ffd388'; SKY='#8bdace'

@lru_cache(None)
def font(size): return ImageFont.truetype('msyhbd.ttc',size)
def text(im,x,y,txt,size=16,col=INK): ImageDraw.Draw(im).text((x,y),txt,font=font(size),fill=col)
def section(im,x,y,w,h,color=CARD): ImageDraw.Draw(im).rectangle((x,y,x+w-1,y+h-1),fill=color)
def scaled(im,k): return im.resize((im.width*k,im.height*k),N)
def small(im):
    # 114×86 is an even viewport centered on the pivot, not a rounded sprite size.
    r=1/.44
    return im.transform((114,86), Image.Transform.AFFINE,(r,0,128-57*r,0,r,192-86*r),N)
def ground(im,x,y,sprite): im.paste(sprite,(x-sprite.width//2,y-sprite.height),sprite)
def variants(i,t):
    d,ref,new=files(i,t)
    original={k:slot(d,k) for k in SLOTS}; swaps={k:slot(new,k) for k in (U,W)}
    return [composite({**original,**{k:swaps[k] for k in keys}}) for keys in [(),(U,),(W,),(U,W)]]

def sheet():
    out=Image.new('RGB',(1456,1106),BG)
    text(out,26,16,'试衣间   /   霜蓝阔袖与嵌金宽脊剑',28)
    text(out,957,27,'H11    ·    B1     /     近臂一件     +     武器一件     /     候选',16,SKY)
    for k,txt in enumerate(['01     原装','02     仅换袖','03     仅换剑','04     两件同换']):
        text(out,34+k*356,65,txt,18,ACC if k==3 else SKY)
    for row,(i,t,name) in enumerate([(4,0,'行走    000 ms'),(7,249,'横斩    249 ms'),(10,150,'回风守    150 ms')]):
        for k,pic in enumerate(variants(i,t)):
            x=20+k*356; y=101+row*288
            section(out,x,y,348,280,CARD if k<3 else '#34465e')
            text(out,x+218,y+9,name,14,INK)
            off=66 if i==10 else 80
            cut=pic.crop((off,46,off+174,182));assert R.nz(R.mask(cut))==R.nz(R.mask(pic))
            c=scaled(cut,2);out.paste(c,(x,y+6),c)
    for k,pic in enumerate(variants(4,0)):
        x=20+k*356; y=972
        view=town.crop((75,139,423,241));ground(view,174,86,small(pic));out.paste(view,(x,y))
    text(out,24,1080,'上方动作局部 2×     /     下方铃庭环街 0.44× 原尺寸     ·     同一姿势、同一脚底、同一握点',15,SKY)
    out.save(OUT/'overview.png')

def replay(i):
    seq=[q for q in poses(i) if q['t']<DUR[i]]; pics=[]
    for q in seq:
        orig,_,_,new=variants(i,q['t']); out=Image.new('RGB',(804,202),BG)
        for a,frame in enumerate((orig,new,ImageOps.mirror(new))):
            x=5+202*a;section(out,x,6,196,190,CARD if a<2 else '#34465e')
            text(out,x+10,12,['B1    /    1×','换件    /    1×','镜像    /    1×'][a],15,SKY if a else INK)
            # Crop empty side margins while keeping every visible pixel.
            lo=41 if a!=2 else 19
            crop=frame.crop((lo,0,lo+196,192));assert R.nz(R.mask(crop))==R.nz(R.mask(frame))
            out.paste(crop,(x,5),crop)
        text(out,623,14,'铃庭环街    /    0.44×',15,ACC)
        region=town.crop((158,133,344,239));ground(region,86,93,small(new));out.paste(region,(612,42))
        text(out,620,161,('行走    440 ms' if i==4 else '横斩    520 ms'),16)
        pics.append(out)
    name='walk' if i==4 else 'slash';ms=[x['hold'] for x in seq]
    assert sum(ms)==DUR[i]
    R.gif(OUT/(name+'.gif'),pics,ms)
    R.exact(OUT/(name+'.apng'),pics,ms)
    R.exact(OUT/(name+'-slow.apng'),pics,[4*x for x in ms])
    if i==7:R.exact(OUT/'slash-hit.apng',pics,[x['hold']+x['stop'] for x in seq])

def onion():
    grid=Image.new('RGB',(1200,336),BG)
    for k,(i,a,b) in enumerate([(4,430,0),(7,235,249),(7,356,362),(7,368,373)]):
        x=k*300; text(grid,x+12,15,f'H{i}     {a} → {b} ms',18,ACC)
        old,new=[R.load(files(i,t)[2]/'Full.png') for t in (a,b)]
        layer=Image.new('RGB',S,CARD);layer.paste('#bd7088',(0,0,*S),R.mask(old));layer.paste(new,mask=new)
        lo=78 if k<2 else 51
        grid.paste(scaled(layer.crop((lo,44,lo+148,184)),2),(x+2,50))
    grid.save(OUT/'onion.png')

if __name__=='__main__':
    sheet();onion();replay(4);replay(7)
