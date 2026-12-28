"""Private Win64 child window, real IMGUI clicks, QA-only Escape via the input adapter."""
import argparse, hashlib, inspect, json, os, re, shutil, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SOLO = HERE.parents[1]
sys.path[:0]=[str(SOLO/'BattleFilm'),str(SOLO/'WalkQA')]
from capture import qa, check, digest, replace, load_manifest, snapshot, fingerprint, SEED, SEED_HASH
import native, graphics
from native import w

OUT=qa.TMP/'polish-market06/mouse'
BASE=OUT.parent/'qa04'
CASE=qa.TMP/'polish-build/run-polish04'
RAW='0ab2d1ab4c98803b2f5e5754b018d59aa7f6a7e7e4e5cd8794741447e6113db4'

def instrument(driver):
    start=driver.index('        void LateUpdate()')
    end=driver.index('        void StepTest()',start)
    return driver[:start]+(HERE/'Pointer.cs').read_text(encoding='utf8')+'\n'+driver[end:]

def compile_case(case,run):
    check(case==case.resolve(strict=True) and case.parent==qa.TMP/'polish-join06' and case.name.startswith(('freeze-','preview-')),case)
    check(digest(Path(qa.__file__))=='be0cd156df10d23e1364e1825ba7e52427a79f657f18b7475910d7a2698c2190','compiler changed')
    src=inspect.getsource(qa.compile_driver)
    src=replace(src,"ref = TMP/'p4-solo-player/Summon/solo-iyz8v0g1/Project' if rehearsal else project","ref = CASE/'Project'")
    src=replace(src,"    if full:\n        from pages import patch_pages","    full=False\n    if full:\n        from pages import patch_pages")
    src=replace(src,"(run/'SoloDriver.cs').write_text(driver,encoding='utf8')","(run/'SoloDriver.cs').write_text(instrument(driver),encoding='utf8')")
    env=dict(vars(qa),CASE=CASE,instrument=instrument)
    exec(src,env)
    info=env['compile_driver'](case/'Project',run,True)
    pinned=load_manifest(case/'runtime.sha256')
    sources=json.loads((run/'sources.json').read_bytes())
    check(sources=={k:v for k,v in pinned.items() if k.endswith('.cs')}, 'incorrect source list')
    info.update(case=case.name,manifest=digest(case/'runtime.sha256'),script=digest(Path(__file__)),probe=digest(HERE/'Pointer.cs'))
    return info

def prepare(run,info):
    check(digest(CASE/'raw.sha256')==RAW==json.loads((CASE/'validated.json').read_bytes())['raw.sha256'],'unexpected player')
    check(BASE==BASE.resolve(strict=True) and run.parent==OUT==OUT.resolve(strict=True),BASE)
    orig=load_manifest(CASE/'raw.sha256')
    src=BASE/'Player'
    player=run/'Player'
    copied={}
    for f in src.rglob('*'):
        check(f==f.resolve() and not f.is_symlink(),f)
        if not f.is_file(): continue
        key=f.relative_to(src).as_posix()
        dst=player/key
        dst.parent.mkdir(parents=True,exist_ok=True)
        if key=='Campaign_Data/resources.assets.resS':
            # This texture stream belongs to the disposable QA copy, never the original build.
            os.link(f,dst)
            copied[key]=orig[key]
        elif key=='Campaign_Data/Managed/DnfPixel.Campaign.dll':
            shutil.copyfile(run/'DnfPixel.Campaign.dll',dst)
            copied[key]=digest(dst)
        else:
            shutil.copyfile(f,dst)
            copied[key]=digest(dst)
    check(set(copied)=={k for k in orig if 'DoNotShip' not in k},'file set mismatch')
    data=player/'Campaign_Data'
    _,old=(data/'app.info').read_bytes().splitlines()
    new=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(old)]
    check(old.startswith(b'QA') and new!=old, 'need disposable source')
    for f in [data/'app.info',data/'globalgamemanagers']:
        f.write_bytes(replace(f.read_bytes(),old,new))
        copied[f.relative_to(player).as_posix()]=digest(f)
    check({k for k in copied if copied[k]!=orig[k]}=={'Campaign_Data/'+x for x in ('app.info','globalgamemanagers','Managed/DnfPixel.Campaign.dll')},'unexpected player difference')
    info.update(raw=RAW,qaIdentity=new.decode('ascii'),copy=fingerprint(copied),seed=SEED_HASH)
    check(fingerprint(snapshot(SEED))==SEED_HASH,'seed changed')
    qa.seed(run,SEED)
    (run/'Local').mkdir()
    (run/'inputs.json').write_text(json.dumps(info,indent=2),encoding='utf8')

