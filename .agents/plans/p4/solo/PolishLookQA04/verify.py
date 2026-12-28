"""Replay saved first wins and chapter completions in isolated Win64 QA copies."""
from pathlib import Path
import argparse, inspect, json, re, shutil, sys, tempfile
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/'BattleFilm'))
from capture import qa, graphics, check, digest, replace, snapshot, fingerprint, load_manifest
from fast import from_trial

OUT=qa.TMP/'polish-lookqa04'
BUILD=qa.TMP/'polish-build'
PREVIEW=qa.TMP/'polish-join03'
OLD='6d0429339bcb8b3e51347d6621a5b6ed3de2ac6a7297891e4674c81cfaea4007'
JOIN='08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916'
SEEDS={
    'route':('trial-n410d443/profile-reopen','62cae948a57373d37ea5c7a02784afe137a6855d7cdaea353db9b462f2ef163a'),
    'all':('rewards-gbvpu280/profile-extend','3bb66f080a75fbaacbd2a48d8a86dbd960b85a5c7a9cd5567fcc2d781c030157')}

def compile_probe(project,run,reference):
    check(digest(Path(qa.__file__))=='be0cd156df10d23e1364e1825ba7e52427a79f657f18b7475910d7a2698c2190',qa.__file__)
    check(digest(Path(graphics.__file__))=='630c6764041c6e5a8d29dfc01bb6982892542a584cedfb717e3bed38558028e8',graphics.__file__)
    src=inspect.getsource(qa.compile_driver)
    src=replace(src,' if rehearsal else project',' if rehearsal else reference')
    src=replace(src,'    if rehearsal:','    if project != reference:')
    src=replace(src,'    if full:\n        from pages import patch_pages','    full=False\n    if full:\n        from pages import patch_pages')
    src=replace(src,'    hashes = {}', '''    changes['M4Game.cs'] += [
        ('world.Frame(Time.unscaledDeltaTime * 1000f,false);','world.Frame((task=="mouse" ? Time.unscaledDeltaTime : Time.deltaTime) * 1000f,false);'),
        ('TickReport(Time.unscaledDeltaTime);','TickReport(task=="mouse" ? Time.unscaledDeltaTime : Time.deltaTime);')]
    changes['ReportHud.cs']=[('int style = DigitStyles.Current(game.P);', 'int style = DigitStyles.Current(game.P); RecordDigits(style);')]
    hashes = {}''')
    src=replace(src,"    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')",'''    driver=replace(driver,'Application.targetFrameRate=60; if (regional) Time.captureFramerate=30;', 'QualitySettings.vSyncCount=0; Application.targetFrameRate=-1; Time.captureFramerate=60;')
    driver=replace(driver,'            if (stopped) return;', '            if (stopped) return; if(task=="mouse") { MenuReport(); return; }')
    driver=replace(driver,'phase!="FIGHT" && phase!="TRIAL"','phase!="FIGHT" && phase!="TRIAL" && phase!="LOOKFIGHT"')
    driver=replace(driver,'                StepTest();','                InspectInput();')
    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')
    shutil.copyfile(extra/'Inspect.cs',run/'Inspect.cs')
    look=(extra/'Look.cs').read_text(encoding='utf8')
    look=replace(look, 'game.P.gold==60-DigitStyles.Price','game.P.gold==60-(task=="default" ? 0 : DigitStyles.Price)')
    (run/'Look.cs').write_text(look,encoding='utf8')
    args += ['"Inspect.cs"','"Look.cs"']''')
    scope=dict(vars(qa),reference=reference,extra=HERE)
    exec(src,scope)
    return scope['compile_driver'](project,run,False)

