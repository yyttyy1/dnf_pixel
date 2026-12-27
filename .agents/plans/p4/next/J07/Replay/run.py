"""Read a J07 candidate, then run the existing J01 and integrated routeqa tests on private copies."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
import re
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
TEMP = ROOT / '.agents/tmp/p4-j07-replay'
CANDIDATE = ROOT / '.agents/tmp/p4-j07/Project'
PLANS = Path('.agents/plans')
QA = PLANS/'p4/routeqa'
J01 = PLANS/'p4/next/J01/Checks'
RUNTIME = Path('Assets/Campaign/Runtime')
TRAIL = RUNTIME/'Features/j01/WhiteStoneTrail.cs'
DATA = ('Assets/Data/Campaign.json', 'Assets/Resources/TownV02/broken.bytes',
        'Assets/Resources/TownV02/repaired.bytes')
FIXTURES = [QA/'run.ps1', QA/'Matrix.cs', J01/'probe.ps1', J01/'TrailProbe.cs', *(
    PLANS/'m4'/name for name in ('solo-trial/TrialChecks.cs', 'trial-gate/TrialInputs.cs.in',
                                 'play-rescue/RescueProbe.cs', 'unity-join/Probe.cs',
                                 'play-routes/RouteProbe.cs', 'battle-join/BattlePilot.cs', 'journey/report.json'))]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(project):
    # Same five trees, relative paths, ordering and LF records as J07/merge.py.
    records = {}
    for name in ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools'):
        directory = project/name
        require(directory.is_dir() and directory.resolve() == directory, directory)
        for file in directory.rglob('*'):
            require(not file.is_symlink() and not file.is_junction(), f'Redirected source: {file}')
            if file.is_file():
                records[file.relative_to(project).as_posix()] = digest(file.read_bytes())
    return records


def store(file, records):
    data = ''.join(f'{records[key]}  {key}\n' for key in sorted(records)).encode()
    file.write_bytes(data)
    return digest(data)


def text(file):
    return file.read_text(encoding='utf-8-sig')


def unique(source, anchor):
    require(source.count(anchor) == 1, f'Missing or ambiguous anchor: {anchor}')
    return source.index(anchor)


def schedule_mail(case):
    # The seeded C1 boss drops ashguard_mail. G02 reserves forge fees before duplicates.
    # Execute the SAME craft once while still missing the item. Keep equip after the boss.
    rescue = case/PLANS/'m4/play-rescue/RescueProbe.cs'
    matrix = case/QA/'Matrix.cs'
    source = text(rescue)
    changes = [
        ('void FirstChapter(bool rescueFirst = false)',
         'void FirstChapter(bool rescueFirst = false, bool prepareMail = false)'),
        ('        Choose("C1-04");', '''        if (prepareMail)
        {
            Check(operations.Count(o => o == MailOrder) == 1 && !P.inventory.Any(i => i.itemId == "ashguard_mail"), "mail order input");
            Prepare("C1-03", preBoss: true);
            Check(P.weaponForge.requests.Count(o => o == MailOrder) == 1 &&
                P.inventory.Count(i => i.itemId == "ashguard_mail") == 1 &&
                string.IsNullOrEmpty(CombatBuildFactory.ActivePreset(P).Get("top")), "pre-boss mail receipt or early equip");
        }
        Choose("C1-04");'''),
        ('    void Prepare(string node)', '''    const string MailOrder = "C1-03:craft:ashguard_mail";
    void Prepare(string node, bool preBoss = false)'''),
        ("            var parts = op.Split(':');", '''            if (preBoss != (op == MailOrder)) continue;
            var parts = op.Split(':');'''),
        ('        FirstChapter();', '        FirstChapter(prepareMail: true);')]
    for anchor, replacement in changes:
        unique(source, anchor)
        source = source.replace(anchor, replacement)
    rescue.write_text(source, encoding='utf-8', newline='\n')
    source = text(matrix)
    unique(source, '        FirstChapter();')
    matrix.write_text(source.replace('        FirstChapter();', '        FirstChapter(prepareMail: true);'),
                      encoding='utf-8', newline='\n')


def prepare(case, project, records):
    # Mirror only the required assets. Both PowerShell runners derive their paths from this tree.
    for name, expected in records.items():
        if name not in DATA and not (name.startswith(RUNTIME.as_posix() + '/') and name.endswith('.cs')):
            continue
        raw = (project/name).read_bytes()
        require(digest(raw) == expected, f'Candidate changed during copy: {name}')
        dest = case/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    for path in FIXTURES:
        (case/path).parent.mkdir(parents=True, exist_ok=True)
        (case/path).write_bytes((ROOT/path).read_bytes())
    schedule_mail(case)

    # Keep all integrated checks and all four phases. The campaign partial now also needs J01.
    runner = case/QA/'run.ps1'
    script = text(runner)
    index = unique(script, '    Get-Item -LiteralPath "$m4/battle-join/BattlePilot.cs"')
    script = script[:index] + '    Get-Item -LiteralPath "$scripts/Features/j01/WhiteStoneTrail.cs"\n' + script[index:]
    runner.write_text(script, encoding='utf-8', newline='\n')

    # Like J01/Checks/run.py, extract the real pointer and pause actions, without a Unity canvas.
    adv = case/RUNTIME/'Adventure'
    hud, settings = text(adv/'CampaignHud.cs'), text(adv/'SettingsHud.cs')
    trail = text(case/RUNTIME/'Features/j01/WhiteStoneHud.cs')
    actions = [hud[unique(hud, '        void TouchSite()'):unique(hud, '        void TownHud()')],
               settings[unique(settings, '        void PausePick(int i)'):unique(settings, '        string NavHelp')]]
    for source, marker, method in [(hud, 'game.PickSiteRow(i);', 'void Pick(int i)'),
                                   (trail, 'world.TouchTrail();', 'void Touch()')]:
        index = unique(source, marker)
        actions.append(method + ' ' + source[source.rindex('{', 0, index):source.index('}', index)+1])
    body = 'namespace DnfPixel.Adventure { internal sealed partial class ProbeHud {\n' + '\n'.join(actions) + '\n} }\n'
    (case/'Callbacks.cs').write_text(body, encoding='utf-8', newline='\n')

    # The original J01 snapshot had no Updraft. Only its synthetic rebind changes, like routeqa -Integrated.
    probe = case/J01/'TrailProbe.cs'
    source = re.sub(r'\bQ\b', 'V', text(probe))
    index = unique(source, '            Check(keys.Assign(Interact, InputKey.V)')
    source = source[:index] + '''            var conflict = keys.Assign(Interact, InputKey.Q);
            Check(conflict.NeedsConflictChoice && conflict.ConflictingAction == Updraft &&
                Key(Updraft) == InputKey.Q && Key(Interact) == InputKey.Z &&
                keys.Profile.FindOwner(InputKey.V) == InputActionId.None, "updraft conflict or V occupied");
''' + source[index:]
    index = unique(source, '        Check(Key(Interact) == (rebind ? InputKey.V : InputKey.Z)')
    source = source[:index] + '        Check(Key(Updraft) == InputKey.Q, "updraft lost on reload");\n' + source[index:]
    probe.write_text(source, encoding='utf-8', newline='\n')


def run(case, label, script, *args):
    with (case/f'{label}.log').open('xb') as log:
        proc = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', case/script, *args],
                              cwd=case, stdout=log, stderr=subprocess.STDOUT)
    lines = text(case/f'{label}.log').splitlines()
    print('\n'.join(lines[-16:] if proc.returncode else (line for line in lines if 'Lv90 ' not in line)), flush=True)
    proc.check_returncode()


def verify(case):
    out, = (case/'.agents/tmp/p4-routeqa').glob('run-*')
    compiled = {Path(row['Path']).resolve().relative_to(case): row['Hash'].lower()
                for row in json.loads(text(out/'inputs.json'))}
    for path in (TRAIL, RUNTIME/'Progression/WeaponForge.cs', RUNTIME/'Progression/LegacyForge.cs',
                 RUNTIME/'Progression/V3Original.cs', QA/'Matrix.cs', Path(DATA[0])):
        require(compiled.get(path) == digest((case/path).read_bytes()), f'Missing candidate input: {path}')
    expected = set(itertools.product(('chase', 'guard', 'flow'), ('standard', 'bridge', 'clock'),
                                     map(''.join, itertools.product('AB', repeat=3))))
    phases = {(key, chapter) for key in expected for chapter in ('C1', 'C2', 'C3', 'C4')}
    presets = {'chase': 'build_a', 'guard': 'build_b', 'flow': 'build_c'}
    for file, wanted in [('results', expected), ('visibility', phases)]:
        with (out/f'matrix/{file}.csv').open(encoding='utf-8-sig', newline='') as rows:
            for row in csv.DictReader(rows):
                key = row['template'], row['way'], row['forks']
                if file == 'results':
                    require(row['state'] == 'PASS' and row['preset'] == presets[key[0]] and row['grants'] == '36'
                            and row['rooms'] == ('16' if key[1] == 'standard' else '14')
                            and all(int(row[col]) > 0 for col in ('c2Ticks', 'c3Ticks', 'c4Ticks', 'trialTicks')), row)
                else:
                    key = key, row['chapter']
                    require(int(row['combatTicks']) > 0 and
                            0 <= int(row['mechanicVisibleTicks']) <= int(row['phase2AliveTicks']) <= int(row['combatTicks']), row)
                require(key in wanted, f'Unexpected or duplicate {file}: {key}')
                wanted.remove(key)
        require(not wanted, f'Missing {file}: {wanted}')
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=CANDIDATE)
    args = parser.parse_args()
    project = args.candidate.resolve(strict=True)
    require(project == CANDIDATE, f'Expected the isolated candidate at {CANDIDATE}')
    require(TEMP.resolve() == TEMP, 'Redirected replay area')
    TEMP.mkdir(parents=True, exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-', dir=TEMP))
    print(f'Replay: {case}', flush=True)
    records = manifest(project)
    stamp = store(case/'candidate.sha256', records)
    print(f'Candidate: {len(records)} files, {stamp}', flush=True)
    prepare(case, project, records)
    inputs = {file.relative_to(case).as_posix(): digest(file.read_bytes())
              for file in case.rglob('*') if file.is_file() and file.name != 'candidate.sha256'}
    inputs['Replay/run.py'] = digest(Path(__file__).read_bytes())
    print(f'Replay inputs: {store(case/"inputs.sha256", inputs)}', flush=True)
    run(case, 'trail', J01/'probe.ps1', '-CasePath', case)
    run(case, 'routeqa', QA/'run.ps1', '-Integrated')
    out = verify(case)
    require(records == manifest(project), 'Candidate changed during replay; do not publish this run')
    summary = f'PASS J07 {stamp}: 2 trail controls, 72/72 routes, 288/288 observations\nMatrix: {out / "matrix"}\n'
    (case/'pass.txt').write_text(summary, encoding='utf-8')
    print(summary, end='')


if __name__ == '__main__':
    main()
