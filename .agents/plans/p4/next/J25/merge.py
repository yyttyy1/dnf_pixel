"""J25 offline integration. Operate only on a new private copy of the frozen J23 input."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, re, runpy, shutil, subprocess, tempfile, zipfile

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3]/'tmp'
BASE = TEMP/'p4-j23'
WORK = TEMP/'p4-j25'
PROJECT = WORK/'Project'
PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
WIRED = '5e03b344569af060a967cc3dce60fc2d8cd939e3182067bbe35b6fcbb7404c28'
FINAL = '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'
PATCHES = ('J25.patch','Skills/Skills.patch','Trial/trial.patch','Echo/Echo.patch','Guide/Guide.patch')
spec = importlib.util.spec_from_file_location('j16', HERE.parent/'J16/merge.py')
tools = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tools)
digest, files, store, read, require = tools.digest, tools.files, tools.store, tools.read, tools.require


def check_base():
    source = BASE/'candidate.sha256'
    require(digest(source) == PIN, source)
    base = read(source)
    require(len(base) == 1994 and files(BASE/'Project') == base, 'J23 inputs changed')
    return base


def prepare(folder=PROJECT):
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK and folder.parent == WORK and not folder.exists(), folder)
    base = check_base()
    folder.mkdir()
    for name in tools.INPUT:
        shutil.copytree(BASE/'Project'/name, folder/name)
    require(files(folder) == base, 'J23 copy differs')
    store(WORK/'source.sha256', base)
    if folder == PROJECT:
        with zipfile.ZipFile(WORK/'rollback-j23.zip', 'x') as archive:
            for path in sorted(base):
                archive.write(folder/path, path)


def compile_at(folder=PROJECT):
    tools.RT = folder/'Assets/Campaign/Runtime'
    tools.WORK = WORK if folder == PROJECT else WORK/(folder.name+'-check')
    tools.WORK.mkdir(exist_ok=True)
    tools.compile_campaign()


def run(*args, cwd=PROJECT):
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TEMP=str(WORK), TMP=str(WORK), PYTHONUTF8='1')
    subprocess.run(args, cwd=cwd, env=env, check=True)


def patch(path, folder=PROJECT, reverse=False):
    print('Reverse' if reverse else 'Apply', path, flush=True)
    args = ['git','apply','--no-index','--whitespace=error']
    if reverse: args.append('--reverse')
    run(*args, '--check', path, cwd=folder)
    run(*args, path, cwd=folder)


def wire(folder=PROJECT):
    require(files(folder) == check_base(), 'Clean J23 needed')
    patch(HERE/PATCHES[0], folder)
    store(WORK/'wired.sha256', files(folder))
    require(digest(WORK/'wired.sha256') == WIRED, 'Main integration patch mismatch')


def join(folder=PROJECT):
    require(digest(WORK/'wired.sha256') == WIRED and files(folder) == read(WORK/'wired.sha256'), 'Expected J25 main patch only')
    for item in PATCHES[1:]:
        patch(HERE/item, folder)
    for flags in (['--verify'], ['--tables', '--verify']):
        run('node', 'Tools/export-campaign.mjs', *flags, cwd=folder)
    run('node', 'Tools/export-config.mjs', '--check', cwd=folder)
    compile_at(folder)


def check_version():
    require(digest(WORK/'candidate.sha256') == FINAL, 'Candidate version')
    expected = read(WORK/'candidate.sha256')
    require(len(expected) == 1998 and files(PROJECT) == expected, 'J25 changed')
    return expected


def verify():
    expected = check_version()
    base = check_base()
    require(digest(WORK/'source.sha256') == PIN and {**base, **read(HERE/'changes.sha256')} == expected, 'Delta mismatch')
    with zipfile.ZipFile(WORK/'rollback-j23.zip') as archive:
        require(sorted(archive.namelist()) == sorted(base), 'Rollback list mismatch')
        for item,key in base.items():
            require(hashlib.sha256(archive.read(item)).hexdigest() == key, item)
    require(read(HERE/'patches.sha256') == {i:digest(HERE/i) for i in PATCHES}, 'Inputs changed')
    guid = {}
    for asset in (PROJECT/'Assets').rglob('*'):
        if asset.suffix == '.meta':
            require(asset.with_suffix('').exists(), asset)
            continue
        path = asset.with_name(asset.name+'.meta')
        key, = re.findall(rb'(?m)^guid: ([0-9a-f]{32})\r?$', path.read_bytes())
        require(key not in guid, path)
        guid[key] = asset
    scene = (PROJECT/'Assets/Scenes/Campaign.unity').read_bytes()
    refs = set(re.findall(rb'guid: ([0-9a-f]{32}), type: [^0]', scene))
    require(refs <= guid.keys(), 'Missing scene references')
    data, = re.findall(rb'combatConfig: .*guid: ([0-9a-f]{32})', scene)
    require(guid[data] == PROJECT/'Assets/Data/Campaign.json', 'Campaign config binding')
    print('Verified J23, rollback, J25, patched files,',len(guid),'GUIDs and',len(refs),'scene bindings')


def reproduce():
    # Verification replays the five patches on a new, independent J23 copy.
    verify()
    folder = Path(tempfile.mkdtemp(prefix='rebuild-',dir=WORK))
    print(folder, flush=True)
    with zipfile.ZipFile(WORK/'rollback-j23.zip') as archive:
        archive.extractall(folder)
    wire(folder)
    join(folder)
    current = files(folder)
    require(current == read(WORK/'candidate.sha256'), 'Rebuild differs')
    store(folder.parent/(folder.name+'-check')/'rebuilt.sha256', current)
    for name in reversed(PATCHES):
        patch(HERE/name, folder, reverse=True)
    require(files(folder) == read(WORK/'source.sha256'), 'Patch reversal differs from original')
    print('Independent forward and reverse checks passed')


def extras():
    # The fixture code belongs to each package. Results stay in J25's sandbox.
    manifest = check_version()
    case = Path(tempfile.mkdtemp(prefix='joined-',dir=WORK))
    print(case,flush=True)
    store(case/'source.sha256',manifest)
    compile_and_run = runpy.run_path(str(HERE.parent/'G08/check.py'))['compile_and_run']
    for branch in ('Guide','Skills'):
        folder = case/branch
        items = {k:v for k,v in manifest.items() if k=='Assets/Data/Campaign.json' or k.endswith('.cs') and
                 k.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))}
        for k,v in items.items():
            path = folder/k
            path.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(PROJECT/k,path)
            require(digest(path) == v, path)
        shutil.copyfile(HERE/branch/'Check.cs',folder/'Check.cs')
        store(folder/'inputs.sha256',{**items,'Check.cs':digest(folder/'Check.cs')})
        compile_and_run(folder)
    require(digest(case/'Guide/lessons.tsv') == digest(HERE/'Guide/lessons.tsv'), 'Guide output changed')
    echo = runpy.run_path(str(HERE/'Echo/check.py'))
    target = case/'Echo'
    echo['compile_check'](PROJECT, (case/'source.sha256').read_bytes(), target)
    outputs = echo['play'](target,'record','joined')
    require(outputs == echo['play'](target,'play','joined') == (HERE/'Echo/evidence/joined/outputs.sha256').read_bytes(), 'Echo replays differ')
    (target/'outputs.sha256').write_bytes(outputs)
    require(files(PROJECT) == manifest, 'Candidate changed during checks')
    print('Three integrated checks PASS')


def check_seats():
    manifest = check_version()
    folder = Path(tempfile.mkdtemp(prefix='seats-', dir=WORK))
    print(folder, flush=True)
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = tools.EDITOR/'Data/Managed/UnityEngine'
    inputs = [p for p in manifest if p.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and p.endswith('.cs')]
    shutil.copyfile(PROJECT/'Assets/Data/Campaign.json', folder/'Campaign.json')
    shutil.copyfile(HERE/'SeatCheck.cs', folder/'SeatCheck.cs')
    flags = ['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:SeatCheck.dll']
    flags.extend(f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll')))
    flags.extend(f'"{PROJECT/p}"' for p in inputs)
    flags.append('SeatCheck.cs')
    (folder/'test.rsp').write_text('\n'.join(flags), encoding='utf-8-sig')
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (folder/'SeatCheck.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    run('dotnet', csc, '/noconfig', '@test.rsp', cwd=folder)
    test = subprocess.run(['dotnet', 'SeatCheck.dll'], cwd=folder, stdout=subprocess.PIPE)
    test.check_returncode()
    (folder/'result.txt').write_bytes(test.stdout)
    print(test.stdout.decode().strip())
    store(folder/'inputs.sha256', {**{p:manifest[p] for p in inputs},'Campaign.json':digest(folder/'Campaign.json'),
                                 'SeatCheck.cs':digest(folder/'SeatCheck.cs')})


if __name__ == '__main__':
    menu = {'prepare':prepare, 'wire':wire, 'join':join, 'compile':compile_at, 'seats':check_seats,
            'verify':verify, 'extras':extras, 'reproduce':reproduce}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=menu)
    menu[parser.parse_args().step]()
