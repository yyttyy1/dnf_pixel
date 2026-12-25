"""Build same-pose comparisons using the export files. No interface artwork baked in."""
from PIL import ImageFont, ImageOps
from build import *

NEAR=Image.Resampling.NEAREST
LABELS=['原待机','红结 · 双刃直锋','叶翼 · 反曲弧刃','蓝穗 · 月镡太刀','赤晶 · 破门厚刃']
CREAM='#fff3e1'; BLUE='#b9c8e3'; GOLD='#ffda75'; TEAL='#71dad0'
INK='#171c30'; NAVY='#252d48'; RULE='#405070'; BACK='#747e97'

def text(im,x,y,s,size=18,color=CREAM,bold=False,anchor='lm',mono=False):
    f = 'consola.ttf' if mono else 'msyhbd.ttc' if bold else 'msyh.ttc'
    font=ImageFont.truetype('C:/Windows/Fonts/'+f,size)
    ImageDraw.Draw(im).text((x,y),s,font=font,fill=color,anchor=anchor)

def blank(w,h,fill=INK):return Image.new('RGBA',(w,h),fill)
def slot(k,old=False):
    img=blank(32,32,PALETTE['well'])
    img.alpha_composite(Image.open(OLD/'png'/f"frame_{ROWS[k]['Rarity']}.png"))
    img.alpha_composite(Image.open((OLD if old else OUT)/'png'/f'{k}.png'),(4,4))
    return img

def zoom(im,n):return im.resize((im.width*n,im.height*n),NEAR)
def stage(im):
    s=blank(80,124,BACK)
    d=ImageDraw.Draw(s)
    d.rectangle((0,108,80,124),fill='#69738c')
    d.line((0,108,80,108),fill='#8992a6')
    d.ellipse((17,109,62,115),fill='#535c78')
    s.alpha_composite(im.crop((88,68,168,192)))
    return s

def tiny(im):
    # Town point sampling at the original bottom center, with no moving pivot.
    return im.transform((112,84),Image.Transform.AFFINE,
        (1/.44,0,128-56/.44,0,1/.44,192-84/.44),resample=NEAR)

def overview():
    page=blank(1280,736)
    d=ImageDraw.Draw(page)
    text(page,28,39,'剑士手持对照',30,bold=True)
    text(page,256,42,'同一待机姿势   /   仅更换武器',19,BLUE)
    text(page,1252,42,'I1   /   02      待复选',17,GOLD,anchor='rm')
    for i,k in enumerate([None,*ART]):
        x=20+250*i
        actor=Image.open(OUT/f'held/{k}.png') if k else cell('base.png')
        page.paste(NAVY,(x,82,x+240,684))
        if k:
            page.alpha_composite(zoom(slot(k),2),(x+13,96))
            text(page,x+91,111,ROWS[k]['Name'],22,bold=True)
            text(page,x+91,141,LABELS[i],16,TEAL)
        else:
            text(page,x+17,111,'原待机',22,bold=True)
            text(page,x+17,141,'长度与站姿参照',16,BLUE)
        page.alpha_composite(zoom(stage(actor),3),(x,173))
        d.line((x,545,x+239,545),fill=RULE,width=1)
        page.alpha_composite(actor.crop((88,68,168,192)),(x+32,565))
        page.alpha_composite(tiny(actor),(x+113,569))
        text(page,x+169,556,'城镇 0.44×',14,BLUE,anchor='mm')
        text(page,x+72,556,'战斗 1×',14,BLUE,anchor='mm')
    text(page,28,707,'上排 3× 放大，图标为背包显示尺寸。下排为原比例静帧。',17,BLUE)
    text(page,1252,707,'单姿预览   /   未接入游戏',16,BLUE,anchor='rm')
    page.convert('RGB').save(OUT/'checks/overview.png')

def compare():
    page=blank(1060,856)
    text(page,28,38,'武器图标改稿',29,bold=True)
    text(page,251,41,'原品质框   /   24 × 24 透明图标',18,BLUE)
    text(page,1032,40,'I1   /   02      待复选',17,GOLD,anchor='rm')
    for x,title in [(311,'原稿 1×'),(400,'新稿 1×'),(530,'原稿 5×'),(722,'新稿 5×'),(929,'新稿 5× 灰度')]:
        text(page,x,92,title,18,TEAL if '新' in title else BLUE,anchor='mm')
    for i,k in enumerate(ART):
        y=117+182*i
        page.paste(NAVY,(20,y,1040,y+175))
        text(page,42,y+51,ROWS[k]['Name'],23,bold=True)
        text(page,42,y+89,k,17,BLUE,mono=True)
        text(page,42,y+125,LABELS[i+1],17,TEAL)
        old,new=slot(k,True),slot(k)
        gray=ImageOps.grayscale(new).convert('RGBA')
        for x,img,n in [(311,old,1),(400,new,1),(530,old,5),(722,new,5),(929,gray,5)]:
            page.alpha_composite(zoom(img,n),(x-n*16,y+87-n*16))
    page.convert('RGB').save(OUT/'checks/compare.png')

if __name__=='__main__':
    overview()
    compare()
