"""Rebuild or audit an assembled P80; run the actual C# 9 runtime and isolated replay fixtures."""
import argparse
from pathlib import Path
from runpy import run_path
import shutil
import sys
import tempfile

from join import AGENTS, HERE, J30, LAYERS, P78, P80, PREP, RT, SOURCE, TMP, apply, digest, listing, need, sources

WORK = TMP/'p4-prep-p80'
NEXT = PREP.parent/'next'
P40, P41, P60, P70 = (PREP/n for n in ('P40', 'P41', 'P60', 'P70'))
V11 = run_path(str(PREP/'P78/join.py'))
encode, files, sha = (V11[k] for k in ('encode', 'files', 'sha'))
BASE = TMP/'p4-prep-p78/Project'


def inputs():
    paths = {SOURCE.parent/'compile.rsp', BASE.parent/'candidate.sha256', *V11['PIN']}
    paths.update(NEXT/name for name in ('J43/merge.py', 'J16/Checks/run.py', 'G08/check.py', 'G09/Accounts.cs',
                                       'J28/Validation/Controls.cs'))
    paths.update(PREP/name for name in ('P78/join.py', 'P73/wire.py', 'P73/Capture.cs', 'P36/Journal/Switch.cs',
                                       'P40/RecordedBook.cs', 'P41/check.py', 'P70/check.py', 'P70/forge.py',
                                       'P70/bank.csv', 'P13/Checks/RaidPilot.cs', 'P16/Checks/RaidProfiles.cs',
                                       'P79/join.py', 'P81/join.py', 'P81/check.py', 'P82/wire.py'))
    for pack in (*LAYERS, 'P81', 'P82'):
        paths.add(PREP/pack/'Check.cs')
    for pack in (*LAYERS, 'P73', 'P78', 'P79', 'P81', 'P82'):
        paths.update((PREP/pack/'Runtime').glob('*.cs*'))
    for pack in LAYERS:
        paths.add(PREP/pack/'wire.py')
    paths.update((P70/'Sounds').glob('*.wav*'))
    paths.update((P60/'art').glob('*.png'))
    paths.add(P60/'art/index.json')
    return {f.relative_to(AGENTS).as_posix(): digest(f) for f in paths}


def conflict_checks(project, home):
    # Missing fifth argument, last layer sound collision and a repeated install must
    # all fail before the first caller file is touched. Recover on the same subset.
    case = home/'conflict/Project'
    required = {RT/name for name in ('Adventure/JournalTasks.cs', 'Adventure/ExpeditionHall.cs',
                'Adventure/SoloForms.cs', 'Combat/SwordForms.cs', 'Eraser/RaidFighter.cs', 'Eraser/RaidFrame.cs')}
    for rel in required | set(sources()):
        (case/rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE/rel, case/rel)
    def reject(reason):
        old = files(case)
        try:
            apply(case)
        except ValueError as e:
            need(reason in str(e) and old == files(case), str(e))
        else:
            raise ValueError('P80 accepted conflict: '+reason)
    fighter = RT/'Eraser/RaidFighter.cs'
    shutil.copyfile(SOURCE/fighter, case/fighter)
    reject('incomplete P78')
    shutil.copyfile(BASE/fighter, case/fighter)
    conflict = case/'Assets/Resources/CampaignSounds/V12FoxCast.wav'
    conflict.parent.mkdir(parents=True, exist_ok=True)
    conflict.write_bytes(b'collision')
    reject('collision:')
    conflict.unlink()
    delta = apply(case)
    need(len(delta)==94 and all(digest(f)==digest(project/f.relative_to(case)) for f in delta), 'recovery drift')
    reject('already present')
    print('PASS incomplete P78, P70 collision, recovery and duplicate refusal', flush=True)


def rollback(project, home, candidate):
    baseline = listing(BASE.parent/'candidate.sha256')
    delta = {k:h for k,h in candidate.items() if h!=baseline.get(k)}
    need(len(delta)==94 and {**baseline, **delta}==candidate, 'wrong V12 delta')
    (home/'changes.sha256').write_bytes(encode(delta))
    restore = home/'rollback/Project'
    for name in baseline:
        target = restore/name
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile((BASE if name in delta else project)/name, target)
    need(sha(encode(files(restore))) == P78, 'rollback mismatch')
    (restore.parent/'candidate.sha256').write_bytes(encode(baseline))
    print('PASS rollback',len(baseline),P78,flush=True)


def replace(src, before, after):
    need(src.count(before) == 1, 'fixture drift: '+before)
    return src.replace(before, after)


