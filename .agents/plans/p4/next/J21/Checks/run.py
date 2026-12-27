"""Compile the J21 simulator and exercise real commands, without Unity or a save file."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
WORK = next(p for p in HERE.parents if p.name == '.agents') / 'tmp' / 'p4-j21'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=WORK / 'Project')
    parser.add_argument('--baseline', action='store_true', help='check compiler and trial on J16 only')
    parser.add_argument('--extra', type=Path, action='append', default=[], help='additional .cs relative to Runtime')
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    runtime = project / 'Assets/Campaign/Runtime'
    assets = sorted((runtime / 'Combat').rglob('*.cs'))
    assets.extend(runtime / name for name in ['World/WorldDefinition.cs', 'Features/boss1/GateBellFight.cs',
                                              'Features/summon/FamiliarTrial.cs'])
    assets.extend(runtime / name for name in args.extra)
    inputs = {p.relative_to(project).as_posix(): p for p in assets + [project / 'Assets/Data/Campaign.json']}
    inputs['Check.cs'] = HERE / 'Check.cs'
    inputs['run.py'] = Path(__file__).resolve()
    if not args.baseline:
        inputs['SummonerChecks.cs'] = HERE / 'SummonerChecks.cs'
        inputs['Integration.cs'] = HERE / 'Integration.cs'
        for name in ['Progression/SummonGear.cs', 'Adventure/SummonControls.cs', 'Input/InputKey.cs',
                     'Input/InputActionCatalog.cs', 'Input/InputProfile.cs']:
            src = runtime / name
            inputs[src.relative_to(project).as_posix()] = src
    WORK.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='probe-', dir=WORK))
    print(folder, flush=True)
    hashes = {}
    for name, src in sorted(inputs.items()):
        dst = folder / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        dst.write_bytes(data)
        hashes[name] = sha256(data).hexdigest()
    manifest = ''.join(f'{h}  {name}\n' for name, h in hashes.items()).encode()
    (folder / 'inputs.sha256').write_bytes(manifest)
    sdk = Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'dotnet'
    compiler = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    opts = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:J21.dll']
    if not args.baseline:
        opts.append('/define:SUMMONER')
    opts.extend(f'/r:"{p}"' for p in sorted(refs.glob('*.dll')))
    opts.extend(f'"{name}"' for name in hashes if name.endswith('.cs'))
    (folder / 'build.rsp').write_text('\n'.join(opts), encoding='utf-8-sig')
    config = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder / 'J21.runtimeconfig.json').write_text(json.dumps(config), encoding='utf-8')
    env = dict(os.environ, TEMP=str(folder), TMP=str(folder), DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1')
    for label, command in [('build', [compiler, '/noconfig', '@build.rsp']), ('run', ['J21.dll'])]:
        result = subprocess.run(['dotnet', *command], cwd=folder, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=60)
        (folder / f'{label}.log').write_bytes(result.stdout)
        print(result.stdout.decode('utf-8', errors='replace'), end='', flush=True)
        result.check_returncode()
    for name, src in inputs.items():
        if sha256(src.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError('Input changed during run; repeat: ' + name)
    message = ('baseline' if args.baseline else 'summoner') + ' passed: ' + sha256(manifest).hexdigest()
    (folder / 'pass.txt').write_text(message + '\n', encoding='utf-8')
    print(message, flush=True)


if __name__ == '__main__':
    main()
