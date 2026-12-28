"""Build the fifth Win64 preview from a frozen overlay and a standalone preflight copy."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import argparse
import shutil
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = spec_from_file_location('digits03', HERE.parent / 'PolishBuild03/digits.py')
digits = module_from_spec(spec)
spec.loader.exec_module(digits)
polish = digits.polish
digits.HERE = polish.HERE = HERE
digits.RUN = 'run-polish05'
digits.CASE = polish.OUT / digits.RUN
polish.JOIN = HERE.parent / 'PolishJoin05'
polish.FILM = polish.build.TMP / 'polish-film05'
polish.LABEL = '剑士战斗精修'
PREVIOUS = '08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916'
SEED = polish.OUT / 'run-polish03'
check, digest, rows = polish.check, polish.digest, polish.rows
check_digits = digits.inspect
digit_report = digits.digit_report
CALLS = ('M4Game::FightNotices', 'M4Game::BossTiming', 'M4Game::BellMarkers',
         'M4Game::MineMarkers', 'M4Game::NoticeCaption', 'M4Game::NoticeReport',
         'M4Game::DrawCombo', 'ComboArt::Width', 'ComboArt::Draw', 'ComboArt::Release',
         'CourtCues::Draw', 'CourtCues::DrawClocks', 'RedRing::Draw')


def seed_files():
    check(SEED.resolve(strict=True) == SEED and not any((SEED / p).exists() for p in
          ('Project/Temp/UnityLockfile', 'inputs.sha256', 'offline.log', 'Project/Builds')), SEED)
    pins = {'parent.sha256': polish.PIN, 'packages.json': polish.town.PKGS,
            'pkgs.sha256': polish.town.PACKAGE_FILES, 'hub-candidate.sha256': polish.walk.PIN,
            'deps.zip': polish.battle.DEPS}
    for name, sha in pins.items():
        check(digest(SEED / name) == sha, name)
    check(digest(polish.BASE / 'raw.sha256') == polish.RAW, 'BattleBuild parent drift')
    check(polish.inputs(SEED) == rows(SEED / 'parent.sha256'), 'Seed source differs')
    project = SEED / 'Project'
    editor = polish.build.worker.UNITY
    version = (project / 'ProjectSettings/ProjectVersion.txt').read_text('utf8').splitlines()[0]
    check(sys.version_info >= (3, 12) and version == 'm_EditorVersion: ' + editor.parents[1].name and
          editor.is_file() and shutil.disk_usage(SEED).free > 12 * 1024**3, version)
    library = project / 'Library'
    check(library.is_dir() and not any((library / d).exists() for d in
          ('ArtifactDB-lock', 'SourceAssetDB-lock', 'ScriptAssemblies', 'Bee')), library)
    print('Existing offline seed ready:', SEED, version, flush=True)
    return pins


def prepare(case):
    pins = seed_files()
    check(case == digits.CASE and not case.exists(), case)
    case.mkdir()
    for n, sha in pins.items():
        shutil.copyfile(SEED / n, case / n)
        check(digest(case / n) == sha, n)
    project = case / 'Project'
    for d in ('Assets', 'ProjectSettings', 'Config', 'Tools', 'Packages'):
        shutil.copytree(SEED / 'Project' / d, project / d)
    check(polish.inputs(case) == rows(case / 'parent.sha256'), 'Seed copy mismatch')
    polish.build.full.source(project)
    # Extract the locked dependency snapshot locally. Never share writable files with a prior run.
    polish.battle.dependencies(case)
    shutil.copytree(SEED / 'Project/Library', project / 'Library')
    print('Ready for overlay:', case, flush=True)


def inspect(approved):
    changes = check_digits(approved)
    prior = HERE.parent / 'PolishJoin04/SHA256SUMS'
    check(digest(prior) == PREVIOUS, 'Previous revision differs')
    files = {n.removeprefix('overlay/'): h for n, h in rows(prior).items()}
    path = digits.RUNTIME + 'Adventure/'
    modified = {n for n in files if files[n] != changes.get(n)}
    added = changes.keys() - files.keys()
    check(modified == {path + n for n in ('FightNotices.cs', 'CourtCues.cs', 'CombatSliceView.cs')}
          and files.keys() <= changes.keys() and added == {path + 'ComboArt.cs', path + 'ComboArt.cs.meta'},
          ('Unexpected combat changes', modified, added))
    print('Fifth revision verified:', sorted(modified | added), flush=True)
    return changes


def report(dll, project):
    data = digit_report(dll, project)
    il = polish.walk.il(dll)[0]
    calls = {name: il.count(name.encode() + b'(') for name in CALLS}
    check(all(calls.values()), ('Missing compiled combat calls', calls))
    for old in ('NoticeThreats', 'NoticeHint', 'NoticeCourt', 'NoticeTide'):
        check(b'M4Game::' + old.encode() + b'(' not in il, 'Obsolete combat banner: ' + old)
    data['combat_calls'] = calls
    return data


def staged_build():
    """Verify the assembly while the previous editor finishes; never overlap editors."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('stage', 'compile'))
    parser.add_argument('run', choices=(digits.RUN,))
    parser.add_argument('--approved', required=True)
    args = parser.parse_args()
    case = digits.CASE
    check(case.resolve() == case, case)
    if args.action == 'stage':
        polish.assemble(case, args.approved)
        return
    previous = polish.OUT / 'run-polish04'
    check((previous / 'raw.sha256').is_file() and not (previous / 'Project/Temp/UnityLockfile').exists(),
          'Fourth editor not finished')
    check(not any((case / name).exists() for name in ('Project/Temp/UnityLockfile', 'offline.log', 'raw.sha256')),
          'Expected an unbuilt stage')
    changes = inspect(args.approved)
    check(digest(case / 'polish.sha256') == args.approved and digest(case / 'parent.sha256') == polish.PIN and
          rows(case / 'inputs.sha256') == rows(case / 'parent.sha256') | changes, 'Staged input drift')
    polish.walk.compile_player(case)
    print('raw.sha256', digest(case / 'raw.sha256'), flush=True)
    digits.validate(case, args.approved)


if __name__ == '__main__':
    polish.prepare = prepare
    polish.inspect = inspect
    digits.inspect = inspect
    digits.digit_report = report
    if sys.argv[1:2] in (['stage'], ['compile']):
        staged_build()
    else:
        digits.main()
