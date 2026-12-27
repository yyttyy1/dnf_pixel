"""Read a WinSword build, compile and run the automated-input driver in a new private folder only."""
from pathlib import Path
import argparse, hashlib, json, re, shutil, struct, subprocess, sys, tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[4] / 'tmp'
OUT = TMP / 'p4-sword-qa'
OLD = HERE.parents[1] / 'Player'
SEED = TMP/'p4-solo-player/close/trial-fag6sw_d/profile-readfinal'
DRIVER = OLD/'close/SoloDriver.cs'
sys.dont_write_bytecode = True
sys.path.insert(0,str(OLD))
from run import digest, check, process, UNITY

def snapshot(root):
    files = {}
    for p in root.rglob('*'):
        check(not p.is_symlink() and not p.is_junction(), p)
        if p.is_file(): files[p.relative_to(root).as_posix()] = digest(p)
    return files

def fingerprint(files):
    return hashlib.sha256('\n'.join(sorted(k+' '+v for k,v in files.items())).encode()).hexdigest()

def probe_list(project, run):
    root = project / 'Assets/Resources'
    rows = []
    for f in sorted((root/'P4').rglob('*.png')):
        with f.open('rb') as image: header = image.read(24)
        check(header.startswith(b'\x89PNG\r\n\x1a\n'),f)
        w,h = struct.unpack('>II',header[16:24])
        rows.append(f'{f.relative_to(root).with_suffix("").as_posix()}\t{w}\t{h}')
    check(len(rows) >= 174, len(rows))
    (run/'textures.tsv').write_text('\n'.join(rows)+'\n',encoding='utf8')
    return len(rows)

def replace(text, old, new):
    check(text.count(old) == 1, old)
    return text.replace(old,new)

