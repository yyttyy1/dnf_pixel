"""Apply the incremental multiplayer sources only to a fresh private project, offline."""
from pathlib import Path
import json, os, re, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
sys.path.insert(0, str(P4/'ui/Hub'))
from install import compile_groups, add_meta, digest, manifest, need, sha, TMP, tree, MARKET

BASE = TMP/'p4-ui-hub/sword-revtwq0e'
PIN = 'c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6'
WORK = TMP/'p4-game-exchange'
WORK.mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
print('Workspace:', run, flush=True)


def compile_tests(project, extra=()):
    env = dict(os.environ, TEMP=str(run), TMP=str(run), DOTNET_CLI_HOME=str(run),
               DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1')
    sdk = Path(shutil.which('dotnet')).parent
    compiler = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path('D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine')
    args = ['/nologo', '/nostdlib+', '/utf8output', '/nowarn:0649,0414', '/langversion:9',
            '/target:exe', '/out:CheckExchange.dll']
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    files = [p for root in ('Assets/Campaign/Runtime', 'Assets/Scripts/Characters') for p in (project/root).rglob('*.cs')]
    files.extend(extra)
    files.append(HERE/'CheckExchange.cs')
    (run/'check.rsp').write_text('\n'.join(args + [f'"{f}"' for f in sorted(files)]), encoding='utf-8-sig')
    (run/'CheckExchange.runtimeconfig.json').write_text(json.dumps({'runtimeOptions': {'tfm':'net8.0',
        'framework': {'name':'Microsoft.NETCore.App', 'version':'8.0.0'}}}), encoding='utf8')

    def execute(*parts):
        result = subprocess.run(['dotnet', *parts], cwd=run, env=env, timeout=55,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        with (run/'tests.log').open('ab') as log:
            log.write(result.stdout)
        print(result.stdout.decode('utf-8-sig', 'replace'), end='', flush=True)
        result.check_returncode()
    execute(compiler, '/noconfig', '@check.rsp')
    for step in ('prepare', 'resume', 'verify'):
        execute('CheckExchange.dll', project/'Assets/Data/Campaign.json', step)


def install():
    base = (BASE/'candidate.sha256').read_bytes()
    need(sha(base) == PIN, 'Hub pin mismatch')
    project = run/'Project'
    before = {}
    for line in base.decode().splitlines():
        expected, name = line.split('  ', 1)
        src = BASE/'Project'/name
        target = project/name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        need(sha(data) == expected, 'Frozen source drift: '+name)
        target.write_bytes(data)
        before[name] = expected
    for src in sorted((HERE/'Runtime').glob('*.cs')):
        dest = project/MARKET/src.name
        with dest.open('xb') as file:
            file.write(src.read_bytes())
        add_meta(project, dest)
    delta = {f.relative_to(project).as_posix():digest(f) for f in (project/MARKET).glob('Exchange*.cs*')}
    need(len(delta) == 6 and not set(delta) & set(before), 'Unexpected delta')
    after = {**before, **delta}
    guids = [re.search(rb'(?m)^guid: ([0-9a-f]{32})', (project/key).read_bytes())[1]
             for key in after if key.startswith('Assets/') and key.endswith('.meta')]
    need(len(set(guids)) == len(guids), 'Duplicate asset GUID')
    (run/'candidate.sha256').write_bytes(manifest(after))
    (run/'delta.sha256').write_bytes(manifest(delta))
    print('delta', len(delta), 'candidate', len(after), sha(manifest(after)), flush=True)
    groups = compile_groups(run, project)
    print('compiled', {k:v['files'] for k,v in groups.items()}, flush=True)
    compile_tests(project)
    # Roll back in another isolated copy. Never delete from the input or candidate.
    rollback = run/'rollback/Project'
    for name, expected in before.items():
        target = rollback/name
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(project/name, target)
    restored = manifest(tree(rollback))
    need(restored == base, 'Rollback drift')
    (run/'rollback.sha256').write_bytes(restored)
    report = {'input':PIN, 'candidate':sha(manifest(after)), 'delta':sha(manifest(delta)), 'guids':len(guids),
              'compile':groups, 'rollback':sha(restored), 'tests':digest(run/'tests.log'), 'player':'NOT_RUN'}
    (run/'report.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print('PASS', report, flush=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['--quick']:
        compile_tests(WORK/'seed/Project', (HERE/'Runtime').glob('*.cs'))
    else:
        install()
