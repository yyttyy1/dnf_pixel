"""Render actual headless UI calls at their logical sizes. No Unity textures or game assets."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def render():
    pages = [json.loads(row) for row in (HERE/'panels.jsonl').read_text('utf8').splitlines()]
    view = Image.new('RGB',(1228,24 + 3*504),'#11121f')
    draw = ImageDraw.Draw(view)
    fonts = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s) for s in (20,22,23,31)}
    for index, rows in enumerate((pages[2],pages[0],pages[1])):
        top=24+index*504
        draw.rectangle((24,top,1203,top+479),fill='#1d1c2b')
        draw.rectangle((24,top,1203,top+1),fill='#ffd67e')
        for r in rows:
            x,y,w,h=r['x']-24,r['y']-120+top,r['w'],r['h']
            rect=(x,y,x+w-1,y+h-1)
            if not r['size']:
                draw.rectangle(rect,fill='#ffd67e')
                continue
            color={20:'#82f2ca',31:'#ffd67e'}.get(r['size'],'#fff5d8')
            if r['button']:
                draw.rectangle(rect,fill='#754d2d' if r['selected'] else '#39384f',
                               outline='#ffd67e' if r['selected'] else '#706d89',width=2)
            font=fonts[r['size']]
            label=r['label']
            if font.getlength(label)>w-4:
                raise ValueError(f'Font overrun: {label} {font.getlength(label)}/{w}')
            draw.text((x+w//2 if r['button'] else x+2,y+h//2-1),label,fill=color,font=font,
                      anchor='mm' if r['button'] else 'lm')
    view.save(HERE/'preview.png')


if __name__=='__main__':
    render()
