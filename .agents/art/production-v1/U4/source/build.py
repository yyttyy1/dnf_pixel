"""Offline composition for M3 on A. Only the four U4 output folders are written."""
import csv, json, sys, math, hashlib, re
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

OUT = Path(__file__).resolve().parents[1]
U1 = OUT.parent / 'U1'
I2 = OUT.parent / 'I2/png'
U3 = OUT.parent / 'U3/preview'
TREE = OUT.parents[1]/'maps/dusk-town-rework-v1/production-a'
ASM, TRIAL = TREE/'assembly', TREE/'unity-trial'
sys.path.insert(0,str(U1/'source'))
from kit import ROOT, SPEC, P, NEAR, nine
from audit import coverage
from copper import pieces

def rows(f, key='Id'):
    with f.open(encoding='utf-8-sig',newline='') as stream:
        return {r[key]:r for r in csv.DictReader(stream,delimiter='\t' if f.suffix=='.tsv' else ',')}

def digest(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def table(name): return rows(ROOT/'Config'/f'{name}.csv')
areas, sites, routes, items, levels, rooms = map(table,['WorldArea','WorldInteractable','WorldRoute','Item','CharacterProgression','DungeonRoom'])
walk, calls = [rows(TRIAL/f,'id') for f in ('walk.tsv','hud.tsv')]
test = json.loads((TREE/'hud-trial/results.json').read_text('utf-8'))
hero_path = ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
assert digest(hero_path)==test['sourceIdle']
hero = Image.open(hero_path).convert('RGBA').resize((112,112),NEAR)
for sub in ('png','preview','checks','layers'): (OUT/sub).mkdir(exist_ok=True)
art = pieces()
screens = {}
view = tuple(SPEC['view'])
rects = SPEC['town']
FACE = Path('C:/Windows/Fonts')

@lru_cache(None)
def face(style):
    name = 'msyhbd.ttc' if style in ('title','heading') else 'msyh.ttc'
    return ImageFont.truetype(str(FACE/name),SPEC['text'][style][0])

def measure(s,style='body'): return math.ceil(face(style).getlength(s))

@lru_cache(None)
def load(f): return Image.open(f).convert('RGBA')

def collide(a,b):
    x,y,w,h = a
    u,v,r,s = b
    return x<u+r and u<x+w and y<v+s and v<y+h

def crop(row):
    return int(row['worldX']), int(row['mapY'])

def town_at(station,state='initial'):
    x,y = crop(walk[station])
    base={'rescued':'clock','gate':'bridge','gate-clock':'clock','rescue-bridge':'bridge'}.get(state,state)
    bg = load(ASM/'variants'/f'{base}.png').copy()
    if state in ('gate','rescued','gate-clock','rescue-bridge'):
        bg.alpha_composite(load(ASM/'exports/town_lamp_gate_on.png'))
    if state in ('rescued','rescue-bridge'):
        for k in ('lamps_all_on','lamplighter_rescued'):
            bg.alpha_composite(load(ASM/'exports'/f'town_{k}.png'))
    bg=bg.resize(view,NEAR)
    bg.alpha_composite(hero,(x*2-56,y*2-112))
    return bg

class Page:
    def __init__(self,name,bg):
        self.name,self.bg = name,bg
        self.chrome,self.ink = Image.new('RGBA',view),Image.new('RGBA',view)
        self.draw = ImageDraw.Draw(self.ink)
        self.data = screens[name] = dict(runs=[],buttons=[],icons=[])

    def tile(self,k,x,y,w,h): self.chrome.alpha_composite(nine(k,(w,h)),(x,y))

    def mark(self,k,x,y,flip=False):
        im = art.get(k)
        if im is None:
            im = load((I2 if (I2/f'{k}.png').exists() else U1/'png')/f'{k}.png')
        if flip: im = ImageOps.mirror(im)
        im = im.resize((im.width*2,im.height*2),NEAR)
        self.chrome.alpha_composite(im,(x,y))
        self.data['icons'].append([k,x,y,*im.size])

    def text(self,x,y,w,s,style='body',color='text',align='l',lines=1):
        f = face(style)
        h = SPEC['text'][style][1]
        queue = ['']
        for t in re.findall(r'[A-Za-z0-9.×/]+|.',s):
            if measure(queue[-1]+t,style)>w:
                if t in '，。；、）！': queue[-1],t=queue[-1][:-1],queue[-1][-1]+t
                queue.append(t)
            else: queue[-1]+=t
        assert len(queue)<=lines,(self.name,s,queue,w)
        for ln in queue:
            width = measure(ln,style)
            left = x+int((w-width)*{'l':0,'r':1,'c':.5}[align])
            bounds = f.getbbox(ln)
            point = (left,y+(h-bounds[1]-bounds[3])//2)
            self.draw.text(point,ln,fill=P[color],font=f)
            box = [left,y,width,h]
            assert width<=w and left>=0 and y>=0 and left+width<=1280 and y+h<=720
            for row in self.data['runs']:
                assert not collide(row['box'],box),(self.name,row,ln,box)
            self.data['runs'].append(dict(text=ln,box=box,style=style,free=w-width))
            y+=h

    def key(self,x,y,s):
        width = max(128 if len(s)>4 else 36,measure(s,'small')+20)
        self.tile('keycap',x,y,width,32)
        self.text(x,y+4,width,s,'small','ink','c')
        return width

    def button(self,x,y,w,s,state='normal'):
        lock = state=='disabled'
        self.tile('button-'+state,x,y,w,44)
        if state=='focus': self.tile('focus',x-4,y-4,w+8,52)
        if lock: self.mark('lock',x+12,y+10)
        assert w>=max(96,measure(s)+40+24*lock),(w,s)
        self.text(x+24*lock,y+8+2*(state=='pressed'),w-24*lock,s,'button','disabled' if lock else 'text','c')
        self.data['buttons'].append([s,state,x,y,w,44])

    def finish(self,layer=None):
        if layer: self.chrome.save(OUT/'layers'/f'{layer}.png')
        composite=Image.alpha_composite(self.bg,self.chrome)
        composite.alpha_composite(self.ink)
        composite.convert('RGB').save(OUT/'preview'/f'{self.name}.png')
        return composite

    def bars(self,profile='new',message='',key='Z'):
        for slot in ['top','bottom']:
            x,y,w,h = rects[slot]
            self.chrome.alpha_composite(art[slot].resize((w,h),NEAR),(x,y))
        self.mark('roof',24,6)
        self.text(84,9,110,'暮铃镇','title','brass')
        self.text(200,22,84,'山城入口','small','muted')
        self.mark('knot',292,22)
        lv,stacks = {
            'new':(1,{}),'first':(2,{'iron_ore':3,'bell_cord':1}),
            'repaired':(2,{'iron_ore':3}),'clear':(3,{'iron_ore':3,'gate_shard':1}),
            'workshop':(3,{'iron_ore':3,'ash_wood':2,'bell_cord':1}),
            'storage':(3,{'iron_ore':1,'ash_wood':1,'bell_cord':1}),
            'full':(4,{'iron_ore':2,'ash_wood':1,'gate_shard':2,'bell_cord':1})}[profile]
        xp = levels[f'swordsman_lv_{lv}']['ExpToNext']
        self.text(350,18,110,f'剑士 Lv.{lv}','heading')
        self.mark('experience',468,16)
        self.text(510,20,130,'经验  '+('30' if profile=='clear' else '0')+'/'+xp,'body','aqua')
        for i,(item,n) in enumerate(stacks.items()):
            x,y = 660+168*(i%2),7+26*(i//2) if len(stacks)>2 else 20
            self.text(x,y,150,items[item]['Name']+' × '+str(n),'small','brass' if item=='bell_cord' else 'muted')
        if not stacks: self.text(660,20,150,'无材料','small','muted')
        self.button(1008,10,116,'F5  保存')
        self.button(1140,10,116,'按键设置')
        x = 24
        for cap,label in [('←↑↓→','行走与纵深换位'),(key,'靠近后交互'),('Esc','返回 / 关闭')]:
            x += self.key(x,684,cap)+10
            self.text(x,688,130,label,'small')
            x+=measure(label,'small')+28
        if message:
            y = 688 if measure(message,'small')<=1256-x else 679
            self.text(x,y,1256-x,message,'small' if y==688 else 'caption','aqua','r',2)

    def prompt(self,station,key='Z'):
        row,hud=walk[station],calls[station]
        x,y=crop(row)
        self.data.update(anchor=[x,y],near=row['near'],prompt=None)
        if row['near']=='-':
            assert not hud['text']
            return
        lifted=y>=308 and x+28.16>193 and x-28.16<447
        slot=rects['raisedPrompt' if lifted else 'prompt']
        assert slot==[int(hud[col]) for col in ('x','y','width','height')]
        assert not collide(slot,[x*2-56.32,y*2-112.64,112.64,112.64])
        label=row['prompt'].split('] ')[1]
        assert hud['text']==row['prompt']
        self.data['prompt']=slot
        left,top,w,h=slot
        self.tile('tooltip',*slot)
        self.mark('hook',left,top)
        self.mark('hook',left+w-20,top,True)
        width=measure(label)
        cap=128 if len(key)>4 else 36
        start=left+(w-width-cap-16)//2
        assert start>=left+24
        self.key(start,top+7,key)
        self.text(start+cap+16,top+9,width,label)

    def shade(self):
        y,h=(0,720) if self.name in ('return','retry') else (68,606)
        # Flatten underlying controls for the proof only; never export them on modal layers.
        self.bg=Image.alpha_composite(self.bg,self.chrome)
        self.bg.alpha_composite(self.ink)
        self.bg.alpha_composite(Image.new('RGBA',(1280,h),(15,21,47,142)),(0,y))
        self.chrome,self.ink=Image.new('RGBA',view),Image.new('RGBA',view)
        self.draw=ImageDraw.Draw(self.ink)

    def panel(self,title,h=488,w=916,close=True):
        self.shade()
        x,y=(1280-w)//2,(720-h)//2
        self.tile('panel',x,y,w,h)
        a,b,n=x+28,y+28,w-56
        self.mark('bell-clasp',a,b-2)
        self.text(a+64,b,n-192,title,'title','brass')
        if close: self.button(a+n-112,b,112,'关闭')
        ImageDraw.Draw(self.chrome).rectangle([a+30,b+56,a+n-30,b+59],fill=P['raised'])
        self.mark('knot',a,b+49)
        self.mark('knot',a+n-34,b+49,True)
        self.data['frame']=[x,y,w,h]
        return a,b+76,n,y+h-28

def facility(mode,site,profile='new',state='initial',message=''):
    pg=Page(mode,town_at(('open-' if state=='bridge' else 'broken-')+site,state))
    pg.data['station']=site
    pg.bars(profile,message)
    return pg

def interiors():
    for site in ('workshop','storage'):
        p=facility(site,site,site)
        p.shade()
        layer=load(U3/f'{site}.png')
        x,y,X,Y=layer.getbbox()
        assert layer.size==view and y>=68 and Y<=674
        p.data.update(frame=[x,y,X-x,Y-y],sharedU3=digest(U3/f'{site}.png'))
        p.ink.alpha_composite(layer)
        p.finish()

def repair(target,choice='unselected',count=1):
    r=sites[target]
    chosen=choice!='unselected'
    owned=choice==target
    can=not chosen and count>0
    phase=('done' if owned else 'locked') if chosen else ('confirm' if can else 'short')
    p=facility(f'{target}-{phase}',target,'repaired' if chosen else 'first' if count else 'new',choice if chosen else 'initial')
    a,b,n,bottom=p.panel('修复'+r['Name'],464,860)
    p.data.update(choice=choice,canConfirm=can,have=count)
    p.mark('sentry_route' if target=='bridge' else 'bell_gate',a,b)
    p.text(a+44,b,n-44,'哨塔侧路' if target=='bridge' else '钟楼旧门','heading','aqua')
    p.text(a,b+44,n,r['Description'])
    p.tile('well',a,b+92,n,68)
    p.text(a+20,b+112,86,'消耗','body','muted')
    p.text(a+112,b+110,330,items[r['RequirementValue']]['Name']+' × '+r['RequirementAmount'],'heading')
    p.text(a+n-186,b+112,166,f'持有 {count}','body','aqua' if count else 'muted','r')
    if chosen:
        p.text(a,b+184,n,r['SuccessText'] if owned else '本局关键材料已经用于另一处，无法再修这里。','body','success' if owned else 'danger')
        p.text(a,b+224,n,'已完成修复，传送点保留。' if owned else '已选择：'+sites[choice]['Name'],'small','muted')
    else:
        p.text(a,b+184,n,r['ConfirmText'],'body','danger')
        p.text(a,b+224,n,'确认后扣除材料，开放路线与传送点，并保存本次选择。' if can else '材料不足：需要暮铃铜丝绳×1','small','muted' if can else 'danger')
    p.button(a+n-460,bottom-44,220,'取消，不扣材料','focus')
    p.button(a+n-220,bottom-44,220,'确认修复并交付','danger' if can else 'disabled')
    p.finish(p.name if phase in ('confirm','locked') else None)

def gate(choice='unselected'):
    selected=choice!='unselected'
    p=facility('routes-'+choice,'gate','repaired' if selected else 'new',choice if selected else 'initial')
    a,b,n,bottom=p.panel('山门与路牌 · 当前可进入的地区',480 if selected else 336,956)
    p.text(a,b,n,'普通试炼按等级和装备开放。修通的路线可从山门直接进入。','body','muted')
    p.data['routes']=[]
    for k,r in routes.items():
        if r['RequiredChoice'] not in ('',choice): continue
        y=b+52+144*len(p.data['routes'])
        p.data['routes'].append(k)
        p.tile('well',a,y,n,128)
        p.mark(k,a+18,y+18)
        p.text(a+62,y+18,n-256,r['Name']+'  ·  '+areas[r['Area']]['Name'],'heading')
        desc=r['Description'] if k!='mountain_trial' else r['Description'].replace(' M2 ','')
        p.text(a+62,y+62,n-250,desc,'body','muted',lines=2)
        focus=bool(r['RequiredChoice']) or not selected
        if focus: p.mark('selected',a+n-182,y+56)
        p.button(a+n-150,y+42,128,'进入','focus' if focus else 'normal')
        if r['RequiredChoice']:
            p.data['teleport']='teleport.'+r['Area']
            p.text(a+n-158,y+92,144,'传送点已开放','small','aqua','c')
    p.finish(p.name)

def lodge(opened):
    msg='旅店药炉重新营业：生命与 MP 已恢复到满值；下一次战斗从安全状态开始。' if opened else ''
    p=facility('inn-open' if opened else 'inn-before','inn','new','inn' if opened else 'initial',msg)
    a,b,n,end=p.panel('旅馆与药铺 · 休整',384,796)
    desc='药炉与客房正在营业；休整会把生命与 MP 恢复到安全满值，下一次战斗从满状态开始。' if opened else '客房与药炉正在整理。提交一次休整后，营业窗灯会点亮，生命与 MP 恢复到安全满值。'
    p.text(a,b,n,desc,lines=2)
    p.tile('well',a,b+80,n,72)
    for i,(key,label) in enumerate([('hp','生命'),('mp','MP')]):
        x=a+24+360*i
        p.mark(key,x,b+100)
        p.text(x+48,b+100,104,label,'heading')
        p.text(x+146,b+102,160,'已恢复' if opened else '休整后恢复','body','success' if opened else 'muted','r')
    p.button(a+n-232,end-44,232,'再次休整并恢复' if opened else '休整并恢复','focus')
    p.text(a,end-36,n-264,'地图状态：旅店营业窗灯已点亮' if opened else '地图状态：整理 / 尚未营业','body','aqua')
    p.finish('inn')

def clue():
    p=facility('clue','cracked_wall')
    a,b,n,end=p.panel('塔下裂墙',320,736)
    p.text(a,b+16,n,sites['cracked_wall']['Description'],lines=2)
    p.button(a+n-242,end-44,242,'记下线索并关闭','focus')
    p.finish('clue')

def dojo(full=False):
    p=facility('dojo-all' if full else 'dojo','dojo','full' if full else 'new')
    a,b,n,end=p.panel('暮铃道场 · 训练与已开放试炼',468 if full else 340,864)
    p.text(a,b,n,'手动战斗，可重练当前房间。四槽装备与强化直接生效，首通奖励仅发放一次。')
    for i,r in enumerate(rooms.values()):
        if i and not full: break
        label='进入山道训练房 · 巡山偶教学（手动战斗）' if i==0 else f"进入第 {i+1} 层 · {r['Name']}（当前可进入）"
        p.button(a,b+64+64*i,n,label,'focus' if i==0 else 'normal')
    p.text(a,end-26,n,'武器强化标记：'+('已达成' if full else '未达成'),'small','muted')
    p.finish(p.name)

def notice(progress):
    active=progress in ('ordinary','hidden')
    secret=progress=='hidden'
    p=facility('board-'+progress,'notice_board','clear' if active else progress,'rescued' if secret else 'gate' if active else 'initial')
    a,b,n,end=p.panel('公告栏 · 主线、线索与世界变化',524,976)
    texts=[
        ('山道首通已带回唯一材料：暮铃铜丝绳。断桥与钟楼只能选择一处。' if progress=='first' else '山道首通带回的暮铃铜丝绳已用于修复'+('钟楼。' if secret else '断桥。') if active else '主线：从山门进入山道，完成第一趟巡山偶战斗；首通必得暮铃铜丝绳。'),
        ('已完成：钟楼恢复摆动，旧门后可在首领预警时敲铃。' if secret else '已完成：断桥接通，哨塔侧路可直达守门人。' if active else '未选择：查看断桥/钟楼时先读用途、代价和后果，确认才会扣除。'),
        ('传闻已解：守门人撞开裂墙，点灯人获救，整条街灯火恢复。' if secret else '线索：钟楼南侧裂墙与守门人盾沿齐高；战斗中留意他撞墙后的异常。'),
        '旅店药铺：可进入完成休整；恢复后窗灯和药炉状态会改变。']
    for i,(section,line) in enumerate(zip(('山道','地标','传闻','营业'),texts)):
        y=b+i*100
        p.tile('well',a,y,n,88)
        p.text(a+24,y+28,76,section,'heading','brass')
        p.text(a+124,y+30,n-144,line,'body','success' if secret and i==2 else 'text')
    p.finish('notice')

def walking():
    for before in (True,False):
        for site in sites:
            k=('broken-' if before else 'open-')+site
            state='broken' if before else 'bridge'
            assert crop(walk[k])==tuple(test['states'][state]['anchors'][site]['nearest'])
            assert walk[k]['near']==site
            key='右Shift' if k=='open-clock' else 'Z'
            bg=load(TRIAL/'editor'/f'{k}-1280.png') if site=='bridge' else town_at(k,'initial' if before else 'bridge')
            p=Page(k,bg)
            p.bars('first' if before else 'repaired',key=key)
            p.prompt(k,key)
            p.finish('prompt-long' if key!='Z' else None)
    p=Page('no-clue',town_at('no-clue','rescued'))
    p.bars('clear')
    p.prompt('no-clue')
    p.finish()
    for state in ['gate','rescue-bridge','gate-clock','rescued']:
        p=Page('lamp-'+state,town_at('town',state))
        p.bars('clear')
        p.prompt('town')
        p.finish()
    for k in ('gate53','gate52','gate36','gate34','town','bridge','clock','ordinary','hidden'):
        gate=k.startswith('gate')
        bg=load(TRIAL/('player' if gate else 'editor')/f'{k}-1280.png')
        p=Page(k,bg)
        message=('新档已进入暮铃镇；方向键行走，靠近地标按 Z 交互。' if k=='town' else
                 sites[k]['SuccessText'] if k in ('bridge','clock') else
                 '进度已保存；城镇、修复与灯的状态均从存档恢复' if not gate else '')
        p.bars('new' if k=='town' or gate else 'repaired' if k in sites else 'clear',message)
        p.prompt(k)
        p.finish('chrome-'+k if gate else None)

def dungeon(mode):
    # Only the route / return elements; U2 supplies actors and live combat HUD.
    tower=mode in ('bell-ready','bell-used')
    route='bell_gate' if tower else 'sentry_route'
    artpath=ROOT/'Assets/Art/World/DuskTown'/('battle_tower.png' if tower else 'battle_mountain.png')
    p=Page(mode,load(artpath).resize(view,NEAR))
    p.tile('tooltip',24,20,920,84)
    p.mark(route,44,44)
    p.text(90,44,246,routes[route]['Name'],'heading','brass')
    detail={'bell-ready':'旧门铜铃：按 [Z] 敲响一次','bell-used':'钟声穿过旧门：守门人的招式被打断并露出破绽',
            'return':'三层试炼完成，进度已保存','retry':'本次挑战失败'}[mode]
    p.text(356,46,560,detail,'body','aqua' if tower else 'text')
    p.button(980,38,276,'保存并返回暮铃镇')
    if not tower:
        a,b,n,end=p.panel('路线首领已击败' if mode=='return' else '本次挑战失败',304,692,False)
        p.text(a,b,n,'首通与路线状态已保存；返回城镇后桥/钟、灯与传送点保持一致。' if mode=='return' else '只重练当前首领房，不清除修复选择、材料、装备或城镇变化。',lines=2)
        p.button(a,end-44,300,'只重练当前房 [R]','focus' if mode=='retry' else 'normal')
        p.button(a+n-300,end-44,300,'保存并返回城镇','focus' if mode=='return' else 'normal')
    p.finish(mode)

def build():
    walking()
    for site,other in [('bridge','clock'),('clock','bridge')]:
        repair(site)
        repair(site,'unselected',0)
        repair(site,site,0)
        repair(site,other,0)
        gate(site)
    gate()
    for flag in (False,True):
        lodge(flag)
        dojo(flag)
    clue()
    interiors()
    for k in ('new','first','ordinary','hidden'): notice(k)
    for k in ('bell-ready','bell-used','retry','return'): dungeon(k)
