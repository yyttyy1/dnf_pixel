"""Compile J30 + P80 + optional chorus in a new, disposable P95 project."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import argparse, json, os, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
TMP = AGENTS/'tmp'
WORK = TMP/'p4-prep-p95'
J30 = TMP/'p4-j30'
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
P80 = TMP/'p4-prep-p80/build-ad63cws_'
V12 = 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'
RT = Path('Assets/Campaign/Runtime')


def sha(path): return sha256(path.read_bytes()).hexdigest()
def listing(items): return ''.join(f'{v}  {k}\n' for k,v in sorted(items.items())).encode()
def files(folder): return {p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file()}


def stage(folder):
    inputs = {}
    def pin(path, expected=None):
        h = sha(path)
        if expected and h != expected: raise ValueError('Input drift: '+str(path))
        inputs[path.relative_to(AGENTS).as_posix()] = h

    pin(J30/'candidate.sha256', PIN)
    pin(P80/'candidate.sha256', V12)
    pin(PREP/'P96/skills.json')
    pin(PREP/'P39/Check.cs')
    pin(PREP/'P39/replay.csv')
    for name in ['P94','P99','P98','P97']:
        base = PREP/name
        pin(base/'wire.py')
        for path in sorted((base/'Runtime').glob('*.cs*')): pin(path)
    for page in run_path(str(PREP/'P97/wire.py'))['PAGES']: pin(PREP/f'P97/art/{page}.png')
    # Leave a complete reproducible private copy for the next integration pass.
    project = folder/'Project'
    shutil.copytree(P80/'Project', project)
    before = files(project)
    if sha256(listing(before)).hexdigest() != V12: raise ValueError('P80 copy drift')
    install = run_path(str(HERE/'join.py'))['apply']
    changes = install(project)
    try: install(project)
    except ValueError: pass
    else: raise ValueError('duplicate installation')
    print('P95 joined',len(changes),flush=True)
    after = files(project)
    (folder/'inputs.sha256').write_bytes(listing(inputs))
    (folder/'delta.sha256').write_bytes(listing({k:v for k,v in after.items() if before.get(k)!=v}))
    (folder/'candidate.sha256').write_bytes(listing(after))
    print('assembled', len(after), sha(folder/'candidate.sha256'), flush=True)
    return project


def compile_run(project, case, source, symbol=''):
    case.mkdir()
    dotnet = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((dotnet/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((dotnet/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
    args = ['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:P95.dll']
    if symbol: args.append('/define:'+symbol)
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    scripts = sorted((project/RT).rglob('*.cs')) + sorted((project/'Assets/Scripts/Characters').rglob('*.cs'))
    args += [f'"{f}"' for f in [*scripts, source]]
    (case/'build.rsp').write_text('\n'.join(args),encoding='utf-8-sig')
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (case/'P95.runtimeconfig.json').write_text(json.dumps(cfg),encoding='utf8')
    (case/'Assets/Data').mkdir(parents=True)
    shutil.copyfile(project/'Assets/Data/Campaign.json',case/'Assets/Data/Campaign.json')
    shutil.copyfile(PREP/'P96/skills.json',case/'skills.json')
    env = dict(os.environ,TEMP=str(case),TMP=str(case),DOTNET_CLI_HOME=str(case),DOTNET_NOLOGO='1')
    print(case.name,len(scripts),'sources',flush=True)
    for name, cmd in [('build',[csc,'/noconfig','@build.rsp']),('run',['P95.dll'])]:
        p = subprocess.run(['dotnet',*cmd],cwd=case,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (case/(name+'.log')).write_bytes(p.stdout)
        print(p.stdout.decode('utf8',errors='replace'),flush=True)
        p.check_returncode()
    return (case/'run.log').read_bytes().replace(b'\r\n',b'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true')
    parser.add_argument('--stage',action='store_true')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve()!=WORK: raise ValueError('Redirected workspace')
    folder = Path(tempfile.mkdtemp(prefix='test-',dir=WORK))
    print(folder,flush=True)
    project = stage(folder)
    if args.stage: return
    results = compile_run(project,folder/'old',PREP/'P39/Check.cs')
    if (folder/'old/replay.csv').read_bytes() != (PREP/'P39/replay.csv').read_bytes():
        raise ValueError('P39 original replay changed')
    for name, symbol in [('original',''),('light','P94_LIGHT'),('cd','P94_CD_ONLY')]:
        results += compile_run(project,folder/name,HERE/'Check.cs',symbol)
    reports = {key:(folder/key).read_bytes() for key in ('inputs.sha256','delta.sha256')}
    reports['checks.txt'] = results
    reports['replay.csv'] = (folder/'original/replay.csv').read_bytes()
    reports['assembled.txt'] = (sha(folder/'candidate.sha256')+'  candidate.sha256\n').encode()
    checks = {p.relative_to(HERE).as_posix():sha(p) for p in [HERE/'wire.py',HERE/'join.py',HERE/'Check.cs',HERE/'check.py',*(HERE/'Runtime').glob('*.cs*')]}
    checks.update({key:sha256(data).hexdigest() for key,data in reports.items()})
    reports['evidence.sha256'] = listing(checks)
    for key,data in reports.items():
        (folder/key).write_bytes(data)
        if args.record: (HERE/key).write_bytes(data)
        elif (HERE/key).read_bytes()!=data: raise ValueError('Evidence drift: '+key)
    print('P95 PASS',sha(folder/'evidence.sha256'))


if __name__ == '__main__': main()
