"""Replay locked J16 rules and compare the unmodified runs against observer copies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
J16 = runpy.run_path(str(PACK / 'J16/Checks/run.py'))
J07 = runpy.run_path(str(PACK / 'J07/Replay/run.py'))
PROJECT = J16['J16']
WORK = PROJECT.parents[1] / 'p4-j17'
EXPECTED = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'
RT = J07['RUNTIME']
digest, require, text = (J07[key] for key in ('digest', 'require', 'text'))


def save(dst, body):
    dst.write_bytes(body.encode())


def sub(body, marker, replacement):
    J07['unique'](body, marker)
    return body.replace(marker, replacement)


def stage(case):
    # Reuse the pinned J07 pilots, three equipment plans and J16 keyboard/menu shell.
    J16['fixtures'](case)
    check = text(case / 'Check.cs')
    start = J07['unique'](check, '        int ContinueRoute()')
    finish = J07['unique'](check, '        void Start()')
    end = J07['unique'](check, '        public static void CheckJourney(')
    check = check[:start] + check[finish:end] + '    }\n}\n'
    check = sub(check, 'game = new Campaign(config, path);', 'game = new Campaign(config, path); game.Signal = Signal;')
    check = sub(check, 'PresetId == "build_a"', 'PresetId == preset')
    check = sub(check, 'new TrialInputs("chase")', 'new TrialInputs(template)')
    check = sub(check, 'P.encounterCounter == 16', 'P.encounterCounter == rooms')
    check = sub(check, 'Console.WriteLine($"TRIAL ', 'trialTicks.Add(ticks); Console.WriteLine($"TRIAL ')
    check = sub(check, 'standard/chase/AAA', '{id}')
    save(case / 'Check.cs', check)
    save(case / 'Matrix.cs', text(HERE / 'Matrix.cs'))
    save(case / 'run.py', text(HERE / 'run.py'))
    script = text(case / 'rules.ps1')
    script = script[:J07['unique'](script, 'Get-FileHash -LiteralPath')]
    script = sub(script, "'p4-j16-checks'", "'p4-j17'")
    script = sub(script, "'Check.cs'", "'Check.cs','Matrix.cs'")
    save(case / 'rules.ps1', 'param([switch]$Observe, [switch]$Extra)\n' + script + text(HERE / 'rules.ps1'))
    observe(case)
    more = case / 'samples'
    more.mkdir()
    for name in ('play-rescue/RescueProbe.cs', 'play-routes/RouteProbe.cs'):
        fixture = '.agents/plans/m4/' + name
        source = (J16['REPLAY'] / fixture).read_bytes()
        require(digest(source) + '  ' + fixture in text(J16['REPLAY'] / 'inputs.sha256').splitlines(), fixture)
        code = source.decode('utf-8-sig').replace('InputKey.Q', 'InputKey.V').replace('bind Q', 'bind V').replace('== "Q"', '== "V"')
        if name.startswith('play-rescue'):
            code = sub(code, 'public sealed class RescueProbe', 'public sealed partial class RescueProbe')
            # The old page-count probe counted pre-J16 side quests; replay the
            # actual completed J16 profile below instead of assuming five rows.
            code = sub(code, 'new RescueProbe(config, folder, "bridge", "late", operations).Late();', '')
        save(more / Path(name).name, code)
    save(more / 'Matrix.cs', sub(text(case / 'Matrix.cs'), 'if (count == 9)',
                                  'Capture(count); if (count == 9)'))
    save(more / 'Extra.cs', text(HERE / 'Extra.cs'))


def observe(case):
    # Insert read-only callbacks at the actual collision tests. The clean assembly
    # uses none of these files and independently records all boss signals.
    hooks = {
        'Combat/BattleSimulation.cs': [('float low = Math.Min(fromX, toX)', 'J02.Impact(enemy, attack.id);')],
        'Combat/EnemyBrain.cs': [('resolveArea?.Invoke(enemy, attack);', 'J02.Impact(enemy, attack.id);')],
        'Features/boss1/GateBellFight.cs': [('if (JumpHeight < 8)', 'J02.Impact(e, "gate_slam");'),
                                            ('EnemyBrain.Interrupt(e, BellOpeningMs);', 'J02.BellContact(e);')],
        'Combat/MineEncounter.cs': [('if (!MineVentHits(Y)) MineVentResponse', 'J02.Impact(e, "mine_vent");')],
        'Combat/RiftBattle.cs': [('RiftRebounded = true;', 'J02.Impact(boss, "rift_reflux");')],
        'Combat/CourtEncounter.cs': [('ResolveCourt(e, a);', 'J02.Impact(e, a.id);'),
                                      ('bool reverse = CourtOnDial;', 'J02.Impact(keeper, Echo.id);')],
    }
    overlays = case / 'observe'
    overlays.mkdir()
    for rel, calls in hooks.items():
        source = text(case / 'Project' / RT / rel)
        for anchor, hook in calls:
            source = sub(source, anchor, hook + ' ' + anchor)
        save(overlays / Path(rel).name, source)
    save(overlays / 'Trace.cs', text(HERE / 'Trace.cs'))
    # J02B's preview and freeze checks, generalized to four chapters.
    tracks = text(PACK / 'J02/Tracks.cs')
    tracks = sub(tracks, 'float priorLure;', 'float priorLure, previewY; int preview;')
    tracks = sub(tracks, 'if (b.BellStep==GateBellStep.Lure)', '''if (b.BellPreview && !boss.IsWarning && !boss.IsAttacking && preview==0)
        {
            preview=t; previewY=b.BellY;
        }
        if (b.BellStep==GateBellStep.Lure && preview>0 && b.BellY!=previewY) throw new Exception("Gold lane moved");
        if (b.BellStep==GateBellStep.Lure)''')
    tracks = sub(tracks, 'tower,rescue,reason', 'tower,rescue,reason,preview')
    tracks = sub(tracks, '{g.First.HiddenEventResolved},{reason}', '{g.First.HiddenEventResolved},{reason},{preview}')
    save(overlays / 'Tracks.cs', tracks)
    scenarios = text(PACK / 'J02/Scenarios.cs')
    scenarios = sub(scenarios, 'test.confirm=InputKey.Q;', 'test.confirm=InputKey.V;')
    scenarios = sub(scenarios, '"edge","wall","edgeR","wallR","quake"', '"edge","wall","edgeR","wallR","quake","burst"')
    scenarios = sub(scenarios, 'else if (mode=="fast") Fast(t,b,boss);', '''else if (mode=="fast") Fast(t,b,boss);
            else if (mode=="burst" && boss.Phase==2) Fast(t,b,boss);''')
    scenarios = sub(scenarios, 'if (idle || mode=="fast") continue;', 'if (idle || mode=="fast" || mode=="burst") continue;')
    scenarios = sub(scenarios, '"fast","idle"', '"linger","fast","idle"')
    scenarios = sub(scenarios, 'else if (mode=="cross")', '''else if (mode=="linger")
            {
                if (t>4000) break;
                Press(); continue;
            }
            else if (mode=="cross")''')
    # Entries are exact copies made at encounter start on the natural paths.
    start = J07['unique'](scenarios, '    void StartTrace()')
    end = J07['unique'](scenarios, '    void Before(InputKey')
    scenarios = scenarios[:start] + '''    internal static void Capture(Campaign g, CombatConfig config, string name,
        string way, string path, string[] operations)
    {
        var b = g.Battle;
        string key=name.Split('-')[0]+"-"+(b.EncounterId=="C1-04" ? way : b.EncounterBranch);
        if (entries.ContainsKey(key)) return;
        string copy=Path.Combine(J02.Dir,key+".entry");
        File.Copy(path,copy);
        entries.Add(key,(new RescueProbe(config,J02.Dir,way,key+"-source",operations),copy,b.EncounterId));
    }
''' + scenarios[end:]
    save(overlays / 'Scenarios.cs', scenarios)
    fixture = '.agents/plans/m4/play-rescue/RescueProbe.cs'
    source = (J16['REPLAY'] / fixture).read_bytes()
    require(digest(source) + '  ' + fixture in text(J16['REPLAY'] / 'inputs.sha256').splitlines(), fixture)
    probe = source.decode('utf-8-sig').replace('InputKey.Q', 'InputKey.V')
    probe = sub(probe, 'public sealed class RescueProbe', 'public sealed partial class RescueProbe')
    probe = sub(probe, 'controls.Frame(CombatFrameClock.TickMs);',
                'Before(key,x,y); controls.Frame(CombatFrameClock.TickMs); After();')
    probe = sub(probe, 'g.Signal = e => {', 'g.Signal = e => { trace?.Signal(e);')
    save(overlays / 'RescueProbe.cs', probe)


def manifest(case, names, out):
    return J07['store'](case / out, {p.relative_to(case).as_posix(): digest(p.read_bytes()) for p in names})


def run(case, name):
    cmd = ['pwsh', '-NoProfile', '-NonInteractive', '-File', case / 'rules.ps1']
    if name == 'trace':
        cmd.append('-Observe')
    if name == 'extra':
        cmd.append('-Extra')
    env = dict(os.environ, TEMP=str(case), TMP=str(case))
    with (case / (name + '.log')).open('xb') as out:
        proc = subprocess.run(cmd, env=env, cwd=case, stdout=out, stderr=subprocess.STDOUT)
    lines = text(case / (name + '.log')).splitlines()
    print('\n'.join(lines[-22:] if proc.returncode else lines[-4:]), flush=True)
    proc.check_returncode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=('all','clean','trace','extra'), default='all')
    suite = parser.parse_args().suite
    require(WORK.resolve() == WORK, 'Redirected replay directory')
    WORK.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print('J17:', case, flush=True)
    pinned = PROJECT.parent / 'built-input.sha256'
    before = pinned.read_bytes()
    require(len(before.splitlines()) == 1924 and digest(before) == EXPECTED, 'J16 pin changed')
    project = case / 'Project'
    fingerprint = J16['fingerprint']
    require(before == fingerprint(PROJECT, project) == fingerprint(project), 'Source or mirror changed')
    print('J16: 1924 files', EXPECTED, flush=True)
    (case / 'source.sha256').write_bytes(before)
    try:
        stage(case)
        manifest(case, [*case.glob('*.*'), *case.glob('observe/*.cs'), *case.glob('samples/*.cs')], 'inputs.sha256')
        if suite == 'all':
            with ThreadPoolExecutor(max_workers=2) as workers:
                jobs = [workers.submit(run, case, label) for label in ('clean', 'trace', 'extra')]
                for job in jobs:
                    job.result()
        else:
            run(case, suite)
    finally:
        after = fingerprint(PROJECT)
        (case / 'after.sha256').write_bytes(after)
        require(before == after == fingerprint(project) == pinned.read_bytes(), 'Changed source or mirror')


if __name__ == '__main__':
    main()
