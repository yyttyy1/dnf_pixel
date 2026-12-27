"""Read-only J07 baseline. Stage the real patch and run the original rules in private copies."""
import csv
from collections import Counter
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
J07 = runpy.run_path(str(HERE.parent / 'J07/Replay/run.py'))
ROOT, PROJECT, RT, QA = (J07[k] for k in ('ROOT', 'CANDIDATE', 'RUNTIME', 'QA'))
TEMP = ROOT / '.agents/tmp/p4-j02b'
PIN = '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
text, digest, require = (J07[k] for k in ('text', 'digest', 'require'))


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def stage():
    manifest = PROJECT.parent / 'built-input.sha256'
    require(digest(manifest.read_bytes()) == PIN, 'Wrong J07 manifest')
    records = {name: value for value, name in (line.split('  ', 1) for line in text(manifest).splitlines())}
    TEMP.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='case-', dir=TEMP))
    print(case, flush=True)
    # J07.prepare checks every copied asset and source against the pinned manifest.
    J07['prepare'](case, PROJECT, records)
    patch = HERE / 'first-bell.patch'
    for opts in (['--check'], [], ['--check', '--reverse']):
        subprocess.run(['git', 'apply', '--directory=' + case.relative_to(ROOT).as_posix(), *opts, patch],
                       cwd=ROOT, check=True)
    files = {p.relative_to(case).as_posix(): digest(p.read_bytes()) for p in (case / RT).rglob('*.cs')}
    changes = {path: h for path, h in files.items() if records[path] != h}
    require(len(changes) == 3, changes)
    print('Runtime changes:', J07['store'](case / 'changes.sha256', changes), flush=True)
    return case


def routes(case):
    J07['run'](case, 'routeqa', QA / 'run.ps1', '-Integrated')
    output = J07['verify'](case) / 'matrix'
    require(rows(output / 'results.csv') == rows(HERE.parent / 'J07/Replay/results.csv'), 'Route changed')
    data = rows(output / 'visibility.csv')
    old = rows(HERE.parent / 'J07/Replay/visibility.csv')
    require([r for r in data if r['chapter'] != 'C1'] == [r for r in old if r['chapter'] != 'C1'], 'C2+ changed')
    for r in data:
        if r['chapter'] == 'C1':
            require(int(r['warningOnsets']) >= 1 and int(r['attacksStarted']) >= 1, r)
    print('PASS 72 routes / 288 chapters, 72 C1 active attacks', output)


def compile_campaign(case):
    # Only invoke Roslyn. All sources, response file and outputs stay in the copy.
    sdk = Path('D:/Unity/2022.3.62f3/Editor/Data')
    rsp, = (PROJECT / 'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    opts = [line.replace('"Library/', f'"{PROJECT.as_posix()}/Library/')
            for line in text(rsp).splitlines() if line.startswith(('-r:', '-define:'))]
    files = sorted((case / RT).rglob('*.cs'))
    src = [f'"{p.relative_to(case).as_posix()}"' for p in files]
    args = case / 'compile.rsp'
    args.write_text('\n'.join(['-nologo', '-nostdlib+', '-target:library', '-langversion:9.0',
                               '-nowarn:0649,0414', '-out:DnfPixel.Campaign.dll', *opts, *src]), encoding='utf8')
    subprocess.run([sdk / 'NetCoreRuntime/dotnet.exe', sdk / 'DotNetSdkRoslyn/csc.dll', '-noconfig', '@compile.rsp'],
                   cwd=case, check=True)
    print(f'PASS C# 9: {len(files)} runtime files with HUD')


def edit(file, anchor, replacement):
    src = text(file)
    J07['unique'](src, anchor)
    file.write_text(src.replace(anchor, replacement), encoding='utf8', newline='\n')


