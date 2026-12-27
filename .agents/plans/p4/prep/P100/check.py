"""Run the isolated J30/P53 side-by-side probe. Never install into the input project."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p100'
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
LOCK = {
    'next/G08/check.py': 'bf4524d1216823e1a69eee7a435a6bc9e26fc7485ad9452a8e575fdd581b5297',
    'prep/P29/FirstStone.json': '9f18f7f274c98818e094b6a54721cbca3158e30a601381ca86a4ac6b708361f8',
    'prep/P29/report.json': 'ba43e259304e24ae6ac46ed4a99c0d214c6c4d4e80118fc68591a0fdc9703da7',
    'prep/P53/report.json': '8bdfe61235ee79696783a1cd22c7cf2e000b3df621a0d5012d2c42ce2345ef6d',
    'prep/P53/inputs.sha256': '59e4dde3b8c563a9d78145f04324f7e7b1e20f5fb0fa8c65c86fe45c58e46873',
}


def need(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def files(raw):
    return {name: h for h, name in (s.split('  ', 1) for s in raw.decode().splitlines())}


def stage(project, work):
    listing = (project.parent / 'candidate.sha256').read_bytes()
    need(digest(listing) == PIN, 'J30 manifest drift')
    pins = {'J30/candidate.sha256': PIN}

    def stage_tool(name, expected=None, target=None):
        data = (HERE.parents[1] / name).read_bytes().replace(b'\r\n', b'\n')
        pins[name] = digest(data)
        need(not expected or pins[name] == expected, 'source drift: ' + name)
        out = work / (target or name)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)

    for name, expected in LOCK.items():
        stage_tool(name, expected)
    previous = files((work / 'prep/P53/inputs.sha256').read_bytes())
    stage_tool('prep/P53/Runtime/EchoBench.cs', previous['P53/Runtime/EchoBench.cs'], 'Assets/P53/EchoBench.cs')
    p29 = json.loads((work / 'prep/P29/report.json').read_bytes())
    need(p29['first']['carrierRuntime'] == 'unsupported' and
         p29['first']['proposal'] == json.loads((work / 'prep/P29/FirstStone.json').read_bytes()), 'P29 drift')
    shared = p29['sharedDataSha256']
    for name, expected in files(listing).items():
        if name not in shared and not (name.endswith('.cs') and name.startswith(
                ('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            continue
        data = (project / name).read_bytes()
        need(expected == digest(data) == shared.get(name, expected), 'J30/P29 drift: ' + name)
        pins['J30/' + name] = expected
        out = work / name
        need(not out.exists(), 'duplicate: ' + name)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    need(all('J30/' + n in pins for n in shared), 'missing skill data')
    for name, target in [('check.py', None), ('Check.cs', 'Check.cs'),
                         ('Runtime/BladeObserver.cs', 'Assets/P100/BladeObserver.cs')]:
        stage_tool('prep/P100/' + name, target=target)
    return ''.join(f'{pins[n]}  {n}\n' for n in sorted(pins))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=TMP / 'p4-j30/Project',
                        help='read-only J30 copy with candidate.sha256 beside Project')
    parser.add_argument('--write', action='store_true', help='refresh only P100 evidence')
    parser.add_argument('--case', help='print one comparison')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, 'redirected temporary directory')
    work = Path(tempfile.mkdtemp(dir=WORK, prefix='watch-'))
    print(work, flush=True)
    inputs = stage(args.project.resolve(strict=True), work)
    runpy.run_path(str(work / 'next/G08/check.py'))['compile_and_run'](work)
    result = json.loads((work / 'comparison.json').read_bytes())
    old = json.loads((work / 'prep/P53/report.json').read_bytes())
    need(not result['authorized'] and not old['authorized'] and not result['defaultOn'], 'offline only')
    for name in ('allHit', 'allMiss', 'turn', 'walk', 'basic'):
        for side in ('original', 'simulation'):
            now = result['rows'][name][side]
            prior = old['rows'][name][side]
            for field in ('damage', 'firstInputTick', 'FirstWalkTick', 'BasicTick', 'Mp', 'CooldownMs'):
                need(now[field] == prior[field], f'{name} {side} {field}: {now[field]} / {prior[field]}')
            need(now['pulseTicks'] == [(q + 24)//25 for q in prior['callbacksQ']], name + ' callbacks')
            need(now['stopMs'] == [q//3 for q in prior['stopsQ']], name + ' stop')
    result['inputDigest'] = digest(inputs.encode())
    for name, text in [('inputs.sha256', inputs), ('report.json', json.dumps(result, indent=2, ensure_ascii=False) + '\n')]:
        path = HERE / name
        need(path.resolve().parent == HERE and not path.is_symlink(), 'redirected evidence')
        if args.write:
            path.write_bytes(text.encode())
        else:
            need(path.read_text(encoding='utf8') == text, 'evidence drift: ' + name)
    print('PASS P53 baselines and P100 evidence', result['inputDigest'])
    if args.case:
        print(json.dumps(result['rows'][args.case], indent=2))


if __name__ == '__main__':
    main()
