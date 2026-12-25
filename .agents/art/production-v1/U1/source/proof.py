"""Off-line UI proofs; type is composited here only. All units are logical."""
import csv
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from kit import BASE, ROOT, SPEC, P, NEAR, nine

CHECK = BASE/'checks'
MAP = ROOT/'.agents/art/maps/dusk-town-rework-v1/production-a/assembly/variants/initial.png'
FONTS = 'C:/Windows/Fonts/'


def data(name):
    with (ROOT/'Config'/f'{name}.csv').open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


@lru_cache(None)
def font(px,bold=False,face=0):
    return ImageFont.truetype(FONTS+('msyhbd.ttc' if bold else 'msyh.ttc'),px,index=face)


class Frame:
    def __init__(self,w,h,world=True):
        self.s=min(w/1280,h/720)
        self.screen=Image.new('RGBA',(w,h),P['ink'])
        self.view=Image.new('RGBA',self.u(1280,720),P['well'])
        self.origin=((w-self.view.width)//2,(h-self.view.height)//2)
        self.regions=[]
        if world:
            shot=Image.open(MAP).convert('RGBA').resize(self.view.size,NEAR)
            self.view=Image.alpha_composite(shot,Image.new('RGBA',shot.size,(15,21,48,142)))
        self.draw=ImageDraw.Draw(self.view)

    def u(self,*args): return tuple(round(v*self.s) for v in args)

    def mat(self,x,y,w,h,c):
        l,t,r,b=self.u(x,y,x+w,y+h)
        self.draw.rectangle((l,t,r-1,b-1),fill=P[c])

    def put(self,name,x,y,w=None,h=None):
        if w is None:
            img=Image.open(BASE/'png'/f'{name}.png').convert('RGBA')
            w,h=img.width*2,img.height*2
            img=img.resize(self.u(w,h),NEAR)
        else:
            img=nine(name,self.u(w,h),2*self.s)
        assert 0<=x<=x+w<=1280 and 0<=y<=y+h<=720
        self.view.alpha_composite(img,self.u(x,y))

    def rule(self,x,y,w):
        self.mat(x,y,w,2,'ink')
        self.mat(x,y+2,w,2,'raised')
        for cx in (x,x+w-4):
            self.mat(cx-2,y,8,4,'bronze')
            self.mat(cx,y-2,4,8,'copper')

    def text(self,text,x,y,w,h,role='body',color='text',align='left',bold=None):
        if bold is None: bold=role in ('title','heading')
        face=font(round(SPEC['text'][role][0]*self.s),bold)
        l,t,r,b=self.u(x,y,x+w,y+h)
        a,d,e,f=face.getbbox(text)
        wi,he=e-a,f-d
        assert wi<=r-l and he<=b-t, (text,(wi,he),(r-l,b-t))
        dx={'left':l,'right':r-wi,'center':(l+r-wi)//2}[align]
        # One optical baseline for CJK and Latin per size; record actual ink.
        _,yt,_,yb=face.getbbox('暮铃')
        dy=max(t-d,min(b-f,round((t+b-yt-yb)/2)))
        rect=(dx,dy+d,dx+wi,dy+f)
        assert 0<=rect[0] and 0<=rect[1] and rect[2]<=self.view.width and rect[3]<=self.view.height
        for other in self.regions:
            L,T,R,B=other['ink']
            assert L>=rect[2] or T>=rect[3] or R<=rect[0] or B<=rect[1],(text,other)
        self.regions.append({'text':text,'box':[l,t,r,b],'ink':rect})
        self.draw.text((dx-a,dy),text,font=face,fill=P[color])

    def button(self,text,x,y,w,state='normal'):
        self.put('button-'+state,x,y,w,44)
        if state=='focus': self.put('focus',x-4,y-4,w+8,52)
        if state=='disabled':
            self.put('lock',x+14,y+10)
            x,w=x+26,w-26
        self.text(text,x+20,y+2*(state=='pressed'),w-40,44,'button',
                  'disabled' if state=='disabled' else 'text','center')

    def key(self,key,x,y,w):
        self.put('keycap',x,y,w,32)
        self.text(key,x+10,y-2,w-20,32,'small','ink','center',True)

    def save(self,name):
        self.screen.alpha_composite(self.view,self.origin)
        file=f'{name}-{self.screen.width}x{self.screen.height}.png'
        self.screen.convert('RGB').save(CHECK/file)
        return {'file':file,'origin':self.origin,'view':self.view.size,'layout':self.regions}


def repair(w,h):
    row=next(i for i in data('WorldInteractable') if i['Id']=='bridge')
    item=next(i for i in data('Item') if i['Id']==row['RequirementValue'])
    f=Frame(w,h)
    f.put('panel',268,166,744,388)
    f.put('bell-clasp',308,200)
    f.text('修复'+row['Name'],374,198,330,50,'title','brass')
    f.text('暮铃镇   /   地标修复',700,208,268,36,'small','muted','right')
    f.rule(312,266,656)
    f.text(row['Description'],312,288,656,34)
    f.put('well',308,340,664,64)
    f.text('消耗',328,356,52,32,'body','muted')
    f.text(item['Name']+'  ×  '+row['RequirementAmount'],400,356,320,32,'heading')
    f.text('持有  1',760,356,184,32,'body','aqua','right')
    f.text(row['ConfirmText'],312,416,656,30,'body','danger')
    f.button('取消，不扣材料',490,472,222)
    f.button('确认修复并交付',734,472,234,'focus')
    f.put('cursor',928,494)
    return f.save('repair')


def states(w,h):
    f=Frame(w,h,False)
    f.put('panel',36,28,1208,664)
    f.put('bell-clasp',80,66)
    f.text('铃庭铜扣',144,64,280,48,'title','brass')
    f.text('界面规范   /   U1.1',720,70,472,36,'body','muted','right')
    f.rule(84,128,1112)
    f.text('操作状态',84,156,360,32,'heading')
    f.text('按键与提示',480,156,380,32,'heading')
    f.text('装备与材料',874,156,304,32,'heading')
    examples=[('normal','常态','装备'),('hover','悬停','卸下'),('focus','焦点','按键设置'),
              ('pressed','按下','快速保存'),('disabled','禁用','材料不足'),('danger','危险','覆盖')]
    for i,(st,name,string) in enumerate(examples):
        y=210+i*60
        f.text(name,84,y,64,44,'body','muted')
        f.button(string,160,y,244,st)
        if st=='hover':f.put('cursor',366,y+18)
    for i,(action,key) in enumerate([('向上移动','↑'),('拾取 / 交互','右Shift'),('重练当前房','左Ctrl'),('音效开关','未绑定')]):
        y=214+i*50
        f.text(action,480,y,162,32)
        f.key(key,672,y,128)
    f.put('caret',728,400)
    f.put('tooltip',474,418,330,134)
    f.text('新键已被占用',496,438,280,34,'heading','brass')
    f.text('交换可保留两个动作的键位。',496,480,280,24,'small')
    f.text('覆盖后，原动作将变为未绑定。',496,508,280,24,'small','danger')
    f.put('well',866,206,336,346)
    f.text('背包',886,222,110,30,'body','muted')
    f.text('20 / 20',1020,222,126,30,'body','aqua','right')
    f.rule(886,260,258)
    for i,(k,v,c) in enumerate([('巡林人短刃','+3','common'),('逐风战靴','稀有','rare'),('断门锋','史诗','epic')]):
        y=278+46*i
        if i==0: f.put('selected',886,y+8)
        f.text(k,910,y,122,32,'body',c)
        f.text(v,1032,y,114,32,'body',c,'right')
    f.rule(886,420,258)
    f.text('暮铃铜丝绳',886,436,220,32)
    f.text('× 2147483647',886,484,258,32,'heading','brass','right')
    f.put('scroll-track',1168,222,16,310)
    f.put('scroll-thumb',1168,224,16,106)
    f.rule(84,584,1112)
    f.text('山道·巡山偶与试炼',84,610,316,38,'heading','aqua')
    f.put('well',414,606,508,46)
    f.text(' [右Shift] 查看本局已封锁的另一处修复选择',430,614,476,30,'body','text','center')
    f.text('Lv.10    HP  0 / 240',940,610,252,38,'body','danger','right')
    return f.save('states')


if __name__=='__main__':
    CHECK.mkdir(exist_ok=True)
    for dims in ((1280,720),(1920,1200),(1024,768)):
        repair(*dims)
        states(*dims)
