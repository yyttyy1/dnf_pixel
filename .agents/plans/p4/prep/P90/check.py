"""Rebuild P90 in a fresh, private P78 subset. Keep probes out of the installable project."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from wire import HERE, TMP, RT, apply, patches, plan

PREP = HERE.parent
WORK = TMP/'p4-prep-p90'
P78 = TMP/'p4-prep-p78'
J30 = TMP/'p4-j30'
BUILD = PREP.parent/'next/G08/check.py'
SOURCES = ('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')


def require(ok, note):
    if not ok:
        raise ValueError(note)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def hashes(paths, base):
    return ''.join(f'{digest(p)}  {p.relative_to(base).as_posix()}\n' for p in sorted(paths)).encode()


def files(folder):
    return hashes([f for f in folder.rglob('*') if f.is_file()], folder)


def fixed(p, value):
    require(digest(p) == value, 'Manifest changed: '+str(p))
    return {line[66:]:line[:64] for line in p.read_text('utf8').splitlines()}


def prepare(project):
    base = fixed(J30/'candidate.sha256', 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c')
    delta = fixed(P78/'candidate.sha256', 'f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50')
    inputs = [J30/'candidate.sha256', P78/'candidate.sha256', BUILD, PREP/'P28/Verify/SideHuntCheck.cs',
              PREP/'P73/Check.cs', PREP/'P73/Capture.cs', PREP/'P88/join.py', PREP/'P84/join.py']
    extras = {'Assets/Data/Campaign.json', 'Assets/Resources/P4/idle/06B.png.meta',
              'Assets/Resources/TownV02/chapter_decor.bytes.meta', 'Assets/Resources/CampaignSounds/Bell.wav.meta',
              'Assets/Resources/TownV02/broken.bytes', 'Assets/Resources/TownV02/repaired.bytes',
              'Assets/Resources/TownV02/Quay/bell_quay_objects.bytes', 'Assets/Resources/TownV02/Quay/bell_quay_walkmask.bytes'}
    for key, value in delta.items():
        if key not in extras and not (key.startswith(SOURCES) and key.endswith('.cs')):
            continue
        src = (J30 if base.get(key) == value else P78)/'Project'/key
        target = project/key
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        require(digest(target) == value, key)
        inputs.append(src)
    for pkg in ('P30','P45','P46','P47','P56','P57','P68','P72'):
        source = PREP/pkg
        inputs += [f for f in source.rglob('*') if f.is_file() and f.relative_to(source).parts[0] in
                   ('Runtime','Integration','Join','apply.py','Sounds','bank.csv')]
    inputs += [PREP/p for p in ('P46/Art/street.png','P46/Art/signs.png','P47/Art/masks.png',
             'P62/atlas/06A.png','P63/Resources/TownV02/Festival/copper_leaf.bytes',
             'P63/Resources/TownV02/Festival/paper_kite.bytes','P72/Art/keepsakes.png')]
    (project.parent/'inputs.sha256').write_bytes(hashes(inputs, TMP.parent))
    run_path(str(PREP/'P88/join.py'))['common'](project, 15)
    run_path(str(PREP/'P84/join.py'))['apply'](project)
    (project.parent/'before.sha256').write_bytes(files(project))


def verify(project):
    before, after, read = plan(project)
    def rejected():
        state = files(project)
        try:
            apply(project)
        except ValueError:
            require(state == files(project), 'partial conflict write')
        else:
            raise ValueError('Expected conflict rejection')

    p = project/RT/'Adventure/QuayHud.cs'
    p.write_bytes(before[p].replace(b'Label(373,23,350,target', b'Label(372,23,350,target'))
    rejected()
    p.write_bytes(before[p])
    for key, raw in patches(project, before, after).items():
        (project.parent/key).write_bytes(raw)
    paths = apply(project)
    rejected()
    snapshot = hashes(paths, project)
    (project.parent/'changes.sha256').write_bytes(snapshot)
    for p, old in before.items():
        require(read(p) == after[p], p)
        if old is None:
            p.unlink()
        else:
            p.write_bytes(old)
    require(files(project) == (project.parent/'before.sha256').read_bytes(), 'rollback mismatch')
    require(hashes(apply(project),project) == snapshot, 're-install mismatch')
    print('PASS preflight: late conflict, duplicate, rollback, reinstall', len(paths), flush=True)


def runner(project):
    folder = project.parent/'Probe'
    for f in (project/'Assets').rglob('*'):
        if f.suffix not in ('.cs','.json','.bytes'):
            continue
        dest = folder/f.relative_to(project)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dest)
    adv = folder/RT/'Adventure'
    hud = (adv/'JournalHud.cs').read_text('utf8')
    source = (adv/'CampaignHud.cs').read_text('utf8')
    start = source.index('        JournalBook journal;')
    hooks = source[start:source.index('\n    }', start)]
    hud = hud.replace('public sealed partial class M4Game','internal sealed partial class RecordedJournal')
    hud = hud.replace('        static readonly string[] journalGroups',hooks+'\n        static readonly string[] journalGroups')
    (folder/'Assets/RecordedJournal.cs').write_bytes(hud.encode())
    shutil.copyfile(PREP/'P73/Capture.cs',folder/'Assets/Capture.cs')
    old = (PREP/'P73/Check.cs').read_text('utf8')
    old = old.replace('internal static class Check', 'internal static partial class Check')
    old = old.replace('        PartialSurvey();', '        OptionalCases();\n        PartialSurvey();')
    (folder/'Check.cs').write_bytes(old.encode())
    moves = (PREP/'P28/Verify/SideHuntCheck.cs').read_text('utf8')
    moves = moves[moves.index('    static int Axis('):moves.index('    static void Journey(')]
    probe = (HERE/'Cases.cs').read_text('utf8').replace('    // HUNT_INPUT', moves)
    (folder/'Assets/OptionalProbe.cs').write_bytes(probe.encode())
    run_path(str(BUILD))['compile_and_run'](folder)
    # Substitute only the physical input backend for the second pass.
    adapter = folder/RT/'Input/UnityKeyboardAdapter.cs'
    text = adapter.read_text('utf8').replace('UnityEngine.Input.GetKeyDown(ToKeyCode(key))','key == Check.Down')
    text = text.replace('UnityEngine.Input.GetKey(ToKeyCode(key))','key == Check.Held')
    adapter.write_bytes(text.encode())
    (folder/'Check.cs').write_bytes(old.replace('foreach (var job in new[] { "swordsman", "summoner" })',
        'if (PhysicalProbe) { Navigate(); return; }\n        foreach (var job in new[] { "swordsman", "summoner" })').encode())
    first = (folder/'run.log').read_bytes()
    run_path(str(BUILD))['compile_and_run'](folder)
    (project.parent/'results.txt').write_bytes((first+(folder/'run.log').read_bytes()).replace(b'\r',b''))


def linked(project, source, pin):
    source = source.absolute()
    require(source.resolve(strict=True)==source and source.is_relative_to(TMP) and source.name=='Project',source)
    manifest = fixed(source.parent/'candidate.sha256',pin)
    names = ['Assets/Data/Campaign.json','Assets/Resources/TownV02/broken.bytes','Assets/Resources/TownV02/repaired.bytes',
             'Assets/Resources/TownV02/Quay/bell_quay_objects.bytes','Assets/Resources/TownV02/Quay/bell_quay_walkmask.bytes']
    names += [k for k in manifest if k.startswith(SOURCES) and k.endswith('.cs')]
    for key in names:
        src = source/key
        dest = project/key
        require(src.resolve()==src and src.is_relative_to(source) and dest.resolve()==dest and dest.is_relative_to(project), key)
        dest.parent.mkdir(exist_ok=True,parents=True)
        with dest.open('xb') as out:
            out.write(src.read_bytes())
        require(digest(dest)==manifest[key],key)
    for file in ('OptionalJournal.cs','JournalRoute.cs'):
        require(digest(project/RT/'Adventure'/file)==digest(HERE/'Runtime'/file), file+' revision')
    (project.parent/'linked.sha256').write_bytes(files(project))
    runner(project)
    print('P90 linked PASS',pin, digest(project.parent/'linked.sha256'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--linked',type=Path,help='read-only, already patched cumulative Project')
    parser.add_argument('--pin',help='required candidate.sha256 digest for --linked')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, WORK)
    case = Path(tempfile.mkdtemp(dir=WORK,prefix='book-'))
    print(case, flush=True)
    project = case/'Project'
    if args.linked:
        linked(project,args.linked,args.pin)
        return
    prepare(project)
    verify(project)
    runner(project)
    evidence = ['inputs.sha256','before.sha256','changes.sha256','journal.patch','route.patch','results.txt']
    refs = [HERE/name for name in ('wire.py','check.py','Cases.cs')] + list((HERE/'Runtime').glob('*.cs'))
    (case/'evidence.sha256').write_bytes(hashes(refs,HERE)+hashes([case/name for name in evidence], case))
    for key in evidence+['evidence.sha256']:
        if args.record:
            shutil.copyfile(case/key,HERE/key)
        else:
            require(digest(case/key) == digest(HERE/key), key+' drift')
    print('P90 PASS', digest(case/'evidence.sha256'))


if __name__ == '__main__':
    main()
