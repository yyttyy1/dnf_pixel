"""Assemble J23 offline. Run from D:/dnf. No Editor, Player, profile or live project writes."""
from pathlib import Path
import argparse, hashlib, importlib.util, os, re, shutil, subprocess, sys, zipfile

HERE = Path(__file__).resolve().parent
PACKS = HERE.parent
TEMP = HERE.parents[3] / 'tmp'
WORK = TEMP / 'p4-j23'
SOURCE = TEMP / 'p4-j16'
PIN = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'
FINAL = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
STAGE = 'b3a858c23f21c285afeecc1dad311761139f554a399479a4adb00be664fa4006'
PROJECT = WORK / 'Project'
RT = PROJECT / 'Assets/Campaign/Runtime'
spec = importlib.util.spec_from_file_location('j16', PACKS/'J16/merge.py')
j16 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(j16)
files, digest, store, read, require = j16.files, j16.digest, j16.store, j16.read, j16.require


def run(*args, cwd=PROJECT):
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TEMP=str(WORK), TMP=str(WORK), PYTHONUTF8='1')
    subprocess.run(args, cwd=cwd, env=env, check=True)


def checked(items, folder=PROJECT):
    for path, key in items.items():
        require(digest(folder/path) == key, path)
    return items


def patch(path):
    for extra in (['--check'], [], ['--reverse', '--check']):
        run('git', 'apply', '--no-index', '--whitespace=error', *extra, path)


def prepare():
    require(not PROJECT.exists(), 'Requires a new Project directory')
    source = SOURCE/'built-input.sha256'
    require(digest(source) == PIN, source)
    base = read(source)
    require(len(base) == 1924 and files(SOURCE/'Project') == base, 'J16 source differs')
    PROJECT.mkdir()
    for name in j16.INPUT:
        shutil.copytree(SOURCE/'Project'/name, PROJECT/name)
    require(files(PROJECT) == base, 'J16 copy differs')
    store(WORK/'source.sha256', base)
    with zipfile.ZipFile(WORK/'rollback-j16.zip', 'x') as z:
        for name in sorted(base):
            z.write(PROJECT/name, name)
    staged = dict(base)
    for name in ('G50', 'J20', 'J21', 'G08'):
        run(sys.executable, '-B', PACKS/name/'apply.py', PROJECT)
        changes = read(PACKS/name/('Checks/assembled.sha256' if name == 'J21' else 'changes.sha256'))
        # These J21 edits land on J20's modified HUD and recovery-aware M4Game.
        if name == 'J21':
            for item in changes.keys() & read(PACKS/'J20/changes.sha256').keys():
                print('Joint J20/J21 anchor:', item, flush=True)
                changes[item] = digest(PROJECT/item)
        checked(changes)
        staged.update(changes)
    for name in ('J38', 'J57'):
        if name == 'J57':
            patch(PACKS/name/'J57.patch')
        current = {k:v for k,v in read(PACKS/name/('outputs.sha256' if name == 'J38' else 'changes.sha256')).items() if k.startswith('Assets/')}
        for path in files(PACKS/name, ('Assets',)):
            require(path in current and not (PROJECT/path).exists(), path)
            (PROJECT/path).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(PACKS/name/path, PROJECT/path)
        staged.update(checked(current))
    require(staged == files(PROJECT), 'Unexpected upstream delta')
    store(WORK/'staged.sha256', staged)
    require(digest(WORK/'staged.sha256') == STAGE, 'Upstream packages changed')


def meta():
    template = (PROJECT/'Assets/Resources/P4/forge/staves.png.meta').read_text('utf8')
    for asset in (PROJECT/'Assets').rglob('*'):
        target = asset.with_name(asset.name+'.meta')
        if asset.suffix == '.meta' or target.exists():
            continue
        name = asset.relative_to(PROJECT).as_posix()
        guid = hashlib.sha256(('dnf_pixel:J23:'+name).encode()).hexdigest()[:32]
        data = f'fileFormatVersion: 2\nguid: {guid}\n'
        if asset.is_dir():
            data += 'folderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n'
        elif asset.suffix == '.png':
            data = re.sub('guid: [0-9a-f]{32}', 'guid: '+guid, template, count=1)
        else:
            require(asset.suffix == '.cs', asset)
        target.write_bytes(data.encode())


