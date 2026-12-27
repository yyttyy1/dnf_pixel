"""Compile and exercise the actual G08 candidate in a private directory, without starting Unity."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
WORK = TEMP / 'p4-g08'
RT = Path('Assets/Campaign/Runtime')
G50 = TEMP / 'p4-g50/run-owcmcczq/Project'
J20 = HERE.parent / 'J20'
J21 = HERE.parent / 'J21'
G50_PIN = '39a60029c23fa3ba441dac18f5c1cf6db3c34b621c12e50ad6ad5ce75e68ba80'
J16_PIN = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'


def digest(data):
    return sha256(data).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def stage(folder):
    j16 = (TEMP / 'p4-j16/built-input.sha256').read_bytes()
    require(digest(j16) == J16_PIN and len(j16.splitlines()) == 1924, 'unexpected J16 manifest')
    delta = (HERE.parent / 'G50/changes.sha256').read_bytes()
    expected = {name: h for h, name in (line.split('  ', 1) for line in (j16+delta).decode().splitlines())}
    require(digest(''.join(f'{expected[k]}  {k}\n' for k in sorted(expected)).encode()) == G50_PIN,
            'unexpected G50 delta')
    for name, h in expected.items():
        if name == 'Assets/Data/Campaign.json' or name.startswith(('Config/Campaign/', 'Assets/Resources/P4/familiar/')) or (
                name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and name.endswith('.cs')):
            data = (G50 / name).read_bytes()
            require(digest(data) == h, f'G50 input drift: {name}')
            dest = folder / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
    inputs = {'J16/built-input.sha256': J16_PIN, 'G50/built-input.sha256': G50_PIN}
    patch = J20 / 'J20.patch'
    inputs['J20/J20.patch'] = digest(patch.read_bytes())
    subprocess.run(['git', 'apply', '--no-index', str(patch)], cwd=folder, check=True,
                   env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK)))
    for script in sorted((J20 / 'Assets').rglob('*.cs')):
        inputs['J20/'+script.name] = digest(script.read_bytes())
        shutil.copyfile(script, folder / script.relative_to(J20))
    for script in [J21 / 'apply.py', *sorted((J21 / 'Assets').rglob('*.cs'))]:
        inputs['J21/'+script.name] = digest(script.read_bytes())
    run_path(str(J21 / 'apply.py'))['assemble'](folder)
    changes = run_path(str(HERE / 'apply.py'))['apply'](folder)
    data = ''.join(f'{h}  {name}\n' for name, h in inputs.items())
    (folder / 'inputs.sha256').write_bytes(data.encode())
    outputs = ''.join(f'{digest(changes[path])}  {path.relative_to(folder).as_posix()}\n' for path in sorted(changes))
    (folder / 'changes.sha256').write_bytes(outputs.encode())
    shutil.copyfile(HERE / 'Check.cs', folder / 'Check.cs')


def compile_and_run(folder):
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    args = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:G08.dll']
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    args += [f'"{f}"' for f in sorted((folder / 'Assets').rglob('*.cs')) + [folder / 'Check.cs']]
    (folder / 'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
    config = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder / 'G08.runtimeconfig.json').write_text(json.dumps(config), encoding='utf8')
    env = dict(os.environ, TEMP=str(folder), TMP=str(folder), DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1')
    for name, cmd in [('build', [csc, '/noconfig', '@build.rsp']), ('run', ['G08.dll'])]:
        result = subprocess.run(['dotnet', *cmd], cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (folder / f'{name}.log').write_bytes(result.stdout)
        print(result.stdout.decode('utf8', errors='replace'), flush=True)
        result.check_returncode()


def audit(folder):
    def read(name):
        with (folder / name).open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    levels = read('levels.csv')
    source = read('Config/Campaign/Progression.csv')
    total = 0
    require(len(source) == len(levels) == 50, '50 levels')
    for n, (row, actual) in enumerate(zip(source, levels), 1):
        require(int(actual['level']) == n and int(actual['totalXp']) == total, 'XP drift')
        shared = '|'.join(s for s in row['unlocks'].split('|') if s and not s.startswith('skill.'))
        require(shared == actual['shared'], 'non-skill unlock drift')
        total += int(row['expToNext'])
    require(total == 76433, 'endgame XP')
    evidence = read('checks.csv')
    require(all(row['expected'] == row['actual'] for row in evidence), 'mismatched receipt')
    for lane in ('standard', 'bridge', 'clock'):
        for job in ('swordsman', 'summoner'):
            require(any(r['scope'] == job+'-'+lane and r['case'] == 'full-workshop' and r['actual'] == '21'
                        for r in evidence), 'missing forge route')
    return len(evidence)


def main():
    sys.stdout.reconfigure(encoding='utf8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'redirected G08 workspace')
    folder = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(folder, flush=True)
    stage(folder)
    compile_and_run(folder)
    count = audit(folder)
    reports = ['inputs.sha256', 'changes.sha256', 'levels.csv', 'checks.csv', 'weapons.csv']
    sources = [HERE / n for n in ('Check.cs', 'apply.py', 'check.py')] + sorted((HERE / RT / 'Progression').glob('Summon*.cs*'))
    manifest = ''.join(f'{digest(p.read_bytes())}  {p.relative_to(HERE).as_posix()}\n' for p in sources)
    manifest += ''.join(f'{digest((folder / n).read_bytes())}  {n}\n' for n in reports)
    (folder / 'evidence.sha256').write_bytes(manifest.encode())
    for name in reports + ['evidence.sha256']:
        if args.publish:
            shutil.copyfile(folder / name, HERE / name)
        else:
            require((folder / name).read_bytes() == (HERE / name).read_bytes(), 'evidence drift: ' + name)
    print('PASS', count, 'checks', digest(manifest.encode()))


if __name__ == '__main__':
    main()
