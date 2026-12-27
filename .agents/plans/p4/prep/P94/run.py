"""Rebuild the three isolated C# 9 scenarios against the exact J30 campaign input."""
from pathlib import Path
import csv, hashlib, json, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
from wire import apply, HERE, RT, TMP

SOURCE = TMP / 'p4-j30' / 'Project'
WORK = TMP / 'p4-prep-p94'
MANIFEST = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
J30_COMPILED = '7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def prepare():
    index = SOURCE.parent / 'candidate.sha256'
    if sha(index) != MANIFEST:
        raise ValueError('unrecognized candidate manifest')
    expected = {line[66:]: line[:64] for line in index.read_text(encoding='utf8').splitlines()}
    work = WORK.absolute()
    if work.resolve() != work:
        raise ValueError('linked output directory')
    work.mkdir(exist_ok=True)
    box = Path(tempfile.mkdtemp(prefix='replay-',dir=work))
    project = box / 'Project'
    paths = [k for k in expected if k.startswith(RT.as_posix()+'/Combat/') and k.endswith('.cs')]
    paths += [(RT/k).as_posix() for k in ('World/WorldDefinition.cs','Progression/SummonGear.cs',
        'Progression/SummonGrowth.cs','Features/boss1/GateBellFight.cs','Features/j52/SummonPose.cs',
        'Adventure/SummonBar.cs','Adventure/Campaign.cs','Adventure/CampaignHud.cs',
        'SoloTrial/TrialPlayer.cs','SoloTrial/SoloTrial.cs','Adventure/TrialCues.cs','Adventure/TrialCueHud.cs')]
    paths.append('Assets/Data/Campaign.json')
    for key in paths:
        dest = project / key
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(SOURCE / key, dest)
        if sha(dest) != expected[key]:
            raise ValueError('input drift: '+key)
    (box/'inputs.sha256').write_bytes((''.join(f'{expected[k]}  {k}\n' for k in sorted(paths))).encode())
    runtime = project/RT
    observer = (runtime/'Features/j52/SummonPose.cs').read_text(encoding='utf8').split('namespace DnfPixel.Adventure')[0]
    (box/'Pose.cs').write_text(observer,encoding='utf8')
    print('Replay:', box,flush=True)
    return box, project


def compile_one(box, project, policy):
    runtime = project/RT
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = sdk/'sdk/8.0.408/Roslyn/bincore/csc.dll'
    refs = sorted((sdk/'packs/Microsoft.NETCore.App.Ref/8.0.15/ref/net8.0').glob('*.dll'))
    src = [box/'Pose.cs', HERE/'Probe.cs', runtime/'World/WorldDefinition.cs',runtime/'Progression/SummonGear.cs',
           runtime/'Features/boss1/GateBellFight.cs',runtime/'SoloTrial/TrialPlayer.cs',*sorted((runtime/'Combat').glob('*.cs'))]
    flags = ['/nologo','/nostdlib+','/utf8output','/langversion:9','/optimize+','/target:exe','/out:'+policy+'.dll']
    flags += {'baseline':['/define:BASELINE'], 'original':[], 'light':['/define:P94_LIGHT'], 'cd':['/define:P94_CD_ONLY']}[policy]
    rsp = flags + [f'/r:"{f}"' for f in refs]+[f'"{f}"' for f in src]
    (box/'build.rsp').write_text('\n'.join(rsp),encoding='utf8')
    subprocess.run(['dotnet',str(csc),'@build.rsp'], cwd=box,check=True)
    opts = dict(runtimeOptions=dict(tfm='net8.0',framework=dict(name='Microsoft.NETCore.App',version='8.0.0')))
    (box/f'{policy}.runtimeconfig.json').write_text(json.dumps(opts),encoding='utf8')
    subprocess.run(['dotnet',policy+'.dll',policy], cwd=box, check=True)


