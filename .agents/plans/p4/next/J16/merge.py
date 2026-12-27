"""Reproduce J16 in a fresh p4-j16/Project only. Never patch the workspace."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
PACKS = HERE.parent
ROOT = HERE.parents[4]
BASE = ROOT / '.agents/tmp/p4-j07'
PIN = '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
WORK = BASE.parent / 'p4-j16'
PROJECT = WORK / 'Project'
RT = PROJECT / 'Assets/Campaign/Runtime'
EDITOR = Path('D:/Unity/2022.3.62f3/Editor')
INPUT = ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def files(root, dirs=INPUT):
    result = {}
    for directory in dirs:
        top = root / directory
        require(top.is_dir() and top.resolve() == top, top)
        for path in top.rglob('*'):
            require(not path.is_junction() and not path.is_symlink(), path)
            if path.is_file():
                result[path.relative_to(root).as_posix()] = digest(path)
    return result


def read(path):
    return {name: key for key, name in (line.split('  ', 1) for line in path.read_text(encoding='utf8').splitlines())}


def store(path, items):
    data = ''.join(f'{items[k]}  {k}\n' for k in sorted(items)).encode()
    if path.exists():
        require(data == path.read_bytes(), f'Manifest mismatch: {path}')
    else:
        with path.open('xb') as fp:
            fp.write(data)
    print(path.name, len(items), digest(path), flush=True)


def run(*args, cwd=PROJECT, **kwargs):
    print('>', *args, flush=True)
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TEMP=str(WORK), TMP=str(WORK), PYTHONUTF8='1')
    subprocess.run(args, cwd=cwd, check=True, env=env, **kwargs)


def snapshot():
    lock = BASE / 'built-input.sha256'
    require(digest(lock) == PIN, 'Unrecognized J07 manifest')
    inputs = read(lock)
    require(len(inputs) == 1787 and inputs == files(BASE/'Project'), 'J07 changed')
    PROJECT.mkdir()
    for directory in INPUT:
        shutil.copytree(BASE/'Project'/directory, PROJECT/directory)
    require(inputs == files(PROJECT) == files(BASE/'Project'), 'J07 copy mismatch')
    store(WORK/'source.sha256', inputs)
    with zipfile.ZipFile(WORK/'rollback-j07.zip', 'x') as archive:
        for name in sorted(inputs):
            data = (PROJECT/name).read_bytes()
            require(hashlib.sha256(data).hexdigest() == inputs[name], name)
            archive.writestr(name, data)
    print('J07 rollback:', digest(WORK/'rollback-j07.zip'), flush=True)


def patch(name):
    args = ['git', 'apply', '--no-index']
    run(*args, '--check', PACKS/name)
    run(*args, PACKS/name)
    run(*args, '--reverse', '--check', PACKS/name)


def assets(name):
    folder = PACKS/name
    for relative in files(folder, ('Assets',)):
        target = PROJECT/relative
        if target.exists():
            require(name == 'J12' and target.name in ('RiftBattle.cs','RiftCues.cs','TideHud.cs'), target)
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(folder/relative, target)


def merge():
    patch('J12/shared.patch')
    assets('J12')
    for name in ('J02B/first-bell.patch', 'J11/J11.patch', 'J13/court.patch'):
        patch(name)
    assets('J13')
    run(sys.executable, '-B', PACKS/'J10/apply.py', PROJECT)
    run(sys.executable, '-B', PACKS/'J09/apply.py', PROJECT, '--with-j10')
    assets('J15')
    patch('J15/hooks.patch')
    patch('G03/build.patch')
    patch('G03/hud.patch')
    assets('G03')
    for name in ('G04','G05'):
        run(sys.executable, '-B', PACKS/name/'apply.py', PROJECT)
    assets('J14')
    patch('J14/J14.patch')
    patch('J14/LegacyLabels.patch')


def lock():
    for name in ('Homecoming.cs', 'HomecomingHud.cs', 'SummitPass.cs'):
        script, = RT.rglob(name)
        path = script.relative_to(PROJECT).as_posix()
        guid = hashlib.sha256(('dnf_pixel:v0.75:J16:'+path).encode()).hexdigest()[:32]
        with script.with_suffix('.cs.meta').open('xb') as fp:
            fp.write(f'fileFormatVersion: 2\nguid: {guid}\n'.encode())
    for verify in ([], ['--verify']):
        for tables in ([], ['--tables']):
            run('node', 'Tools/export-campaign.mjs', *tables, *verify)
    run('node', 'Tools/export-config.mjs', '--check')
    source = read(WORK/'source.sha256')
    current = files(PROJECT)
    require(source.keys() <= current.keys(), 'Deleted J07 input')
    changes = {k:v for k,v in current.items() if source.get(k) != v}
    print('Updated:', len(source.keys() & changes.keys()), 'new:', len(current) - len(source))
    store(HERE/'changes.sha256', changes)
    store(WORK/'candidate.sha256', current)


def compile_campaign():
    # Use the same immutable reference list and target symbols as J07 Windows64.
    project = BASE/'Project'
    rsp, = (project/'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    opts = [s.replace('"Library/', f'"{project.as_posix()}/Library/')
            for s in rsp.read_text(encoding='utf-8-sig').splitlines() if s.startswith(('-r:', '-define:'))]
    inputs = [f'"{p.as_posix()}"' for p in sorted(RT.rglob('*.cs'))]
    args = ['-nologo','-nostdlib+','-target:library','-langversion:9.0','-nowarn:0649,0414',
            '-out:DnfPixel.Campaign.dll', *opts, *inputs]
    (WORK/'compile.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    with (WORK/'compile.log').open('wb') as log:
        run(EDITOR/'Data/NetCoreRuntime/dotnet.exe', EDITOR/'Data/DotNetSdkRoslyn/csc.dll',
            '-noconfig', '@compile.rsp', cwd=WORK, stdout=log, stderr=subprocess.STDOUT)
    print('C# 9', len(inputs), 'files compiled', flush=True)


def verify_input():
    expected = read(WORK/'candidate.sha256')
    require(files(PROJECT) == expected, 'Candidate changed')
    require(digest(WORK/'source.sha256') == PIN, 'Rollback list changed')
    original = read(WORK/'source.sha256')
    with zipfile.ZipFile(WORK/'rollback-j07.zip') as archive:
        require(sorted(archive.namelist()) == sorted(original), 'Rollback file list')
        for name, key in original.items():
            require(hashlib.sha256(archive.read(name)).hexdigest() == key, name)
    require({**original, **read(HERE/'changes.sha256')} == expected, 'Invalid changes')
    assets = PROJECT/'Assets'
    index = {}
    for path in assets.rglob('*'):
        if path.suffix == '.meta':
            require(path.with_suffix('').exists(), path)
            continue
        meta = path.with_name(path.name + '.meta')
        guid, = re.findall(rb'(?m)^guid: ([0-9a-f]{32})\r?$', meta.read_bytes())
        require(guid not in index, meta)
        index[guid] = path
    scene = (assets/'Scenes/Campaign.unity').read_bytes()
    refs = set(re.findall(rb'guid: ([0-9a-f]{32}), type: [^0]', scene))
    require(refs <= index.keys(), 'Missing scene references')
    data, = re.findall(rb'combatConfig: .*guid: ([0-9a-f]{32})', scene)
    require(index[data] == assets/'Data/Campaign.json', 'Campaign scene binds incorrect data')
    print('Verified rollback, delta,', len(index), 'GUIDs and', len(refs), 'scene bindings')


def build():
    require(read(WORK/'candidate.sha256') == files(PROJECT), 'Unlocked candidate')
    require(not (PROJECT/'Builds').exists() and not (WORK/'build.log').exists(), 'Existing build')
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    run(EDITOR/'Unity.exe', '-batchmode', '-nographics', '-quit', '-projectPath', PROJECT,
        '-executeMethod', 'BuildCampaign.Build', '-logFile', WORK/'build.log',
        startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW)


def record():
    log = (WORK/'build.log').read_text(encoding='utf8', errors='replace')
    for marker in ('Build Finished, Result: Success.', 'M4 player ready:', 'terminate with return code 0'):
        require(marker in log, marker)
    require(log.count('M4 imported:') == 47, 'Expected 47 audio checks')
    before = read(WORK/'candidate.sha256')
    after = files(PROJECT)
    store(WORK/'built-input.sha256', after)
    diff = [k for k in before.keys() | after.keys() if before.get(k) != after.get(k)]
    require(not diff, 'Unity changed: ' + ', '.join(diff))
    output = PROJECT/'Builds/Campaign'
    require((output/'Campaign.exe').is_file() and not (output/'CampaignProfile').exists(), output)
    player = files(output, ('.',))
    store(WORK/'player.sha256', player)
    print('Player bytes:', sum((output/k).stat().st_size for k in player))
    for name in ('Campaign.exe', 'Campaign_Data/Managed/DnfPixel.Campaign.dll'):
        print(name, player[name])


if __name__ == '__main__':
    WORK.mkdir(exist_ok=True)
    require(PROJECT.resolve() == PROJECT, PROJECT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=('merge', 'verify', 'compile', 'build', 'record'))
    step = parser.parse_args().step
    if step == 'merge':
        snapshot()
        merge()
        lock()
    elif step == 'verify':
        verify_input()
        run('node', HERE/'content.mjs')
    elif step == 'compile':
        compile_campaign()
    elif step == 'build':
        build()
    else:
        record()
