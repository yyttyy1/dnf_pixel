"""F4 inspection plates and timed clips. Only write underneath F4."""
import sys, json
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parents[1]
U1=BASE.parent/'U1'
I1=BASE.parent/'I1'
sys.path.insert(0,str(U1/'source'))
from proof import Frame, data, P, NEAR, font
CHECK=BASE/'checks'
CHECK.mkdir(exist_ok=True)
CLIPS=json.loads((BASE/'manifest.json').read_text('utf-8'))
ITEMS={r['Id']:r for r in data('Item')}
INK=[]

@lru_cache(None)
def art(key):
    if key=='bell-clasp': return Image.open(U1/'png'/'bell-clasp.png').convert('RGBA')
    if not key:return Image.new('RGBA',(32,32))
    slot=Image.open(I1/'png'/('frame_'+ITEMS[key]['Rarity']+'.png')).convert('RGBA')
    icon=Image.open(I1/'png'/(key+'.png')).convert('RGBA')
    assert icon.size==(24,24) and slot.size==(32,32)
    slot.alpha_composite(icon,(4,4))
    return slot

@lru_cache(None)
def cel(key,n):
    return Image.open(BASE/'png'/key/('%02d.png'%n)).convert('RGBA')

def place(canvas,im,x,y,z):
    w,h=im.width*z,im.height*z
    l,t=x-w//2,y-h//2
    assert l>=0 and t>=0 and l+w<=canvas.width and t+h<=canvas.height,(x,y,w,h)
    canvas.alpha_composite(im.resize((w,h),NEAR),(l,t))

def composite(key,n=None,base='auto'):
    m=CLIPS[key]
    img=Image.new('RGBA',tuple(m['size']))
    place(img,art(m['base'] if base=='auto' else base),*m['origin'],1)
    if n is not None and 0<=n<m['frames']:img.alpha_composite(cel(key,n))
    return img

def spot(frame,key,x,y,base='auto',play=True):
    m=CLIPS[key]
    mark=composite(key,m['key'] if play else None,base)
    place(frame.view,mark,x,y,2)
    frame.marks.append((x-mark.width,y-mark.height,x+mark.width,y+mark.height))

def plate(title,tag):
    f=Frame(1280,720,world=False);f.marks=[]
    f.text(title,44,26,840,44,'title','text')
    f.text(tag,888,36,346,28,'body','brass','right')
    f.rule(44,86,1192)
    for x in [32,648]:f.put('panel',x,110,600,542)
    return f

def save(f,name):
    for region in f.regions:
        a,b,c,d=region['ink']
        for l,t,r,u in f.marks:assert a>=r or b>=u or c<=l or d<=t,(name,region['text'],(l,t,r,u))
    INK.append({'name':name,'textRuns':len(f.regions),'reservedFxRects':f.marks})
    f.view.convert('RGB').save(CHECK/(name+'.png'))

def victory():
    f=plate('巡山偶教学  /  第 1 层','战斗结算    ·    首次通关与再次通关')
    for x,new in [(64,True),(680,False)]:
        spot(f,'first_clear',x+98,196,play=new)
        f.text('首次通关' if new else '再次通关',x+214,154,310,44,'title','focus' if new else 'text')
        f.text('奖励已存入背包' if new else '该层首通奖励已经领取',x+214,206,310,28,'body','muted')
        f.rule(x,260,536)
        f.text('本次获得',x,280,224,32,'heading','brass')
        f.text('经验  +60' if new else '经验  +0',x+272,280,264,32,'heading','aqua' if new else 'disabled','right')
        f.put('well',x,326,536,154)
        if new:
            for offset,key,qty in [(92,'iron_ore',3),(268,'bell_cord',1),(444,'windstep_boots',1)]:
                spot(f,'acquire',x+offset,386,key,key=='windstep_boots')
                f.text(ITEMS[key]['Name']+' ×'+str(qty),x+offset-82,438,164,28,'body',ITEMS[key]['Rarity'],'center')
            spot(f,'level_up',x+66,552)
            f.text('升级    Lv.1  →  Lv.2',x+134,506,386,44,'heading','focus')
            f.text('饰品槽已解锁',x+134,558,386,28,'body','success')
        else:
            f.text('无新的首通奖励',x+20,384,496,32,'heading','disabled','center')
            f.text('角色等级    Lv.2',x+20,506,492,44,'heading','text')
            f.text('饰品槽已解锁',x+20,558,492,28,'body','muted')
    f.text('新档示例  ·  左侧并列展示各段关键帧，实际依次播放。右侧为重进后再次通关，所有奖励动效静默。',44,668,1192,28,'small','muted')
    save(f,'clear-reentry')