def execute(case,raw,preview,mode,existing=None):
    project=case/'Project'
    package=project/'Builds/Campaign'
    check(case.resolve(strict=True)==case and case.parent==BUILD and not (project/'Temp/UnityLockfile').exists(),case)
    check(digest(case/'raw.sha256')==raw,'wrong player')
    index=case/'inputs.sha256'
    sources=project
    if preview:
        check(preview.parent==PREVIEW and preview==preview.resolve(strict=True) and preview.name.startswith('preview-'),preview)
        sources=preview/'Project'; index=preview/'runtime.sha256'
    pinned=load_manifest(index)
    if not preview:
        check(case.name=='run-polish04' and digest(case/'polish.sha256')==JOIN,'different digit release')
        overlay=load_manifest(case/'polish.sha256')
        check(len(overlay)==37 and all(pinned.get(k.removeprefix('overlay/'))==v for k,v in overlay.items()),'incomplete overlay')
    check(OUT.resolve()==OUT,OUT)
    OUT.mkdir(exist_ok=True)
    run=Path(tempfile.mkdtemp(dir=OUT,prefix=('preview-' if preview else 'trial-')+mode+'-'))
    print(run,flush=True)
    if existing:
        check(existing.parent==OUT and existing.resolve(strict=True)==existing,existing)
        prior=json.loads((existing/'inputs.json').read_bytes())
        check(prior['raw']==raw and prior['inputs']==digest(index) and prior['probes']['Inspect.cs']==digest(HERE/'Inspect.cs'),prior['source'])
        check((existing/'Look.cs').read_text(encoding='utf8')==replace((HERE/'Look.cs').read_text(encoding='utf8'),
            'game.P.gold==60-DigitStyles.Price','game.P.gold==60-(task=="default" ? 0 : DigitStyles.Price)'),'input sequence changed')
        for filename in ['DnfPixel.Campaign.dll','sources.json']:
            shutil.copyfile(existing/filename,run/filename)
        check(digest(run/'DnfPixel.Campaign.dll')==prior['driver'],'different driver')
        hashes={k:prior[k] for k in ('sources','driver','rsp')}
    else: hashes=compile_probe(sources,run,project)
    manifest=json.loads((run/'sources.json').read_bytes())
    check(manifest=={k:v for k,v in pinned.items() if k.startswith('Assets/Campaign/Runtime/') and k.endswith('.cs')},'source mismatch')
    exe=from_trial(existing,run,hashes) if existing else qa.prepare_player(package,run,hashes)
    check(hashes['raw']==raw,'unexpected raw player')
    first,seed_hash=SEEDS['all' if mode=='all' else 'route']
    seed=qa.TMP/'polish-qa'/first
    check(fingerprint(snapshot(seed))==seed_hash,'changed checkpoint')
    shutil.copytree(seed,run/'User/CampaignProfile')
    hashes.update(script=digest(Path(__file__)),seed=first,seed_hash=seed_hash,source=case.name,inputs=digest(index),
                  preview=preview.name if preview else False,mode=mode,compiler_run=existing.name if existing else run.name,
                  probes={f.name:digest(f) for f in run.glob('*.cs')})
    (run/'inputs.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    print('QA player ready',run,flush=True)
    tasks=['collect','persist'] if mode=='all' else [mode]
    for task in tasks:
        qa.play(run,exe,task,gui=True)
        text=(run/(task+'.log')).read_text(encoding='utf-8-sig',errors='replace')
        check(not re.search('SOLO FAIL|Exception|Shader error|Shader.*not supported|Invalid pass|failed to create',text,re.I),task)
        frames=re.findall(r'LOOK_FRAME (\S+)',text)
        check(frames and len(set(frames))==len(frames),task)
        for title in frames:
            with Image.open(run/(title+'.png')) as im:
                check(im.size==(1280,720) and im.getcolors(64) is None,title)
        if task=='collect':
            awards=re.findall(r'LOOK_DRAW id=(\d) left=(\d) balance=(\d+)',text)
            check(sorted(int(a[0]) for a in awards)==[2,3,4,5] and [int(a[2]) for a in awards]==[100,80,60,40],awards)
            check('LOOK_SEPARATE buyer=5:40:0 other=1:0:4' in text,'role isolation missing')
            check(text.count('IMGUI button result injected: 切换出战')==2,'missing roster round trip')
            print('receipts',awards,flush=True)
        elif mode!='all':
            check('LOOK_CLEAR' in text and 'LOOK_LABEL' in text,'battle missing')
            print(re.search(r'LOOK_CLEAR.*',text).group(),flush=True)
        print(task,'frames',len(frames),flush=True)
        if mode=='all':
            folder=run/('profile-'+task)
            buyer=qa.payload(seed)
            buyer['gold']-=80
            buyer['market']['revision']+=4
            buyer['features'].extend(['digits.own.'+str(i) for i in range(2,6)]+['digits.use.5'])
            other=json.loads(json.loads((seed/'save.json').read_bytes())['payload'])
            other['features'].append('digits.use.1')
            for expected,actual in [(buyer,qa.payload(folder)),(other,json.loads(json.loads((folder/'save.json').read_bytes())['payload']))]:
                for profile in (expected,actual): profile['features'].sort()
                check(expected==actual,('unexpected role save deltas', [k for k in expected if expected[k]!=actual.get(k)]))
            print(task, 'both complete profile payloads verified',flush=True)
    check(fingerprint(snapshot(seed))==seed_hash,'changed seed')
    check(fingerprint(snapshot(package))==hashes['package'] and fingerprint(snapshot(run/'Player'))==hashes['copy'],'player mutated')
    with (run/'evidence.sha256').open('x',encoding='utf8') as out:
        for p in sorted(run.iterdir()):
            if p.is_file() and p.name!='evidence.sha256': out.write(f'{digest(p)}  {p.name}\n')
    print('PASS',mode,run,digest(run/'evidence.sha256'),flush=True)
    return run

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--preview',type=Path)
    group.add_argument('--raw')
    p.add_argument('--reuse',type=Path)
    p.add_argument('--mode',choices=['all','shopmovie','default'],default='all')
    args=p.parse_args()
    case=BUILD/('run-polish01' if args.preview else 'run-polish04')
    execute(case,args.raw or OLD,args.preview.absolute() if args.preview else None,args.mode,args.reuse.absolute() if args.reuse else None)
