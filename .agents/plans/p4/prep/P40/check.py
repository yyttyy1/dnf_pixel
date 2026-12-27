"""Build and replay P40 with the pinned P38 sources and P39; no Unity or user saves."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import argparse
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
TMP = AGENTS/'tmp'
WORK = TMP/'p4-prep-p40'
P38 = TMP/'p4-prep-p38'
P39 = PREP/'P39'
P60 = PREP/'P60'
BUILD = PREP.parent/'next/G08/check.py'
PIN = '7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b'
J26 = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def stage(folder):
    inputs = {}

    def pin(f, expected=None):
        h = digest(f)
        if expected and h != expected:
            raise ValueError('Input drift: ' + str(f))
        inputs[f.relative_to(AGENTS).as_posix()] = h

    pin(TMP/'p4-j26/candidate.sha256', J26)
    pin(P38/'candidate.sha256', PIN)
    pin(BUILD)
    for f in [P60/'wire.py',P60/'Runtime/OrderVisual.cs',P60/'art/index.json',
              *sorted((P60/'art').glob('page*.png')),
              *(P60/'art'/name for name in ('ember.png','stone.png','wall.png'))]:
        pin(f)
    for f in [P39/'wire.py', *sorted((P39/'Runtime').glob('*.cs*'))]:
        pin(f)
    for row in (P38/'candidate.sha256').read_text('utf8').splitlines():
        h, name = row.split('  ', 1)
        if name not in ('Assets/Data/Campaign.json','Assets/Resources/P4/j52/summoner/index.json',
                        'Assets/Resources/P4/j52/summoner/page0.png.meta',
                        'Assets/Resources/P4/j56/lab/summoner/index.json') and not (name.endswith('.cs') and
                name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            continue
        source, dest = P38/'Project'/name, folder/name
        pin(source, h)
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, dest)
    (folder/'inputs.sha256').write_bytes(''.join(f'{h}  {k}\n' for k,h in sorted(inputs.items())).encode())
    run_path(str(P39/'wire.py'))['apply'](folder)
    changed = run_path(str(HERE/'wire.py'))['apply'](folder)
    run_path(str(P60/'wire.py'))['apply'](folder)
    (folder/'changes.sha256').write_bytes(''.join(f'{digest(f)}  {f.relative_to(folder).as_posix()}\n'
                                                 for f in sorted(changed)).encode())
    shutil.copyfile(HERE/'Check.cs',folder/'Check.cs')
    # Compile the real HUD as-is. A second copy of just these methods records layout
    # calls instead of opening Unity, using a C# fixture with the same drawing API.
    hud = (HERE/'Runtime/SkillBookHud.cs').read_text('utf8')
    (folder/'Assets/RecordedBook.cs').write_bytes(hud.replace('public sealed partial class M4Game',
                                                              'internal sealed partial class RecordedBook').encode())
    shutil.copyfile(HERE/'RecordedBook.cs',folder/'Assets/RecordedBookProbe.cs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='save local P40 evidence after passing all checks')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Redirected workspace')
    folder = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))/'Project'
    folder.mkdir()
    print(folder, flush=True)
    stage(folder)
    run_path(str(BUILD))['compile_and_run'](folder)
    refs = [HERE/n for n in ('check.py', 'wire.py', 'Check.cs','RecordedBook.cs','preview.py')] + sorted((HERE/'Runtime').glob('*.cs*'))
    shutil.copyfile(folder/'run.log',folder/'results.txt')
    files = ['inputs.sha256','changes.sha256','layouts.csv','results.txt','panels.jsonl']
    lines = ''.join(f'{digest(f)}  {f.relative_to(HERE).as_posix()}\n' for f in refs)
    lines += ''.join(f'{digest(folder/n)}  {n}\n' for n in files)
    (folder/'evidence.sha256').write_bytes(lines.encode())
    for n in files + ['evidence.sha256']:
        target = HERE/n
        if args.record:
            shutil.copyfile(folder/n, target)
        elif digest(folder/n) != digest(target):
            raise ValueError('Evidence drift: ' + n)
    if args.record:
        run_path(str(HERE/'preview.py'))['render']()
    print('P40 PASS',digest(folder/'evidence.sha256'))


if __name__ == '__main__':
    main()