def focus(case):
    # Reuse J02's actual input/retry probes, reduced to C1. The second pass alone
    # adds observer calls on the copies of real hit tests (not the warning event).
    test = case / QA
    runner = test / 'run.ps1'
    for f in ('Scenarios.cs', 'Tracks.cs'):
        (test / f).write_bytes((HERE.parent / 'J02' / f).read_bytes())
    scenarios = test / 'Scenarios.cs'
    edit(scenarios, '!b.EncounterId.EndsWith("-04",StringComparison.Ordinal)', 'b.EncounterId!="C1-04"')
    edit(scenarios, 'test.confirm=InputKey.Q;', 'test.confirm=InputKey.V;')
    # Also try deliberately saving the first Chase for the half-HP hit confirm.
    edit(scenarios, '"edge","wall","edgeR","wallR","quake"', '"edge","wall","edgeR","wallR","quake","burst"')
    edit(scenarios, 'else if (mode=="fast") Fast(t,b,boss);', '''else if (mode=="fast") Fast(t,b,boss);
            else if (mode=="burst" && boss.Phase==2) Fast(t,b,boss);''')
    edit(scenarios, 'if (idle || mode=="fast") continue;', 'if (idle || mode=="fast" || mode=="burst") continue;')
    matrix = test / 'Matrix.cs'
    edit(matrix, 'var run = new RescueProbe', 'if (forks != "AAA") continue; var run = new RescueProbe')
    edit(matrix, 'var result = run.Journey(forks,levels,template,preset);', '''run.Check(run.g.Service.SwitchPreset(preset).Ok,"preset");
            run.Prepare("C1-01"); run.Load(); run.FirstChapter(prepareMail:true);
            string result = template+","+way;''')
    edit(test / 'Tracks.cs', 'float priorLure;', 'float priorLure, previewY; int preview;')
    edit(test / 'Tracks.cs', 'if (b.BellStep==GateBellStep.Lure)', '''if (b.BellPreview && !boss.IsWarning && !boss.IsAttacking && preview==0)
        {
            preview=t; previewY=b.BellY;
        }
        if (b.BellStep==GateBellStep.Lure && preview>0 && b.BellY!=previewY) throw new Exception("Gold lane moved");
        if (b.BellStep==GateBellStep.Lure)''')
    edit(test / 'Tracks.cs', 'tower,rescue,reason', 'tower,rescue,reason,preview')
    edit(test / 'Tracks.cs', '{g.First.HiddenEventResolved},{reason}', '{g.First.HiddenEventResolved},{reason},{preview}')
    edit(case / RT / 'Combat/BattleSimulation.cs', 'float low = Math.Min(fromX, toX)',
         'J02.Impact(enemy, attack.id); float low = Math.Min(fromX, toX)')
    edit(case / RT / 'Combat/EnemyBrain.cs', 'resolveArea?.Invoke(enemy, attack);',
         'J02.Impact(enemy, attack.id); resolveArea?.Invoke(enemy, attack);')
    bell = case / RT / 'Features/boss1/GateBellFight.cs'
    edit(bell, 'if (JumpHeight < 8)', 'J02.Impact(e, "gate_slam"); if (JumpHeight < 8)')
    edit(bell, 'EnemyBrain.Interrupt(e, BellOpeningMs);', 'J02.BellContact(e); EnemyBrain.Interrupt(e, BellOpeningMs);')
    edit(runner, 'Set-Content -LiteralPath "$out/RescueProbe.cs"', '''
$body = InsertOne $body 'controls.Frame(CombatFrameClock.TickMs);' 'Before(key,x,y); controls.Frame(CombatFrameClock.TickMs); After();'
$body = InsertOne $body 'g.Signal = e => {' 'g.Signal = e => { trace?.Signal(e);'
$body = InsertOne $body 'var c = BattlePilot.Next(g.Battle, t);' 'StartTrace(); var c = BattlePilot.Next(g.Battle, t);'
Set-Content -LiteralPath "$out/RescueProbe.cs"''')
    edit(runner, '"$PSScriptRoot/Matrix.cs"', '"$PSScriptRoot/Matrix.cs","$PSScriptRoot/Tracks.cs","$PSScriptRoot/Scenarios.cs"')
    edit(runner, "foreach ($test in 'campaign','routes','rescue','matrix')",
         "[RescueProbe]::InitJ02($out)\nforeach ($test in 'matrix')")
    edit(runner, "'PASS integrated rules'", "[RescueProbe]::Cases(); 'PASS focused C1'")
    J07['run'](case, 'focus', QA / 'run.ps1', '-Integrated')
    out, = (case / '.agents/tmp/p4-routeqa').glob('run-*')
    return out


def verify_focus(out):
    rooms, moves = rows(out / 'rooms.csv'), rows(out / 'moves.csv')
    counts = Counter(r['mode'] for r in rooms)
    expected = {m: 6 for m in ('idle','retry','counter','evade','break','cross','edge','wall','edgeR','wallR','quake','burst')}
    expected.update(natural=9, fast=9, tower=2)
    require(counts == expected, counts)
    for r in rooms:
        mode = r['mode']
        attacks = [m for m in moves if m['run'] == r['run'] and m['mode'] == mode]
        require(bool(attacks) and r['node'] == 'C1-04', r)
        if mode in ('idle', 'retry'):
            require(r['reason'] == 'defeat' and r['phase2'] == '0', r)
            continue
        require((r['rescue'] == 'True') == (mode in ('wall','wallR')) == (int(r['wall']) > 0), r)
        require((int(r['bell']) > 0) == (mode in ('counter','edge','edgeR')), r)
        bell, = [m for m in attacks if m['kind'] == 'bell' and m['attack'] == 'gate_wall_charge']
        require(bell['first'] == r['phase2'], r)
        if mode == 'cross':
            require(r['ticks'] == r['phase2'], r)
            continue
        if mode in ('burst','fast','natural'):
            require(r['reason'] == 'victory' and int(r['bossDied']) > 0, r)
        if mode == 'natural':
            require(0 < int(r['preview']) < int(r['phase2']) and bell['result'] == 'PlayerHurt', bell)
        if mode == 'burst' and r['attackScale'] == '3.000':
            require(bell['activation'] == '0' and bell['cancel'] == 'boss-death', bell)
        elif mode in ('break','tower'):
            require(bell['activation'] == '0' and bell['cancel'] == ('break' if mode=='break' else 'tower-bell'), bell)
        else:
            require(0 < int(bell['track']) < int(bell['lock']) <= int(bell['activation']) - 86, bell)
            require(0 < int(bell['activation']) < int(bell['check']) <= int(bell['lastCheck']), bell)
        if mode in ('counter','edge','edgeR'):
            require(bell['result'] == 'bell' and int(bell['end']) - int(bell['counter']) >= 251, bell)
        if mode == 'evade':
            require(bell['result'] == 'no-hit', bell)
        if mode == 'quake':
            require(any(m['kind']=='quake' and m['result']=='no-hit' for m in attacks), attacks)
    print(f'PASS {len(rooms)} C1 rooms, {len(moves)} moves, 0 double triggers: {out}')


if __name__ == '__main__':
    if sys.argv[1:] == ['--focus']:
        verify_focus(focus(stage()))
    elif sys.argv[1:] == ['--compile']:
        compile_campaign(stage())
    else:
        routes(stage())
