"""Offline U5 composition. The glyph layer is rendered only for inspection."""
from PIL import Image, ImageDraw
from art import PNG, NEAR, MARKS, cap, ROOT
from proof import Frame, MAP
from catalog import (FLOW, DEFAULT, LONG, TABLE, TARGET, OWNER, LABEL, new_key,
                     target, owner, literal)

BATTLE = ROOT/'Assets/Art/World/DuskTown/battle_mountain.png'
GROUP = {'移动':'move', '战斗':'combat','通用':'interact','系统':'system'}


class Page(Frame):
    def __init__(self,w,h,background=MAP):
        super().__init__(w,h,False)
        self.scene = Image.open(background).convert('RGBA').resize(self.view.size,NEAR)
        self.scene.alpha_composite(Image.new('RGBA', self.view.size, (15,21,49,165)))
        self.start()

    def start(self):
        self.view = Image.new('RGBA',self.scene.size)
        self.letters = Image.new('RGBA',self.scene.size)
        self.draw = ImageDraw.Draw(self.view)
        self.regions, self.controls, self.parts = [],[],[]

    def text(self,text,x,y,w,h,role='body',color='text',align='left',bold=None):
        self.draw = ImageDraw.Draw(self.letters)
        super().text(text,x,y,w,h,role,color,align,bold)
        self.regions[-1].update(role=role,color=color,align=align,
                                bold=role in ('title','heading') if bold is None else bold)
        self.draw = ImageDraw.Draw(self.view)

    def put(self,name,x,y,w=None,h=None):
        self.parts.append((name,x,y,w,h))
        if name in MARKS:
            im = Image.open(PNG/f'{name}.png')
            dest = self.u(im.width*2,im.height*2)
            self.view.alpha_composite(im.resize(dest,NEAR),self.u(x,y))
        else:
            super().put(name,x,y,w,h)

    def plate(self,label,x,y,w=128,skin='normal'):
        self.parts.append(('cap-'+skin,x,y,w,32))
        self.view.alpha_composite(cap(skin,self.u(w,32),2*self.s),self.u(x,y))
        tone = {'listening':'aqua','empty':'danger'}.get(skin,'ink')
        self.text(label,x+10,y-(2 if skin in ('normal','occupied') else 0),w-20,32,'small',tone,'center',True)

    def hit(self,i,x,y,w,focus=False):
        self.controls.append(dict(id=i, rect=[x,y,x+w,y+44],focus=focus))
        if focus:
            self.put('focus',x-4,y-4,w+8,52)

    def action(self,i,label,x,y,w,focus=False,skin='normal'):
        self.button(label,x,y,w,'focus' if focus and skin=='normal' else skin)
        self.controls.append(dict(id=i,rect=[x,y,x+w,y+44],focus=focus))
        if focus and skin!='normal':
            self.put('focus',x-4,y-4,w+8,52)

    def composite(self):
        return Image.alpha_composite(Image.alpha_composite(self.scene,self.view),self.letters)

    def shade(self):
        self.scene=self.composite()
        self.scene.alpha_composite(Image.new('RGBA',self.scene.size,(15,21,45,204)))
        self.start()


