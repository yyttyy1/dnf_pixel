"""Run a P24..P27 encounter, or the P28 integration, in the caller's disposable workspace."""
import argparse
import hashlib
import difflib
import json
import re
from pathlib import Path
from runpy import run_path
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
SOURCE = TMP / 'p4-j23/Project'
RT = Path('Assets/Campaign/Runtime')
CONFIG = Path('Assets/Data/Campaign.json')
PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
QUAY_PIN = '628ff87bf52bab4fbdd73646a820e5de28c76dc551ecc9e2036d1510a0276b73'
ELITES = ('P24', 'P25', 'P26', 'P27')
COMPILE = HERE.parents[1] / 'next/G08/check.py'
P23 = HERE.parent/'P23'
TEMPLATE = Path('Assets/Resources/P4/j01/markers.png.meta')
MASKS = [Path(f'Assets/Resources/TownV02/{name}.bytes') for name in ('broken','repaired')]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def integrate(case, stage, used):
    from PIL import Image
    script = HERE/'wire.py'
    used[script.relative_to(HERE.parents[3]).as_posix()] = digest(script.read_bytes())
    originals = {p:p.read_bytes() for p in (case/RT).rglob('*.cs') if 'SideHunts' not in p.parts}
    edits = run_path(str(script))['wire'](case)
    for file in sorted((HERE/'Integration').glob('*.cs')):
        stage(file, RT/'SideHunts'/file.name)
    for n, package in enumerate(ELITES, 1):
        for name in (['elite2', 'railshield'] if n == 2 else [f'elite{n}']):
            path = Path(f'Assets/Resources/P4/SideHunts/{name}.png')
            stage(HERE.parent/package/'Art'/path.name, path)
            with Image.open(case/path) as img:
                size = (24,40) if name=='railshield' else (1024,384 if n==2 else 768)
                if img.size != size or img.convert('RGBA').getchannel('A').getextrema() != (0,255):
                    raise ValueError(f'bad sheet {path}, expected {size}, actual {img.size}')
            edits.append(case/path)
    for folder in [case/RT/'SideHunts', case/'Assets/Resources/P4/SideHunts']:
        for p in [folder, *sorted(folder.rglob('*'))]:
            name = p.relative_to(case).as_posix()
            guid = digest(name.encode())[:32]
            if p.suffix == '.png':
                meta = re.sub('guid: [0-9a-f]{32}', 'guid: '+guid, (case/TEMPLATE).read_text())
                meta = meta.replace('spritePixelsToUnits: 100','spritePixelsToUnits: 32')
                meta = re.sub(r'[ \t]+$', '', meta, flags=re.MULTILINE)
            else:
                kind = ('folderAsset: yes\nDefaultImporter:' if p.is_dir() else 'MonoImporter:')
                meta = f'fileFormatVersion: 2\nguid: {guid}\n{kind}\n  externalObjects: {{}}\n'
            Path(str(p)+'.meta').write_bytes(meta.encode())
        edits.extend(p for p in folder.rglob('*') if p.is_file())
        edits.append(Path(str(folder)+'.meta'))
    diff = []
    for path in sorted(set(edits)):
        if path.suffix == '.png': continue
        name = path.relative_to(case).as_posix()
        diff.extend(difflib.unified_diff(originals.get(path,b'').decode().splitlines(True),
                    path.read_text(encoding='utf-8').splitlines(True), 'a/'+name if path in originals else '/dev/null', 'b/'+name))
    (case/'SideHunts.patch').write_bytes(''.join(diff).encode())
    (case/'changes.sha256').write_bytes(''.join(f'{digest(p.read_bytes())}  {p.relative_to(case).as_posix()}\n'
        for p in sorted(set(edits))).encode())


