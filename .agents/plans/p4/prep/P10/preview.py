"""Native contact sheets and hand details. Run after build.py."""
from PIL import Image, ImageDraw
from view import render, ROWS, WEAPONS, TONES, OUT

INK='#172033'
GOLD='#ffdb99'
BLUE='#a3d6ed'
BG=['#242f47','#29364e']
HITS = [4,12,20,29,34,44,60,73,77,81]


def panel(sheet,x,y,w,h,label,im,alt=False):
    d=ImageDraw.Draw(sheet)
    d.rectangle((x+1,y+1,x+w-2,y+h-2),fill=BG[int(alt)])
    sheet.paste(im,(x+(w-im.width)//2,y+h-im.height-2),im)
    d.text((x+9,y+6),label,fill=GOLD if alt else BLUE)


def sheets():
    w,h=370,184
    out=Image.new('RGB',(w*4,h*5),INK)
    for i,n in enumerate(HITS):
        r=ROWS[n]
        label = f"CROSS {r['crossing']} / {r['frame']}" if n<24 else f"{r['skill'][10:].upper()} / {r['actionMs']} ms"
        for j in range(2):
            weapon=WEAPONS[(i+j*2)%4] if not j or i%3 else 'none'
            x,y= (2*(i%2)+j)*w,i//2*h
            im=render(n,['base','sleeve'][j],weapon,TONES[(i%5+1) if j else 0],bool(j))
            box=(110,18,476,184) if not j else (4,18,370,184)
            panel(out,x,y,w,h,f'{label}    {weapon}',im.crop(box),bool(j))
    out.save(OUT/'contacts.png')
    w,h=268,184
    out=Image.new('RGB',(w*5,h*6),INK)
    for i,n in enumerate([4,14,21,29,44,60]):
        r=ROWS[n];x,y=r['gripMain'];x+=112
        for j,k in enumerate(WEAPONS):
            im=render(n,['base','sleeve'][i%2],k,TONES[i],effects=False)
            tile=im.crop((x-33,y-20,x+33,y+20)).resize((264,160),0)
            panel(out,j*w,i*h,w,h,r['id']+'   '+k,tile,i%2==1)
    out.save(OUT/'grips.png')
    w,h=212,160
    out=Image.new('RGB',(w*8,h*11),INK)
    for i,r in enumerate(ROWS):
        k=WEAPONS[i%4]
        im=render(i,['base','sleeve'][i%2],k,effects=False)
        box=(146,40,354,183)
        assert im.getbbox()[0]>=box[0] and im.getbbox()[2]<=box[2],i
        panel(out,i%8*w,i//8*h,w,h,r['id']+'   '+k,im.crop(box),i//8%2==1)
    out.save(OUT/'poses.png')


if __name__=='__main__': sheets()
