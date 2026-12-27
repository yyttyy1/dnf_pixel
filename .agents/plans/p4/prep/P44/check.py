"""C# 9 console replay in a fresh, disposable J26 copy. No game process or profile."""
from pathlib import Path
from hashlib import sha256
from runpy import run_path
import argparse, re, sys, tempfile

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
WORK = AGENTS/'tmp/p4-prep-p44'
J26 = AGENTS/'tmp/p4-j26'
P42 = HERE.parent/'P42'
G08 = HERE.parents[1]/'next/G08/check.py'
RT = Path('Assets/Campaign/Runtime')
RES = Path('Assets/Resources/P4')
META = RES/'j01/markers.png.meta'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def digest(data): return sha256(data).hexdigest()


def wire(project):
    """Use on a throwaway integration copy. P42 owns the map hook and MistContract.cs."""
    project = Path(project).resolve()
    if not project.is_relative_to(AGENTS/'tmp') or project.is_relative_to(J26):
        raise ValueError('pass a disposable project copy')
    file = project/RT/'Adventure/CombatSliceView.cs'
    old = file.read_bytes().decode('utf-8')
    text = old.replace('sealed class CombatSliceView :', 'sealed partial class CombatSliceView :')
    if text.count('sealed partial class CombatSliceView :') != 1 or text.count('mine.Dispose();') != 1:
        raise ValueError('CombatSliceView anchor drift')
    if 'ReleasePilotArt();' not in text:
        text = text.replace('mine.Dispose();', 'ReleasePilotArt(); mine.Dispose();')
    if text != old: file.write_bytes(text.encode())
    folders = [RT/'MistPilot', RES/'MistCrossing']
    for folder in folders: (project/folder).mkdir(exist_ok=True, parents=True)
    items = {folders[0]/src.name:src for part in ['Runtime', 'Integration'] for src in (HERE/part).glob('*.cs')}
    items[folders[1]/'pilot.png'] = HERE/'Art/pilot.png'
    for relative, source in items.items():
        dst = project/relative
        if dst.exists() and dst.read_bytes() != source.read_bytes(): raise ValueError('collision: '+str(relative))
        dst.write_bytes(source.read_bytes())
    for relative in [*folders, *items]:
        file = project/(relative.as_posix()+'.meta')
        if file.exists(): continue
        guid = digest(relative.as_posix().encode())[:32]
        if relative.suffix == '.png':
            text = re.sub('guid: [0-9a-f]{32}', 'guid: '+guid, (project/META).read_text())
            text = text.replace('spritePixelsToUnits: 100', 'spritePixelsToUnits: 32')
        else:
            kind = 'folderAsset: yes\nDefaultImporter:' if relative in folders else 'MonoImporter:'
            text = f'fileFormatVersion: 2\nguid: {guid}\n{kind}\n  externalObjects: {{}}\n'
        file.write_bytes(text.encode())


def verify():
    WORK.mkdir(exist_ok=True, parents=True)
    if WORK.resolve() != WORK: raise ValueError('redirected workspace')
    run = Path(tempfile.mkdtemp(prefix='tide-', dir=WORK))
    print(run,flush=True)
    used = {}
    def stage(src, target=None, expected=None):
        data = src.read_bytes()
        key = src.relative_to(AGENTS).as_posix()
        used[key] = digest(data)
        if expected and used[key] != expected: raise ValueError('input drift: '+key)
        if target:
            dst = run/target
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(data)
        return data
    manifest = stage(J26/'candidate.sha256',expected=PIN)
    for line in manifest.decode().splitlines():
        pin, name = line.split('  ',1)
        p = Path(name)
        if name.startswith('Config/Campaign/') and p.suffix == '.csv' or name == 'Tools/export-campaign.mjs' or p in (
            META,Path('Assets/Data/Campaign.json'),RES/'hero/base.png',RES/'hero/poses.json',RES/'rift/field.png') or (
            p.suffix=='.cs' and (RT in p.parents or p.parent == Path('Assets/Scripts/Characters'))):
            stage(J26/'Project'/p,p,pin)
    for name,pin in [('MistContract.cs','8e187a2858c9b475482dba08de3b148258b6aea5228d04305a6a636b48edfe90'),
                     ('MistVoyage.cs','082eca6e0b780ad3f40e0053489bc292865ea5ab9ffb5e14ea1042fa9d7e6f9f')]:
        stage(P42/'Runtime'/name,RT/'MistMap'/name,pin)
    for side in ('west','east'):
        name = f'mist-{side}.bytes'
        stage(P42/'Masks'/name,name)
    for pattern in ['Runtime/*.cs','Integration/*.cs','Source/*.py','Art/*','check.py']:
        for src in sorted(HERE.glob(pattern)): stage(src)
    stage(G08,expected='bf4524d1216823e1a69eee7a435a6bc9e26fc7485ad9452a8e575fdd581b5297')
    stage(HERE/'Verify/PilotChecks.cs','Check.cs')
    for pack, entry, method in [('P23','check.py','configure'), ('P39','wire.py','apply')]:
        src = HERE.parent/pack
        stage(src/entry)
        if pack == 'P23': stage(src/'SwordForms.patch')
        for file in (src/'Runtime').glob('*.cs*'): stage(file)
        run_path(str(src/entry))[method](run)
    wire(run)
    (run/'inputs.sha256').write_bytes(''.join(f'{used[k]}  {k}\n' for k in sorted(used)).encode())
    run_path(str(G08))['compile_and_run'](run)
    return run


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--record',action='store_true',help='refresh evidence under P44/Review')
    record=cli.parse_args().record
    case = verify()
    run_path(str(HERE/'Source/guide.py'))['render'](case)
    files=['inputs.sha256','routes.csv','contact.json','guide.png','motion.webp','silhouette.png']
    (case/'checks.txt').write_bytes((case/'run.log').read_bytes().replace(b'\r',b''))
    files.append('checks.txt')
    (case/'replay.sha256').write_bytes(''.join(f'{digest((case/n).read_bytes())}  {n}\n' for n in
        ['manual.json','flash.json','light.json',*files]).encode())
    for name in [*files,'replay.sha256']:
        evidence=HERE/'Review'/name
        if record:
            evidence.parent.mkdir(exist_ok=True)
            evidence.write_bytes((case/name).read_bytes())
        if (case/name).read_bytes() != evidence.read_bytes(): raise ValueError('review drift: '+name)
    print('Replay and art match the delivered evidence.')
