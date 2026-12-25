"""Build stills and evidence, entirely in U2. Run from the repo using python -B."""
from hud import *
records={}
def count(mask):return sum(mask.histogram()[1:])
def intersect(a,b):return count(ImageChops.darker(a,b))
def zoom(n):return round((720/672)*n)
def wx(x):return round(640+(x-597)*720/672)

def labels(ui,actors,raw):
    # Stable back-to-front allocation. Reserve bar + damage + marker, even during motion.
    blockers=ImageChops.lighter(raw[1],raw[2]); occupied=[]
    for a in sorted(actors,key=lambda a:(a.y,a.x)):
        if a.role=='hero' or (a.role=='boss' and not a.marker and not a.flash):continue
        bar=a.hp>0 and a.role!='boss'
        top=a.y-{'post':105,'guard':123,'thrower':129,'boss':148}[a.role]
        old=(a.x-38,top,a.x+38,top+10)
        for dx,lift in [(0,0),(0,22),(-50,0),(50,0),(0,48),(-72,22),(72,22),(0,78),(-110,32),(110,32)]:
            x=a.x+dx; y=top-lift
            fy=y-54+round(a.flash/13) if a.role=='post' else y-50+round(a.flash/16)
            left=x-(88 if a.marker and bar else 38);right=x+(46 if a.marker and bar else 38)
            test=(left,min(y-20 if a.marker else y-6,fy-16 if a.flash else y-6),right,y+30 if a.marker else y+24 if dx else y+12)
            if left<6 or right>1188 or any(overlap(test,o,4) for o in occupied):continue
            if blockers.crop(test).getbbox():continue
            projected=(wx(left),zoom(test[1]),wx(right),zoom(test[3]))
            if ui.im.crop(projected).getbbox():continue
            break
        else:raise ValueError(('no room',a,occupied))
        occupied.append(test)
        if bar:
            u0=wx(x-38);v0=zoom(y);width=wx(x+38)-u0
            ui.rect(u0,v0,width,11,'outline');ui.rect(u0+2,v0+2,width-4,7,'alertBase')
            fill=max(1,round((width-4)*a.hp/a.maximum));ui.rect(u0+2,v0+2,fill,7,'hp');ui.rect(u0+2,v0+2,fill,2,'danger')
            if dx:
                tip=art(P/'U1/png/caret.png').transpose(Image.Transpose.ROTATE_180)
                ui.im.alpha_composite(tip.resize((12,12),NEAR),(u0+(width-16 if dx<0 else 4),v0+11))
        if a.marker:
            symbol=Image.new('RGBA',WORLD);field(symbol,'armor' if a.marker=='armor' else 'break_window',x-64 if bar else x,y+5,0)
            ui.im.alpha_composite(symbol.resize((1279,720),NEAR))
        if a.flash:
            word=f'{a.dmg:.1f}'.removesuffix('.0')
            ui.text(word,wx(x)-38,zoom(fy),76,'heading','focus','m',True,2)
        ui.tags.append(dict(role=a.role,foot=[a.x,a.y],oldBar=old,oldBarActorPx=count(raw[1].crop(old)) if bar else None,
                            newOrigin=[x,y],delta=[dx,-lift],reserve=test,damage=a.dmg,flash=a.flash,health=a.hp,max=a.maximum,marker=a.marker))

def save(name,raw,actors,u,modal=None):
    labels(u,actors,raw)
    canvas=view(raw[0]);canvas.alpha_composite(u.im)
    vis=u.im.getchannel('A'); masks=[view(m) for m in raw[1:]]
    counts=dict(zip(('actors','warning','feet'),[intersect(vis,m) for m in masks]))
    assert sum(counts.values())==0,(name,counts)
    records[name]=dict(overlapPx=counts,warningBounds=masks[1].getbbox(),worldTags=u.tags,
         components=u.boxes,text=u.lines,usedPercent=round(100*count(vis)/(1280*720),2))
    if modal:
        canvas.alpha_composite(modal.im)
        records[name]['dialog']={'components':modal.boxes,'text':modal.lines}
    canvas.convert('RGB').save(SHOTS/(name+'.png'))
    return canvas