def run(pack, preview=False, j43=False):
    if j43 and (pack != 'P28' or preview):
        raise ValueError('J43 is a separate P28 integration target')
    work = TMP / ('p4-prep-' + pack.lower())
    if work.resolve() != work:
        raise ValueError('redirected workspace')
    work.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='hunt-', dir=work))
    print(case, flush=True)
    source_root = TMP / 'p4-j43/Project' if j43 else SOURCE
    listing = (source_root.parent / 'candidate.sha256').read_bytes()
    if digest(listing) != (QUAY_PIN if j43 else PIN):
        raise ValueError('candidate pin mismatch: ' + str(source_root))
    used = {Path(__file__).resolve().relative_to(HERE.parents[3]).as_posix():digest(Path(__file__).read_bytes())}
    used[(source_root.parent/'candidate.sha256').relative_to(HERE.parents[3]).as_posix()] = digest(listing)
    if j43:
        (case/'quay').touch()
    if preview:
        if pack != 'P28': raise ValueError('preview is for P28 only')
        p23 = run_path(str(P23/'check.py'))
        p23['stage'](case)
        p23['configure'](case)
        if len(json.loads((case/CONFIG).read_bytes())['skills']) != 10:
            raise ValueError('P23 missing')
        for line in (case/'inputs.sha256').read_text().splitlines():
            h, k = line.split('  ',1)
            if k.startswith('p4-'):
                used['tmp/'+k] = h
        used['tmp/p4-j25/candidate.sha256'] = p23['CANDIDATE']
        for file in [P23/'check.py',P23/'SwordForms.patch',*sorted((P23/'Runtime').glob('*.cs*'))]:
            used[file.relative_to(HERE.parents[3]).as_posix()] = digest(file.read_bytes())
        (case/'preview').touch()

    def stage(source, destination, expected=None):
        data = source.read_bytes()
        key = source.relative_to(HERE.parents[3]).as_posix()
        used[key] = digest(data)
        if expected and used[key] != expected:
            raise ValueError('source drift: ' + key)
        dest = case / destination
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as out:
            out.write(data)

    for line in listing.decode().splitlines():
        sha, name = line.split('  ', 1)
        path = Path(name)
        if pack == 'P28' and path in [TEMPLATE,*MASKS]:
            stage(source_root/path, path, sha)
        elif not preview and (path in (CONFIG, RT/'World/WorldDefinition.cs', RT/'Features/boss1/GateBellFight.cs') or
                path.parent == RT/'Combat' and path.suffix == '.cs' or
                pack == 'P28' and path.suffix == '.cs' and
                (RT in path.parents or path.parent == Path('Assets/Scripts/Characters'))):
            stage(source_root/path, path, sha)

    for key in (ELITES if pack == 'P28' else [pack]):
        src = HERE.parent/key/'Runtime'
        for file in sorted(src.rglob('*.cs')):
            stage(file, RT/'SideHunts'/key/file.relative_to(src))
    for file in sorted((HERE/'Runtime').glob('*.cs')):
        stage(file, RT/'SideHunts'/file.name)
    if pack == 'P28': integrate(case, stage, used)
    stage(HERE/'Verify/Fixture.cs', 'Check.cs')
    verify = HERE.parent/pack/'Verify'
    for file in sorted(verify.rglob('*.cs')):
        if file != HERE/'Verify/Fixture.cs':
            stage(file, Path('Assets/Verify')/file.relative_to(verify))
    used[COMPILE.relative_to(HERE.parents[3]).as_posix()] = digest(COMPILE.read_bytes())
    (case/'inputs.sha256').write_bytes(''.join(f'{used[k]}  {k}\n' for k in sorted(used)).encode())
    build = run_path(str(COMPILE))['compile_and_run']
    build(case)
    if pack == 'P28':
        # Compile the complete production surface above. For the second test pass substitute
        # only the keyboard backend: InputRouter, bindings, TownInput and CampaignControls stay real.
        (case/'smoke.log').write_bytes((case/'run.log').read_bytes())
        adapter = case/RT/'Input/UnityKeyboardAdapter.cs'
        source = adapter.read_text(encoding='utf-8')
        for edge, field in [('GetKeyDown', 'Pressed'), ('GetKey', 'Held')]:
            original = 'UnityEngine.Input.' + edge + '(ToKeyCode(key))'
            if source.count(original) != 1: raise ValueError('Keyboard adapter changed')
            source = source.replace(original, 'SideHuntCheck.'+field+'.Contains(key)')
        original = adapter.read_bytes()
        try:
            adapter.write_bytes(source.encode())
            (case/'keyboard').touch()
            build(case)
        finally:
            adapter.write_bytes(original)
    return case


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack', choices=(*ELITES, 'P28'), nargs='?', default='P28')
    candidate = parser.add_mutually_exclusive_group()
    candidate.add_argument('--preview', action='store_true', help='P28 plus J25 + P23')
    candidate.add_argument('--j43', action='store_true', help='P28 plus J43 town travel')
    args = parser.parse_args()
    run(args.pack, args.preview, args.j43)
