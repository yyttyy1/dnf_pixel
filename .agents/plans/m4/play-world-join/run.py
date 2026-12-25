"""Build only the local M4 campaign preview. Requires the unmodified 19:42:55 source snapshot."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = HERE.parents[3]
WORK = ROOT / '.agents/tmp/m4-play-world-join'
BASE = WORK.parent / 'm4-play-build-next'
MANIFEST = 'a9e3978808a0460085962e86106ad4ab9cba801ecde110560aa5ad852f5679dd'
VERIFIED = '9ffcec62c63d4760c8cbe1f2bcd139260a51f03655670e16ed7cfb7c0fc4ed9f'
PROJECT = WORK / 'Project'
PLAYER = WORK / 'Player'
UNITY = Path('D:/Unity/2022.3.62f3/Editor/Unity.exe')
DATA = UNITY.parent / 'Data'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path):
    if not path.is_relative_to(WORK) or path.resolve() != path or WORK.resolve() != WORK:
        raise ValueError(f'Not in the isolated workspace: {path}')
    if path.is_file() and path.stat().st_nlink != 1:
        raise ValueError(f'Linked file: {path}')
    return path


def write(path, data):
    checked(path).parent.mkdir(exist_ok=True, parents=True)
    if not path.exists() or data != path.read_bytes():
        path.write_bytes(data)


def fresh():
    checked(WORK).mkdir(exist_ok=True, parents=True)
    if os.path.lexists(PLAYER) or (PROJECT / 'Temp/UnityLockfile').exists():
        raise RuntimeError('Existing Player or busy project. Refusing to overwrite.')


def local_env():
    # Child process only. No registry packages, downloads, Hub or interactive login.
    proxy = 'http://127.0.0.1:9'
    return dict(os.environ, TEMP=str(WORK), TMP=str(WORK), HTTP_PROXY=proxy, HTTPS_PROXY=proxy,
                NO_PROXY='127.0.0.1,localhost', DOTNET_PROCESSOR_COUNT='2', DOTNET_CLI_TELEMETRY_OPTOUT='1',
                M4_PRIVATE_OUTPUT=str(WORK))


def compile_offline():
    refs = [DATA / 'NetStandard/ref/2.1.0/netstandard.dll', *(DATA / 'Managed/UnityEngine').glob('UnityEngine*.dll')]
    args = ['-nologo', '-nostdlib', '-langversion:9', '-target:library', '-out:../Campaign.dll', '-nowarn:0649']
    args.extend('-r:"' + str(d) + '"' for d in refs)
    args.extend(str(p.relative_to(PROJECT)) for p in sorted((PROJECT / 'Assets/Scripts').rglob('*.cs')))
    checked(WORK / 'Campaign.dll')
    write(WORK / 'compile.rsp', '\n'.join(args).encode())
    subprocess.run([DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll', '@../compile.rsp'],
                   cwd=PROJECT, check=True, env=local_env())
    print('PASS Unity Roslyn runtime assembly', flush=True)


def build():
    fresh()
    raw = checked(WORK / 'inputs.json').read_bytes()
    if digest(raw) != VERIFIED:
        raise ValueError('Not the tested merge. Recheck all suites before changing VERIFIED.')
    snapshot = json.loads(raw)
    if snapshot['base'] != MANIFEST:
        raise ValueError('Unexpected base manifest')
    base = (BASE / 'inputs.json').read_bytes()
    if digest(base) != MANIFEST or not json.loads(base)['files'].keys() <= snapshot['files'].keys():
        raise ValueError('Unexpected input files')
    for path in (PROJECT / 'Assets').rglob('*'):
        if checked(path).is_file() and path.relative_to(PROJECT).as_posix() not in snapshot['files']:
            raise ValueError(f'Untracked asset: {path}')
    for name, sha in snapshot['files'].items():
        if digest(checked(PROJECT / name).read_bytes()) != sha:
            raise ValueError(f'Changed since compilation: {name}')
    deps = json.loads((PROJECT / 'Packages/manifest.json').read_bytes())['dependencies']
    for package, version in deps.items():
        desc = DATA / 'Resources/PackageManager/BuiltInPackages' / package / 'package.json'
        if json.loads(desc.read_bytes())['version'] != version:
            raise ValueError(f'Expected built-in package {package} at {version}')
    log = checked(WORK / 'build.log')
    start = subprocess.STARTUPINFO()
    start.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    start.wShowWindow = subprocess.SW_HIDE
    subprocess.run([UNITY, '-batchmode', '-nographics', '-noUpm', '-job-worker-count', '2',
                    '-projectPath', PROJECT, '-logFile', log, '-executeMethod', 'BuildCampaign.Build', '-quit'],
                   cwd=PROJECT, env=local_env(), startupinfo=start, timeout=450, check=True)
    if 'M4 player ready:' not in log.read_text(encoding='utf-8', errors='replace') or not (PLAYER / 'Campaign.exe').is_file():
        raise RuntimeError(f'Missing build result; review {log}')
    with checked(PLAYER / '玩法说明.txt').open('xb') as guide:
        guide.write((HERE / '玩法说明.txt').read_bytes())
    print('PASS Windows standalone:', PLAYER / 'Campaign.exe')



PACKS = {
    'town-nav': {'Adventure/TownWalkV02.cs'},
    'town-hero': {'Adventure/TownMotion.cs'},
    'town-actions': {'Adventure/Campaign.cs', 'Adventure/CampaignTown.cs'},
    'mine-cues': {'Adventure/MineCues.cs'},
    'rift-cues': {'Adventure/RiftCues.cs'},
    'court-cues': {'Adventure/CourtCues.cs'},
    'trial-cues': {'Adventure/TrialCues.cs', 'Adventure/TrialCueHud.cs', 'SoloTrial/TrialCueSignals.cs'},
}

def index(folder):
    return {p.relative_to(folder).as_posix():digest(checked(p).read_bytes()) for p in sorted(folder.rglob('*')) if p.is_file()}

def stage():
    fresh()
    if PROJECT.exists() or (WORK/'stage.json').exists(): raise ValueError('Existing private project')
    raw=(BASE/'inputs.json').read_bytes()
    assert digest(raw)==MANIFEST
    manifest=json.loads(raw)['files']
    observed={}
    for folder in ['Assets','Packages','ProjectSettings']:
        for p in sorted((BASE/'Project'/folder).rglob('*')):
            if not p.is_file(): continue
            name=p.relative_to(BASE/'Project').as_posix()
            if p.resolve()!=p or p.stat().st_nlink!=1: raise ValueError(p)
            data=p.read_bytes()
            value=digest(data)
            if name=='ProjectSettings/ProjectSettings.asset':
                assert value=='dc7d9c2fe7198931be0ff16ccab3464b67750aaa3bf3c7644e892f99fc6bb31a'
            elif name in manifest: assert manifest[name]==value,name
            else: assert name.startswith('Assets/') and name.endswith('.meta'), name
            observed[name]=value
            write(PROJECT/name,data)
    assert observed.keys() >= manifest.keys() and len(observed)==len(manifest)+25
    assert observed==index(PROJECT)
    assets=PROJECT/'Assets'
    scripts=assets/'Scripts'
    steps={}
    for group,scope in PACKS.items():
        patch=runpy.run_path(str(M4/('play-'+group)/'apply.py'))
        before=index(scripts)
        patch['install'](scripts)
        after=index(scripts)
        delta={k:v for k,v in after.items() if before.get(k)!=v}
        assert set(delta)==scope and before.keys()<=after.keys(),delta
        steps[group]=delta
        print('PASS',group,*delta,flush=True)
        if group=='town-nav': masks=patch['red_masks']()
    res=assets/'Resources'/'TownV02'
    for name,data,expected in zip(['broken','repaired'],masks,['a0b220be3c0d','17babeb2e64c'],strict=True):
        assert len(data)==1536*864 and digest(data).startswith(expected)
        write(res/(name+'.bytes'),data)
    from PIL import Image
    layers=ROOT/'.agents/art/maps/dusk-town-rework-v1/production-a/layers-v02/exports'
    for p in layers.glob('town_*.png'):
        with Image.open(p) as img: assert img.size==(1536,864) and img.mode=='RGBA'
        write(res/(p.stem+'.bytes'),p.read_bytes())
    assert len(list(res.glob('town_*.bytes')))==8
    atlas=json.loads((M4/'play-town-hero/resources.json').read_bytes())
    assert len(atlas['pages'])==20
    for item in atlas['pages']:
        p=ROOT/atlas['source']/item['path']
        data=p.read_bytes()
        assert digest(data)==item['sha256'] and len(data)==item['bytes']
        with Image.open(p) as img: assert img.size==(item['width'],item['height'])
        write(res/'Hero'/(p.stem+'.bytes'),data)
    assert len(index(res))==30
    write(WORK/'stage.json',json.dumps(dict(base=MANIFEST,baseline=observed,steps=steps,files=index(PROJECT)),indent=2).encode())
    print('PASS',len(observed),'baseline files, 2 masks + 8 layers + 20 sheets')

if __name__=='__main__':
    if sys.argv[1:]==['--stage']: stage()
    elif sys.argv[1:]==['--build']: build()
    else: raise ValueError('Select --stage (new project only) or --build')
