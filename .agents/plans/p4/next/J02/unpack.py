"""Read only the dispatch archive. Extract pinned, verified inputs to a new directory."""
from pathlib import Path
import hashlib
import sys
from zipfile import ZipFile

package = Path(__file__).resolve().parent
baseline = package.parents[3] / 'tmp' / 'p4-baseline-1226'
dest = (package / 'tmp' / sys.argv[1]).resolve()
if dest.parent != (package / 'tmp').resolve():
    raise ValueError('Supply a new directory name within tmp/')
manifest = (baseline / 'sources.sha256').read_bytes()
digest = hashlib.sha256(manifest).hexdigest()
if digest != '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8':
    raise ValueError('Unexpected baseline: ' + digest)
expected = {s[66:]: s[:64] for s in manifest.decode().splitlines()}
with ZipFile(baseline / 'source.zip') as archive:
    if len(expected) != 2562 or sorted(archive.namelist()) != sorted(expected):
        raise ValueError('Unexpected archive file list')
    dest.mkdir(parents=True)
    n = 0
    for path, sha in expected.items():
        if not path.startswith(('.agents/plans/m4/', '.agents/plans/p4/routeqa/',
                                'Assets/Campaign/Runtime/', 'Assets/Data/Campaign.json')):
            continue
        if path.endswith('.meta'):
            continue
        content = archive.read(path)
        if hashlib.sha256(content).hexdigest() != sha:
            raise ValueError('Hash mismatch: ' + path)
        target = (dest / path).resolve()
        if dest not in target.parents:
            raise ValueError(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        n += 1
    print(f'{digest}: {n} verified files extracted')
