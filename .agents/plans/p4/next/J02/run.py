"""Run routeqa's integrated matrix and the J02 input probes in a fresh scratch directory."""
from pathlib import Path
from hashlib import sha256
from argparse import ArgumentParser
import subprocess
import sys
import uuid

package = Path(__file__).resolve().parent
args = ArgumentParser(description=__doc__)
args.add_argument('--patch', action='append', choices=['bell', 'tempo'], default=[])
args.add_argument('--quick', action='store_true', help='Use standard AAA, bridge BBB and clock AAA per template')
args.add_argument('--save', help='Save the verified tables under a named evidence/ folder')
params = args.parse_args()
temp = package / 'tmp'
run = temp / uuid.uuid4().hex[:10]
run.mkdir(parents=True)
print('J02:', run, flush=True)
snapshot = temp / (run.name + '-src')
subprocess.run([sys.executable, package / 'unpack.py', snapshot.name], check=True)
build = run / 'build'
build.mkdir()
qa = snapshot / '.agents/plans/p4/routeqa'
runtime = snapshot / 'Assets/Campaign/Runtime'

def read(path):
    return path.read_text(encoding='utf-8-sig')

def edit(code, old, new):
    if code.count(old) != 1:
        raise ValueError('Missing or ambiguous anchor: ' + old)
    return code.replace(old, new)

def write(path, source):
    path.write_text(source, encoding='utf-8', newline='\n')

def ps(path):
    return "'" + path.as_posix().replace("'", "''") + "'"

def inject(source, anchor, statement):
    return edit(source, anchor, statement + '\n' + anchor)

# All modifications below are confined to the generated compilation inputs.
# Observe actual resolver entry, including misses. EnemyAttack alone marks activation.
hooks = {
    'Combat/EnemyBrain.cs': [('if (attack.shape == "line")',
        'if (!enemy.AttackResolved) J02.Impact(enemy, attack.id);')],
    'Features/boss1/GateBellFight.cs': [('if (JumpHeight < 8)', 'J02.Impact(e, "gate_slam");'),
                                        ('EnemyBrain.Interrupt(e, BellOpeningMs);',
                                         'J02.BellContact(e);')],
    'Combat/MineEncounter.cs': [('if (MineVentHits(Y))', 'J02.Impact(e, "mine_vent");')],
    'Combat/RiftBattle.cs': [('RiftRebounded = true;', 'J02.Impact(boss, "rift_reflux");')],
    'Combat/CourtEncounter.cs': [('ResolveCourt(e, a);', 'J02.Impact(e, a.id);'),
                                  ('bool reverse = CourtOnDial;', 'J02.Impact(keeper, Echo.id);')],
}
for rel in hooks:
    write(build / Path(rel).name, read(runtime / rel))
for name in params.patch:
    root = package.parents[4]
    target = build / 'GateBellFight.cs'
    before = target.read_bytes()
    subprocess.run(['git', 'apply', '-p6', '--directory=' + build.relative_to(root).as_posix(),
                    str(package / (name + '.patch'))], cwd=root, check=True)
    if before == target.read_bytes():
        raise RuntimeError('Patch not applied: ' + name)
for rel, calls in hooks.items():
    target = build / Path(rel).name
    source = read(target)
    for anchor, hook in calls:
        source = inject(source, anchor, hook)
    write(target, source)

# Reuse original Matrix, RescueProbe, campaign input adapter, legal craft operations and clocks.
matrix = read(qa / 'Matrix.cs')
# Baseline routeqa shadows foreach(var c in "AB") with a for(int c=0;...) (CS0136).
matrix = edit(matrix, 'foreach (var c in "AB")', 'foreach (var lastFork in "AB")')
matrix = edit(matrix, '{a}{b}{c}', '{a}{b}{lastFork}')
if params.quick:
    matrix = inject(matrix, 'var run = new RescueProbe', 'if (forks != (way=="bridge" ? "BBB" : "AAA")) continue;')
write(build / 'Matrix.cs', matrix)
script = read(qa / 'run.ps1')
script = script[:script.index('$root =')] + f'''
$root = {ps(snapshot)}
$p4 = "$root/.agents/plans/p4"
$m4 = "$root/.agents/plans/m4"
$out = {ps(run)}
$assets = $null
''' + script[script.index('function InsertOne'):]
script = inject(script, 'Set-Content -LiteralPath "$out/RescueProbe.cs"', '''
$body = InsertOne $body 'controls.Frame(CombatFrameClock.TickMs);' 'Before(key,x,y); controls.Frame(CombatFrameClock.TickMs); After();'
$body = InsertOne $body 'g.Signal = e => {' 'g.Signal = e => { trace?.Signal(e);'
$body = InsertOne $body 'var c = BattlePilot.Next(g.Battle, t);' 'StartTrace(); var c = BattlePilot.Next(g.Battle, t);'
''')
script = edit(script, 'Get-FileHash -LiteralPath', '''
$files = @($files | Where-Object {!(Test-Path -LiteralPath (Join-Path $PSScriptRoot $_.Name))}) + @(Get-ChildItem -LiteralPath $PSScriptRoot -Filter *.cs)
Get-FileHash -LiteralPath''')
script = edit(script, "foreach ($test in 'campaign','routes','rescue','matrix')", "foreach ($test in 'matrix')")
script = inject(script, 'foreach ($test in', '''[RescueProbe]::InitJ02($out)
''')
script += '\n[RescueProbe]::Cases()\n'
write(build / 'observe.ps1', script)
for name in ['Tracks.cs', 'Scenarios.cs']:
    write(build / name, read(package / name))
signature = ''.join(f'{sha256(path.read_bytes()).hexdigest()}  {path.name}\n'
                    for path in sorted(build.glob('*.cs')))
write(run / 'hooks.sha256', signature)
print('J02 overlay:', sha256(signature.encode()).hexdigest(), flush=True)
subprocess.run(['pwsh', '-NoProfile', '-File', build / 'observe.ps1', '-Integrated'],
               cwd=run, check=True)
check = [sys.executable, package / 'verify.py', run.name, *('--'+name for name in params.patch)]
if params.quick:
    check.append('--quick')
if params.save:
    check.extend(['--save', params.save])
subprocess.run(check, check=True)
