"""Run the trade checks against a disposable player and a copy of the synthetic C4 profile."""
from pathlib import Path
import inspect,json,sys,tempfile,time,shutil,re,os,hashlib

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BattleFilm'))
from capture import qa,graphics,load_manifest,check,replace,digest,SEED,SEED_HASH,snapshot,fingerprint
OUT=qa.TMP/'polish-tradeqa06'

def fanout(base,run,info):
    # Reuse the verified, read-only texture stream of a disposable capture, never the source player.
    texture='Campaign_Data/resources.assets.resS'
    old=qa.TMP/'polish-flow04/take-27__42l8'
    texture_copy=old/'Player'/texture
    oldbase=qa.TMP/'polish-build/run-polish01'
    previous=json.loads((old/'inputs.json').read_bytes())
    check(previous['raw']==digest(oldbase/'raw.sha256') and previous['source']==oldbase.name,old)
    raw=load_manifest(base/'raw.sha256')
    check(raw[texture]==load_manifest(oldbase/'raw.sha256')[texture] and texture_copy.stat().st_size==1042135168,texture)
    data=run/'Player/Campaign_Data'
    for name,sha in raw.items():
        if 'DoNotShip' in name:continue
        src=base/'Project/Builds/Campaign'/name
        dst=run/'Player'/name
        check(dst.resolve()==dst and dst.is_relative_to(run/'Player'),name)
        dst.parent.mkdir(exist_ok=True,parents=True)
        if name==texture:
            os.link(texture_copy,dst)
        else:
            shutil.copyfile(src,dst)
            check(digest(dst)==sha,name)
    shutil.copyfile(run/'DnfPixel.Campaign.dll',data/'Managed/DnfPixel.Campaign.dll')
    product=(data/'app.info').read_bytes().splitlines()[1]
    tag=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(product)]
    for f in [data/'app.info',data/'globalgamemanagers']:
        f.write_bytes(replace(f.read_bytes(),product,tag))
    check((data/'resources.assets.resS').samefile(texture_copy),texture)
    info.update(qaIdentity=tag.decode(),stream=raw[texture],raw=digest(base/'raw.sha256'))

def private_snapshot(run):
    return [(f.relative_to(run).as_posix(),f.stat().st_size,f.stat().st_mtime_ns) for f in sorted((run/'Player').rglob('*')) if f.is_file()]

def reuse(template,run,info):
    check(template.parent==OUT and template.resolve(strict=True)==template and template.name.startswith('check-'),template)
    base=json.loads((template/'inputs.json').read_bytes())
    check(base['raw']=='0ab2d1ab4c98803b2f5e5754b018d59aa7f6a7e7e4e5cd8794741447e6113db4',template)
    data=run/'Player/Campaign_Data'
    ident=base['qaIdentity'].encode()
    tag=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(ident)]
    for source in (template/'Player').rglob('*'):
        if source.is_dir():continue
        check(source.resolve()==source and not source.is_symlink(),source)
        dest=run/'Player'/source.relative_to(template/'Player')
        dest.parent.mkdir(exist_ok=True,parents=True)
        if dest.name=='DnfPixel.Campaign.dll':shutil.copyfile(run/dest.name,dest)
        elif dest.name in ('globalgamemanagers','app.info'):dest.write_bytes(replace(source.read_bytes(),ident,tag))
        elif source.stat().st_size>4000000:os.link(source,dest)
        else:shutil.copyfile(source,dest)
    info.update(raw=base['raw'],qaIdentity=tag.decode(),previous=template.name)