def compile_driver(project, run, rehearsal):
    # Rehearsal uses an older platform response file for compiler references only.
    ref = TMP/'p4-solo-player/Summon/solo-iyz8v0g1/Project' if rehearsal else project
    candidates = [f for f in (ref/'Library/Bee/artifacts').glob('*.dag/DnfPixel.Campaign.rsp')
                  if '-define:UNITY_EDITOR\n' not in f.read_text(encoding='utf-8-sig')]
    check(len(candidates)==1,candidates)
    rsp = candidates[0]
    items = rsp.read_text(encoding='utf-8-sig').splitlines()
    sources = [line[1:-1] for line in items if line.startswith('"Assets/') and line.endswith('.cs"')]
    if rehearsal:
        sources = [f.relative_to(project).as_posix() for f in sorted((project/'Assets/Campaign/Runtime').rglob('*.cs'))]
    check(len(sources) > 140 and len(sources)==len(set(sources)),len(sources))
    args = [line.replace('"Library/',f'"{ref.as_posix()}/Library/') for line in items
            if not line.startswith(('-out:', '-refout:', '"Assets/'))]
    check('-define:UNITY_STANDALONE_WIN' in args and '-define:UNITY_EDITOR' not in args, rsp)
    local = [('Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData)',
              'DnfPixel.Adventure.M4Game.TestLocalRoot()')]
    changes = {
        'InputSettingsStore.cs': local, 'ProfileStorage.cs': local,
        'M4Game.cs': [('Application.persistentDataPath','TestUserRoot()')],
        'CampaignHud.cs': [('void OnGUI()\n        {','void OnGUI()\n        {\n            ++passes;')],
        'RosterHud.cs': [('if (!clicked && !(focus && rosterConfirm))',
                          'if (!clicked && !ChooseRosterButton(label) && !(focus && rosterConfirm))')],
        'UnityKeyboardAdapter.cs': [
            ('key != InputKey.None && UnityEngine.Input.GetKeyDown(ToKeyCode(key))','DnfPixel.Adventure.M4Game.TestDown(key)'),
            ('key != InputKey.None && UnityEngine.Input.GetKey(ToKeyCode(key))','DnfPixel.Adventure.M4Game.TestHeld(key)')],
    }
    full = (project/'Assets/Campaign/Runtime/Features/Market/TownHub.cs').exists()
    if full:
        from pages import patch_pages
        patch_pages(changes)
    hashes = {}
    for name in sources:
        file = project/name
        check(file.resolve()==file and file.is_relative_to(project/'Assets'),file)
        hashes[name] = digest(file)
        text = file.read_text(encoding='utf-8-sig')
        if file.name in changes:
            for old,new in changes.pop(file.name): text = replace(text,old,new)
            file = run/file.name
            file.write_text(text,encoding='utf8')
        check('Application.persistentDataPath' not in text and 'SpecialFolder.LocalApplicationData' not in text, name)
        args.append('"'+file.as_posix()+'"')
    check(not changes, list(changes))
    check(digest(DRIVER)=='5a159586407f60a2139829affe9af1ceef48f5f191221975e615f5113adb89ea', DRIVER)
    driver = DRIVER.read_text(encoding='utf-8-sig')
    for old,new in [
        ('Application.isBatchMode && !Application.isEditor','QaMode && !Application.isEditor'),
        ('Application.targetFrameRate=60;', 'Application.runInBackground=true; Application.targetFrameRate=60;'),
        ('if (ageTotal<5) return;', '''if (ageTotal<5) return;
                if (!Application.isBatchMode && phase=="BOOT" && passes<2) { System.Threading.Thread.Sleep(2); return; }'''),
        ('case "TRAIL":','case "TRAIL":\n                    if(age==3 || age%500==0) Trace($"dt={Time.unscaledDeltaTime*1000:F3}ms rt={Time.realtimeSinceStartup:F3} gui={passes} x={game.Trail.X} y={game.Trail.Y} near={game.Trail.Near} paused={controls.Paused} screen={Screen.width}x{Screen.height}");'),
        ('choice="新建角色"', 'choice="新建剑士"'),
        ('roster.CreateCampaign(rosterDraft,rosterClass,config)',
         'roster.CreateCampaign(rosterDraft,CharacterClassCatalog.Swordsman,config)'),
        ('case "BOOT":', 'case "BOOT":\n                    if (task=="textures") { CheckTextures(); return; }'),
        ('case "FIGHT":', 'case "FIGHT":\n                    if (age==1) CheckSceneSprites(false);'),
        ('TrialTest(); return;', 'if (lastStep!=game.Trial.Sample.Step) CheckSceneSprites(true); TrialTest(); return;'),
    ]: driver = replace(driver,old,new)
    if full:
        driver = replace(driver,'CheckSaved(); Go("GATE"); return;',
                         'CheckSaved(); if (!Application.isBatchMode) { StartPages(); return; } Go("GATE"); return;')
        driver = replace(driver,'switch (phase)','if (RunPages()) return;\n            switch (phase)')
        driver = replace(driver,'Finish("reopened"); return;',
                         'if (task=="reopen" && !Application.isBatchMode) VerifyStyle(4); Finish("reopened"); return;')
        shutil.copyfile(HERE/'Pages.cs',run/'Pages.cs')
        args.append('"Pages.cs"')
    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')
    shutil.copyfile(HERE/'Probe.cs',run/'Probe.cs')
    args += ['"SoloDriver.cs"','"Probe.cs"','-out:"DnfPixel.Campaign.dll"']
    (run/'qa.rsp').write_text('\n'.join(args)+'\n',encoding='utf8')
    (run/'sources.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    data = UNITY.parent/'Data'
    with (run/'compile.log').open('wb') as log:
        rc = subprocess.run([data/'NetCoreRuntime/dotnet.exe',data/'DotNetSdkRoslyn/csc.dll','-noconfig','@qa.rsp'],
                            cwd=run,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW).returncode
    if rc: raise RuntimeError((run/'compile.log').read_text(encoding='utf8',errors='replace')[:2000])
    print('compiled',len(hashes),'C# sources; rsp',digest(rsp),flush=True)
    return {'sources':fingerprint(hashes),'rsp':digest(rsp),'driver':digest(run/'DnfPixel.Campaign.dll')}

def prepare_player(package, run, hashes):
    exe, = [p for p in package.glob('*.exe') if (package/(p.stem+'_Data')).is_dir()]
    check(not any(package.glob('CampaignProfile*')),package)
    player = run/'Player'
    original = snapshot(package)
    manifest = package.parents[2]/'raw.sha256'
    if manifest.is_file():
        expected = {name:sha for sha,name in (s.split('  ',1) for s in manifest.read_text(encoding='utf-8-sig').splitlines())}
        check(original==expected,manifest)
        hashes['raw']=digest(manifest)
        print('verified',len(original),'raw files',hashes['raw'],flush=True)
    shutil.copytree(package,player,ignore=shutil.ignore_patterns('*DoNotShip*'),copy_function=shutil.copyfile)
    data = player/(exe.stem+'_Data')
    dll = data/'Managed/DnfPixel.Campaign.dll'
    hashes.update(package=fingerprint(original),exe=digest(exe),campaign=digest(dll))
    shutil.copyfile(run/'DnfPixel.Campaign.dll',dll)
    # Unity's screen/window preferences use the native product name before scripts start.
    # Isolate that identity too; retain exact serialized string lengths in the QA copy.
    info = data/'app.info'
    _, product = info.read_bytes().splitlines()
    check(8 <= len(product) <= 64, 'unexpected product name length')
    tag = ('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(product)]
    for f in [info,data/'globalgamemanagers']:
        f.write_bytes(replace(f.read_bytes(), product, tag))
    copied = snapshot(player)
    check({k for k,v in copied.items() if original.get(k)!=v} == {
        f.relative_to(player).as_posix() for f in (dll,info,data/'globalgamemanagers')},'unexpected changed player files')
    check(all(k in copied or 'DoNotShip' in k for k in original), 'missing file')
    hashes.update(qaIdentity=tag.decode(),copy=fingerprint(copied))
    print('exe',hashes['exe'],'dll',hashes['campaign'],flush=True)
    return player/exe.name

def payload(folder):
    save, = folder.glob('Characters/*/save.json')
    return json.loads(json.loads(save.read_bytes())['payload'])

def seed(run, checkpoint):
    original = snapshot(checkpoint)
    if checkpoint == SEED:
        check(fingerprint(original)=='2c01cd5648780aac0997d041814904189c2314c953f52ee545c09d52199f1dd9',checkpoint)
        dest = run/'Player/CampaignProfile'  # exercise the P74 old-install migration
    else:
        check(checkpoint.parent.parent==OUT and checkpoint.name.startswith('profile-'),checkpoint)
        dest = run/'User/CampaignProfile'
    shutil.copytree(checkpoint,dest)
    check(snapshot(dest)==original,dest)
    return original

def play(run, exe, task, migrated=None, gui=False):
    profile = run/'User/CampaignProfile'
    before = snapshot(profile)
    log = run/(task+'.log')
    (run/'Local').mkdir(exist_ok=True)
    env = {'P4_SOLO_TEST':task,'P4_SOLO_NAME':'独行实测','P4_SOLO_DIR':str(profile),'LOCALAPPDATA':str(run/'Local')}
    if gui:
        from graphics import graphics
        graphics(exe,log,env)
    else: process(exe.parent,exe,['-silent-crashes','-noaudio','-screen-fullscreen','0','-noanalytics'],log,360,env)
    lines = log.read_text(encoding='utf-8-sig',errors='replace').splitlines()
    if gui:
        check(any('Direct3D 11' in s for s in lines) and any(re.search(r'gui=[1-9]',s) for s in lines)
              and not any('no IMGUI' in s for s in lines),log)
        if task=='fresh':
            check([s.split('injected: ')[-1] for s in lines if 'IMGUI button result injected:' in s]
                  == ['新建剑士','下一步','确认创建'], log)
    ok = [s for s in lines if s.startswith('SOLO ') and ' PASS ' in s]
    errors = [s for s in lines if re.search('Exception|SOLO FAIL|Assertion failed|^ERROR:(?! Shader)|Invalid monster atlas|图集不完整|备用绘制',s)]
    check(len(ok)==1 and 'class=swordsman' in ok[0] and not errors,errors[:5] or log)
    check(not (run/'Local/DnfPixel').exists(),'unexpected legacy settings write')
    print(ok[0][:124],flush=True)
    if task == 'textures': return
    if gui and task=='fresh' and (run/'Pages.cs').is_file():
        from pages import verify
        verify(run,lines)
    after = snapshot(profile)
    shutil.copytree(profile,run/('profile-'+task))
    if migrated:
        backup, = (run/'User').glob('CampaignProfile.backup-*')
        check(migrated==snapshot(backup)==snapshot(run/'Player/CampaignProfile'),backup)
        before = migrated
    if ' PASS reopened ' in ok[0]:
        check(len(before)>=5 and before==after,task)
        print(task,len(after),'files unchanged',flush=True)
    else:
        check(any('EXPECT_QUIT adapter=Z' in s for s in lines),task)
    if task=='finale':
        check(set(re.findall(r' cue=(\d):','\n'.join(lines)))==set('012345'),task)
        for key in ('bossTexture=silencer','victory bossHp=0','homecoming=SouthGate'):
            check(any(key in line for line in lines),key)
        previous = payload(run/'profile-readfinal')
        ending = 'ending:ENDGAME_TRIAL'
        flags = previous['world']['worldFlags']
        check(ending not in flags, flags)
        flags.append(ending)
        check(previous==payload(profile),'unexpected ending payload change')
    if task in ('fresh','extend','chapter2','chapter3','chapter4'):
        wins = sum(' wins=' in s and ' TOWN ' in s for s in lines)
        check(wins=={'fresh':1,'extend':3}.get(task,4), (task,wins))
        check(sum(' enemyTextures=' in s for s in lines)>=wins,task)

SUITES = {'textures':'textures', 'first':'fresh reopen', 'summit':'readfinal finale ended',
          'journey':'fresh reopen extend reload deliver readc2 chapter2 readc3 chapter3 readc4 chapter4 readfinal finale ended'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('--package',type=Path)
    parser.add_argument('--play',choices=SUITES)
    parser.add_argument('--gui',action='store_true')
    parser.add_argument('--resume',type=Path,help='private QA snapshot for the journey suite')
    parser.add_argument('--rehearse',action='store_true',help='compile only with existing local platform references')
    a=parser.parse_args()
    project=a.project.resolve()
    check(project.is_relative_to(TMP) and OUT.resolve()==OUT,project)
    check(not a.play or a.package and not a.rehearse, 'running requires the exact build and its matching project')
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=OUT,prefix=(a.play or 'compile')+'-'))
    print(run,flush=True)
    n = probe_list(project,run)
    hashes = compile_driver(project,run,a.rehearse)
    if not a.play: return
    package = a.package.resolve()
    check(not (project/'Temp/UnityLockfile').exists(),project)
    check(package.is_dir() and not OUT.is_relative_to(package),package)
    exe = prepare_player(package,run,hashes)
    hashes.update(textures=n,suite=a.play,source=str(project),packageRoot=str(package))
    (run/'inputs.json').write_text(json.dumps(hashes,ensure_ascii=False,indent=2),encoding='utf8')
    tasks = SUITES[a.play].split()
    legacy = None
    if a.resume:
        path = a.resume.resolve()
        check(a.play=='journey' and path.parent.parent==OUT,path)
        prior=json.loads((path.parent/'inputs.json').read_bytes())
        check(all(prior[k]==hashes[k] for k in ('sources','package','rsp')),path)
        start=path.name.removeprefix('profile-')
        seed(run,path)
        if start=='readfinal': shutil.copytree(path,run/'profile-readfinal')
        tasks=tasks[tasks.index(start)+1:]
        check(tasks, path)
    elif a.play=='summit': legacy=seed(run,SEED)
    for task in tasks:
        play(run,exe,task,legacy if task=='readfinal' else None,a.gui)
    check(fingerprint(snapshot(package))==hashes['package'],'build changed')
    print('package unchanged', hashes['package'],flush=True)

if __name__=='__main__': main()
