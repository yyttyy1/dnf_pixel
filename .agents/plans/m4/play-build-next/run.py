"""Build only the local M4 campaign preview. Requires the unmodified 17:36 source snapshot."""
import argparse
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
WORK = ROOT / '.agents/tmp/m4-play-build-next'
BASE = WORK.parent / 'm4-join-review'
MANIFEST = '3b3620b46fa22fb39e5ceab3e0edc6b94756420c1c9dc852f2f9b69955ef2991'
PREVIOUS = '0cb1f62392ce13596d469dc2555c4d5b471512e7b7863f3c154ce793e7c483cf'
VERIFIED = 'a9e3978808a0460085962e86106ad4ab9cba801ecde110560aa5ad852f5679dd'
SCRIPTS = ('Campaign', 'CampaignControls', 'CampaignHud')
PATCHES = {
    'play-routes': SCRIPTS, 'play-practice': SCRIPTS,
    'play-rescue': ('Campaign', 'CampaignHud'), 'play-journal': ('Campaign', 'CampaignHud'),
    'play-gear': ('CampaignHud',), 'play-craft': ('CampaignHud',),
}
PROJECT = WORK / 'Project'
PLAYER = WORK / 'Player'
TEMPLATES = WORK / 'templates'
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


def stage():
    fresh()
    if any(os.path.lexists(p) for p in (TEMPLATES, PROJECT, WORK / 'inputs.json')):
        raise RuntimeError('Only stage once, in a clean private folder.')
    manifest = (BASE / 'inputs.json').read_bytes()
    if digest(manifest) != MANIFEST:
        raise ValueError('Unknown base inputs; expected the 17:36 release')
    base = json.loads(manifest)
    old = (WORK.parent / 'm4-play-build/inputs.json').read_bytes()
    if digest(old) != PREVIOUS or json.loads(old)['base'] != MANIFEST:
        raise ValueError('Unknown 19:23 snapshot')
    previous = json.loads(old)['files']
    files = {}
    for name, sha in base['files'].items():
        # The previous Editor rewrote this one file; the pre-build bytes still exist upstream.
        src = (ROOT if name == 'ProjectSettings/ProjectSettings.asset' else BASE / 'Project') / name
        data = src.read_bytes()
        if digest(data) != sha:
            raise ValueError(f'Base input changed: {name}')
        files[name] = data
    destination = {}
    for src in (M4 / 'unity-join').glob('*.cs.in'):
        name = ('Assets/Editor/' if src.name.startswith('Build') else 'Assets/Scripts/Adventure/') + src.stem
        if files[name] != src.read_bytes():
            raise ValueError(f'Unexpected template revision: {src}')
        destination[name] = TEMPLATES / src.name
        write(destination[name], files[name])
    write(TEMPLATES / 'BuildCampaign.cs.in', (HERE / 'BuildCampaign.cs.in').read_bytes())
    def template_hashes():
        if set(TEMPLATES.iterdir()) != set(destination.values()):
            raise ValueError('Unexpected files in templates')
        return {name: digest(checked(path).read_bytes()) for name, path in destination.items()}

    hashes, steps = template_hashes(), {}
    for group, stems in PATCHES.items():
        runpy.run_path(str(M4 / group / 'apply.py'))['install'](TEMPLATES)
        updated = template_hashes()
        diff = {name: sha for name, sha in updated.items() if hashes[name] != sha}
        if set(diff) != {'Assets/Scripts/Adventure/' + stem + '.cs' for stem in stems}:
            raise ValueError(f'Unexpected patch footprint for {group}: {diff}')
        if group == 'play-practice' and any(previous[name] != sha for name, sha in diff.items()):
            raise ValueError('Runtime differs from 19:23 baseline')
        steps[group] = diff
        hashes = updated
        print('PASS', group, *stems, flush=True)
    hud = (TEMPLATES / 'CampaignHud.cs.in').read_text(encoding='utf-8')
    for anchor in ('if (tab == 1) { GearOverview(); return; }', 'else if (tab == 2) CraftGuide();',
                   'else if (tab == 3) Skills();', 'else if (tab == 4) ShowJournal();', 'else Workshop();',
                   'game.TurnTownPage(-1);', 'game.TurnTownPage(1);', 'PracticeHud(game.Practice);'):
        if hud.count(anchor) != 1:
            raise ValueError('Review HUD branch: ' + anchor)
    for name, path in destination.items():
        files[name] = checked(path).read_bytes()
    for path in (PROJECT / 'Assets').rglob('*.cs'):
        if path.relative_to(PROJECT).as_posix() not in files:
            raise ValueError(f'Unexpected script: {path}')
    for name, data in files.items():
        write(PROJECT / name, data)
    merged = {name: digest(data) for name, data in sorted(files.items())}
    changed = [name for name, sha in merged.items() if base['files'][name] != sha]
    snapshot = {'base': MANIFEST, 'previous': PREVIOUS, 'journey': base['journey'],
                'steps': steps, 'changed': changed, 'files': merged}
    write(WORK / 'inputs.json', json.dumps(snapshot, indent=2).encode())
    print('Pinned', len(files), 'inputs. Changed:', *changed, sep=' ', flush=True)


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
    if digest(base) != MANIFEST or snapshot['files'].keys() != json.loads(base)['files'].keys():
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


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--build', action='store_true', help='Build the previously staged and verified project')
    if cli.parse_args().build:
        build()
    else:
        stage()
        compile_offline()
