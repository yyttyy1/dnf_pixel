"""Install P95 and P108 on a disposable, unfrozen cumulative P88 copy."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import argparse
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')
PINS = {'full': 'c42dcda164f8c229d4d510bc5ba81b89eab49f353f25c13c19be7a6e42cef0b4',
        'close': 'c5a7d38abc05712589a75c44f6685234f0d04b4949c2eae0f4f78d023f726446'}


def sha(data):
    return sha256(data).hexdigest()


def manifest(path, pin=None):
    data = path.read_bytes()
    if pin and sha(data) != pin:
        raise ValueError('Manifest drift: ' + str(path))
    return {Path(name): h for h, name in (r.split('  ', 1) for r in data.decode().splitlines())}


def adapt(stage):
    # Match the entire hunk at the recorded line, including context. No fuzz or offset search.
    patch = (HERE/'chorus.patch').read_text('utf8').split('--- a/')[1:]
    for block in patch:
        name, header, hunks = block.split('\n', 2)
        path = stage / RT / name
        if header != '+++ b/' + name or not path.resolve(strict=True).is_relative_to(stage / RT):
            raise ValueError(name)
        nl = '\r\n' if b'\r\n' in path.read_bytes() else '\n'
        lines = path.read_text('utf8').splitlines(True)
        parts = re.split(r'(?m)^@@ -(\d+),(\d+) \+(\d+),(\d+) @@\n', hunks)
        if parts[0] or len(parts) < 6:
            raise ValueError('Invalid patch: ' + name)
        for i in range(len(parts)-5, 0, -5):
            start, count, _, new_count = map(int, parts[i:i+4])
            chunk = parts[i+4].splitlines(True)
            old = [r[1:] for r in chunk if r[0] in ' -']
            new = [r[1:] for r in chunk if r[0] in ' +']
            target = slice(start-1, start-1+count)
            if lines[target] != old or len(old) != count or len(new) != new_count:
                raise ValueError(f'P108 context changed {name}:{start}')
            lines[target] = new
        path.write_bytes(''.join(lines).replace('\n', nl).encode())
    entry = stage/RT/'Adventure/ChorusEntry.cs'
    with entry.open('xb') as out:
        out.write((HERE/'Runtime'/entry.name).read_bytes())
    entry.with_suffix('.cs.meta').write_bytes(('fileFormatVersion: 2\nguid: ' + sha(b'P108/ChorusEntry.cs')[:32] + '\n').encode())


def apply(project):
    p = Path(project).absolute()
    if (p.name != 'Project' or p.resolve(strict=True) != p or not p.is_relative_to(TMP)
            or not p.relative_to(TMP).parts[0].startswith('p4-prep-p')
            or any((d/'candidate.sha256').exists() for d in (p, *p.parents) if d.is_relative_to(TMP))):
        raise ValueError('P108 needs a new unfrozen .agents/tmp/p4-prep-p*/.../Project')
    if (p/'Assets/Resources/P4/p97').exists():
        raise ValueError('Already installed')
    ref = PREP/'P95'
    for rel, expected in manifest(ref/'evidence.sha256','89e9fbd03738220bf23c42f823d71c7d0efde99f90197cbf41d88138f8565e04').items():
        if sha((ref/rel).read_bytes()) != expected:
            raise ValueError('P95 changed: ' + str(rel))
    for rel, expected in manifest(ref/'inputs.sha256').items():
        if sha((TMP.parent/rel).read_bytes()) != expected:
            raise ValueError('P95 dependency changed: ' + str(rel))
    if p.joinpath(RT).resolve(strict=True) != p/RT:
        raise ValueError('Linked Runtime')
    inputs = [Path('Assets/Resources/P4/j52/summoner/page0.png.meta')]
    inputs.extend(f.relative_to(p) for f in (p/RT).rglob('*.cs'))
    original = {}
    with TemporaryDirectory(dir=p.parent, prefix='p108-stage-') as folder:
        stage = Path(folder)/'Project'
        for rel in inputs:
            source = p/rel
            if source.resolve(strict=True) != source or source.stat().st_nlink != 1:
                raise ValueError('Linked source: ' + str(source))
            original[rel] = source.read_bytes()
            (stage/rel).parent.mkdir(parents=True, exist_ok=True)
            (stage/rel).write_bytes(original[rel])
        # Allow unrelated increments only if all cumulative P88 combat/adventure inputs still match.
        for version, pin in PINS.items():
            expected = manifest(TMP/'p4-prep-p88'/version/'candidate.sha256', pin)
            if all(sha(original.get(k,b'')) == v for k,v in expected.items()
                   if k == inputs[0] or k.is_relative_to(RT) and k.suffix == '.cs'):
                break
        else:
            raise ValueError('Not a matching P88 cumulative source set')
        changes = run_path(str(ref/'join.py'))['apply'](stage)
        if {f.relative_to(stage) for f in changes} != set(manifest(ref/'delta.sha256')):
            raise ValueError('P95 output changed')
        adapt(stage)
        writes = {}
        for file in sorted(stage.rglob('*')):
            if not file.is_file():
                continue
            rel = file.relative_to(stage)
            data = file.read_bytes()
            if data != original.get(rel):
                writes[rel] = data
    for rel, data in original.items():
        dest = p/rel
        if dest.resolve() != dest or dest.stat().st_nlink != 1 or dest.read_bytes() != data:
            raise ValueError('Drift: ' + str(dest))
    for rel in writes.keys() - original.keys():
        dest = p/rel
        if dest.exists() or dest.resolve() != dest or dest.is_symlink():
            raise ValueError('Collision: ' + str(dest))
    for rel,data in writes.items():
        (p/rel).parent.mkdir(parents=True,exist_ok=True)
        with (p/rel).open('wb' if rel in original else 'xb') as out:
            out.write(data)
    return [p/rel for rel in writes]


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    print('P108 changed', len(apply(cli.parse_args().project)), 'files')
