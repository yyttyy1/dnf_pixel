"""Rebuild screens, lay out checks separately, and validate upstream evidence."""
from build import *
from PIL import __version__ as pillow
CHECK=OUT/'checks'

def sheet(name,labels,cols=2,w=640):
    h=w*9//16
    out=Image.new('RGB',(cols*w,math.ceil(len(labels)/cols)*(h+40)),P['well'])
    draw=ImageDraw.Draw(out)
    for i,(k,caption) in enumerate(labels):
        x,y=i%cols*w,i//cols*(h+40)
        draw.text((x+14,y+7),caption,fill=P['brass'],font=face('body'))
        tile=Image.open(OUT/'preview'/f'{k}.png')
        out.paste(tile.resize((w,h),Image.Resampling.LANCZOS),(x,y+40))
    out.save(CHECK/f'{name}.png')

def sheets():
    for state in ('broken','open'):
        sheet(state,[(state+'-'+k,f"{site['Name']}   {crop(walk[state+'-'+k])}") for k,site in sites.items()],3,480)
    sheet('gate',[('gate53','307  ·  原位 616'),('gate52','308  ·  抬升至 444'),('gate36','324  ·  角色脚下留白'),('gate34','326  ·  距离 40，提示消失')])
    sheet('routes',[(k,s) for k,s in zip(['bridge-confirm','clock-confirm','clock-locked','bridge-locked','routes-bridge','routes-clock'],['修桥前','修钟前','修桥后 · 钟楼锁定','修钟后 · 断桥锁定','哨塔侧路 · 直达','钟楼旧门 · 敲铃一次'])])
    sheet('clue',[('clue','裂墙 · 战前仅显示线索'),('no-clue','救援已发生 · 同地点无提示'),('ordinary','普通通关 · 仅镇口亮灯'),('hidden','完成救援 · 全街亮灯'),('board-ordinary','普通公告 · 线索保留'),('board-hidden','救援后公告 · 传闻已解')])
    sheet('facilities',[(key,sites[k]['Name']) for k,key in zip(list(sites)[:6],['dojo-all','board-first','workshop','storage','inn-open','routes-clock'])])
    sheet('return',[('bell-ready','旧门 · 本房可敲铃'),('bell-used','敲铃后 · 隐去提示'),('retry','战败 · 仅重练本房'),('return','通关 · 保存并回镇')])
    sheet('lamps',[('lamp-gate','桥路 · 普通通关'),('lamp-rescue-bridge','桥路 · 救援完成'),('lamp-gate-clock','钟路 · 普通通关'),('lamp-rescued','钟路 · 救援完成')])

def windows():
    data={}
    for k,W,H in [('gate52',1024,768),('board-hidden',1920,1200),('open-clock',1680,720),('bridge-confirm',1024,768),('routes-clock',640,360)]:
        s=min(W/1280,H/720)
        w,h=round(1280*s),round(720*s)
        x,y=(W-w)//2,(H-h)//2
        out=Image.new('RGB',(W,H))
        source=Image.open(OUT/'preview'/f'{k}.png')
        out.paste(source.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        f=f'{k}-{W}x{H}.png'
        out.save(CHECK/f)
        data[f]=dict(viewport=[x,y,w,h],scale=s,bodyPx=18*s)
    return data

def literals():
    cs=ROOT/'Assets/Scripts/Adventure/M3TownHud.cs'
    strings=re.findall('"([^"\\n]+)"',cs.read_text('utf-8-sig'))
    lines=[next(t for t in strings if t.startswith(s)) for s in ('确认后将','沿用 M1','只列出当前','主线：','药炉与','只重练当前首领')]
    p=Page('literal-stress',Image.new('RGBA',view,P['well']))
    p.text(36,22,1192,'原 HUD 长文 · 设计宽与窄栏换行','title','brass')
    for i,s in enumerate(lines):
        y=90+100*i
        p.text(36,y,180,str(measure(s))+' px','heading','aqua')
        p.tile('tooltip',228,y-8,996,96)
        p.text(260,y,660,s,lines=3)
    im=Image.alpha_composite(p.bg,p.chrome)
    im.alpha_composite(p.ink)
    im.convert('RGB').save(CHECK/'long-copy.png')
    return screens.pop(p.name)['runs']

def report():
    long=literals()
    stats={'screens':len(screens),'pillow':pillow,'contract':SPEC['version'],'windows':windows(),'longCopy':long}
    assert len(sites)==9 and len(routes)==3 and len(areas)==3
    for choice,route in [('unselected',''),('bridge','sentry_route'),('clock','bell_gate')]:
        p=screens['routes-'+choice]
        assert p['routes']==['mountain_trial']+([route] if route else [])
        if route: assert p['teleport']=='teleport.'+routes[route]['Area']
    for k,p in screens.items():
        if 'canConfirm' in p:
            can=(p['choice']=='unselected' and p['have']==1)
            assert p['canConfirm']==can and (p['buttons'][-1][1]=='danger')==can
        strings=''.join(r['text'] for r in p['runs'])
        if k!='board-hidden': assert not any(t in strings for t in ['点灯人','传闻已解','整条街灯火'])
        else: assert '点灯人获救' in strings
        assert '▶' not in strings
        for icon,x,y,w,h in p['icons']:
            assert not any(collide([x,y,w,h],s['box']) for s in p['runs']),(k,icon)
        assert Image.open(OUT/'preview'/f'{k}.png').size==view
    runs=[r for p in screens.values() for r in p['runs']]
    stats['textLines']=len(runs)
    chars=''.join(sorted(set(''.join(r['text'] for r in runs+long))))
    stats['characters']=len(chars)
    stats['fonts']=[coverage(FACE/file,0,chars) for file in ('msyh.ttc','msyhbd.ttc')]
    assert not any(f['missing'] for f in stats['fonts'])
    for f in (OUT/'layers').glob('*.png'):
        assert Image.open(f).getextrema()[3]==(0,255),f.name
    stats['inputs']={str(path.relative_to(ROOT)):digest(path) for path in [
        *sorted((ROOT/'Config').glob('World*.csv')),ROOT/'Assets/Scripts/Adventure/M3TownHud.cs',hero_path,
        U1/'ui.json',U1/'png/selected.png',U3/'workshop.png',U3/'storage.png',
        *(I2/f'{k}.png' for k in [*routes,'experience','hp','mp']),ASM/'runtime-manifest.json',
        TREE/'hud-trial/results.json',TRIAL/'walk.tsv',TRIAL/'hud.tsv']}
    for name,doc in [('report',stats),('layout',screens)]:
        (CHECK/f'{name}.json').write_text(json.dumps(doc,ensure_ascii=False,indent=1),'utf-8')
    print(stats['screens'],len(runs),len(chars), 'checks passed')

if __name__=='__main__':
    build()
    report()
    sheets()
