"""Reuse the offline build. No editor, project writes or live profiles."""
from pathlib import Path
import shutil, subprocess, sys, tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from run import OUT, UNITY, process, check, digest

case = OUT/'solo-748qzss5'
project = case/'Project'
prev = case/'driver-z13pnfa8'
root = OUT/'close'
src = 'Assets/Campaign/Runtime/Adventure/CombatSliceView.cs'

def snapshot(p):
    return {f.relative_to(p).as_posix(): digest(f) for f in p.rglob('*') if f.is_file()}

def prepare():
    check(root.resolve()==root and case.resolve()==case, root)
    root.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=root,prefix='trial-'))
    print(run, flush=True)
    check(digest(project/src)=='3cae5de6d70dcf03ab311e5dd12a9b82a87559cd83a78f078bce631a5ba40424',src)
    (run/src).parent.mkdir(parents=True)
    shutil.copyfile(project/src,run/src)
    subprocess.run(['git','apply','--whitespace=error',HERE/'CombatSliceView.Dispose.patch'],cwd=run,check=True)
    check(digest(run/src)=='a2c3e2f45c7644ee939dbc171666d5603c26924caafd055a9802e6f68da890f3',src)
    shutil.copyfile(HERE/'SoloDriver.cs', run/'SoloDriver.cs')
    rsp = (prev/'driver.rsp').read_text(encoding='utf-8-sig')
    for f in ['SoloDriver.cs','DnfPixel.Campaign.dll']:
        check(rsp.count((prev/f).as_posix())==1,f)
        rsp=rsp.replace((prev/f).as_posix(), (run/f).as_posix())
    check(rsp.count('"'+src+'"')==1,src)
    rsp=rsp.replace('"'+src+'"','"'+(run/src).as_posix()+'"')
    (run/'driver.rsp').write_text(rsp, encoding='utf8')
    data=UNITY.parent/'Data'
    with (run/'compile.log').open('wb') as log:
        rc=subprocess.run([data/'NetCoreRuntime/dotnet.exe',data/'DotNetSdkRoslyn/csc.dll','-noconfig','@'+str(run/'driver.rsp')],
            cwd=project,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW).returncode
    if rc: raise RuntimeError((run/'compile.log').read_text(encoding='utf8',errors='replace')[:2200])
    origin=project/'Builds/Campaign'
    check(not (origin/'CampaignProfile').exists() and b'OfflineQA-solo-748qzss5' in (origin/'Campaign_Data/app.info').read_bytes(),origin)
    shutil.copytree(origin,run/'Player',ignore=shutil.ignore_patterns('*DoNotShip*'))
    shutil.copyfile(run/'DnfPixel.Campaign.dll',run/'Player/Campaign_Data/Managed/DnfPixel.Campaign.dll')
    return run

def play(start, tasks):
    check(tasks and all(t.isalnum() for t in tasks),tasks)
    run=prepare()
    base=run/'Player'
    profile=base/'CampaignProfile'
    if start!='new':
        source=prev/'profile-readc3' if start=='c3' else root/start
        check(source.resolve()==source and source.name.startswith('profile-') and
              (source.parent==prev or source.parent.parent==root),source)
        shutil.copytree(source,profile)
        check(snapshot(source)==snapshot(profile),source)
    for task in tasks:
        log=run/(task+'.log')
        before=snapshot(profile)
        extras={'P4_SOLO_TEST':task, 'P4_SOLO_NAME':'独行实测','P4_SOLO_DIR':str(profile)}
        process(base,base/'Campaign.exe',['-silent-crashes','-noaudio','-screen-fullscreen','0','-noanalytics'],log,240,extras)
        lines=log.read_text(encoding='utf-8-sig',errors='replace').splitlines()
        ok=[s for s in lines if ' PASS ' in s and s.startswith('SOLO ')]
        errors=[s for s in lines if 'Exception' in s or 'SOLO FAIL' in s or 'Assertion failed' in s]
        check(len(ok)==1 and not errors,errors or log)
        print(ok[0][:120],flush=True)
        shutil.copytree(profile,run/('profile-'+task))
        after=snapshot(profile)
        if ' PASS reopened ' in ok[0]:
            check(after and before==after,task)
            print(task,len(before),'files unchanged',flush=True)

if __name__=='__main__': play(sys.argv[1],sys.argv[2:])
