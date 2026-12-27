"""Review boards only. Game inputs are PNGs in parts/, never these composites."""
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageOps
from verify import read,OUT,assets,compose

data=read(OUT/'index.json')
frames={v['id']:v for v in data['frames']}
labels={v['id']:v['name'] for v in data['weapons']}
BG='#141c2c';PAPER='#485973';LIGHT='#536381';TITLE='#fff3e1';GREY='#bac9df';AQUA='#8be6d9';GOLD='#ffda75'
@lru_cache(None)
def font(n,bold=False):
    return ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',n)
@lru_cache(None)
def layers(code):return assets(frames[code])
def render(code,weapon,sleeve='sleeve'):
    body,ss,ws,hand=layers(code)
    return compose(body,ss[sleeve],ws[weapon],hand,frames[code]['weaponBehind'])

class Board:
    def __init__(self,w,h,title,subtitle,issue):
        self.im=Image.new('RGB',(w,h),BG);self.d=ImageDraw.Draw(self.im)
        self.text((38,45),title,TITLE,34,True)
        self.text((40,88),subtitle,GREY,19)
        self.text((w-40,46),issue,AQUA,20,True,'rm')
    def text(self,at,txt,color=TITLE,n=20,bold=False,anchor='lm'):
        self.d.text(at,txt,fill=color,font=font(n,bold),anchor=anchor)
    def tile(self,im,cx,top,crop,scale,w,bg=PAPER,ground=False):
        a,b,c,d=crop;h=(d-b)*scale
        self.d.rectangle((cx-w//2,top,cx+w//2-1,top+h-1),fill=bg)
        if ground:
            y=top+(180-b)*scale
            self.d.line((cx-w//2,y,cx+w//2-1,y),fill='#7488a0',width=1)
        z=im.crop(crop).resize(((c-a)*scale,h),Image.Resampling.NEAREST)
        assert z.width<=w
        self.im.paste(z,(cx-z.width//2,top),z)
    def save(self,name):self.im.save(OUT/name)

def overview():
    p=Board(1760,1230,'同一帧，换一把剑','上排  斜侧待机 · 原装短衫  3×       下排  双手横斩 · 镶金宽袖  2×       横线为统一脚底基准。','剑士  /  01     武器')
    ids=['none','worn_sword','watchman_blade','tempered_blade','gatebreaker_edge']
    for i,(k,label) in enumerate(zip(ids,['移除武器','铜十字  ·  红结','叶翼  ·  反弧刃','蓝穗  ·  月镡','金环  ·  厚脊斜锋'])):
        cx=200+340*i
        p.text((cx,145),labels[k],GOLD if i else GREY,24,True,'mm')
        p.text((cx,180),label,GREY,17,False,'mm')
        p.tile(render('i00',k,'base'),cx,207,(86,63,170,191),3,332,PAPER,True)
        p.tile(render('x249',k),cx,600,(82,42,244,189),2,332,LIGHT,True)
    p.text((36,939),'横斩的七个瞬间',TITLE,24,True)
    p.text((269,941),'持暮铁长剑   /   1×     ·     从身后起手，双手平挥，收至右腰。',GREY,18)
    for i,t in enumerate([0,160,210,249,315,362,520]):
        cx=148+i*244
        p.tile(render(f'x{t:03}','tempered_blade'),cx,978,(20,36,246,188),1,234,PAPER if t!=249 else '#596372',True)
        p.text((cx,1170),f'{t} ms'+('   命中' if t==249 else ''),GOLD if t==249 else GREY,17,t==249,'mm')
    p.save('compare.png')

def detail():
    p=Board(1580,1112,'同一把剑，换一只袖','横斩命中 249 ms    /    断门锋    /    4×     ·     手指、握点、脚位置不随衣袖变化。','剑士  /  02     衣袖与握持')
    sword='gatebreaker_edge';code='x249'
    for i,(sk,name) in enumerate([('base','原装短衫'),('sleeve','镶金宽袖')]):
        x=409+i*762
        p.tile(render(code,sword,sk),x,125,(71,42,251,190),4,752,PAPER,True)
        p.text((x-344,166),name,TITLE,23,True)
    p.text((34,754),'拆开看双手握柄',TITLE,24,True)
    p.text((262,756),'相同位置  6×      ·      宽袖后片垫底，剑柄穿过双握，前片与指节压回。',GREY,18)
    body,ss,ws,h=layers(code)
    for i,(im,name) in enumerate([(render(code,'none'),'空手'),(ws[sword],'独立的护手与剑柄'),(h,'压住剑柄的手指'),(render(code,sword),'叠放结果')]):
        x=218+381*i
        p.tile(im,x,800,(118,112,178,149),6,372,LIGHT)
        p.text((x,1060),name,AQUA if i==3 else GREY,19,True,'mm')
    p.save('sleeves.png')

if __name__=='__main__':
    overview();detail()