def workshop(craft):
    f=plate('工坊  /  '+('配方制作' if craft else '武器强化'),'暮铁长剑    ·    单次制作' if craft else '旧制短剑    ·    +1 → +2    ·    75%')
    for x,win in [(64,True),(680,False)]:
        event=('craft' if win else 'denied') if craft else ('enhance_ok' if win else 'enhance_miss')
        spot(f,event,x+66,202)
        head=('制作完成' if win else '材料不足') if craft else CLIPS[event]['name']
        item='暮铁长剑' if craft else '旧制短剑  +1  →  +'+('2' if win else '1')
        f.text(head,x+148,154,378,44,'title','focus' if win else 'danger')
        f.text(item,x+148,208,378,32,'heading','text')
        f.rule(x,274,536)
        f.text('所需材料',x,294,210,32,'heading','brass')
        f.text('持有数量',x+290,294,246,32,'heading','brass','right')
        f.put('well',x,340,536,164)
        before=(3,2) if craft and win else (2,0) if craft else (2,1)
        paid=win or not craft
        for y,key,cost,count in [(386,'iron_ore',2,before[0]),(458,'ash_wood',1,before[1])]:
            place(f.view,art(key),x+50,y,2)
            f.text(ITEMS[key]['Name']+' ×'+str(cost),x+108,y-14,196,28)
            f.text(f'{count}  →  {count-cost*paid}',x+308,y-14,204,28,'body','danger' if cost>count else 'text','right')
        detail=('长剑已放入背包，可前往仓库装备。' if win else '图纸保留，未扣除任何资源。') if craft else ('强化等级已提升，本次材料已消耗。' if win else '仅消耗本次材料，武器保留，等级不变。')
        f.text(detail,x,544,536,32,'heading','success' if win else 'danger')
    note='同一图纸在两份不同库存下的返回结果。右侧已制作逐风战靴，灰纹木料不足。' if craft else '两列为同一次尝试的两种可能结果。右侧仍是 +1，材料已经扣除。'
    f.text(note,44,668,1192,28,'small','muted')
    save(f,'craft-denied' if craft else 'enhance-outcomes')

def review():
    # Compare all nine on the same background. Hold in the clear for 250 ms.
    f=Frame(1280,720,world=False)
    f.text('暮铃镇  /  回音',44,18,464,44,'title')
    f.text('物品与成长    ·    界面 2× 试排',602,26,634,32,'heading','brass','right')
    f.rule(44,78,1192)
    grid=[]
    subtitles=['巡山偶教学','轻履  ×1','暮铁长剑','Lv.1  →  Lv.2','暮铁长剑','旧制短剑  +1 → +2','旧制短剑  +1 保留','生命与 MP 已回满','材料不足，未扣除']
    for j,(key,m) in enumerate(CLIPS.items()):
        x,y=32+j%3*408,102+j//3*196
        f.put('panel',x,y,400,188)
        grid.append((key,x+106,y+94))
        f.text(m['name'],x+208,y+42,164,32,'heading','danger' if j in (6,8) else 'focus')
        f.text(subtitles[j],x+208,y+82,164,28,'small','text')
        f.text(f"{m['totalMs']} ms",x+208,y+120,164,24,'caption','muted')
    keyframe=f.view.copy()
    for key,x,y in grid:place(keyframe,composite(key,CLIPS[key]['key']),x,y,2)
    keyframe.convert('RGB').save(CHECK/'all.png')
    frames=[]
    palette=keyframe.convert('RGB').quantize(256)
    for i in range(26):
        im=f.view.copy()
        for key,x,y in grid:place(im,composite(key,i),x,y,2)
        frames.append(im.convert('RGB').quantize(palette=palette,dither=Image.Dither.NONE))
    for name,ms in [('normal',50),('slow',200)]:
        frames[0].save(CHECK/(name+'.gif'),save_all=True,append_images=frames[1:],duration=ms,loop=0,optimize=False)

def adjacent():
    native=Image.new('RGBA',(32+21*100,9*56+8),P['well'])
    d=ImageDraw.Draw(native)
    overlap=Image.new('RGBA',(1152,9*114+64),P['well'])
    label=ImageDraw.Draw(overlap)
    for x,t in [(20,'动作'),(222,'前一帧'),(442,'关键帧'),(662,'后一帧'),(882,'叠图  ·  前红  /  当前  /  后青')]:
        label.text((x,16),t,font=font(16,True),fill=P['brass'])
    for row,(key,m) in enumerate(CLIPS.items()):
        y=114*row+114
        d.text((8,20+56*row),str(row+1),font=font(14),fill=P['text'])
        for i in range(m['frames']):place(native,cel(key,i),82+100*i,32+56*row,1)
        label.text((20,y-18),m['name'],font=font(18,True),fill=P['text'])
        label.text((20,y+10),f"{m['key']*50} ms",font=font(14),fill=P['muted'])
        for i in [-1,0,1]:
            n=m['key']+i
            place(overlap,composite(key,n),466+220*i,y,2)
            if i:
                img=Image.new('RGBA',m['size'],P['hp' if i<0 else 'aqua'])
                img.putalpha(cel(key,n).getchannel('A').point(lambda a:a*0.68))
                place(overlap,img,972,y,2)
        place(overlap,cel(key,m['key']),972,y,2)
    native.save(CHECK/'native.png')
    overlap.save(CHECK/'onion.png')

if __name__=='__main__':
    victory();workshop(True);workshop(False);review();adjacent()
    (CHECK/'layout.json').write_text(json.dumps(INK,indent=2),'utf-8')
