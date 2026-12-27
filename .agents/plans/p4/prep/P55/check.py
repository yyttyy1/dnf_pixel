"""P55: build three offline campaigns, replay originals, compare P29 and P50 evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
PREP = HERE.parent
TMP = AGENTS / 'tmp'
WORK = TMP / 'p4-prep-p55'
P29 = PREP / 'P29'
G08 = PREP.parent / 'next/G08/check.py'
V2 = PREP.parents[1] / 'v2/shape-compat'
PINS = {
    TMP / 'p4-j26/candidate.sha256': 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e',
    TMP / 'p4-prep-p38/candidate.sha256': '7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b',
    PREP / 'P23/evidence.sha256': '90e876de7e5d6a4c6e8d0837faf061dc9c76e30b07bd162abd3630e0df9d6c9c',
    PREP / 'P39/evidence.sha256': '4ed06b739aaf987de6421cf519aa1f792d50177a147a04ab23f7c01cc1cb4ba5',
    PREP / 'P50/evidence.sha256': 'f493c2df67d237c61f2535b77f559bd8ff3d74779c81e1347bf9a4f1c219f1d9',
    PREP / 'P53/report.json': '8bdfe61235ee79696783a1cd22c7cf2e000b3df621a0d5012d2c42ce2345ef6d',
    P29 / 'report.json': 'ba43e259304e24ae6ac46ed4a99c0d214c6c4d4e80118fc68591a0fdc9703da7',
    P29 / 'segments.csv': '3406f93cf1d5fd7850a6ba582519f447a930a4b1c62d41f4aa1fbd064c0454bd',
    P29 / 'conflicts.csv': '7a931c69672a915e7065efe96d7537d6e99d3ff53b04494b00a4166829624fab',
}


def digest(data):
    return sha256(data).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def manifest(path):
    return {name: h for h, name in (line.split('  ', 1) for line in path.read_text('utf8').splitlines())}


def stage(root):
    sources = {}

    def verify(file, expected, lf=False):
        data = file.read_bytes()
        need(digest(data.replace(b'\r\n', b'\n') if lf else data) == expected, f'input drift: {file}')
        sources[file.relative_to(AGENTS).as_posix()] = digest(data)
        return data

    for pin, expected in PINS.items():
        verify(pin, expected)
    old = json.loads((P29 / 'report.json').read_bytes())
    for name, h in old['toolsSha256'].items():
        verify((AGENTS / 'plans' if '/' in name else P29) / name, h, lf=True)
    for package, wanted in [('P23', {'check.py', 'SwordForms.patch'}), ('P39', {'wire.py'}),
                            ('P50', {'origins.csv', 'events.csv', 'results.csv'})]:
        folder = PREP / package
        if package != 'P50':
            wanted.update(f.relative_to(folder).as_posix() for f in (folder / 'Runtime').glob('*.cs*'))
        known = manifest(folder / 'evidence.sha256')
        for name in sorted(wanted):
            verify(folder / name, known[name])

    base = TMP / 'p4-j26'
    listing = manifest(base / 'candidate.sha256')
    need(all(listing.get(n) == h for n, h in old['sharedDataSha256'].items()), 'P29/J26 table drift')
    case = root / 'J26'
    for name, h in listing.items():
        if not (name in ('Tools/export-campaign.mjs', 'Assets/Data/Campaign.json') or
                name.startswith('Config/Campaign/') and name.endswith('.csv') or
                name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and name.endswith('.cs')):
            continue
        dest = case / name
        need(dest.resolve().is_relative_to(case), name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(verify(base / 'Project' / name, h))
    sword = root / 'P23'
    shutil.copytree(case, sword)
    run_path(str(PREP / 'P23/check.py'))['configure'](sword)
    # Independent v1.1 prebuild: only compare the campaign tables and export, not the rest of V11.
    merged = TMP / 'p4-prep-p38'
    reviewed = manifest(merged / 'candidate.sha256')
    for name in old['sharedDataSha256']:
        data = verify(merged / 'Project' / name, reviewed[name])
        need((sword / name).read_bytes() == data, 'P38 table drift: ' + name)
    orders = root / 'P39'
    shutil.copytree(sword, orders)
    run_path(str(PREP / 'P39/wire.py'))['apply'](orders)
    (root / 'inputs.sha256').write_bytes(''.join(f'{h}  {n}\n' for n,h in sorted(sources.items())).encode())
    return old


def probe(folder):
    driver = (P29 / 'Check.cs').read_text('utf8')
    need(driver.count('static void Main()') == 1, 'P29 driver entry')
    (folder / 'Assets/P29.cs').write_bytes(driver.replace('static void Main()', 'public static void Probe()').encode())
    shutil.copyfile(V2 / 'Probe.cs', folder / 'Assets/Probe.cs')
    shutil.copyfile(HERE / 'Runtime/SegmentDiff.cs', folder / 'Assets/SegmentDiff.cs')
    shutil.copyfile(HERE / 'Check.cs', folder / 'Check.cs')
    run_path(str(G08))['compile_and_run'](folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='only refresh reviewed P55 results')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, 'redirected workspace')
    root = Path(tempfile.mkdtemp(dir=WORK, prefix='run-'))
    print(root, flush=True)
    old = stage(root)
    for stage_id in ('J26', 'P23', 'P39'):
        probe(root / stage_id)
    sys.path.insert(0, str(P29))
    p29 = run_path(str(P29 / 'check.py'))
    from compare import compare
    compare(root, old, p29, args.record)


if __name__ == '__main__':
    main()
