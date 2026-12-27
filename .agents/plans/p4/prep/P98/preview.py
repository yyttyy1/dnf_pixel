"""Rasterize recorded M4Game calls with P97's original transparent atlas frames."""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import json

HERE = Path(__file__).resolve().parent
ART = HERE.parent/'P97/art'


def render(folder):
    rows=[json.loads(line) for line in (folder/'panels.jsonl').read_text('utf8').splitlines()]
    fonts = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s) for s in (17,20,22,23,31)}
    pages = {name: Image.open(ART/f'{name}.png').convert('RGBA') for name in ('hart','chorus')}
    for im in pages.values():
        if im.size!=(512,192): raise ValueError('unexpected P97 sheet size')
    rendered={}
    for row in rows:
        left,top,w,h=(22,595,1236,118) if row['battle'] else (48,120,1180,480)
        panel=Image.new('RGB',(w,h),'#1d1c2b')
        draw=ImageDraw.Draw(panel)
        draw.rectangle((0,0,w-1,1),fill='#ffd67e')
        for item in row['draw']:
            x,y=item['x']-left,item['y']-top
            width,height=item['w'],item['h']
            label=item['label']
            rect=(x,y,x+width-1,y+height-1)
            if label.startswith('#'):
                pet=int(label[1:]); col,idx=(0,0) if pet<0 else (3,pet)
                sprite=pages['hart' if pet<0 else 'chorus'].crop((col*64,idx*64,col*64+64,idx*64+64))
                if not sprite.getbbox(): raise ValueError('empty P97 glyph')
                panel.paste(sprite,(x,y),sprite)
            elif not item['size']:
                draw.rectangle(rect,fill='#ffd67e')
            else:
                button=item['button']; font=fonts[item['size']]
                if button:
                    draw.rectangle(rect,fill='#754d2d' if item['selected'] else '#39384f',
                                   outline='#ffd67e' if item['selected'] else '#706d89',width=2)
                if font.getlength(label)>width-(18 if button else 8):
                    raise ValueError(f'{row["id"]}: {label} {font.getlength(label)} / {width}')
                color={20:'#82f2ca',31:'#ffd67e'}.get(item['size'],'#fff5d8')
                draw.text((x+width//2 if button else x+3,y+height//2-1),label,fill=color,font=font,
                          anchor='mm' if button else 'lm')
        rendered[row['id']]=panel
    sections=[('selected','01    道场  /  契灵合奏与三宠变招'),('second','02    章节  /  换位后再次按 K'),
              ('pet1','03    章节  /  改键后的移灯窗口'),('gap','04    章节  /  留隙锁定')]
    view=Image.new('RGB',(1280,30+sum(rendered[n].height+59 for n,_ in sections)),'#10121e')
    draw=ImageDraw.Draw(view)
    top=10
    for name,title in sections:
        pic=rendered[name]; x=(view.width-pic.width)//2
        draw.text((x,top+15),title,fill='#ffd67e',font=fonts[20])
        draw.text((1280-x,top+17),'界面离线复绘    /    1280 × 720',fill='#aaaac4',font=fonts[17],anchor='ra')
        view.paste(pic,(x,top+52))
        top+=pic.height+59
    view.save(folder/'preview.png')
    print(len(rows),'panels: all text and button widths fit, 4 portraits sampled')


if __name__=='__main__': render(HERE)