def training():
    for tick,name in [(91,'dojo-hit'),(566,'dojo-near'),(312,'dojo-clear')]:
        setting=drill(tick);actors=setting[1];raw=stage(*setting);s=TRACE[tick]
        u=dojo(s['wave'],s['hearts'],tick//120,s['hits'],s['phase'])
        out=save(name,raw,actors,u)
        if tick==91:continue
        old=view(raw[0]);x,y=map(round,s['xy']); u=Canvas()
        if tick==566:
            u.rect(wx(x-38),zoom(y-105),82,11,'outline');u.rect(wx(x-38)+2,zoom(y-105)+2,78,7,'hp')
            region=(242,284,560,556)
        else:
            u.text('12',wx(x)-40,zoom(y-159+round(s['flash']/13)),80,'heading','focus','m',True,2)
            region=(544,328,862,600)
        old.alpha_composite(u.im)
        if tick==566:
            proof=Image.new('RGB',(1344,1256),C['well'])
        for j,pic in enumerate((old,out)):
            i=0 if tick==566 else 1; yy=24+i*618
            title=[['旧位 · 近身压住白发','同组上移 22 px · 保持靶心'],['旧条件 · 间场仍显示末击','仅战斗中显示 · 间场撤字']][i][j]
            ImageDraw.Draw(proof).text((24+j*660,yy),title,font=font(22,True),fill=C['danger' if j==0 else 'aqua'])
            proof.paste(pic.crop(region).resize((636,544),NEAR),(24+j*660,yy+42))
    proof.save(PROOF/'dojo-before-after.png')
    actors=[Actor('hero',738,582),Actor('post',795,556,'S3/frames/reset/04_idle.png',24,48),Actor('post',258,498,'S3/frames/reset/04_idle.png',36,36)]
    raw=stage('S3/plates/dojo-floor-test.png',actors,[('dojo',795,556,.68)])
    save('dojo-wave3',raw,actors,dojo(3,1,38,9))
    for cleared in (False,True):
        room=[Actor('hero',738,556)];raw=stage('S3/plates/dojo-floor-test.png',room,[])
        n=14 if cleared else 10
        dialog=result('三波尽破' if cleared else '修习未成',[f'用时  00:48       命中  {n} 次'],[('R','重练')],'win' if cleared else 'lose')
        save('dojo-win' if cleared else 'dojo-loss',raw,room,dojo(3,1 if cleared else 0,48,n,'Cleared' if cleared else 'Defeated'),dialog)

def battle():
    mountain='S1/preview/battle_mountain.png';pair='S1/preview/battle_mountain_pair.png'
    guard='E1/frames/warning_04.png';stone='E2/frames/attack_06.png'
    def show(name,bg,actors,fx,state,dialog=None):
        raw=stage(bg,actors,fx)
        return save(name,raw,actors,combat(state),dialog)
    m1=State(1,76,0,hint='击败巡山偶',warning='巡山冲撞 · 向纵深躲避')
    show('empty-mp',mountain,[Actor('hero',360,520),Actor('guard',618,500,guard,70,70,marker=True)],
         [('watcher_charge',618,500,9,True)],m1)
    first=State(2,78,53,hint='击败两名抛石偶',cds=(98,0,3440,0),canChase=True,active=0)
    show('overlap',pair,[Actor('hero',549,492),Actor('thrower',582,483,'E2/frames/hurt_00.png',43,55,12,312),
         Actor('thrower',610,508,'E2/frames/hurt_02.png',31,55,12,312)],[],first)
    front=State(2,12,60,110,105,2,'1.30',mode='M2',hint='击败两名抛石偶',warning='抛石落点 · 离开方框',
         cds=(0,1201,4104,4920),keys=('空格','左Shift','右Shift','左Ctrl'),active=3,retry='右Ctrl')
    show('front-edge',pair,[Actor('hero',497,582),Actor('thrower',824,478,stone,55,55,marker=True),
         Actor('thrower',785,554,stone,55,55,marker=True)],
         [('thrower_stone',438,582,5),('thrower_stone',447,582,5)],front)
    # Lv.3 +1 tempered blade, ashguard mail & duelist charm. (12+7+2+2)/10.
    boss=State(3,119,90,145,110,3,'2.30',mode='M3',route='钟楼旧门',phase=1,boss=194,
         warning='守门冲撞 · 破势可断',stance='精准格挡',bell='available',cds=(0,820,0,4901),active=3)
    show('boss-p1','S2/preview/available.png',[Actor('hero',436,510),Actor('boss',700,504,
         'E3/frames/p1_gate_charge/warning_04.png',194,240,marker=True)],[('gate_charge',700,504,9,True)],boss)
    p2=replace(boss,hp=11,mp=50,phase=2,boss=72,warning='撞墙冲锋 · 破势可断',stance='',cds=(0,0,0,1801),
               active=-1,empower=True,interact='左Shift')
    show('boss-p2','S2/preview/available.png',[Actor('hero',148,532),Actor('boss',362,514,
         'E3/frames/p2_gate_wall_charge/warning_04.png',72,240,marker=True)],
         [('gate_wall_charge',362,514,8,True),('wall_target',68,514,0,True)],p2)
    used=replace(p2,hp=87,warning='',hint='留意方向线与落点',bell='used',empower=False,stance='基础格挡',
           cds=(0,1198,6222,4700),active=3)
    show('bell-used','S2/preview/used.png',[Actor('hero',478,516),Actor('boss',690,504,
         'E3/frames/p2_idle/loop_00.png',72,240)],[],used)
    slam=replace(boss,warning='短距砸击 · 破势无效',route='哨塔侧路',stance='',bell='',cds=(0,0,0,0),active=-1)
    show('sentry-armor','S1/preview/battle_mountain_sentry.png',[Actor('hero',562,524),Actor('boss',641,508,
         'E3/frames/p1_gate_slam/warning_04.png',194,240,marker='armor')],[('gate_slam',641,508,8)],slam)
    die=replace(p2,hp=0,warning='',hint='本次挑战结束',retry='右Shift',empower=False,bell='')
    show('retry','S2/preview/available.png',[Actor('boss',836,520,'E3/frames/p2_idle/loop_00.png',72,240)],[],die,
         result('本次挑战失败',['只重练当前首领房。','保留修复选择、材料、装备和城镇变化。'],['只重练当前房 [右Shift]','保存并返回城镇'],'lose'))
    win=replace(used,phase=0,boss=0,stance='',hint='已击败守门人',cds=(0,0,0,0),active=-1)
    show('victory','S2/preview/used.png',[Actor('hero',254,508)],[],win,
         result('路线首领已击败',['钟楼旧门已经走通。','首通与路线状态已保存，回镇后保留城镇变化。'],['保存并返回城镇']))
    clear=replace(front,hp=67,warning='',hint='本房已清场',active=-1,cds=(0,0,0,0))
    for name,title,msg,buttons in [('gate','深处石门尚未开启',['返回城镇制作并强化武器至 +1。','本房奖励已保存。'],['保存并返回城镇']),
            ('blocked','奖励尚未提交',['背包已满；整次结算未写档，请留出装备位','不会出现已扣材料或重复领取。'],['重试本次结算','只重练当前房 [右Ctrl]'])]:
        show(name,pair,[Actor('hero',240,502)],[],clear,result(title,msg,buttons,'gate' if name=='gate' else 'failed'))
    show('m2-win','S1/preview/battle_mountain_sentry.png',[Actor('hero',388,502)],[],
         replace(win,bell='',mode='M2'),result('三层试炼完成',['首通经验与材料已写档，可安全返回并退出重进。'],['保存并返回城镇']))
    show('m1-win','S1/preview/battle_mountain_sentry.png',[Actor('hero',346,502)],[],State(3,33,60,hint='已通过全部房间'),
         result('三房规则通过',['巡山偶 / 抛石偶 / 双阶段守门人'],[('R','从第一房再开一局')]))
    show('m1-loss',mountain,[Actor('guard',810,500,'E1/frames/warning_04.png',24,70)],[],State(1,0,32,hint='本次挑战结束'),
         result('本房失败',['生命、MP、冷却和敌人状态全部重置。'],[('R','只重试当前房')],'lose'))

def evidence():
    viewport={}
    for name,entry in F3['attacks'].items():
        clip=F3['clips'][name];y=582 if name=='thrower_stone' else 564
        bounds=[]
        for j,f in enumerate(clip['frames']):
            draw=Image.new('RGBA',WORLD);field(draw,name,564,y,j,True)
            lo=view(draw.getchannel('A')).getbbox()[3]
            bounds.append(lo)
        assert max(bounds)<672
        viewport[name]=dict(centerY=y,exclusiveEnd=bounds,gap=672-max(bounds))
    assert records['dojo-near']['worldTags'][0]['delta']==[0,-22]
    assert records['dojo-near']['worldTags'][0]['oldBarActorPx']==217
    assert records['dojo-clear']['worldTags']==[] and TRACE[312]['flash']==TRACE[419]['flash']>0
    assert sum(records['front-edge']['overlapPx'].values())==0
    full=Image.new('RGB',(1280,720),C['well'])
    allparts={}
    ordered=['portrait-rim','portrait','slot','heart','heart-lost','vital-lock','phase-notch','track','hp-band','critical-band','mp-band','boss-band']
    for i,key in enumerate(ordered):
        pic=art(PNG/(key+'.png'));w,h=pic.size
        if key in ('slot','portrait-rim'):assert pic.crop((4,4,w-4,h-4)).getbbox() is None
        x=160+320*(i%4);y=105+240*(i//4)
        z=pic.resize((w*4,h*4),NEAR);full.paste(z,(x-z.width//2,y-z.height//2),z)
        ImageDraw.Draw(full).text((x,y+108),f'{key}   {w} × {h}',anchor='mm',font=font(16,True),fill=C['text'])
        allparts[key]=[w,h]
    full.save(PROOF/'parts.png')
    grid=Image.new('RGB',(1296,860),C['well']); pen=ImageDraw.Draw(grid)
    for i,(name,title) in enumerate([('overlap','同帧受击 · 可追击'),('front-edge','长键名 · 最前沿'),('empty-mp','空蓝 · 破势锁定'),('boss-p1','一阶段 · 精准格挡'),('boss-p2','二阶段 · 强化破势'),('dojo-wave3','道场 · 第三波'),('retry','失败 · 只重练当前房'),('victory','成功 · 路线结算')]):
        shot=art(SHOTS/(name+'.png')); x=16+320*(i%4);y=16+214*(i//4)
        grid.paste(shot.resize((304,171),Image.Resampling.LANCZOS),(x,y));pen.text((x,y+177),title,font=font(16,True),fill=C['brass'])
        x=16+320*(i%4);y=444+214*(i//4)
        grid.paste(ImageOps.grayscale(shot).resize((304,171),Image.Resampling.LANCZOS),(x,y));pen.text((x,y+177),title,font=font(16,False),fill=C['muted'])
    grid.save(PROOF/'index.png')
    for k in ['CharacterProgression','Enemy','EnemyAttack','DungeonRoom','Item','SkillEvent','Modifier','WorldRoute']:
        read(ROOT/'Config'/(k+'.csv'))
    for k in ['Adventure/CombatSliceHud','Adventure/M2AdventureHud','Adventure/M3TownHud','Combat/BattleSimulation','Combat/SkillTimeline','Training/TrainingRoom','Training/TrainingHud','Input/InputActionCatalog','Input/InputKey','Progression/AdventureSession']:
        read(ROOT/'Assets/Scripts'/(k+'.cs'))
    for k in ['U1/ui.json','U1/CONTRACT.md','U1/source/kit.py','S3/timing.csv','E2/timing.csv']:
        read(P/k)
    patch=ROOT/'.agents/plans/m4/combat-input/combat-input.base.patch'
    if patch.exists():read(patch)
    layout=dict(version='U2.1',contract='U1.1',ui=VIEW,world=WORLD,origin='top-left',sourceScale=2,
                units='components [id,x,y,width,height,...] and area [x,y,w,h] in UI; text ink and warningBounds [left,top,right,bottom) in UI; worldTags in world px',
                parts=allparts,screens=records)
    report=dict(screens=len(records),measuredText=sum(len(v['text'])+len(v.get('dialog',{}).get('text',[])) for v in records.values()),
                warningMargins=viewport,dojoNear=records['dojo-near']['worldTags'],dojoBottomGap=648-records['dojo-wave3']['warningBounds'][3],
                flashAtIntermission={k:TRACE[k]['flash'] for k in (312,419)},overlap={k:v['overlapPx'] for k,v in records.items()},
                inputs=dict(sorted(inputs.items())))
    print(json.dumps({k:v for k,v in report.items() if k not in ['inputs','overlap']},indent=1))
    for file,objdata in ((OUT/'layout.json',layout),(PROOF/'audit.json',report)):
        file.write_text(json.dumps(objdata,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    build();training();battle();evidence()
