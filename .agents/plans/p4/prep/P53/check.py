"""Compile the P53 offline comparison on verified copies of J26 and P29."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p53'
SOURCE = TMP / 'p4-j26'
MANIFEST = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
TOOLS = {
    'prep/P29/FirstStone.json': '9f18f7f274c98818e094b6a54721cbca3158e30a601381ca86a4ac6b708361f8',
    'prep/P29/report.json': 'ba43e259304e24ae6ac46ed4a99c0d214c6c4d4e80118fc68591a0fdc9703da7',
    'next/G08/check.py': 'bf4524d1216823e1a69eee7a435a6bc9e26fc7485ad9452a8e575fdd581b5297',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(valid, what):
    if not valid:
        raise ValueError(what)


def stage(work):
    listing = (SOURCE / 'candidate.sha256').read_bytes()
    require(sha(listing) == MANIFEST, 'J26 manifest drift')
    pins = {'J26/candidate.sha256': MANIFEST}
    for name, pin in TOOLS.items():
        data = (HERE.parents[1] / name).read_bytes().replace(b'\r\n', b'\n')
        require(sha(data) == pin, name)
        (work / Path(name).name).write_bytes(data)
        pins[name] = pin
    p29 = json.loads((work / 'report.json').read_bytes())
    proposal = json.loads((work / 'FirstStone.json').read_bytes())
    require(proposal == p29['first']['proposal'] and p29['first']['carrierRuntime'] == 'unsupported',
            'P29 proposal changed')
    shared = p29['sharedDataSha256']
    for row in listing.decode().splitlines():
        pin, rel = row.split('  ', 1)
        if rel not in shared and not (rel.endswith('.cs') and rel.startswith(
                ('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            continue
        target = work / rel
        require(target.resolve().is_relative_to(work) and not target.exists(), rel)
        data = (SOURCE / 'Project' / rel).read_bytes()
        require(sha(data) == pin == shared.get(rel, pin), rel + ' differs from J26 or P29')
        pins['J26/' + rel] = pin
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    require(all('J26/' + rel in pins for rel in shared), 'missing P29 table')
    for path in [HERE / 'Check.cs', HERE / 'check.py', *sorted((HERE / 'Runtime').glob('*.cs'))]:
        data = path.read_bytes().replace(b'\r\n', b'\n')
        pins['P53/' + path.relative_to(HERE).as_posix()] = sha(data)
        if path.suffix == '.cs':
            (work / ('Assets' if path.parent.name == 'Runtime' else '.') / path.name).write_bytes(data)
    return p29, ''.join(f'{pins[n]}  {n}\n' for n in sorted(pins))


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--case', help='show the full two-lane JSON of a named case')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'redirected temporary directory')
    work = Path(tempfile.mkdtemp(dir=WORK, prefix='cast-'))
    print(work, flush=True)
    p29, inputs = stage(work)
    runpy.run_path(str(work / 'check.py'))['compile_and_run'](work)
    result = json.loads((work / 'comparison.json').read_bytes())
    require(not result['authorized'], 'offline only')
    for name, sample in p29['first']['comparisonMs'].items():
        rows = result['rows'][name]
        for lane in rows.values():
            require(lane['callbacksQ'] == [t*3 for t in sample['baselineCallbacksMs']], name)
            require(sum(lane['stopsQ']) == sample['hitstopMs']*3, name)
        require(rows['original']['FreeQ'] == sample['baselineFinishMs']*3 and
                rows['simulation']['FreeQ'] == sample['proposedOwnerFreeMs']*3 and
                rows['simulation']['WaveEndQ'] == sample['proposedEntityFinishMs']*3, name)
    result['inputsSha256'] = sha(inputs.encode())
    outputs = {'inputs.sha256': inputs, 'report.json': json.dumps(result, indent=2, ensure_ascii=False) + '\n'}
    for name, text in outputs.items():
        file = HERE / name
        if args.write:
            file.write_text(text, encoding='utf8', newline='\n')
        else:
            require(file.read_text(encoding='utf8') == text, name + ' drift')
    print('PASS P29 comparison and P53 artifacts', result['inputsSha256'])
    print('样本            可接招拍    命中次数   有效伤害      1秒余冷却ms   （原招/模拟）')
    for name, pair in result['rows'].items():
        left, right = pair['original'], pair['simulation']
        print(f"{name:12} {left['firstInputTick']:>4}/{right['firstInputTick']:<4}  "
              f"{len(left['hits']):>3}/{len(right['hits']):<3}  {left['damage']:>4}/{right['damage']:<4}  "
              f"{left['CooldownMs']:>7.1f}/{right['CooldownMs']:<7.1f}")
    if args.case:
        require(args.case in result['rows'], 'unknown case: ' + args.case)
        print(json.dumps(result['rows'][args.case], indent=2))


if __name__ == '__main__':
    run()
