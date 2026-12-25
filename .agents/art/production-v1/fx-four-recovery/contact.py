from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
root=Path(__file__).resolve().parent
packs=['F5-whirlwind','F6-parry','F7-skyfall','F8-edge-storm']
def font(n,b=False):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n)
def contact():
    out=Image.new('RGB',(1728,1340),'#0a1222');d=ImageDraw.Draw(out)
    d.text((28,13),'冷银剑光   /   四招关键帧',font=font(30,True),fill='#e3f6ff')
    d.text((1696,28),'M4    /    32 PPU    •    2×    /    橙标为脚底原点，标注为有效时间',font=font(17),anchor='ra',fill='#a0c4dc')
    y=78
    for r,pack in enumerate(packs):
        path=root.parent/pack
        a=json.loads((path/'atlas.json').read_text(encoding='utf8'))
        back,front,hit=[Image.open(path/i).convert('RGBA') for i in a['layers'].values()]
        base=Image.alpha_composite(back,front);base.save(path/'atlas.png')
        atlas=Image.alpha_composite(base,hit)
        d.text((28,y+25),pack[:2],font=font(19,True),fill='#58bfed')
        d.text((28,y+60),a['name'],font=font(30,True),fill='#ebf9ff')
        d.text((28,y+125),f"{a['activeMs']} ms",font=font(18),fill='#9ec9da')
        d.text((28,y+155),f"停 {a['allHitMs']-a['activeMs']} ms",font=font(15),fill='#9ec9da')
        for col,ms in enumerate([[210,290,390],[40,100,140],[400,440,545],[260,420,580]][r]):
            f=next(f for f in a['frames'] if f['activeMs']==ms);p=f['frame'];x=144+col*522
            height=190 if r==2 else 111
            scene=Image.new('RGB',(256,height),'#12213a'); dd=ImageDraw.Draw(scene)
            cx=[128,78,30,18][r];by=height-18
            dd.line((0,by,255,by),'#334964')
            for i in range(32,255-cx,32):dd.line((cx+i,by,cx+i,by+2),'#47607b')
            dd.line((cx-2,by,cx+2,by),'#deb277');dd.line((cx,by-2,cx,by+2),'#deb277')
            image=atlas.crop((p['x'],p['y'],p['x']+p['w'],p['y']+p['h']))
            scene.paste(image,(cx-a['pivot'][0],by-a['pivot'][1]),image)
            out.paste(scene.resize((512,2*height),Image.Resampling.NEAREST),(x,y))
            d.text((x+4,y+2*height+5),f"{ms:03} ms",font=font(16,True),fill='#eaf7ff' if f['event'] else '#91aeca')
            if f['event']:
                event=a['events'][f['event']-1]
                d.text((x+508,y+2*height+5),'第 %d 击    /    X %+d px    /    顿帧 %d ms'%(f['event'],event['offset'][0],event['hitstopMs']),font=font(16),anchor='ra',fill='#72ddf9')
        y+=height*2+50
    out.save(root/'overview.png')
if __name__=='__main__':contact()
