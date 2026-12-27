"""D:/dnf: python -B -X utf8 .agents/plans/p4/game/ExchangeJoin/check.py"""
import sys, os, json, tempfile, shutil, subprocess, re, hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
from wire import HERE, MARKET, wire
sys.path.insert(0, str(HERE.parents[1]/'ui/Hub'))
from install import compile_groups, TMP, sha, manifest, need, add_meta

WORK = TMP/'p4-game-exchangejoin'
BASE = TMP/'p4-ui-hub/sword-revtwq0e'
PIN = 'c86bbd6531145c14d6910fa43315ce944907832151519cd07de1a3731de943a6'
EXCHANGE = '81cde373b69f6ae45ad0ae10d5006eda3433705ee7b58d06ac49a425402b9576'
WORK.mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(prefix='join-', dir=WORK))
print(run, flush=True)


def copy(src, dest, expected):
    def one(name):
        data = (src/name).read_bytes()
        need(sha(data) == expected[name], 'source drift: '+name)
        t = dest/name
        t.parent.mkdir(parents=True, exist_ok=True)
        with t.open('xb') as f:
            f.write(data)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(one, expected))


def index(folder):
    names = sorted(p for p in folder.rglob('*') if p.is_file())
    def one(p):
        return p.relative_to(folder).as_posix(), sha(p.read_bytes())
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(pool.map(one, names))


def verify(project, extra=()):
    sdk = Path(shutil.which('dotnet')).parent
    compiler = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path('D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine')
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Join.dll']
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    files = [f for root in ('Assets/Campaign/Runtime','Assets/Scripts/Characters') for f in (project/root).rglob('*.cs')]
    files.extend(extra)
    files.append(HERE/'CheckJoin.cs')
    (run/'join.rsp').write_text('\n'.join(args+[f'"{f}"' for f in sorted(files)]), encoding='utf-8-sig')
    (run/'Join.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}), encoding='utf8')
    def execute(*parts):
        env = dict(os.environ, TEMP=str(run), TMP=str(run), DOTNET_CLI_HOME=str(run),
                   DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1')
        proc = subprocess.run(['dotnet',*parts],cwd=run,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=55)
        with (run/'tests.log').open('ab') as log:
            log.write(proc.stdout)
        print(proc.stdout.decode('utf-8-sig','replace'),end='',flush=True)
        proc.check_returncode()
    execute(compiler,'/noconfig','@join.rsp')
    for step in ('prepare','resume','verify'):
        execute('Join.dll',project/'Assets/Data/Campaign.json',step)


def full():
    base = (BASE/'candidate.sha256').read_bytes()
    need(sha(base)==PIN,'Hub drift')
    baseline = {line[66:]:line[:64] for line in base.decode().splitlines()}
    project = run/'Project'
    copy(BASE/'Project',project,baseline)
    def add(folder):
        for src in sorted((folder/'Runtime').glob('*.cs')):
            dest = project/MARKET/src.name
            with dest.open('xb') as handle:
                handle.write(src.read_bytes())
            add_meta(project, dest)
    add(HERE.parent/'Exchange')
    before = index(project)
    need(sha(manifest(before))==EXCHANGE,'Exchange drift')
    (run/'ExchangeJoin.patch').write_bytes(wire(project))
    add(HERE)
    after = index(project)
    delta = {k:v for k,v in after.items() if before.get(k)!=v}
    need(len(delta)==11 and set(before)<=set(after),'unexpected delta')
    guids = [re.search(rb'(?m)^guid: ([0-9a-f]{32})',(project/path).read_bytes())[1]
             for path in after if path.startswith('Assets/') and path.endswith('.meta')]
    need(len(set(guids))==len(guids),'duplicate GUID')
    for name,table in [('candidate',after), ('delta',delta), ('exchange',before)]:
        (run/(name+'.sha256')).write_bytes(manifest(table))
    print('candidate',len(after),sha(manifest(after)),flush=True)
    compiled = compile_groups(run, project)
    print({k:v['files'] for k,v in compiled.items()},flush=True)
    verify(project)
    rollback = run/'undo/Project'
    copy(project,rollback,{k:after[k] for k in before})
    wire(rollback,reverse=True)
    restored = index(rollback)
    need(restored==before,'ExchangeJoin rollback drift')
    need({k:restored[k] for k in baseline}==baseline,'Hub rollback drift')
    (run/'rollback.sha256').write_bytes(manifest(restored))
    report = {'hub':PIN,'exchange':EXCHANGE,'compiled':compiled,'guids':len(guids),'player':'NOT_RUN',
              **{key:sha((run/key).read_bytes()) for key in ['candidate.sha256','delta.sha256','ExchangeJoin.patch','rollback.sha256','tests.log']}}
    (run/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('PASS',report,flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['--quick']:
        project = run/'Project'
        for root in ('Assets/Campaign/Runtime','Assets/Scripts/Characters','Assets/Data'):
            shutil.copytree(WORK/'baseline/Project'/root,project/root,ignore=shutil.ignore_patterns('*.meta'))
        wire(project)
        verify(project,[p for folder in (HERE.parent/'Exchange',HERE) for p in (folder/'Runtime').glob('*.cs')])
    else:
        full()
