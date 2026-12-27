"""Offline P19 join. All generated files and artificial player profiles go into a new private run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
PREP, NEXT = HERE.parent, HERE.parents[1]/'next'
TMP = HERE.parents[3]/'tmp'
WORK = TMP/'p4-prep-p19'
RT = Path('Assets/Campaign/Runtime')
CHAR = Path('Assets/Scripts/Characters')
DATA = Path('Assets/Data/Campaign.json')
EDITOR = Path('D:/Unity/2022.3.62f3/Editor/Data')
J23 = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
J25 = '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'
PARTS = [f'P{n}' for n in range(13, 20)]
EXTRA = ['P13/Checks/RaidPilot.cs', 'P14/Validation/ExpeditionLoop.cs',
         'P15/Verify/ExpeditionFixture.cs', 'P16/Checks/RaidProfiles.cs',
         'P18/Adapters/RaidHudAdapter.cs', 'P19/Checks/Driver.cs']


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def put(dst, src, pin=None):
    dst.parent.mkdir(exist_ok=True, parents=True)
    dst.write_bytes(src.read_bytes())
    if pin and digest(dst) != pin:
        raise RuntimeError(f'Unexpected input {src}')


def manifest(path, pin):
    if digest(path) != pin:
        raise RuntimeError(f'Unexpected revision: {path}')
    return {n: h for h, n in (s.split('  ', 1) for s in path.read_text().splitlines())}


def invoke(tag, cmd):
    env = dict(os.environ, TMP=str(folder), TEMP=str(folder), APPDATA=str(folder), LOCALAPPDATA=str(folder),
               DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1',
               GIT_CEILING_DIRECTORIES=str(WORK))
    with (folder/(tag+'.log')).open('wb') as log:
        result = subprocess.run(cmd, cwd=folder, env=env, stdout=log, stderr=subprocess.STDOUT,
                                timeout=300 if tag == 'play' else 50)
    output = (folder/(tag+'.log')).read_text(encoding='utf8', errors='replace')
    if result.returncode or tag == 'play':
        print(output[-3500:], flush=True)
    result.check_returncode()


def patch(src, include=None, pin=None):
    dst = folder/'patches'/src.name
    put(dst, src, pin)
    args = ['--include='+include] if include else []
    invoke(src.stem, ['git', 'apply', '--no-index', *args, dst])


def stage():
    put(folder/'base.sha256', TMP/'p4-j23/candidate.sha256', J23)
    base = manifest(folder/'base.sha256', J23)
    for name, sha in base.items():
        rel = Path(name)
        if rel == DATA or (rel.is_relative_to(RT) or rel.is_relative_to(CHAR)) and rel.suffix == '.cs':
            put(folder/rel, TMP/'p4-j23/Project'/rel, sha)
    # Rebuild the five deltas instead of compiling files out of a moving J25 worktree.
    for name in ('J25.patch', 'Skills/Skills.patch', 'Trial/trial.patch', 'Echo/Echo.patch', 'Guide/Guide.patch'):
        patch(NEXT/'J25'/name)
    put(folder/'preview.sha256', TMP/'p4-j25/candidate.sha256', J25)
    preview = manifest(folder/'preview.sha256', J25)
    for name, sha in preview.items():
        rel = Path(name)
        if rel == DATA or (rel.is_relative_to(RT) or rel.is_relative_to(CHAR)) and rel.suffix == '.cs':
            if digest(folder/rel) != sha:
                raise RuntimeError('J25 patch mismatch: '+name)
    patch(NEXT/'J22/J22.patch', (RT/'Features/lan/LanPeer.cs').as_posix(),
          '25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7')
    put(folder/'base.rsp', TMP/'p4-j23/compile.rsp',
        '95bfcfdb17de8154eba495043f590e6e190f00e2b5806591ab2f8156c707c330')


def stage_parts():
    missing = []
    hooks = PREP/'P13/TrialHooks.patch'
    if hooks.is_file():
        patch(hooks)
    else:
        missing.append(hooks.relative_to(PREP).as_posix())
    for part in PARTS:
        sources = sorted((PREP/part/'Runtime').rglob('*.cs'))
        if not sources:
            missing.append(part+'/Runtime/*.cs')
        for src in sources:
            put(folder/src.relative_to(PREP), src)
    for name in EXTRA:
        if not (PREP/name).is_file():
            missing.append(name)
        else:
            put(folder/name, PREP/name)
    return missing


def build(with_driver):
    code = sorted(folder.rglob('*.cs'))
    runtime = [p for p in code if p.is_relative_to(folder/RT) or p.parent.name in ('Runtime', 'Adapters')
               or any(p.is_relative_to(folder/part/'Runtime') for part in PARTS)]
    inputs = code+[folder/DATA, folder/'base.rsp', folder/'run.py']+sorted((folder/'patches').glob('*'))
    (folder/'inputs.sha256').write_bytes(''.join(f'{digest(p)}  {p.relative_to(folder).as_posix()}\n'
                                                for p in inputs).encode())
    print('inputs', digest(folder/'inputs.sha256'), flush=True)
    options = [line for line in (folder/'base.rsp').read_text(encoding='utf-8-sig').splitlines() if line.startswith('-')]
    (folder/'runtime.rsp').write_text('\n'.join(options+[f'"{p}"' for p in runtime]), encoding='utf-8-sig')
    invoke('runtime', [EDITOR/'NetCoreRuntime/dotnet.exe', EDITOR/'DotNetSdkRoslyn/csc.dll', '-noconfig', '@runtime.rsp'])
    print('PASS Windows64 C#9 offline', len(runtime), flush=True)
    if not with_driver:
        return
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    opts = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:Pairs.dll']
    opts += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))+sorted((EDITOR/'Managed/UnityEngine').glob('*.dll'))]
    (folder/'pairs.rsp').write_text('\n'.join(opts+[f'"{p}"' for p in code]), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder/'Pairs.runtimeconfig.json').write_text(json.dumps(cfg), encoding='utf8')
    invoke('build', ['dotnet', csc, '/noconfig', '@pairs.rsp'])
    print('PASS .NET 8 runtime + driver', len(code), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', nargs='?', default='matrix', choices=['base', 'runtime', 'build', 'matrix', 'smoke'])
    parser.add_argument('--case', choices=['normal', 'rtt120', 'jitter', 'drop', 'returns'])
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise RuntimeError('Private folder required')
    folder = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(folder, flush=True)
    put(folder/'run.py', Path(__file__))
    stage()
    if args.mode != 'base':
        missing = stage_parts()
        if args.mode == 'runtime':
            missing = [x for x in missing if '/Adapters/' in x or x not in EXTRA]
        if missing:
            (folder/'missing.txt').write_text('\n'.join(missing), encoding='utf8')
            raise SystemExit('BLOCKED by '+', '.join(missing))
    build(args.mode not in ('base', 'runtime'))
    if args.mode in ('matrix', 'smoke'):
        invoke('play', ['dotnet', 'Pairs.dll', args.mode, args.case or 'all'])
