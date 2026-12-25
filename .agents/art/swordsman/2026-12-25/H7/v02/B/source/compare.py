from PIL import Image, ImageDraw, ImageFont
from draw import base, out, result


def label(img, x, y, s, size=18, color='#EBF4FF', bold=False):
    f = ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
    ImageDraw.Draw(img).text((x,y),s,font=f,fill=color,anchor='lm')


def compare(sc):
    clip = (85,39,204,189) if sc > 1 else (0,0,256,192)
    cw = (clip[2]-clip[0])*sc
    ch = (clip[3]-clip[1])*sc
    z = Image.new('RGB', (cw*2+60,ch+135),'#111C2C')
    label(z,20,30,'白发剑士   /   横斩     ·     315 ms',22,bold=True)
    label(z,z.width-95,30,f'{sc}×  对照',17,'#B1C9DA')
    for i, (name, layer) in enumerate([('A    细节眼   /   2.05 头身',Image.open(base/'pixel/315.png')),('B    短竖眼   /   1.81 头身',result)]):
        x = 20 + (cw + 20)*i
        cell = Image.new('RGB',(cw,ch+40),'#34465D')
        label(cell,14,22,name,17,'#D4F5F0',True)
        tile=layer.crop(clip).resize((cw,ch), Image.Resampling.NEAREST)
        cell.paste(tile,(0,40),tile)
        z.paste(cell,(x,60))
    label(z,20,ch+116,'同一动作、同一放大倍率，双手、剑轴和脚底位置一致。',14,'#ACBFD6')
    z.save(base/'review'/f'AB-{sc}x.png')

if __name__ == '__main__':
    for n in (1,4): compare(n)