def settings(p,state,dormant=False):
    bindings,focus,mark,notes = FLOW[state]
    if dormant:
        focus,mark,notes = None,None,[]
    p.put('panel',120,44,1040,632)
    p.put('keyboard',152,76)
    p.text(literal('按键设置 ·'),216,70,420,44,'title','brass')
    p.put('lock',818,84)
    p.text('F/G/H 与 1–6 为后续槽位保留。',852,80,276,32,'body','muted','right')
    hint='点击动作后按新键。录入时按 Esc 只取消本次录入。'
    if mark=='record':
        hint='点击动作后按新键。Esc 只取消本次录入，不会退出设置。'
    p.text(hint,216,112,860,24,'small','muted')
    for ix,(aid,row) in enumerate(TABLE.items()):
        x = 152+500*(ix//7)
        y = 150+54*(ix%7)
        armed = mark=='record' and aid==focus
        p.put('button-focus' if focus==aid else 'button-normal',x,y,476,44)
        p.hit(row['id'],x,y,476,focus==aid)
        p.put(GROUP[row['group']],x+16,y+6)
        p.text(row['group'],x+56,y,48,44,'small','muted')
        p.mat(x+106,y+10,2,24,'raised')
        p.text(row['label'],x+130,y,178,44,'button','focus' if focus==aid else 'text',bold=focus==aid)
        key = bindings[aid]
        if armed:
            p.plate('请按新键',x+332,y+6,128,'listening')
        else:
            p.plate(LABEL[key],x+332,y+6,128,'empty' if key=='None' else 'normal')
        if focus==aid:
            p.put('selected',x+304,y+14)
    p.put('well',152,530,976,60)
    if mark=='alert':
        p.mat(158,536,964,48,'alertBase')
    if mark:
        px,py = {'lock':(172,548),'keyboard':(164,536)}.get(mark,(168,544))
        p.put(mark,px,py)
    color = {'alert':'danger','saved':'success','record':'aqua','lock':'danger'}.get(mark,'muted')
    if len(notes)==2:
        p.text(notes[0],216,536,890,24,'small')
        p.text(notes[1],216,560,890,24,'small',color)
    elif notes:
        p.text(notes[0],216,540,890,40,'heading' if mark=='record' else 'body',color)
    p.action('restore','恢复 DNF 默认',152,604,204,focus=='restore')
    if not dormant:
        p.plate('Esc',716,610,60)
        p.text('取消本次录入' if mark=='record' else '关闭设置',788,604,140,44,'small','muted')
    p.action('close','关闭设置',948,604,180)


def conflict(p):
    settings(p,'rebound',True)
    p.shade()
    p.put('panel',300,184,680,352)
    p.put('alert',336,220)
    p.text('新键已被占用',384,214,330,44,'title','brass')
    p.plate('Esc',804,220,60)
    p.text('取消',876,220,60,32,'small','muted')
    p.put('well',332,268,616,58)
    p.text(target,348,280,114,32)
    p.plate(LABEL[LONG[TARGET]],464,280,128)
    p.put('swap',624,280)
    p.text(owner,682,280,114,32)
    p.plate(new_key,804,280,128,'occupied')
    p.text(f'「{new_key}」当前属于「{owner}」。',332,332,616,30)
    p.text('请明确选择交换、覆盖或取消，不会静默生成同键双绑定。',332,362,616,28,'small','muted')
    p.action('swap','交换',332,402,180)
    p.action('overwrite','覆盖',550,402,180,skin='danger')
    p.action('cancel','取消',768,402,180,True)
    p.text(f'交换：把「{target}」原来的键交给「{owner}」。',332,456,616,24,'small','muted')
    p.text(f'覆盖：把「{owner}」清为未绑定。',332,480,616,24,'small','danger')


def pause(p,scene,bindings):
    # Cover four menus without adding a non-existent resume button.
    k = LABEL[bindings['Pause']]
    retry = LABEL[bindings['Retry']]
    if scene=='m3':
        p.action('settings','按键设置',858,28,128,True)
        p.action('town','保存并返回暮铃镇',1000,28,254)
    p.put('panel',356,202,568,316)
    p.put('pause',538,246)
    p.text('修习暂停' if scene=='training' else '战斗暂停',580,240,200,44,'title','brass')
    p.rule(400,304,480)
    if scene=='training':
        p.plate(k,430,348)
        p.text('继续',574,348,54,32)
        p.plate(retry,662,348)
        p.text('重练',806,348,54,32)
    elif scene=='combat':
        p.text('按',444,334,28,32)
        p.plate(k,478,334)
        p.text('继续，或点击「按键设置」',622,334,252,32)
        p.text('当前房间不会推进',416,380,448,28,'small','muted','center')
    elif scene=='m2':
        p.text('继续当前房间；按',460,330,156,32)
        p.plate(k,624,330)
        p.text('恢复',768,330,60,32)
    elif scene=='m3':
        p.text('按',482,344,26,32)
        p.plate(k,514,344)
        p.text('继续当前房间',658,344,160,32)
    if scene in ('m2','m3'):
        y = 380 if scene=='m2' else 416
        p.put('button-normal',388,y,288,44)
        p.hit('retry',388,y,288)
        p.text('只重练当前房',408,y,116,44,'button')
        p.plate(retry,532,y+6)
        p.action('leave','保存并返回城镇',692,y,200)
    if scene!='m3':
        p.action('settings','按键设置',540,440,200,True)


def deletion(p,armed):
    # A local crop of the M2 town save controls, not a release menu.
    p.put('panel',410,232,460,256)
    p.put('alert',442,266)
    p.text(LABEL[DEFAULT['Retry']]+' 只重练战斗房；删档只在城镇单独确认',486,266,352,32,'small','muted')
    p.put('button-normal',442,334,180,44)
    p.hit('save',442,334,180)
    p.plate(LABEL[DEFAULT['QuickSave']],456,340,54)
    p.text('保存进度',526,334,80,44,'button')
    p.action('save-quit','保存并退出',632,334,206)
    label = '再次点击：删除旧档并新建' if armed else '删档（需再次确认）'
    p.action('delete',label,442,404,396,True,skin='danger')


def states(p):
    # A visual control proof only. No fake slots or menus are added to the application.
    p.put('panel',166,116,948,488)
    p.put('keyboard',212,160)
    p.text('键帽与按钮',280,164,416,44,'title','brass')
    p.text('状态对照    /    U5.1',736,164,328,44,'body','muted','right')
    p.rule(214,232,850)
    for i,(name,key,skin) in enumerate([('默认','X','normal'),('长键名','右Shift','normal'),
             ('正在录入','请按新键','listening'),('已被占用','左Shift','occupied'),('覆盖后','未绑定','empty')]):
        y=264+60*i
        p.text(name,216,y,160,44)
        p.plate(key,380,y+6,128,skin)
    for i,(name,skin) in enumerate([('悬停','hover'),('焦点','focus'),('按下','pressed'),('禁用','disabled'),('危险','danger')]):
        y=264+60*i
        p.text(name,680,y,104,44)
        p.button('覆盖' if skin=='danger' else '按键设置',816,y,244,skin)
    p.put('cursor',1024,286)


PAGES = [*FLOW,'conflict','pause-m3-default','pause-m3-rebound','pause-m2','pause-combat','pause-training',
         'confirm-first','confirm-armed','controls']

def render(name,w,h):
    p=Page(w,h,BATTLE if name.startswith('pause-') else MAP)
    if name in FLOW:
        settings(p,name)
    elif name=='conflict':
        conflict(p)
    elif name.startswith('pause-'):
        pause(p,name.split('-')[1],DEFAULT if name.endswith('default') else LONG)
    elif name.startswith('confirm-'):
        deletion(p,name=='confirm-armed')
    elif name=='controls':
        states(p)
    else:
        raise ValueError(name)
    return p