def build(src,run):
    compiler=inspect.getsource(qa.compile_driver)
    compiler=replace(compiler,"ref = TMP/'p4-solo-player/Summon/solo-iyz8v0g1/Project' if rehearsal else project", "ref = TMP/'polish-build/run-polish04/Project'")
    compiler=replace(compiler,'    if full:\n        from pages import patch_pages','    full=False\n    if full:\n        from pages import patch_pages')
    compiler=replace(compiler,"    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')", '''    driver=replace(driver,'                StepTest();','                DriveTrade();')
    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')
    shutil.copyfile(source,run/'TradeCheck.cs')
    args.append('"TradeCheck.cs"')''')
    scope=dict(vars(qa),source=HERE/'TradeCheck.cs')
    exec(compiler,scope)
    hashes=scope['compile_driver'](src/'Project',run,True)
    pinned=load_manifest(src/'runtime.sha256')
    compiled=json.loads((run/'sources.json').read_bytes())
    check(all(pinned[k]==v for k,v in compiled.items()),'unmatched C# input')
    hashes.update(inputs=digest(src/'runtime.sha256'),source=src.name,seed=SEED_HASH,probe=digest(HERE/'TradeCheck.cs'))
    return hashes

def play(run,mode):
    # Pointer actions go only to the PID-verified child supplied by the project QA harness.
    log=run/(mode+'.log')
    actions=[]
    def pointer(proc,child,ui):
        if not log.is_file():return
        lines=re.findall(r' CLICK (\d+) (\d+) (\d+)',log.read_text(encoding='utf8',errors='replace'))
        if len(lines)==len(actions):return
        index,x,y=map(int,lines[-1])
        check(index==len(actions)+1 and 0<x<1280 and 0<y<720 and proc.poll() is None,'unexpected pointer request')
        w=graphics.wt
        ui.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
        for msg,on in [(0x200,0),(0x201,1),(0x202,0)]:
            check(ui.PostMessageW(child,msg,on,x+(y<<16)),'private child pointer event')
            time.sleep(.14)
        actions.append((index,x,y))
        (run/f'click-{index}').touch(exist_ok=False)
    host=replace(inspect.getsource(graphics.graphics),'if not visible: ui.ShowWindowAsync(child,4)','if not visible: ui.ShowWindowAsync(child,4)\n                        elif enable: pointer(proc,child,ui)')
    host=replace(host,'time.monotonic()+240','time.monotonic()+720')
    scope=dict(vars(graphics),pointer=pointer,enable=mode=='trade')
    exec(host,scope)
    scope['graphics'](run/'Player/Campaign.exe',log,dict(P4_SOLO_TEST=mode,P4_SOLO_NAME='独行实测',P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local')))
    text=log.read_text(encoding='utf8',errors='replace')
    check('Direct3D 11' in text and ' PASS '+mode+' ' in text and not re.search('Exception|SOLO FAIL|Assertion failed',text),log)
    return dict(actions=actions,log=digest(log),passed=re.findall(r' TRADE_PASS (.+)',text))

def run_checks(source):
    src=qa.TMP/'polish-join06'/source
    check(src.resolve(strict=True)==src and src.parent==qa.TMP/'polish-join06' and src.name.startswith(('preview-','freeze-')),src)
    check(OUT.resolve()==OUT,OUT)
    OUT.mkdir(exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix='check-',dir=OUT))
    print(run,flush=True)
    info=build(src,run)
    base=qa.TMP/'polish-build/run-polish04'
    check(digest(base/'raw.sha256')=='0ab2d1ab4c98803b2f5e5754b018d59aa7f6a7e7e4e5cd8794741447e6113db4',base)
    if len(sys.argv)>2: reuse(OUT/sys.argv[2],run,info)
    else: fanout(base,run,info)
    player=private_snapshot(run)
    check(fingerprint(snapshot(SEED))==SEED_HASH,SEED)
    qa.seed(run,SEED)
    (run/'Local').mkdir(exist_ok=True)
    (run/'inputs.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    report={'trade':play(run,'trade')}
    profile=run/'User/CampaignProfile'
    files=snapshot(profile)
    after=qa.payload(profile)
    report.update(gold=after['gold'],revision=after['market']['revision'],profile=fingerprint(files),reload=play(run,'readtrade'))
    check(snapshot(profile)==files and not (run/'Local/DnfPixel').exists(),'save diverged on restart')
    check(fingerprint(snapshot(SEED))==SEED_HASH and private_snapshot(run)==player,'source profile or private player changed')
    (run/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(report,flush=True)

if __name__=='__main__':run_checks(sys.argv[1])
