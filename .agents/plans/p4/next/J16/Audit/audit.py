"""Read-only J07/J16 inputs. Reports, binaries and synthetic saves live in a new audit directory."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PACKS = HERE.parents[1]
TMP = HERE.parents[4] / 'tmp'
OLD, NEW = (TMP / slot / 'Project' for slot in ('p4-j07','p4-j16'))
J07 = '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
J16 = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'
BASE = TMP / 'p4-j16-audit'
BASE.mkdir(exist_ok=True)
WORK = Path(tempfile.mkdtemp(dir=BASE,prefix='run-'))
ENV = dict(os.environ,TEMP=str(WORK),TMP=str(WORK),DOTNET_CLI_HOME=str(WORK),DOTNET_NOLOGO='1')

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def log(*values):
    print(*values,flush=True)
    with (WORK/'audit.log').open('a',encoding='utf8') as fp:
        print(*values,file=fp)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def text(p):
    return p.read_text(encoding='utf-8-sig')

def pins(root, filename, expected):
    lock = root.parent/filename
    require(sha(lock)==expected,lock)
    rows = text(lock).splitlines()
    files = {row[66:]:row[:64] for row in rows}
    paths = [f for d in ('Assets','Config','Packages','ProjectSettings','Tools') for f in (root/d).rglob('*') if f.is_file()]
    actual = {p.relative_to(root).as_posix():sha(p) for p in paths}
    require(len(rows)==len(files) and files==actual,sorted(files.items() ^ actual.items())[:6])
    log('PASS',root.parent.name,len(files),filename,expected)
    return files

def shell():
    rt=NEW/'Assets/Campaign/Runtime'
    methods={
        'Features/forge/ForgePage.cs':['ForgeSelect','ForgeReload','ForgeStep'],
        'Features/forge/ForgeTrailHud.cs':['TrailOpen','TrailSelect'],
        'Features/forge/ForgeRouteHud.cs':['OpenForgeMaterialMap','ShowForgeRoute'],
        'Features/j09/LandmarkHud.cs':['ShowRailCopper'],
        'Features/j09/RailCopperLink.cs':['TryRailCopperMap'],
        'Features/finale/Homecoming.cs':['BeginVisit','CloseVisit','OpenSummit','OpenRumorList'],
        'Adventure/EchoHuntHud.cs':['OpenEchoHunt']}
    shared = text(HERE/'MenuProbe.cs')
    bodies = []
    for f,names in methods.items():
        source=text(rt/f)
        for name in names:
            matches = re.findall(r'^        (?:partial )?\w+ '+name+r'\([^\n]*?\)(?: => .*?;|\n        \{.*?\n        \})$', source, re.M|re.S)
            require(len(matches)==1, (f,name))
            bodies.append(matches[0])
    path=WORK/'Shell.cs'
    path.write_text(shared[:shared.rindex('}')]+'\n'+'\n'.join(bodies)+'\n}\n',encoding='utf8')
    log('candidate controller methods in headless shell:',len(bodies),sha(path))
    return path

def run(cmd):
    result=subprocess.run(cmd,cwd=WORK,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    out=result.stdout.decode('utf8',errors='replace').strip()
    if out: log(out)
    result.check_returncode()

def compile_app(root):
    sdk=Path(os.environ['ProgramFiles'])/'dotnet'
    compiler=max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs=list(max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0')).glob('*.dll'))
    engine=Path('D:/Unity/2022.3.62f3/Editor/Data/Managed/UnityEngine')
    sources=sorted(f for d in ('Assets/Campaign/Runtime','Assets/Scripts/Characters') for f in (root/d).rglob('*.cs'))
    name='J07' if root==OLD else 'J16'
    args=['/nologo','/nostdlib+','/langversion:9','/target:exe','/out:'+name+'.dll','/nowarn:0649,0414']
    args += ['/r:"'+str(p)+'"' for p in refs+sorted(engine.glob('*.dll'))]
    args += ['"'+str(p)+'"' for p in sources+[HERE/'Transition.cs']]
    args += ['/define:LEGACY'] if root==OLD else ['"'+str(shell())+'"']
    (WORK/(name+'.rsp')).write_text('\n'.join(args),encoding='utf-8-sig')
    (WORK/(name+'.runtimeconfig.json')).write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),encoding='utf8')
    run(['dotnet',compiler,'/noconfig','@'+name+'.rsp'])
    log('compiled',name,len(sources),'runtime + character sources')
    return ['dotnet',name+'.dll',root/'Assets/Data/Campaign.json']

if __name__=='__main__':
    log('work',WORK)
    old=pins(OLD,'built-input.sha256',J07)
    new=pins(NEW,'candidate.sha256',J16)
    oldcmd=compile_app(OLD)
    run(oldcmd)
    run(compile_app(NEW))
    run(oldcmd+['rollback'])
    pins(NEW,'candidate.sha256',J16)
