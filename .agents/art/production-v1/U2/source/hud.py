"""Image layout + measured text boxes. Dynamic content never enters the PNG components."""
from stage import *
from dataclasses import replace
I2=obj(P/'I2/icons.json')
SK=rows(ROOT/'Config/Skill.csv')
ROOMS=['巡山偶教学','抛石偶组合','双阶段守门人']
@lru_cache(None)
def font(size,bold): return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
def overlap(a,b,pad=0):
    return a[0]<b[2]+pad and a[2]>b[0]-pad and a[1]<b[3]+pad and a[3]>b[1]-pad

class Canvas:
    def __init__(self):
        self.im=Image.new('RGBA',VIEW)
        self.lines=[];self.boxes=[];self.tags=[]
    def panel(self,k,x,y,w,h):
        self.im.alpha_composite(nine(k,(w,h),source=art(P/('U1/png/'+k+'.png'))),(x,y))
        self.boxes.append([k,x,y,w,h])
    def icon(self,key,x,y,source='U2'):
        path=P/source/'png'/(key+'.png'); stamp=art(path)
        if source=='I2': assert list(stamp.size)==I2[key]['sourceSize']
        self.im.alpha_composite(stamp.resize((stamp.width*2,stamp.height*2),NEAR),(x,y))
        self.boxes.append([source+'/'+key,x,y,stamp.width*2,stamp.height*2])
    def rect(self,x,y,w,h,c):ImageDraw.Draw(self.im).rectangle((x,y,x+w-1,y+h-1),C[c])
    def text(self,word,x,cy,w,mode='small',ink='text',align='l',bold=None,edge=0):
        if bold is None:bold=mode in ('heading','title')
        size,h=SPEC['text'][mode]; draw=ImageDraw.Draw(self.im)
        f=font(size,bold); l,t,r,b=draw.textbbox((0,0),word,font=f,stroke_width=edge)
        width=r-l; height=b-t
        x0={'l':x,'m':x+(w-width)//2,'r':x+w-width}[align];y0=cy-height//2
        box=[x0,y0,x0+width,y0+height]
        assert width<=w and height<=h+2*edge,(word,width,w,height,h)
        assert 0<=x0 and x0+width<=1280 and 0<=y0 and y0+height<=720,(word,box)
        for old in self.lines:assert not overlap(box,old['ink']), (word,box,old)
        draw.text((x0-l,y0-t),word,fill=C[ink],font=f,stroke_width=edge,stroke_fill=C['outline'])
        self.lines.append(dict(text=word,ink=box,area=[x,cy-h//2,w,h],style=mode,bold=bold,color=ink,stroke=edge))
    def key(self,s,x,y):
        w=max(36,2*math.ceil((font(16,True).getbbox(s)[2]+20)/2))
        assert w<=128
        self.panel('keycap',x,y,w,32);self.text(s,x,y+15,w,'small','ink','m',True)
        return w
    def button(self,s,x,y,w,focus=False):
        self.panel('button-focus' if focus else 'button-normal',x,y,w,44)
        if focus:self.panel('focus',x-4,y-4,w+8,52)
        self.text(s,x+20,y+21,w-40,'button','text','m')
    def bar(self,k,x,y,w,value,maximum):
        assert 0<=value<=maximum and w%2==0
        a=art(PNG/'track.png')
        for src,dx,width in [((0,0,5,10),0,10),((5,0,6,10),10,w-20),((6,0,11,10),w-10,10)]:
            self.im.alpha_composite(a.crop(src).resize((width,20),NEAR),(x+dx,y))
        fill=max(2,2*round((w-8)/2*value/maximum)) if value>0 else 0
        if fill:self.im.alpha_composite(art(PNG/(k+'-band.png')).resize((fill,12),NEAR),(x+4,y+4))
        if k=='boss':self.icon('phase-notch',x+w//2-7,y-2)
        self.boxes.append([k+'-meter',x,y,w,20,fill,value,maximum])
    def portrait(self):
        self.rect(46,46,80,80,'blue');self.icon('portrait',46,46);self.icon('portrait-rim',38,38)

@dataclass
class State:
    room:int; hp:int; mp:int
    maxhp:int=100;maxmp:int=100;level:int=0;attack:str='1.00';cdscale:str='1.00'
    phase:int=0; boss:int=0; route:str=''; warning:str=''; hint:str=''; stance:str=''
    cds:tuple=(0,0,0,0); canChase:bool=False; empower:bool=False; bell:str=''
    keys:tuple=('X','A','S','D'); retry:str='R'; interact:str='Z'; active:int=-1
    basic:int=8; mode:str='M1'

def status(u,s):
    u.panel('tooltip',24,24,384,124); u.portrait()
    u.text('剑士'+(f'  Lv.{s.level}' if s.level else ''),148,52,126,'heading')
    low=0<s.hp<=s.maxhp*.2
    if low:
        u.icon('vital-lock',272,36);u.text('生命危急',308,52,80,'small','danger','r',True)
    elif s.stance:
        if s.stance in ['精准格挡','基础格挡','跳跃中']:
            u.icon({'精准格挡':'perfect_guard','基础格挡':'guard','跳跃中':'jump'}[s.stance],274,36,'I2')
        u.text(s.stance,306,52,82,'small','aqua','r',True)
    else:u.text('试炼山道' if s.mode!='M3' else s.route,278,52,110,'small','brass','r')
    for k,y,value,maximum in [('hp',84,s.hp,s.maxhp),('mp',116,s.mp,s.maxmp)]:
        u.icon(k,144,y-16,'I2'); u.bar('critical' if low and k=='hp' else k,180,y-10,116,value,maximum)
        u.text(f'{value} / {maximum}',300,y,88,'small','danger' if low and k=='hp' or not value else 'text','r',True)

def objective(u,s):
    u.panel('tooltip',424,24,432,124)
    if s.phase:
        u.text(ROOMS[2],444,54,178,'heading')
        u.text('第一阶段' if s.phase==1 else '第二阶段',710,54,124,'body','focus','r',True)
        u.bar('boss',444,74,296,s.boss,240);u.text(f'{s.boss} / 240',746,84,88,'small','text','r',True)
    else:
        u.text(ROOMS[s.room-1],444,54,208,'heading');u.text(f'{s.room} / 3',748,54,88,'body','brass','r',True)
        u.text(s.hint,444,86,392,'body','text')
    if s.warning:
        u.icon('warning',442,100,'I2');u.text(s.warning,482,116,354,'small','danger','l',True)
    elif s.phase:u.text(s.hint,444,116,392,'small','aqua')
    elif s.hint.startswith('击败'):u.text('留意方向线与落点',444,116,392,'small','aqua')

def controls(u,s):
    u.panel('tooltip',872,24,384,124)
    if s.mode=='M1':
        u.text('操作',892,52,60,'heading');u.text('M  音效开',1060,52,174,'small','aqua','r')
        u.text('普攻命中后，按追斩向前突进。',892,86,344,'body')
        u.text('迎向来袭方向，回风守格挡回蓝。',892,116,344,'small','muted')
    else:
        u.button('按键设置',892,44,124);u.button('保存并返回城镇',1028,44,208)
        if s.bell:
            u.icon('bell_gate',892,94,'I2')
            if s.bell=='used':u.text('旧门铜铃已用',936,110,300,'small','muted')
            else:
                keyWidth=u.key(s.interact,936,94)
                u.text('敲铃打断 · 仅一次',948+keyWidth,110,288-keyWidth,'small','focus','l',True)
        else:u.text('攻击 ×'+s.attack+'   冷却 ×'+s.cdscale,892,112,344,'small','aqua')

def skills(u,s):
    for start in (24,872):
        u.panel('well',start,156,384,100);u.rect(start+192,172,2,68,'face')
    for i,skill in enumerate(SK):
        x=(24 if i<2 else 872)+16+184*(i%2); y=174
        u.rect(x+8,y+8,48,48,'blue');u.icon('slot',x,y)
        u.icon(skill['Id'],x+8,y+8,'I2'); cool=s.cds[i]
        title=skill['Name']; active=s.active==i
        sub=[f'命中 +{s.basic} MP','20 MP','25 MP','格挡回蓝'][i]; tone='muted'
        if cool>0:
            # Keep untouched I2 art under the retracting cover. No rounding to 0.0 while locked.
            ratio=min(1,cool/(1000*float(skill['Cooldown'])*float(s.cdscale)))
            h=2*math.ceil(24*ratio);u.im.alpha_composite(Image.new('RGBA',(48,h),(15,21,59,195)),(x+8,y+56-h))
            u.text(f'{math.ceil(cool/100)/10:.1f}',x+4,y+32,56,'heading','highlight','m',True,2)
        elif i==2 and s.mp<25:
            u.im.alpha_composite(Image.new('RGBA',(48,48),(15,21,59,175)),(x+8,y+8));u.icon('lock',x+20,y+20,'U1')
            sub,tone='需 25 MP','danger'
        elif i==1 and s.canChase:
            assert s.mp>=20 and not cool
            sub,tone='可追击','focus';u.panel('focus',x-4,y-4,72,72)
        elif i==1:sub='命中后 20 MP'
        if i==2 and s.empower:
            title='强化破势'
            if len(s.keys[i])<3:u.icon('empower_break',x+114,164,'I2')
        u.key(s.keys[i],x+72,166)
        u.text(title,x+72,212,100,'small','focus' if i==2 and s.empower else 'aqua' if active else 'text','l',True)
        u.text(sub,x+72,236,100,'caption',tone,'l',tone!='muted')

def ribbon(u,line):
    w=math.ceil(font(16,False).getlength(line)/4)*4+48
    u.panel('well',640-w//2,672,w,34);u.text(line,652-w//2,689,w-24,'small','text','m')

def combat(s):
    u=Canvas(); status(u,s);objective(u,s);controls(u,s);skills(u,s)
    ribbon(u,f'← ↑ ↓ →  走位      C  跳跃      {s.retry}  重练      Esc  暂停'+('      F5  保存' if s.mode=='M2' else ''))
    return u

def dojo(wave,hearts,seconds,hits,phase='Fighting'):
    u=Canvas();u.panel('tooltip',24,24,284,124);u.portrait()
    u.text('剑士',156,62,120,'heading')
    for j in range(3):u.icon('heart' if j<hearts else 'heart-lost',152+j*44,86)
    u.panel('tooltip',482,24,316,124)
    u.text('暮铃道场',504,58,130,'heading');u.text('第'+'一二三'[wave-1]+'波',690,58,84,'body','brass','r',True)
    for i in range(1,4):
        done=i<wave or i==wave and phase in ('Intermission','Cleared')
        u.rect(504+(i-1)*92,82,86,6,'aqua' if done else 'brass' if i==wave else 'raised')
    message={'Intermission':'本波已清场','Cleared':'已完成三波','Defeated':'本次修习结束'}.get(phase,'击破木桩' if wave==1 else '避开机关红圈')
    u.text(message,504,114,272,'body','aqua' if phase in ('Intermission','Cleared') else 'danger' if wave>1 else 'text','m',True)
    u.panel('tooltip',1012,24,244,124)
    for y,word,n in [(62,'用时',f'{seconds//60:02}:{seconds%60:02}'),(110,'命中',f'{hits} 次')]:
        u.text(word,1040,y,80,'body','brass');u.text(n,1100,y,128,'heading','text' if y==62 else 'aqua','r')
    u.rect(1040,86,188,2,'raised')
    u.panel('well',200,648,880,60)
    x=224
    for key in ('←','↑','↓','→'):x+=u.key(key,x,662)+6
    u.text('走位',396,678,58,'body')
    for x,key,hint in [(484,'X','出剑'),(616,'Esc','暂停'),(764,'R','重练'),(904,'M','音效 开')]:
        w=u.key(key,x,662);u.text(hint,x+w+10,678,90,'body','aqua' if key=='M' else 'text')
    return u

def result(title,lines,buttons,kind='win',focus=0):
    u=Canvas();u.im.paste((15,21,59,154),(0,0,*VIEW));u.panel('panel',332,188,616,344)
    ink={'win':'aqua','lose':'danger','gate':'brass','failed':'danger'}[kind]
    u.icon('bell-clasp' if kind=='win' else 'warning',616 if kind=='win' else 624,212 if kind=='win' else 222,'U1' if kind=='win' else 'I2')
    u.text(title,364,286,552,'title',ink,'m')
    for j,line in enumerate(lines):u.text(line,364,340+j*32,552,'body','text' if j==0 else 'muted','m')
    u.rect(366,410,548,2,'raised')
    for j,word in enumerate(buttons):
        if isinstance(word,tuple):
            bw=max(36,2*math.ceil((font(16,True).getbbox(word[0])[2]+20)/2))
            tx=640-(bw+12+font(18,False).getbbox(word[1])[2])//2
            n=u.key(word[0],tx,444);u.text(word[1],tx+n+12,460,180,'body');continue
        u.button(word,366+j*282 if len(buttons)==2 else 508,440,264,focus==j)
    return u
