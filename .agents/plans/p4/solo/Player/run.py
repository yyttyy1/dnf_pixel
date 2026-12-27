"""Build an offline, isolated copy of the J30 Windows campaign. Python 3.12+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
SRC = TMP / 'p4-j30/Project'
OUT = TMP / 'p4-solo-player'
CACHE = TMP / 'p4-j07/Project/Library/PackageCache'
UNITY = Path('D:/Unity/2022.3.62f3/Editor/Unity.exe')
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def check(cond, note):
    if not cond:
        raise RuntimeError(str(note))

def verify(root):
    manifest = SRC.parent / 'candidate.sha256'
    check(digest(manifest) == PIN, 'wrong candidate')
    files = {name: sha for sha,name in (s.split('  ',1) for s in manifest.read_text(encoding='utf8').splitlines())}
    seen = set()
    for name in ('Assets','Config','Packages','ProjectSettings','Tools'):
        check((root/name).resolve() == root/name, name)
        for p in (root/name).rglob('*'):
            check(not p.is_symlink() and not p.is_junction(), p)
            if p.is_file():
                n = p.relative_to(root).as_posix()
                check(files.get(n)==digest(p), n)
                seen.add(n)
    check(seen==files.keys(), files.keys()-seen)
    print('Verified',len(seen),PIN,root,flush=True)
    return files

def prepare():
    check(OUT.resolve()==OUT and SRC.resolve()==SRC, 'redirected path')
    OUT.mkdir(exist_ok=True,parents=True)
    case = Path(tempfile.mkdtemp(prefix='solo-',dir=OUT))
    print(case,flush=True)
    project = case/'Project'
    for name in verify(SRC):
        dest = project/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(SRC/name,dest)
    verify(project)
    offline(case)
    # Isolate native Unity screen settings and crash data by distinct product ID.
    settings = project/'ProjectSettings/ProjectSettings.asset'
    data = settings.read_bytes()
    check(data.count(b'productName: Dusk Dojo')==1, settings)
    settings.write_bytes(data.replace(b'productName: Dusk Dojo',b'productName: OfflineQA-'+case.name.encode()))
    return case

def offline(case):
    project = case/'Project'
    # Resolve registry packages from a private copy of the local J07 cache.
    deps = json.loads((SRC/'Packages/packages-lock.json').read_bytes())['dependencies']
    pins = {}
    for name, entry in deps.items():
        # Same 24 packages registered on the successful offline build, excluding feature.2d and its graph.
        if name.startswith('com.unity.2d.') or name in {'com.unity.feature.2d','com.unity.collections',
                  'com.unity.burst','com.unity.mathematics','com.unity.modules.tilemap'}:
            continue
        if entry['source'] != 'registry':
            pins[name]=entry['version']
            continue
        cache = CACHE / (name+'@'+entry['version'])
        check(cache.resolve()==cache and cache.is_dir(), cache)
        for p in cache.rglob('*'):
            check(not p.is_symlink() and not p.is_junction(), p)
        dest=case/'pkgs'/cache.name
        shutil.copytree(cache,dest)
        check(json.loads((dest/'package.json').read_bytes())['version']==entry['version'], cache)
        pins[name]='file:../../pkgs/'+cache.name
    check(len(pins)==24,pins)
    (project/'Packages/manifest.json').write_text(json.dumps({'dependencies':pins},indent=2),encoding='utf8')

def process(case, exe, args, log, timeout, extra=None):
    check(not log.exists(), log)
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    env = os.environ.copy()
    env.pop('UNITY_MCP_ALLOW_BATCH',None)
    env.update(HTTP_PROXY='http://127.0.0.1:1',HTTPS_PROXY='http://127.0.0.1:1',NO_PROXY='localhost,127.0.0.1',
               UNITY_NOPROXY='localhost,127.0.0.1',UPM_OFFLINE='true',UNITY_DISABLE_AUTOMATIC_SYSTEM_PROXY='1')
    env.update(extra or {})
    rc = subprocess.run([exe,'-batchmode','-nographics','-logFile',log,*args],cwd=case,
                        env=env,startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW,timeout=timeout).returncode
    print(log,rc,flush=True)
    check(rc==0,log)

def build(case,label):
    project = case/'Project'
    process(project,UNITY,['-quit','-disable-assembly-updater','-projectPath',project,
            '-executeMethod','BuildCampaign.Build','-disablePackageManagerTraces','-noanalytics',
            '-disableManagedDebugger','-disableUnityConnect','-disableUpdateCheck','-silent-crashes'],case/(label+'.log'),900)

def compile_driver(case, dry=False):
    project=case/'Project'
    work=Path(tempfile.mkdtemp(prefix='driver-',dir=case))
    print('driver:',work,flush=True)
    inputs=list((project/'Library/Bee/artifacts').glob('*.dag/DnfPixel.Campaign.rsp'))
    options = [p for p in inputs if ('-define:UNITY_EDITOR\n' in p.read_text(encoding='utf-8-sig')) == dry]
    check(len(options)==1,inputs)
    text=options[0].read_text(encoding='utf-8-sig')
    text='\n'.join(line for line in text.splitlines() if not line.startswith(('-out:', '-refout:')))+'\n'
    files = {
        'Adventure/CampaignHud.cs': [('void OnGUI()\n        {','void OnGUI()\n        {\n            ++passes;')],
        'Features/roster/RosterHud.cs': [('if (!clicked && !(focus && rosterConfirm))', 'if (!clicked && !ChooseRosterButton(label) && !(focus && rosterConfirm))')],
        'Input/UnityKeyboardAdapter.cs': [
            ('key != InputKey.None && UnityEngine.Input.GetKeyDown(ToKeyCode(key))','DnfPixel.Adventure.M4Game.TestDown(key)'),
            ('key != InputKey.None && UnityEngine.Input.GetKey(ToKeyCode(key))','DnfPixel.Adventure.M4Game.TestHeld(key)')]
    }
    for n, replacements in files.items():
        name='Assets/Campaign/Runtime/'+n
        local=work/Path(name).name
        raw=(project/name).read_text(encoding='utf-8-sig')
        for old,new in replacements:
            check(raw.count(old)==1,name)
            raw=raw.replace(old,new)
        local.write_text(raw,encoding='utf8')
        check(text.count('"'+name+'"')==1,name)
        text=text.replace('"'+name+'"','"'+local.as_posix()+'"')
    dll=work/'DnfPixel.Campaign.dll'
    shutil.copyfile(HERE/'SoloDriver.cs',work/'SoloDriver.cs')
    text+=f'"{work.as_posix()}/SoloDriver.cs"\n-out:"{dll.as_posix()}"\n'
    rsp=work/'driver.rsp'
    rsp.write_text(text,encoding='utf8')
    data=UNITY.parent/'Data'
    with (work/'compile.log').open('wb') as log:
        rc=subprocess.run([data/'NetCoreRuntime/dotnet.exe',data/'DotNetSdkRoslyn/csc.dll','-noconfig','@'+str(rsp)],
                          cwd=project,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW).returncode
    if rc:
        print((work/'compile.log').read_text(encoding='utf8',errors='replace')[:2000]); raise RuntimeError('compile failed')
    return dll

def simulate(case,tasks,checkpoint=None):
    original=case/'Project/Builds/Campaign'
    check(not (case/'Project/Temp/UnityLockfile').exists() and 'Build Finished, Result: Success.' in (case/'offline.log').read_text(encoding='utf8',errors='replace'),'need finished build')
    dll=compile_driver(case)
    base=dll.parent/'Player'
    print('player:',base,'driver sha',digest(dll),flush=True)
    check(not (original/'CampaignProfile').exists(),'unexpected profile')
    for f in original.iterdir():
        if 'DoNotShip' in f.name: continue
        base.mkdir(exist_ok=True)
        if f.is_dir(): shutil.copytree(f,base/f.name)
        else: shutil.copyfile(f,base/f.name)
    target=base/'Campaign_Data/Managed/DnfPixel.Campaign.dll'
    print('production DLL',digest(target),'exe',digest(base/'Campaign.exe'),flush=True)
    shutil.copyfile(dll,target)
    profiles=base/'CampaignProfile'
    if checkpoint:
        check(checkpoint.resolve().parent.parent==case and checkpoint.name=='profile-readc2',checkpoint)
        shutil.copytree(checkpoint,profiles)
    errors=[]
    for task in tasks:
        log=base.parent/(task+'.log')
        extras={'P4_SOLO_TEST':task,'P4_SOLO_NAME':'独行实测','P4_SOLO_DIR':str(profiles)}
        process(base,base/'Campaign.exe',['-silent-crashes','-noaudio','-screen-fullscreen','0','-noanalytics'],log,240,extras)
        lines=log.read_text(encoding='utf-8-sig',errors='replace').splitlines()
        errors.extend(f'{task}:{i} {s}' for i,s in enumerate(lines,1) if 'Exception' in s or 'SOLO FAIL' in s)
        check(any('SOLO ' in line and ' PASS ' in line for line in lines),log)
        print('\n'.join(line for line in lines if line.startswith('SOLO ') and (' PASS ' in line or 'IMGUI' in line)),flush=True)
        shutil.copytree(profiles,base.parent/('profile-'+task))
    if errors:
        print('Runtime exceptions despite completed checkpoints:',*errors,sep='\n',flush=True)
    return errors

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--built',help='name of a previously prepared private build')
    args=parser.parse_args()
    if not args.built:
        case = prepare()
        build(case,'offline')
    else:
        case=OUT/args.built
        check(case.resolve().parent==OUT and case.name.startswith('solo-'),case)
    errors=simulate(case,['fresh','reopen','extend','reload','deliver','readc2','chapter2','readc3'])
    verify(SRC)
    check(not errors,errors)