def joined_compile(box, project):
    # Offline J30 rendering boundary. Do not execute any lobby/expedition probes.
    index = SOURCE.parent / 'compiled.sha256'
    if sha(index) != J30_COMPILED:
        raise ValueError('unrecognized J30 compile boundary')
    runtime = project/RT
    src = [runtime / 'Combat/ManaRules.cs']
    for line in index.read_text(encoding='utf8').splitlines():
        rel = line[66:]
        path = SOURCE.parent / rel
        if sha(path) != line[:64] or path.suffix != '.cs':
            raise ValueError('J30 compiler source drift: '+rel)
        src.append(box/rel if (box/rel).exists() else path)
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = sdk/'sdk/8.0.408/Roslyn/bincore/csc.dll'
    refs = sorted((sdk/'packs/Microsoft.NETCore.App.Ref/8.0.15/ref/net8.0').glob('*.dll'))
    flags = ['/nologo','/nostdlib+','/utf8output','/langversion:9','/target:library','/out:Joined.dll',
             '/define:P94_LIGHT','/nowarn:0649,0414']
    rsp = flags + [f'/r:"{f}"' for f in refs]+[f'"{f}"' for f in src]
    (box/'joined.rsp').write_text('\n'.join(rsp),encoding='utf8')
    subprocess.run(['dotnet',str(csc),'@joined.rsp'],cwd=box,check=True)
    print('J30 offline compile:',len(src),'C# files')


def tables(box):
    modes = ('original','light','cd')
    def rows(tag):
        for mode in modes:
            with (box/f'{mode}-{tag}.csv').open(encoding='utf8') as f:
                for row in csv.DictReader(f):
                    yield dict(policy=mode,**row)
    def save(name, data):
        with (box/name).open('w',encoding='utf8',newline='') as f:
            out = csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
            out.writeheader()
            out.writerows(data)
    data = list(rows('results'))
    regular = [r for r in data if r['run']=='0']
    if len(regular) != 240 or len(data)!=960:
        raise ValueError('incomplete matrix')
    save('matrix.csv',regular)
    save('denied.csv',list(rows('trace')))
    summary = []
    for mode in modes:
        for job in ('sword','summon'):
            for room in ('rift','target'):
                part=[r for r in data if r['policy']==mode and r['job']==job and r['room']==room and r['seconds']=='60' and r['run']!='0']
                if len(part)!=30: raise ValueError('incomplete 30-minute set')
                totals = {k:sum(int(r[k]) for r in part) for k in ('edges','starts','denied','breakpoints','waitTicks','drained','interrupts','hpLost')}
                summary.append(dict(policy=mode,job=job,room=room,minutes=30,**totals,
                    worstWait=max(int(r['maxWaitTicks']) for r in part),minMp=min(int(r['minMp']) for r in part)))
    save('session.csv', summary)
    if any(int(x['denied']) for x in data if x['policy']=='cd'):
        raise ValueError('unexpected CD-only gate')
    if any(int(r['denied']) for r in summary if r['policy']=='light'):
        raise ValueError('normal or telegraph-aware rotation blocked')
    for name in ('inputs.sha256','changes.sha256','matrix.csv','session.csv','denied.csv'):
        expected = HERE / 'evidence' / name
        if expected.exists() and expected.read_bytes().replace(b'\r\n',b'\n') != (box/name).read_bytes():
            raise ValueError('evidence drift: '+name)


def main():
    box, project = prepare()
    compile_one(box, project,'baseline')
    changed = apply(project)
    (box/'changes.sha256').write_bytes(''.join(f'{sha(p)}  {p.relative_to(project).as_posix()}\n' for p in sorted(changed)).encode())
    for mode in ('original','light','cd'):
        compile_one(box, project,mode)
    for suffix in ('results.csv','trace.csv'):
        if (box/f'baseline-{suffix}').read_bytes() != (box/f'original-{suffix}').read_bytes():
            raise ValueError(f'original behavior diverged from unpatched J30: {suffix}')
    joined_compile(box,project)
    tables(box)
    print('Baseline identical. Output:',box)


if __name__ == '__main__':
    main()
