"""Join P73 before source sealing, and exercise the skills + journal input boundaries offline."""
from pathlib import Path
from runpy import run_path
from hashlib import sha256
import argparse
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parents[1]
AGENTS = PREP.parents[2]
P38 = '7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b'


def verify(folder, manifest):
    for line in manifest.read_text('utf8').splitlines():
        key, name = line.split('  ', 1)
        f = folder / name
        if f.resolve(strict=True) != f or sha256(f.read_bytes()).hexdigest() != key:
            raise ValueError('Evidence drift: ' + str(f))


def inputs():
    verify(AGENTS, HERE / 'inputs.sha256')
    for n in (39, 40, 73):
        pack = PREP / f'P{n}'
        verify(pack, pack / 'evidence.sha256')


inputs()
sys.path.insert(0, str(HERE.parent))
import prepare as base
from prepare import iso, RT, PREP, TMP, WORK, ROOTS, digest, need, tree, manifest, sha, json_bytes, replace_once


def stage(run, name, upstream, pin):
    need(digest(upstream / 'candidate.sha256') == pin, 'Baseline digest: ' + name)
    src = iso.local(upstream / 'Project')
    before = tree(src, ROOTS)
    need(sha(manifest(before)) == pin, 'Baseline content: ' + name)
    out = run / name / 'Project'
    base.copy(src, out, before)
    return out, before


def add(project, n):
    return run_path(str(PREP / f'P{n}/wire.py'))['apply'](project)


def sources(project, files, dest):
    keys = {'Assets/Data/Campaign.json', 'Assets/Resources/TownV02/broken.bytes', 'Assets/Resources/TownV02/repaired.bytes'}
    base.copy(project, dest, {k:v for k,v in files.items() if k in keys or
              k.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and k.endswith('.cs')})


def compile_run(dest):
    run_path(str(PREP.parent / 'next/G08/check.py'))['compile_and_run'](dest)
    return digest(dest / 'run.log')


def journal_capture(folder):
    hud = (folder / RT / 'Adventure/JournalHud.cs').read_text('utf8')
    shell = (folder / RT / 'Adventure/CampaignHud.cs').read_text('utf8')
    left = shell.index('        JournalBook journal;')
    hooks = shell[left:shell.index('\n    }', left)]
    hud = replace_once(hud, 'public sealed partial class M4Game', 'internal sealed partial class RecordedJournal')
    key = '        static readonly string[] journalGroups'
    hud = replace_once(hud, key, hooks+'\n'+key)
    (folder / 'Assets/RecordedJournal.cs').write_bytes(hud.encode())
    (folder / 'Assets/Capture.cs').write_bytes((PREP / 'P73/Capture.cs').read_bytes())


def journal(project, files, dest):
    sources(project, files, dest)
    journal_capture(dest)
    (dest / 'Check.cs').write_bytes((PREP / 'P73/Check.cs').read_bytes())
    actual = compile_run(dest)
    need(actual == digest(PREP / 'P73/results.txt'), 'P73 replay changed')
    return actual


def migrated(run, source, files):
    dest = run / 'live-test'
    sources(source, files, dest)
    origin = run / 'migration/模拟读写/迁入与本机设置联测'
    prior = tree(origin)
    base.copy(origin, dest / '迁档', prior)
    (dest / 'Check.cs').write_bytes((HERE / 'Migrated.cs').read_bytes())
    actual = compile_run(dest)
    need(tree(dest / '迁档') == prior, 'journal modified migrated data')
    return actual


def release(run):
    need(digest(base.J26 / 'candidate.sha256') == base.DEV, 'J26 dev pin')
    upstream = base.J26 / 'release'
    project, original = stage(run, 'journal', upstream, base.RELEASE)
    changed, patches = add(project, 73)
    for name, data in patches.items():
        need(data == (PREP / 'P73' / name).read_bytes(), 'P73 release patch drift: ' + name)
    verify(project, PREP / 'P73/changes.sha256')
    files = tree(project, ROOTS)
    need(files == {**original, **{k.relative_to(project).as_posix():sha(v) for k,v in changed.items()}}, 'Extra files')
    (project.parent / 'candidate.sha256').write_bytes(manifest(files))
    merged, integrated = base.compose(run, project, files)
    iso.WORK = run
    output, info = iso.prepare(merged, sha(manifest(integrated)))
    prepared, audit = base.validate(run, output, info)
    print('PASS release sources', info['prepared'], flush=True)
    settings = base.events(run, output / 'Project', prepared)
    migration = base.migration(run, output / 'Project', info['prepared'])
    live = migrated(run, output / 'Project', prepared)
    checks = journal(output / 'Project', prepared, run / 'journal-test')
    need(tree(upstream / 'Project', ROOTS) == original and tree(project, ROOTS) == files and
         tree(merged, ROOTS) == integrated and tree(output / 'Project', ROOTS) == prepared, 'Release drift')
    return dict(pin=base.RELEASE, journal=sha(manifest(files)), integrated=info['source'],
                prepared=info['prepared'], rules=info['rules'], offline=info['offline'], audit=audit,
                settings=settings, migration=migration, migratedLog=live, journalLog=checks)