def wire():
    require(digest(WORK/'staged.sha256') == STAGE and files(PROJECT) == read(WORK/'staged.sha256'), 'Expected clean staging copy')
    patch(HERE/'J23.patch')
    shutil.copyfile(HERE/'SummonTownMotion.cs', RT/'Adventure/SummonTownMotion.cs')
    meta()
    for flags in ([], ['--tables'], ['--verify'], ['--tables', '--verify']):
        run('node', 'Tools/export-campaign.mjs', *flags)
    run('node', 'Tools/export-config.mjs', '--check')
    run('node', PACKS/'J16/content.mjs')


def compile_campaign():
    # Reuse J16's Roslyn invocation with only the source and output paths redirected.
    j16.RT, j16.WORK = RT, WORK
    j16.compile_campaign()


def verify():
    require(digest(WORK/'candidate.sha256') == FINAL, 'Unexpected version')
    candidate = read(WORK/'candidate.sha256')
    require(files(PROJECT) == candidate, 'Candidate changed')
    base = read(WORK/'source.sha256')
    require(digest(WORK/'source.sha256') == PIN and files(SOURCE/'Project') == base, 'J16 changed')
    require({**base, **read(HERE/'changes.sha256')} == candidate, 'Delta mismatch')
    with zipfile.ZipFile(WORK/'rollback-j16.zip') as z:
        require(sorted(z.namelist()) == sorted(base), 'Rollback file list mismatch')
        for name,key in base.items():
            require(hashlib.sha256(z.read(name)).hexdigest() == key, name)
    assets = PROJECT/'Assets'
    index = {}
    for asset in assets.rglob('*'):
        if asset.suffix == '.meta':
            require(asset.with_suffix('').exists(), asset)
            continue
        meta_file = asset.with_name(asset.name + '.meta')
        guid, = re.findall(rb'(?m)^guid: ([0-9a-f]{32})\r?$', meta_file.read_bytes())
        require(guid not in index, meta_file)
        index[guid] = asset
    scene = (assets/'Scenes/Campaign.unity').read_bytes()
    refs = set(re.findall(rb'guid: ([0-9a-f]{32}), type: [^0]', scene))
    require(refs <= index.keys(), 'Missing scene references')
    data, = re.findall(rb'combatConfig: .*guid: ([0-9a-f]{32})', scene)
    require(index[data] == assets/'Data/Campaign.json', 'Unexpected config binding')
    print('Verified J16, rollback, J23, delta,', len(index), 'GUIDs and', len(refs), 'scene bindings')


def lock():
    current = files(PROJECT)
    base = read(WORK/'source.sha256')
    require(base.keys() <= current.keys(), 'Deleted J16 inputs')
    store(HERE/'changes.sha256', {k:v for k,v in current.items() if base.get(k) != v})
    store(WORK/'candidate.sha256', current)
    verify()


def evidence():
    verify()
    for branch,count in [('Replay',11), ('Checks',9)]:
        report = HERE/branch/'progress.md'
        manifest = HERE/branch/'evidence.sha256'
        text = report.read_text('utf8')
        require(FINAL in text and digest(manifest) in text, branch+' report version')
        require(len(checked(read(manifest), HERE/branch)) == count, branch+' archive')
    require(digest(HERE/'Replay/evidence/source.sha256') == FINAL, 'Replay input')
    require((HERE/'Checks/checks.txt').read_text('utf8').find(FINAL) >= 0, 'Checks input')
    items = ['merge.py', 'J23.patch', 'SummonTownMotion.cs', 'changes.sha256',
             'Checks/evidence.sha256', 'Replay/evidence.sha256', 'Checks/progress.md', 'Replay/progress.md']
    store(HERE/'evidence.sha256', {k:digest(HERE/k) for k in items})


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    steps = dict(prepare=prepare, wire=wire, compile=compile_campaign, lock=lock, verify=verify, evidence=evidence)
    cli.add_argument('step', choices=steps)
    WORK.mkdir(exist_ok=True)
    require(PROJECT.resolve() == PROJECT and WORK.resolve() == WORK, PROJECT)
    steps[cli.parse_args().step]()
