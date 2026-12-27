"""Replay all three ranges on a checked, disposable P38 + P39 + P40 campaign."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import argparse
import csv
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
NEXT = HERE.parents[1]/'next'
TMP = AGENTS/'tmp'
WORK = TMP/'p4-prep-p41'
J26 = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
BASE = TMP/'p4-prep-p38'
PIN = '7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b'
BUILD = NEXT/'G08/check.py'
OUTFITS = NEXT/'G09/Accounts.cs'


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def stage(case):
    sources = {}

    def capture(f, expected=None):
        h = digest(f)
        if expected and h != expected:
            raise ValueError('Input drift: '+str(f))
        sources[f.relative_to(AGENTS).as_posix()] = h

    capture(TMP/'p4-j26/candidate.sha256', J26)
    capture(BASE/'candidate.sha256', PIN)
    capture(BUILD)
    capture(OUTFITS)
    for line in (BASE/'candidate.sha256').read_text('utf8').splitlines():
        h, rel = line.split('  ', 1)
        if rel == 'Assets/Data/Campaign.json' or rel.endswith('.cs') and rel.startswith(
                ('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')):
            src = BASE/'Project'/rel
            capture(src, h)
            (case/rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, case/rel)
    for pack in ('P39','P40'):
        path = HERE.parent/pack
        for f in [path/'wire.py', *sorted((path/'Runtime').glob('*.cs*'))]:
            capture(f)
        run_path(str(path/'wire.py'))['apply'](case)
    (case/'inputs.sha256').write_bytes(''.join(f'{h}  {name}\n' for name,h in sorted(sources.items())).encode())
    changes = run_path(str(HERE/'wire.py'))['apply'](case)
    (case/'changes.sha256').write_bytes(''.join(f'{digest(f)}  {f.relative_to(case).as_posix()}\n'
                                                for f in sorted(changes)).encode())
    # Reuse G09's paid 36-claim + full crafting path as fixture setup. No battle code is mocked.
    text = OUTFITS.read_text('utf-8-sig')
    code = text[:text.index('    static void Main(')] + text[text.index('    Accounts(string job'):text.index('    // Sword input')]
    code = code.replace('sealed class Accounts','sealed partial class Accounts').replace('rows, seats, faces;', 'rows;') + '}\n'
    (case/'Assets/Outfits.cs').write_bytes(code.encode())
    shutil.copyfile(HERE/'Check.cs', case/'Check.cs')


def audit(case):
    with (case/'matrix.csv').open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 36 or any(r['seed'] != '103' or r['ticks'] != '1200' or r['passed'] != 'True' for r in rows):
        raise ValueError('Matrix not complete')
    lookup = {(r['job'],r['build'],r['layout'],r['mode']): r for r in rows}
    for job in ('swordsman','summoner'):
        for build in ('build_a','build_b','build_c'):
            gains = []
            for mode in ('Relay','Cross','Escort'):
                old, new = [lookup[job,build,layout,mode] for layout in ('old','swap')]
                gains.extend((float(new[k])-float(old[k]))*sign for k,sign in (
                    ('damage',1),('spent',-1),('ownerLoss',-1),('escortLoss',-1)))
            if min(gains) >= 0 and max(gains) > 0:
                raise ValueError('New layout dominates all three: '+job+' '+build)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Redirected temporary root')
    case = Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))/'Project'
    case.mkdir()
    print(case,flush=True)
    stage(case)
    run_path(str(BUILD))['compile_and_run'](case)
    audit(case)
    files = ['inputs.sha256','changes.sha256','matrix.csv','hits.csv','edges.csv','ticks.sha256','results.txt']
    shutil.copyfile(case/'run.log',case/'results.txt')
    refs = [HERE/name for name in ('check.py','wire.py','Check.cs')] + sorted((HERE/'Runtime').glob('*.cs*'))
    manifest = ''.join(f'{digest(f)}  {f.relative_to(HERE).as_posix()}\n' for f in refs)
    manifest += ''.join(f'{digest(case/f)}  {f}\n' for f in files)
    (case/'evidence.sha256').write_bytes(manifest.encode())
    for name in files + ['evidence.sha256']:
        if args.record:
            shutil.copyfile(case/name,HERE/name)
        elif digest(case/name) != digest(HERE/name):
            raise ValueError('Evidence drift: '+name)
    print('P41 PASS',digest(case/'evidence.sha256'))


if __name__ == '__main__':
    main()
