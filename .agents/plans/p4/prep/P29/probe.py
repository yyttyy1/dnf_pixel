"""Compile isolated source snapshots using the existing G08 offline harness."""
import hashlib
import json
import runpy
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p29'
V2 = HERE.parents[2] / 'v2/shape-compat'
G08 = HERE.parents[1] / 'next/G08/check.py'
PINS = {'j23': '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22',
        'j25': '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'}
TABLES = ('Animations', 'Skills', 'SkillSegments', 'SkillEvents', 'Items', 'Modifiers',
          'EquipmentSlots', 'Progression')


def ensure(cond, why):
    if not cond:
        raise ValueError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def probe(stage):
    source = TMP / ('p4-' + stage)
    listing = (source / 'candidate.sha256').read_bytes()
    ensure(digest(listing) == PINS[stage], stage + ' candidate manifest changed; review before repinning')
    WORK.mkdir(exist_ok=True)
    ensure(WORK.resolve() == WORK, 'unexpected temporary directory')
    out = Path(tempfile.mkdtemp(dir=WORK, prefix=stage + '-'))
    wanted = {'Assets/Data/Campaign.json', *(f'Config/Campaign/{key}.csv' for key in TABLES)}
    files = {}
    for row in listing.decode('utf8').splitlines():
        sha, rel = row.split('  ', 1)
        if rel not in wanted and not (rel.endswith('.cs') and rel.startswith(
                ('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            continue
        dest = out / rel
        ensure(dest.resolve().is_relative_to(out) and rel not in files, rel)
        data = (source / 'Project' / rel).read_bytes()
        ensure(digest(data) == sha, stage + ': ' + rel)
        files[rel] = sha
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    ensure(wanted <= files.keys(), str(wanted - files.keys()))
    (out / 'Check.cs').write_bytes((HERE / 'Check.cs').read_bytes())
    (out / 'Assets/Probe.cs').write_bytes((V2 / 'Probe.cs').read_bytes())
    print(stage, out, flush=True)
    runpy.run_path(str(G08))['compile_and_run'](out)
    result = json.loads((out / 'probe.json').read_bytes())
    return out, files, result


if __name__ == '__main__':
    for key in PINS:
        probe(key)
