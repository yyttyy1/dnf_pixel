"""Build and check an independent P88 + P95 + P108; never launch an editor or player."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from join import HERE, TMP, PREP, PINS, RT, apply, manifest, sha

WORK = TMP/'p4-prep-p108'
TOWN = Path('Assets/Resources/TownV02')


def listing(items):
    return ''.join(f'{v}  {k}\n' for k,v in sorted((k.as_posix(),v) for k,v in items.items())).encode()


def files(root):
    return {p.relative_to(root): sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}


def stage(version, out):
    base = TMP/'p4-prep-p88'/version
    before = manifest(base/'candidate.sha256', PINS[version])
    p = out/'Project'
    out.mkdir(parents=True, exist_ok=True)
    if out.resolve() != out or p.exists(): raise ValueError('Expected new output: ' + str(out))
    shutil.copytree(base/'Project', p)
    if files(p)!=before: raise ValueError('P88 copy drift')
    # Fail before writing if an unrelated file occupies a new asset path.
    conflict = p/RT/'Adventure/ChorusEntry.cs.meta'
    conflict.write_bytes(b'collision')
    try: apply(p)
    except ValueError as ex:
        if 'Collision:' not in str(ex): raise
    else: raise AssertionError('Collision accepted')
    conflict.unlink()
    if files(p)!=before: raise AssertionError('Partial writes on collision')
    changed = apply(p)
    try: apply(p)
    except ValueError: pass
    else: raise AssertionError('Re-install accepted')
    after = files(p)
    diff = {k:v for k,v in after.items() if before.get(k)!=v}
    if not set(before).issubset(after) or set(diff)!={f.relative_to(p) for f in changed}:
        raise ValueError('Unexpected changes')
    (out/'candidate.sha256').write_bytes(listing(after))
    (out/'delta.sha256').write_bytes(listing(diff))
    print(version,len(after),len(diff),sha(listing(after)),flush=True)
    return p


def build(p, case, source=None, probe=False, version='close'):
    case.mkdir()
    tools = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((tools/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((tools/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
    scripts = sorted((p/RT).rglob('*.cs')) + sorted((p/'Assets/Scripts/Characters').rglob('*.cs'))
    print(case.name,len(scripts),'production sources',flush=True)
    args = ['/nologo','/nostdlib+','/utf8output','/langversion:9','/out:P108.dll','/nowarn:0649,0414',
            '/target:exe' if source else '/target:library']
    if probe: instrument(p, case, scripts, version)
    if source: scripts.append(source)
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll'))+sorted(engine.glob('*.dll'))]
    args += [f'"{f}"' for f in scripts]
    (case/'compile.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    env = dict(os.environ,TEMP=str(case),TMP=str(case),DOTNET_CLI_HOME=str(case),DOTNET_NOLOGO='1')
    def run(name,*cmd):
        result = subprocess.run(['dotnet',*cmd],cwd=case,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=55)
        (case/(name+'.log')).write_bytes(result.stdout)
        print(result.stdout.decode('utf8',errors='replace'),flush=True)
        result.check_returncode()
        return result.stdout.replace(b'\r',b'')
    run('compile',csc,'/noconfig','@compile.rsp')
    if not source: return
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (case/'P108.runtimeconfig.json').write_text(json.dumps(cfg),encoding='utf8')
    (case/'Assets/Data').mkdir(parents=True)
    shutil.copyfile(p/'Assets/Data/Campaign.json',case/'Assets/Data/Campaign.json')
    shutil.copyfile(PREP/'P96/skills.json',case/'skills.json')
    return run('run','P108.dll')


def instrument(p, case, scripts, version):
    scripts.append(PREP/'P15/Verify/ExpeditionFixture.cs')
    # Compile the real methods a second time in an ordinary class to record GUI calls and inputs.
    def add(name, text):
        dest = case/(name + '.cs')
        dest.write_bytes(text.encode())
        scripts.append(dest)
    def part(src, a, b):
        start = src.index(a)
        return src[start:src.index(b, start)]
    def read(path): return (p/RT/(path + '.cs')).read_text('utf8')
    for name in ('InputActionCatalog','InputSettingsCodec','InputProfile','InputKey'):
        src = (TMP/'p4-prep-p88'/version/'Project'/RT/'Input'/(name + '.cs')).read_text('utf8')
        add('Old'+name, src.replace('namespace DnfPixel.Input','namespace Old'))
    adapter = p/RT/'Input/UnityKeyboardAdapter.cs'
    src = adapter.read_text('utf8')
    for edge,method in [('Down','GetKeyDown'),('Held','GetKey')]:
        before = f'UnityEngine.Input.{method}(ToKeyCode(key))'
        if src.count(before)!=1: raise ValueError('Keyboard source changed')
        src = src.replace(before,f'Check.{edge}.Contains(key)')
    scripts.remove(adapter)
    add('Adapter',src)
    add('RecordedBook',(PREP/'P40/RecordedBook.cs').read_text('utf8'))
    for name in ('SkillBookHud','SummonBar','ChorusHud','SoloAbilityHud'):
        add('Recorded'+name,read('Adventure/'+name).replace('public sealed partial class M4Game',
                                                           'internal sealed partial class RecordedBook'))
    overlay = read('Input/KeyBindingOverlay')
    menu = read('Input/MenuKeys')
    methods = part(overlay,'private InputActionId captureAction','public void Initialize(')
    methods += part(overlay,'public void OpenSettings()', 'private void OnGUI()')
    methods += part(overlay,'private void BeginCapture(', 'private void DrawConflict()')
    methods += part(overlay,'private void ResolveConflict(', 'private GUIStyle Style(')
    methods += part(menu,'readonly InputActionDefinition[] rows=', 'internal void Navigate()')
    add('RecordedBindings','using System; using System.Linq; namespace DnfPixel.Input { internal sealed partial class RecordedBindings {\n' + methods + '\n}}')
    journal = part(read('Adventure/JournalHud'),'static readonly string[] journalGroups','string JournalInteract')
    journal += part(read('Adventure/CampaignHud'),'JournalBook journal;', 'void ShowJournal()')
    journal += part(read('Adventure/M4Game'),'void SyncPanel()', 'void DrawStage()')
    add('Journal','using System; using System.Linq; using static DnfPixel.Input.InputActionId; namespace DnfPixel.Adventure { internal sealed partial class RecordedBook {\n' + journal + '\n}}')
    visit = read('Adventure/MirrorVisit')
    method = part(visit,'interact|=keys.IsPressed(Interact);','                    var f=run.Step(input);')
    add('MirrorEdges','''using DnfPixel.Combat; using DnfPixel.Input; using DnfPixel.MirrorHall;
using static DnfPixel.Input.InputActionId;
static partial class Check {
    static MirrorInput MirrorRead(InputRouter keys, MirrorRun run) {
        var clock = new CombatFrameClock(); float ms = CombatFrameClock.TickMs;
        bool interact = false, attack = false;
        '''+method+'''if (i==0) return input; } throw new System.Exception("no tick");
    }
}''')
    src = (PREP/'P98/Check.cs').read_text('utf8')
    for before, after in [('static class Check','static partial class Check'),('章节 · 离轨','变招 · 离轨'),
                          ('章节 · 留隙','变招 · 留隙'),('仅单人章节','本场合奏与变招停用'),
                          ('Book(keys); HartRoom(keys); Variants(keys);','Book(keys); HartRoom(keys); Variants(keys); Extra(keys);')]:
        if src.count(before)!=1: raise ValueError(before)
        src = src.replace(before,after)
    add('P98',src)
    for name in ['broken','repaired','Mist/mist-west','Mist/mist-east']:
        src = p/TOWN/(name+'.bytes')
        shutil.copyfile(src,case/src.name)


def inputs(version):
    paths = [TMP/'p4-prep-p88'/version/'candidate.sha256',
             TMP/'p4-prep-p95/test-4c6ppffs/candidate.sha256',
             *(PREP/name for name in ['P15/Verify/ExpeditionFixture.cs','P39/Check.cs','P39/replay.csv',
                   'P40/RecordedBook.cs','P95/evidence.sha256','P95/inputs.sha256','P95/Check.cs',
                   'P95/replay.csv','P96/skills.json','P98/Check.cs'])]
    manifest(paths[0],PINS[version])
    manifest(paths[1],'88be8acd1e8f4afacb517fc70a9c021d14e025d7cceb8e6bdb6e2579dfe1c50c')
    return listing({f.relative_to(TMP.parent):sha(f.read_bytes()) for f in paths})


def asset_check(p, after):
    seen = set()
    for path in after:
        if path.suffix!='.meta': continue
        match = re.search(rb'^guid: ([a-f0-9]{32})\s*$',(p/path).read_bytes(),re.M)
        if not match or match[1] in seen or not (p/path.with_suffix('')).exists(): raise ValueError(path)
        seen.add(match[1])
    for path, calls in {
        'MistCrew/CrewView':['Panel(22,18,1236,124);','Y(Mathf.Max(BattleSimulation.Back,'],
        'MistPilot/PilotView':['Panel(22,18,1236,111);','Wave(North,','DrawHero(room, worn);'],
        'Adventure/MistHud':['SummonBar(room.Room.Summon, room.Room);','view.DrawPilot(room.Pilot,','view.Draw(room.Crew.Battle,'],
        'Adventure/CombatSliceView':['DrawHero(battle, worn);','summoner.Draw(battle,'],
        'Adventure/SummonArt':['DrawTide(b);'],
        'Adventure/TideArt':['TideVisual.Sample(tideStamps,b)']}.items():
        src = (p/RT/(path+'.cs')).read_text('utf8')
        for call in calls:
            if call not in src: raise ValueError(path+': '+call)
    return len(seen)


def rollback(p,version,after):
    base = TMP/'p4-prep-p88'/version
    before = manifest(base/'candidate.sha256',PINS[version])
    changed = manifest(p.parent/'delta.sha256')
    if changed != {k:v for k,v in after.items() if before.get(k)!=v}: raise ValueError('unexpected delta')
    restored = p.parent/'rollback/Project'
    restored.mkdir(parents=True)
    for rel in before:
        src = base/'Project' if rel in changed else p
        (restored/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src/rel,restored/rel)
    if files(restored)!=before: raise ValueError('rollback drift')
    shutil.copyfile(base/'candidate.sha256',restored.parent/'candidate.sha256')
    return f'Rollback: {len(before)} files match P88 {version}; {len(set(before)&set(changed))} restored, {len(set(changed)-set(before))} additions excluded'


def seal(p,version,record):
    out = p.parent
    after = manifest(out/'candidate.sha256')
    before = manifest(TMP/'p4-prep-p88'/version/'candidate.sha256',PINS[version])
    if files(p)!=after or files(out/'rollback/Project')!=before: raise ValueError('project drift')
    guid = asset_check(p,after)
    added = len(after.keys()-before.keys())
    delta = manifest(out/'delta.sha256')
    sources = sum(1 for k in after if k.suffix=='.cs' and (k.is_relative_to(RT) or k.is_relative_to('Assets/Scripts/Characters')))
    checks = f'C# 9: {sources} production scripts; {guid} unique asset GUIDs; collision and duplicate rejected\n'.encode()
    for name in ('P39','P95','P108'):
        data = (out/name/'replay.csv').read_bytes()
        if name!='P108' and data!=(PREP/name/'replay.csv').read_bytes(): raise ValueError(name+' replay drift')
        checks += (name+' replay '+sha(data)+'\n').encode() + (out/name/'run.log').read_bytes().replace(b'\r',b'')
    for name in ('panels.jsonl','mist-panels.jsonl'):
        data = (out/'P108'/name).read_bytes()
        checks += f'{len(data.splitlines())} captures {name} {sha(data)}\n'.encode()
    checks += f'Rollback P88 {version}: {len(delta)-added} replaced, {added} additions excluded, {len(before)} original files verified\n'.encode()
    reports = {'inputs.sha256': inputs(version), 'delta.sha256':(out/'delta.sha256').read_bytes(),
               'assembled.txt': (sha((out/'candidate.sha256').read_bytes())+'  candidate.sha256\n').encode(),
               'checks.txt':checks,'replay.csv':(out/'P108/replay.csv').read_bytes()}
    sources = {Path(k):sha((HERE/k).read_bytes()) for k in ('Runtime/ChorusEntry.cs','join.py','chorus.patch','Check.cs','check.py')}
    reports['evidence.sha256'] = listing({**sources, **{Path(k):sha(data) for k,data in reports.items()}})
    for key,data in reports.items():
        (out/key).write_bytes(data)
        if version=='close' and record: (HERE/key).write_bytes(data)
        elif (version=='close' or key=='replay.csv') and (HERE/key).read_bytes()!=data:
            raise ValueError('Evidence drift: '+key)
    print('P108 PASS',version,sha(reports['evidence.sha256']))


def verify(p,version,record):
    out = p.parent
    build(p,out/'release')
    for name in ('P39','P95'): build(p,out/name,PREP/name/'Check.cs')
    build(p,out/'P108',HERE/'Check.cs',True,version)
    print(rollback(p,version,manifest(out/'candidate.sha256')),flush=True)
    seal(p,version,record)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--stage',action='store_true')
    cli.add_argument('--version',choices=PINS,default='close')
    cli.add_argument('--record',action='store_true')
    args = cli.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve()!=WORK: raise ValueError(WORK)
    out = Path(tempfile.mkdtemp(dir=WORK,prefix=args.version+'-'))
    print(out,flush=True)
    project = stage(args.version,out)
    if not args.stage: verify(project,args.version,args.record)
