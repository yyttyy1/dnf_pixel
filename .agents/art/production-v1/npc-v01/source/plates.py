from build import *
from functools import lru_cache
# Plate inks, paper and the town bell printer's mark.
ink='#243145';letter='#42303a';pap='#f3e7ca';faint='#dfcca8';sun='#ffce75';red='#984326';green='#245857';cream='#fff6df'
@lru_cache(None)
def font(size,weight=1):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if weight else '')+'.ttc',size)
def text(d,x,y,msg,size,col,anchor='lm',bold=1):
    f=font(size,bold);box=d.textbbox((0,0),msg,font=f);w=box[2]-box[0];dx=0 if anchor=='lm' else -w if anchor=='rm' else -w//2
    d.text((x+dx-box[0],y-(box[1]+box[3])//2),msg,font=f,fill=col)
def bell(d,x,y,k):
    mark=['.....##.....','....#++#....','...######...','..#++####...','..#++####+..','..#+#####o..','..#+#####o..','.#+######oo.','.########oo.','############','....oooo....','.....##.....']
    for j,row in enumerate(mark):
        for i,ch in enumerate(row):
            if ch!='.':d.rectangle((x+i*k,y+j*k,x+i*k+k-1,y+j*k+k-1),fill={'#':sun,'+':cream,'o':'#e69041'}[ch])
def top(out,title,note):
    d=ImageDraw.Draw(out);w=out.width
    d.rectangle((0,0,w,85),fill=ink);d.rectangle((0,82,w,85),fill='#d89b52');bell(d,28,23,3)
    text(d,83,41,title,34,cream);text(d,w-29,42,note,20,sun,'rm');return d

def sheet(figs,rows,cols,z,name):
    isgroup=cols==1
    gap=18; boxw=64*z+22;w=boxw*2;h=62+z*64+42
    out=Image.new('RGB',(gap+(w+gap)*cols,86+gap+((len(rows)+cols-1)//cols)*(h+gap)),faint)
    d=top(out,('暮铃镇   /   ' + ('村民图册' if isgroup else '六位村民')),'全身待机     '+('0%d – 0%d'%(rows[0]+1,rows[-1]+1) if isgroup else '01 – 06')+f'     /     {z}×')
    for j,r in enumerate(rows):
        x=gap+(j%cols)*(w+gap);y=86+gap+(j//cols)*(h+gap);b=y+h
        d.rectangle((x,y,x+w-1,b-1),fill=pap);d.rectangle((x,y,x+w-1,y+52),fill=cream)
        d.rectangle((x+16,y+11,x+58,y+41),fill=red);text(d,x+37,y+26,f'{r+1:02d}',21,cream,'mm')
        text(d,x+73,y+25,roles[r],25,ink)
        if r in (4,5):text(d,x+w-22,y+26,('约 50 岁' if r==4 else '中年'),18,red,'rm')
        d.line((x+boxw,y+72,x+boxw,b-23),fill=faint,width=2)
        by=y+54+58*z
        for side in range(2):
            i=2*r+side;id=ids[i];f=figs[id];x0=x+side*boxw;cx=x0+boxw//2
            d.line((x0+19,by,x0+boxw-19,by),fill='#dbc7a5',width=2)
            d.rectangle((cx-17*z,by,cx+17*z,by+z-1),fill='#d9c6a5')
            d.rectangle((cx-13*z,by,cx+13*z,by+z),fill='#c9b28f')
            paste(out,mul(f,z),cx-32*z,by-58*z)
            label=tags[i];size=23 if isgroup else 18
            tw=font(size).getlength(label);offset=34 if isgroup else 29
            start=int(cx-(tw+offset+13)/2);ty=b-(36 if isgroup else 31)
            d.rectangle((start,ty-offset//2,start+offset,ty+offset//2),fill=green);text(d,start+offset//2,ty,id[-1],size,cream,'mm')
            text(d,start+offset+12,ty,label,size,letter)
    out.save(SHEETS/f'{name}.png')

def native(figs):
    out=Image.new('RGB',(804,120),pap);d=ImageDraw.Draw(out);d.rectangle((0,0,804,29),fill=ink)
    for j,r in enumerate(roles):
        x=6+132*j;text(d,x+66,14,f'0{j+1} {r}',14,cream,'mm');d.line((x+5,92,x+127,92),fill='#b38967')
        for k in range(2):
            id=ids[2*j+k];cx=x+34+64*k;paste(out,figs[id],cx-32,34);text(d,cx,105,id,13,green,'mm')
    out.save(SHEETS/'native.png')

sites=[(846,233,'工坊街'),(704,479,'铃花圆庭'),(882,619,'花车小市'),(1273,350,'东钟楼'),(674,417,'公告栏'),(412,258,'道场前院')]
def scene(figs):
    copy=world.copy();locs={};pairs={i:world.copy() for i in range(6)}
    for j,id in enumerate(ids):
        x,y,name=sites[j//2];fx=x+42*(1 if j%2 else -1);assert walk.getpixel((fx,y))==255
        locs[id]=[fx,y];shadow=Image.new('RGBA',(38,10));sd=ImageDraw.Draw(shadow)
        sd.ellipse((1,1,36,8),fill=(77,36,40,58));sd.ellipse((6,2,32,7),fill=(61,31,42,53));sd.ellipse((8,3,30,6),fill=(40,18,40,74))
        for canvas in [copy,pairs[j//2]]:
            canvas.alpha_composite(shadow,(fx-19,y-4));canvas.alpha_composite(figs[id],(fx-32,y-58))
    copy.convert('RGB').save(TRIAL/'town-1x.png')
    for z in (1,2):
        bw,bh=244,142;gap=8*z
        banner=86 if z==2 else 0;th=23*z
        out=Image.new('RGB',(gap*3+2*bw*z,banner+gap*4+3*(th+bh*z)),faint)
        d=top(out,'暮铃镇   /   街景试摆','左 A    ·    右 B      /      等比取景  2×') if banner else ImageDraw.Draw(out)
        for j,(x,y,s) in enumerate(sites):
            x0=x-bw//2;y0=y-115
            crop=pairs[j].crop((x0,y0,x0+bw,y0+bh));px=gap+j%2*(bw*z+gap);py=banner+gap+j//2*(th+bh*z+gap)
            d.rectangle((px,py,px+bw*z-1,py+th-1),fill=ink)
            text(d,px+8*z,py+th//2,f'0{j+1}  {roles[j]}',11*z,cream);text(d,px+(bw-9)*z,py+th//2,s,10*z,sun,'rm')
            out.paste(mul(crop,z),(px,py+th))
            for side in range(2):
                cx=px+z*(bw//2-42+side*84);cy=py+th+128*z
                d.rectangle((cx-10*z,cy-7*z,cx+10*z-1,cy+7*z-1),fill=ink);text(d,cx,cy,'AB'[side],10*z,cream,'mm')
        out.save(TRIAL/f'streets-{z}x.png')
    return locs

def assemble(figs):
    sheet(figs,list(range(6)),2,4,'overview');native(figs)
    for i in range(3):sheet(figs,[i*2,i*2+1],1,7,f'group-{2*i+1:02d}-{2*i+2:02d}')
    return scene(figs)

if __name__=='__main__':assemble(render())