def book_capture(folder):
    hud = (folder / RT / 'Adventure/SkillBookHud.cs').read_text('utf8')
    hud = replace_once(hud, 'public sealed partial class M4Game', 'internal sealed partial class RecordedBook')
    (folder / 'Assets/RecordedBook.cs').write_bytes(hud.encode())
    (folder / 'Assets/RecordedBookProbe.cs').write_bytes((PREP / 'P40/RecordedBook.cs').read_bytes())


def book(project, files, dest):
    sources(project, files, dest)
    book_capture(dest)
    # The P60 pose suite needs artwork outside this P38+39+73+40 composition.
    check = (PREP / 'P40/Check.cs').read_text('utf8')
    check = check[:check.index('    static void Orders()')] + check[check.index('    static void Main()'):]
    check = replace_once(check, '        Orders();', '')
    (dest / 'Check.cs').write_bytes(check.encode())
    result = compile_run(dest)
    for name in ('layouts.csv','panels.jsonl'):
        need(digest(dest / name) == digest(PREP / 'P40' / name), name)
    return result


def switching(project, files, dest):
    sources(project, files, dest)
    journal_capture(dest)
    book_capture(dest)
    keyboard = dest / RT / 'Input/UnityKeyboardAdapter.cs'
    data = keyboard.read_text('utf8')
    data = replace_once(data, 'public static bool IsDown(InputKey key)',
        'internal static InputKey[] Down = System.Array.Empty<InputKey>();\n        public static bool IsDown(InputKey key)')
    data = replace_once(data, 'UnityEngine.Input.GetKeyDown(ToKeyCode(key))', 'System.Array.IndexOf(Down, key) >= 0')
    data = replace_once(data, 'UnityEngine.Input.GetKey(ToKeyCode(key))', 'IsDown(key)')
    keyboard.write_bytes(data.encode())
    (dest / 'Check.cs').write_bytes((HERE / 'Switch.cs').read_bytes())
    return compile_run(dest)


def skills(run):
    upstream = TMP / 'p4-prep-p38'
    project, original = stage(run, 'skills', upstream, P38)
    add(project, 39)
    changed, _ = add(project, 73)
    book_changes = add(project, 40)
    files = tree(project, ROOTS)
    (project.parent / 'candidate.sha256').write_bytes(manifest(files))
    common = sorted(path.relative_to(project).as_posix() for path in set(changed) & set(book_changes))
    need(len(common) == 4, common)
    # A second order on a new copy must preserve every shared method, not just compile.
    alt = run / 'reverse/Project'
    subset = {k:v for k,v in original.items() if k.startswith(RT.as_posix()+'/')}
    base.copy(upstream / 'Project', alt, subset)
    for pack in (39,40,73):
        add(alt, pack)
    need(tree(alt) == {k:v for k,v in files.items() if k.startswith(RT.as_posix()+'/')}, 'noncommuting HUD changes')
    print('PASS P73 and P40 both orders', common, flush=True)
    report = dict(pin=P38, integrated=sha(manifest(files)), files=len(files), shared=common,
                  inputLog=switching(project, files, run / 'switch-test'),
                  journalLog=journal(project, files, run / 'journal-book-test'),
                  bookLog=book(project, files, run / 'book-test'))
    need(tree(upstream / 'Project', ROOTS) == original and tree(project, ROOTS) == files, 'Skill input drift')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=('release','skills','both'), default='both')
    args = parser.parse_args()
    expected = iso.read(HERE / 'results.json')
    need(digest(HERE / 'delta.sha256') == digest(PREP / 'P73/changes.sha256'), 'Unexpected release delta')
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='journal-', dir=iso.local(WORK)))
    print('Journal:', run, flush=True)
    for name, action in [('release', release), ('skills', skills)]:
        if args.stage in ('both', name):
            report = action(run)
            (run / (name + '.json')).write_bytes(json_bytes(report))
            need(report == expected[name], 'Evidence drift: ' + name)
            print('PASS', name, report['integrated'], flush=True)
    base.pins()
    inputs()


if __name__ == '__main__':
    main()