def instrument(case):
    # Keep the order, range and audio choreography from P70 including G09's earned builds.
    sys.path.insert(0, str(P70))
    run_path(str(P70/'check.py'))['instrument'](case)
    assets = case/'Assets'
    text = (NEXT/'G09/Accounts.cs').read_text('utf-8-sig')
    setup = text[:text.index('    static void Main(')] + text[text.index('    Accounts(string job'):text.index('    // Sword input')]
    setup = replace(setup, 'sealed class Accounts', 'sealed partial class Accounts')
    (assets/'Outfits.cs').write_bytes((replace(setup, 'rows, seats, faces;', 'rows;') + '}\n').encode())
    for pack, cls in ((P40, 'BookChecks'), (P60, 'PoseChecks')):
        body = replace((pack/'Check.cs').read_text('utf8'), 'static class Check', 'static class '+cls)
        (assets/(cls+'.cs')).write_bytes(replace(body, 'static void Main()', 'internal static void Verify()').encode())
    # Same methods, recording the HUD calls instead of invoking engine draw APIs.
    for panel, proof in [('Book', P40/'RecordedBook.cs'), ('Journal', PREP/'P73/Capture.cs')]:
        hud = case/RT/'Adventure'/('SkillBookHud.cs' if panel == 'Book' else 'JournalHud.cs')
        body = replace(hud.read_text('utf8'), 'public sealed partial class M4Game',
                       'internal sealed partial class Recorded'+panel)
        if panel == 'Journal':
            shell = (case/RT/'Adventure/CampaignHud.cs').read_text('utf8')
            left = shell.index('        JournalBook journal;')
            key = '        static readonly string[] journalGroups'
            body = replace(body, key, shell[left:shell.index('\n    }', left)]+'\n'+key)
        (assets/('Capture'+panel+'.cs')).write_bytes(body.encode())
        shutil.copyfile(proof, assets/proof.name)
    # Only replace engine key polling in the console fixture. InputRouter, world,
    # shortcuts, clock and the entire combat command pipeline run the installed code.
    adapter = case/RT/'Input/UnityKeyboardAdapter.cs'
    marker = 'public static bool IsDown(InputKey key)'
    keyboard = replace(adapter.read_text('utf8'), marker,
                       'internal static InputKey[] Down = System.Array.Empty<InputKey>();\n        '+marker)
    keyboard = replace(keyboard, 'UnityEngine.Input.GetKeyDown(ToKeyCode(key))', 'System.Array.IndexOf(Down, key) >= 0')
    adapter.write_bytes(replace(keyboard, 'UnityEngine.Input.GetKey(ToKeyCode(key))', 'IsDown(key)').encode())
    switch = (PREP/'P36/Journal/Switch.cs').read_text('utf8')
    (assets/'Switch.cs').write_bytes(replace(switch, 'static void Main()', 'internal static void Switch()').encode())
    shutil.copyfile(HERE/'KeyboardRun.cs', assets/'KeyboardRun.cs')
    check = case/'Check.cs'
    start = 'CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;'
    driver = replace(check.read_text('utf8'), start, start+'''
        RecordedJournal.Switch();
        BookChecks.Verify();
        PoseChecks.Verify();''')
    check.write_bytes(replace(driver, '        foreach (var reward', '        KeyboardRun.Verify(config);\n        foreach (var reward').encode())


def compile_campaign(project, home):
    # J43's compiler takes its output directory from project.parent. Give it a
    # private copy of just the compilation units so --project never writes to input.
    folder = home/'compile'
    shutil.copytree(project/RT, folder/RT, ignore=shutil.ignore_patterns('*.meta'))
    compiler = run_path(str(NEXT/'J43/merge.py'))['compile_campaign']
    compiler.__globals__.update(WORK=home, SRC=SOURCE)
    compiler(folder)