def play(run,info):
    log=run/'native.log'
    trace=run/'actions.jsonl'
    ctx={'due':None,'step':None,'proc':None,'state':None,'pending':None}
    tests=scenario()
    def probe(proc,child,ui):
        if ctx['due'] is None:
            if not log.is_file() or ' QA_POINTER ' not in log.read_text(encoding='utf8',errors='replace'): return
            ui.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
            ctx.update(proc=proc,child=child,due=time.perf_counter()+1.3)
            info.update(pid=proc.pid,hwnd=child)
        check(ctx['proc']==proc and ctx['child']==child,'unexpected Unity window')
        if time.perf_counter()<ctx['due']: return
        if ctx['step']=='end': raise RuntimeError('player did not close')
        delay,action,param=ctx['pending'] or tests.send(ctx['state'])
        ctx['state']=None
        ctx['step']=action
        if action=='shot':
            name,expected=param
            rows=re.findall(' QA_POINTER (.+)',log.read_text(encoding='utf8',errors='replace'))
            state=dict(pair.split('=',1) for pair in rows[-1].split())
            if not ctx['pending']: ctx['until']=time.perf_counter()+30
            if time.perf_counter()<ctx['until'] and any(state[k]!=str(v) for k,v in expected.items()):
                ctx['pending']=(delay,action,param)
                ctx['due']=time.perf_counter()+.12
                return
            if ctx['pending'] and not ctx.get('ready'):
                ctx['due']=time.perf_counter()+.21
                ctx['ready']=True
                return
            ctx.update(pending=None,ready=False)
            param=name
            frame=native.screenshot(child,True)
            if frame.getcolors(64) is not None:
                ctx.update(pending=(delay,action,(name,expected)),due=time.perf_counter()+.35)
                return
            check(frame.size==(1280,720),'wrong frame size')
            path=run/(param+'.png')
            frame.save(path,compress_level=2)
            ctx['state']=state
            print(param,state['atlas'],state['gold'],state['ore'],state['mode'],state['qty'],flush=True)
        elif action=='end': check(ui.PostMessageW(child,0x10,0,0),'close')
        elif action=='esc':
            pending=run/'next-input.txt'
            pending.write_text('Esc',encoding='ascii')
            pending.rename(run/'escape.txt')
        else:
            x,y=param
            check(ui.PostMessageW(child,{'move':0x200,'press':0x201,'lift':0x202}[action],int(action=='press'),x+(y<<16)),param)
        with trace.open('a',encoding='utf8') as f:
            f.write(json.dumps(dict(now=time.perf_counter(),action=action,param=param,state=ctx['state']))+'\n')
        ctx['due']=time.perf_counter()+delay
    check(digest(Path(graphics.__file__))=='630c6764041c6e5a8d29dfc01bb6982892542a584cedfb717e3bed38558028e8','host changed')
    src=inspect.getsource(graphics.graphics)
    src=replace(src,'if not visible: ui.ShowWindowAsync(child,4)','if not visible: ui.ShowWindowAsync(child,4)\n                        else: probe(proc, child, ui)')
    src=replace(src,'time.monotonic()+240','time.monotonic()+1500')
    env=dict(vars(graphics),probe=probe)
    exec(src,env)
    env['graphics'](run/'Player/Campaign.exe',log,dict(P4_SOLO_TEST='marketmouse',P4_SOLO_NAME='独行实测',P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local')))
    text=log.read_text(encoding='utf8',errors='replace')
    check('Exception' not in text and 'POINTER FAIL' not in text and 'Direct3D 11' in text and ctx['step']=='end',log)
    check(fingerprint(snapshot(SEED))==SEED_HASH and not (run/'Local/DnfPixel').exists(),'isolation')
    check(fingerprint(snapshot(run/'Player'))==info['copy'],'copy changed')
    info.update(shots=len(list(run.glob('*.png'))),exit=ctx['proc'].returncode)
    (run/'report.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    manifest=run/'evidence.sha256'
    manifest.write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(run.iterdir()) if p.is_file()),encoding='utf8')
    print('PASS',info['shots'],digest(manifest),flush=True)

def scenario():
    def shot(name,**expected):
        state=yield .015,'shot',(name,expected)
        expected['pause']=False
        check(all(str(v)==state[k] for k,v in expected.items()),(name,expected,state))
        return state
    def click(name,point,**expected):
        if point=='Esc': yield .35,'esc',None
        else:
            yield .06,'move',point
            yield .12,'press',point
            yield .11,'lift',point
            yield (1.7 if point in (ok,auction) else .30),'move',(962,122)
        return (yield from shot(name,**expected))
    def shield(name,coord,before):
        state=yield from click(name,coord)
        check(state==before,(name,'unintended input',before,state))
    left=(633,311); right=(823,311); maxqty=(925,311); back=(640,482); ok=(888,482)
    ore=(470,286); first=(764,248); auction=(190,432); ret=(1110,95)
    money=dict(gold=540,ore=12)
    yield from shot('01-street',atlas='Closed',**money)
    yield from click('02-book',(1165,45),atlas='Guide',**money)
    yield from click('03-shop',(182,485),atlas='HubShop',dialog=False,**money)
    # Capture the existing selected tab while hovering and holding it; it must stay on the same shelf.
    yield .25,'move',(381,230)
    yield from shot('03a-tab-hover',atlas='HubShop',dialog=False,item='iron_ore',**money)
    yield .25,'press',(381,230)
    yield from shot('03b-tab-pressed',atlas='HubShop',dialog=False,item='iron_ore',**money)
    yield .22,'lift',(381,230)
    yield .25,'move',ore
    yield from shot('04-hover',dialog=False,**money)
    s=yield from click('05-select',ore,dialog=True,item='iron_ore',quantity=1,max=3,**money)
    yield from shield('06-other-slot',(1058,286),s)
    yield from shield('07-sidebar',auction,s)
    yield from shield('08-return',ret,s)
    yield from click('09-plus',right,quantity=2,dialog=True,**money)
    yield from click('10-minus',left,quantity=1,dialog=True,**money)
    s=yield from click('11-stock',maxqty,quantity=3,dialog=True,**money)
    yield from shield('12-upper-bound',right,s)
    yield from click('13-cancel',back,dialog=False,**money)
    yield from click('14-select',ore,dialog=True,quantity=1,**money)
    yield from click('15-esc','Esc',atlas='HubShop',dialog=False,**money)
    yield from click('16-open',ore,dialog=True,quantity=1,**money)
    yield from click('17-pair',right,dialog=True,quantity=2,**money)
    money=dict(gold=492,ore=14)
    yield from click('18-buy',ok,dialog=False,**money)
    yield from click('19-gift-list',(717,229),gifts=True,gift=False,left=4,**money)
    s=yield from click('20-gift',(764,495),gift=True,left=4,**money)
    yield from shield('21-gift-block',auction,s)
    yield from click('22-gift-cancel',back,gift=False,left=4,**money)
    yield from click('23-gift-reopen',(764,495),gift=True,left=4,**money)
    money=dict(gold=472,ore=14)
    yield from click('24-gift-paid',ok,gift=False,left=3,style=0,**money)
    s=yield from click('25-auction',auction,atlas='HubAuction',mode='List',quote=False,auction='Shelf',**money)
    yield .24,'move',first
    yield from shot('26-hover',mode='List',quote=False,**money)
    # Pick a material actually available from this round (inventory/order can differ per seed).
    lots=[row.split(':') for row in s['lots'].split(',')]
    eligible=[i for i,row in enumerate(lots[:5]) if int(row[2])>=2 and int(row[3])>0]
    if not eligible:
        s=yield from click('26-next',(891,512),idx=5,mode='List',quote=False,**money)
        lots=[row.split(':') for row in s['lots'].split(',')]
        eligible=[i-5 for i,row in enumerate(lots) if i>=5 and int(row[2])>=2 and int(row[3])>0]
    i=eligible[0]
    point=(764,248+54*i)
    s=yield from click('27-bid',point,mode='Quantity',qty=1,quote=True,allowed=True,**money)
    yield from shield('28-auction-block',(488,156),s)
    yield from shield('29-auction-rail',(182,332),s)
    yield from shield('30-auction-return',ret,s)
    yield from click('31-raise',right,qty=2,**money)
    yield from click('32-lower',left,qty=1,**money)
    yield from click('33-max',maxqty,qty=s['limit'],**money)
    yield from click('34-auction-cancel',back,mode='List',quote=False,**money)
    yield from click('35-row',point,mode='Quantity',qty=1,**money)
    yield from click('36-auction-esc','Esc',mode='List',atlas='HubAuction',quote=False,**money)
    s=yield from click('37-select',point,mode='Quantity',qty=1,**money)
    row=lots[int(s['idx'])]
    cost=int(row[1])*2
    yield from click('38-double',right,qty=2,buy=472-cost,**money)
    money=dict(gold=472-cost,ore=14+2*(row[0]=='iron_ore'))
    s=yield from click('39-auction-buy',ok,mode='List',quote=False,**money)
    yield from click('40-post',(488,156),auction='Post',mode='List',**money)
    yield from click('41-post-item',first,mode='Quantity',qty=1,**money)
    yield from click('42-post-plus',right,qty=2,**money)
    yield from click('43-price-plus',(823,358),price=10,sell=False,**money)
    posted=dict(gold=money['gold'],ore=money['ore']-2)
    yield from click('44-escrow',ok,auction='Mine',mode='List',orders=1,quote=False,**posted)
    yield from click('45-withdraw',first,mode='Review',orders=1,**posted)
    yield from click('46-withdraw-cancel',back,mode='List',orders=1,quote=False,**posted)
    yield from click('47-withdraw-again',first,mode='Review',orders=1,**posted)
    yield from click('48-returned',ok,mode='List',orders=0,quote=False,**money)
    yield from click('49-close',ret,atlas='Closed',**money)
    yield 8,'end',None

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('case',type=Path)
    p.add_argument('--compiled',type=Path)
    a=p.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(dir=OUT,prefix='probe-'))
    print(folder,flush=True)
    if a.compiled:
        compiled=a.compiled.absolute()
        case=a.case.absolute()
        check(compiled.parent==OUT and compiled.resolve(strict=True)==compiled,compiled)
        check(case.parent==qa.TMP/'polish-join06' and case==case.resolve(strict=True),case)
        info=json.loads((compiled/'inputs.json').read_bytes())
        check(info['manifest']==digest(case/'runtime.sha256') and info['case']==case.name,'different source')
        check(info['probe']==digest(HERE/'Pointer.cs') and info['driver']==digest(compiled/'DnfPixel.Campaign.dll'),'different probe')
        for file in ['DnfPixel.Campaign.dll','sources.json']: shutil.copyfile(compiled/file,folder/file)
        info.update(script=digest(Path(__file__)),compiled=compiled.name)
    else: info=compile_case(a.case.absolute(),folder)
    prepare(folder,info)
    play(folder,info)
