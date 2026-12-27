"""Read J21 privately with the same offline .NET 8 toolchain as its Checks/run.py."""
import json
import os
import subprocess
from pathlib import Path
from hashlib import sha256

OUT = Path(__file__).resolve().parents[1]
AGENTS = OUT.parents[3]
WORK = AGENTS / 'tmp/p4-prep-p12'
NEXT = OUT.parents[1] / 'next'


def probe():
    work = WORK / 'probe'
    work.mkdir(parents=True, exist_ok=True)
    project = AGENTS / 'tmp/p4-j21/probe-02_24h2w'
    runtime = project / 'Assets/Campaign/Runtime'
    config = project / 'Assets/Data/Campaign.json'
    assets = sorted((runtime / 'Combat').rglob('*.cs')) + [runtime / p for p in (
        'World/WorldDefinition.cs', 'Features/boss1/GateBellFight.cs')]
    for name in ('SummonBattle.cs', 'SummonPact.cs'):
        assert (runtime / 'Combat' / name).read_bytes() == (NEXT / 'J21/Assets/Campaign/Runtime/Combat' / name).read_bytes()
    inputs = {f.relative_to(project).as_posix():sha256(f.read_bytes()).hexdigest() for f in [*assets,config]}
    manifest = (NEXT/'J21/Checks/inputs.sha256').read_text(encoding='utf8').splitlines()
    for name,digest in inputs.items(): assert f'{digest}  {name}' in manifest, name
    hero = AGENTS/'tmp/p4-j16/Project/Assets/Campaign/Runtime/Features/hero/BattleHeroPose.cs'
    assets.append(hero)
    inputs['J16/BattleHeroPose.cs']=sha256(hero.read_bytes()).hexdigest()
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    compiler = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    opts = ['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:probe.dll']
    opts += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))]
    opts += [f'"{p}"' for p in assets + [OUT / 'source/Probe.cs']]
    (work/'build.rsp').write_text('\n'.join(opts),encoding='utf-8-sig')
    (work/'probe.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}),encoding='utf8')
    env = dict(os.environ,TEMP=str(work),TMP=str(work),DOTNET_CLI_HOME=str(work),DOTNET_NOLOGO='1')
    for cmd in ([compiler,'/noconfig','@build.rsp'], ['probe.dll',config]):
        p = subprocess.run(['dotnet',*cmd],cwd=work,env=env,capture_output=True,timeout=30)
        if p.returncode:
            print((p.stdout[-1500:] + p.stderr).decode('utf8',errors='replace'))
            p.check_returncode()
    (work/'samples.jsonl').write_bytes(p.stdout)
    result = {}
    for line in p.stdout.splitlines():
        row=json.loads(line)
        result.setdefault(row.pop('test'),[]).append(row)
    return result,inputs


if __name__=='__main__':
    samples,inputs=probe()
    for test,rows in samples.items():
        print(test, 'jump, phase, hurt, down:',*[sum(f(r) for r in rows) for f in
              [lambda r:r['IsJumping'],lambda r:r['Phased'],lambda r:r['HurtMs']>0,lambda r:r['Hp']==0]])
