"""Fresh J26 copy, isolated C# 9 runtime build and journal scenario replay."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
import tempfile
import sys

sys.dont_write_bytecode = True
from wire import apply, HERE, TMP, RT

J26 = TMP/'p4-j26'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
WORK = TMP/'p4-prep-p73'
BUILD = HERE.parents[1]/'next/G08/check.py'


def digest(path): return sha256(path.read_bytes()).hexdigest()


def stage(folder):
    manifest = J26/'candidate.sha256'
    if digest(manifest) != PIN: raise ValueError('J26 digest drift')
    inputs = [manifest, BUILD]
    for row in manifest.read_text('utf8').splitlines():
        h, name = row.split('  ', 1)
        if name not in ('Assets/Data/Campaign.json','Assets/Resources/TownV02/broken.bytes',
                        'Assets/Resources/TownV02/repaired.bytes') and not (name.endswith('.cs') and
                name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))): continue
        source, dest = J26/'Project'/name, folder/name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, dest)
        if digest(dest) != h: raise ValueError('Input changed: '+name)
        inputs.append(source)
    (folder/'inputs.sha256').write_bytes(''.join(f'{digest(p)}  {p.relative_to(TMP.parent).as_posix()}\n'
        for p in sorted(inputs)).encode())
    changed, patches = apply(folder)
    for key,data in patches.items(): (folder/key).write_bytes(data)
    (folder/'changes.sha256').write_bytes(''.join(f'{digest(f)}  {f.relative_to(folder).as_posix()}\n'
        for f in sorted(changed)).encode())
    shutil.copyfile(HERE/'Check.cs',folder/'Check.cs')
    # Keep the original M4Game compilation intact. A second copy of the same menu methods
    # substitutes recordable controls for Unity IMGUI, preserving menu and world calls.
    hud = (folder/RT/'Adventure/JournalHud.cs').read_text('utf8')
    shell = (folder/RT/'Adventure/CampaignHud.cs').read_text('utf8')
    left = shell.index('        JournalBook journal;')
    hooks = shell[left:shell.index('\n    }',left)]
    hud = hud.replace('public sealed partial class M4Game','internal sealed partial class RecordedJournal')
    hud = hud.replace('        static readonly string[] journalGroups',hooks+'\n        static readonly string[] journalGroups')
    (folder/'Assets/RecordedJournal.cs').write_bytes(hud.encode())
    shutil.copyfile(HERE/'Capture.cs',folder/'Assets/Capture.cs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='update P73 evidence only')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK: raise ValueError('Redirected temporary path')
    folder = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))/'Project'
    folder.mkdir()
    print(folder, flush=True)
    stage(folder)
    run_path(str(BUILD))['compile_and_run'](folder)
    refs = [HERE/n for n in ('check.py','wire.py','Check.cs','Capture.cs')] + sorted((HERE/'Runtime').glob('*.cs*'))
    shutil.copyfile(folder/'run.log',folder/'results.txt')
    files = ['inputs.sha256','changes.sha256','rules.patch','hud.patch','results.txt']
    lines = ''.join(f'{digest(f)}  {f.relative_to(HERE).as_posix()}\n' for f in refs)
    lines += ''.join(f'{digest(folder/n)}  {n}\n' for n in files)
    (folder/'evidence.sha256').write_bytes(lines.encode())
    for name in files + ['evidence.sha256']:
        if args.record: shutil.copyfile(folder/name,HERE/name)
        elif digest(folder/name) != digest(HERE/name): raise ValueError('Evidence drift: '+name)
    print('P73 PASS',digest(folder/'evidence.sha256'))


if __name__ == '__main__': main()