def replay_sources(project, case):
    for file in project.rglob('*.cs'):
        if not (file.is_relative_to(project/RT) or file.is_relative_to(project/'Assets/Scripts/Characters')):
            continue
        target = case/file.relative_to(project)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, target)
    for rel in ('Assets/Data/Campaign.json', 'Assets/Resources/TownV02/broken.bytes', 'Assets/Resources/TownV02/repaired.bytes'):
        (case/rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(project/rel, case/rel)


def exercise(project, home):
    case = home/'play'
    replay_sources(project, case)
    instrument(case)
    run_path(str(NEXT/'G08/check.py'))['compile_and_run'](case)
    run_path(str(P41/'check.py'))['audit'](case)
    comparisons = {}
    for pack, names in ((PREP/'P39', ['replay.csv']), (P40, ['layouts.csv', 'panels.jsonl']),
                        (P41, ['hits.csv', 'matrix.csv', 'edges.csv', 'ticks.sha256']), (P70, ['feedback.csv'])):
        for name in names:
            need(digest(case/name) == digest(pack/name), 'gameplay drift: '+name)
            comparisons[name] = digest(case/name)
    (home/'replay.sha256').write_bytes(encode(comparisons))
    (home/'results.txt').write_bytes((case/'run.log').read_bytes().replace(b'\r\n', b'\n'))
    print('PASS gameplay and HUD files byte-identical:', len(comparisons), flush=True)


def modes(project, home):
    # Keep the public db4641... input intact. Use a private subset for the two
    # modes; neither harness nor installation touches the other teams' copies.
    extra = home/'modes'
    folder = extra/'Project'
    replay_sources(project, folder)
    changed = run_path(str(HERE/'modes.py'))['apply'](folder)
    delta = {p.relative_to(folder).as_posix(): digest(p) for p in changed}
    (home/'modes.sha256').write_bytes(encode(delta))
    compile_campaign(folder, extra)
    solo = extra/'solo'
    replay_sources(folder, solo)
    for name in ('P13/Checks/RaidPilot.cs','P16/Checks/RaidProfiles.cs'):
        shutil.copyfile(PREP/name, solo/'Assets'/Path(name).name)
    shutil.copyfile(PREP/'P82/Check.cs', solo/'Check.cs')
    hud = (folder/RT/'Adventure/SoloAbilityHud.cs').read_text('utf8')
    hud = replace(hud, 'public sealed partial class M4Game', 'internal sealed partial class Recorded')
    (solo/'Assets/Recorded.cs').write_bytes(hud.encode())
    run_path(str(NEXT/'G08/check.py'))['compile_and_run'](solo)
    for name in ('matrix.csv', 'hud.txt'):
        need(digest(solo/name) == digest(PREP/'P82'/name), name)
    # Import P81's local dependency in this interpreter without switching its work root.
    local = sys.modules.pop('join', None)
    sys.path.insert(0, str(PREP/'P81'))
    try:
        pair = run_path(str(PREP/'P81/check.py'))
    finally:
        sys.path.pop(0)
        sys.modules.pop('join', None)
        if local:
            sys.modules['join'] = local
    pair['replay'](extra, folder)
    need(digest(extra/'results.txt') == digest(PREP/'P81/results.txt'), 'pair replay')
    report = (solo/'run.log').read_bytes().replace(b'\r\n', b'\n') + (extra/'results.txt').read_bytes()
    (home/'mode-results.txt').write_bytes(report)
    print('PASS P79/P81/P82', len(delta), 'files', sha(encode(delta)), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, help='read-only preassembled P80')
    parser.add_argument('--record', action='store_true', help='replace P80 evidence after a successful fresh build')
    args = parser.parse_args()
    need(not (args.record and args.project), 'record only on a fresh rebuild')
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, WORK)
    home = Path(tempfile.mkdtemp(prefix='verify-', dir=WORK))
    print(home, flush=True)
    need(digest(SOURCE.parent/'candidate.sha256')==J30 and digest(BASE.parent/'candidate.sha256')==P78, 'baseline drift')
    refs = inputs()
    if not args.record:
        need(listing(HERE/'inputs.sha256')==refs, 'input drift')
    (home/'inputs.sha256').write_bytes(encode(refs))
    project = args.project.resolve(strict=True) if args.project else home/'Project'
    if not args.project:
        shutil.copytree(SOURCE, project)
        apply(project)
    candidate = files(project)
    need(sha(encode(candidate)) == P80, 'wrong candidate')
    (home/'candidate.sha256').write_bytes(encode(candidate))
    conflict_checks(project, home)
    compile_campaign(project, home)
    exercise(project, home)
    modes(project, home)
    rollback(project, home, candidate)
    need(files(project)==candidate and inputs()==refs, 'inputs changed during replay')
    output = ('changes.sha256','inputs.sha256','replay.sha256','results.txt','modes.sha256','mode-results.txt')
    evidence = {name:digest(home/name) for name in output}
    evidence.update({name:digest(HERE/name) for name in ('join.py','modes.py','verify.py','KeyboardRun.cs')})
    (home/'evidence.sha256').write_bytes(encode(evidence))
    for name in (*output,'evidence.sha256'):
        if args.record:
            shutil.copyfile(home/name, HERE/name)
        else:
            need(digest(home/name)==digest(HERE/name), 'evidence drift: '+name)
    print('P80 PASS', len(candidate), P80)


if __name__ == '__main__':
    main()
