"""Compile P104 in a fresh private workspace, verify the J30 inputs and compare replay evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p104'
J30 = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
PINS = {
    'next/G08/check.py': 'bf4524d1216823e1a69eee7a435a6bc9e26fc7485ad9452a8e575fdd581b5297',
    'prep/P29/FirstStone.json': '9f18f7f274c98818e094b6a54721cbca3158e30a601381ca86a4ac6b708361f8',
    'prep/P53/Runtime/EchoBench.cs': '39ac0e2534c7d8a345b44df9cf5abf66e18d428c4ac920ce7f9c829a12c1a822',
    'prep/P54/Runtime/Conversion.cs': 'e6773448dc570f61bd54dc11a4aded99526950d633c0ec67ece09fd14f8f055c',
    'prep/P55/report.json': 'fac858abc7c7f8f44dcc5744d8f4f16fc73de4cffd232c9bdc80187992d82035',
    'prep/P71/Runtime/StoneDesk.cs': 'd1da82e0dba5cc2d6b33410adeb35d2f3b29c2548d568e3150a6fb8eca9ea569',
    'prep/P102/Runtime/StoneState.cs': '89a6a243e9363c289a8994d88ab7de9ab366c6a88341ebb985eeae2fcd78fcb3',
    'prep/P102/Runtime/StoneCodec.cs': '4be0435075b96eab5e1f2cb978016c8a823cbf4506efb1d2a1c37425a4ee2198',
    'prep/P102/Runtime/StoneStore.cs': 'cc9cc29fb8ccfad7ae8d4a6dc07d681d899ed4680a72868243c9be1334d38ece',
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def stage(project, work):
    pins = {}

    def take(src, key, target, expected=None):
        data = src.read_bytes()
        if key.startswith('prep/') or key.startswith('next/'):
            data = data.replace(b'\r\n', b'\n')
        digest = sha256(data).hexdigest()
        require(not expected or digest == expected, 'input drift: ' + key + ' got ' + digest)
        dest = work / target
        require(dest.resolve().is_relative_to(work) and not dest.exists(), 'overlapping input: ' + key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        pins[key] = digest
        return data

    listing = take(project.parent / 'candidate.sha256', 'J30/candidate.sha256', 'candidate.sha256', J30)
    for line in listing.decode().splitlines():
        expected, path = line.split('  ', 1)
        if path == 'Assets/Data/Campaign.json' or (path.startswith(('Assets/Campaign/Runtime/',
                'Assets/Scripts/Characters/')) and path.endswith('.cs')):
            take(project / path, 'J30/' + path, path, expected)
    for key, digest in PINS.items():
        take(HERE.parents[1] / key, key, 'Assets/' + key if key.endswith('.cs') else key, digest)
    for name, target in [('Check.cs', 'Check.cs'), ('Runtime/BattleLock.cs', 'Assets/P104/BattleLock.cs'),
                         ('check.py', 'check.py')]:
        take(HERE / name, 'prep/P104/' + name, target)
    report = json.loads((work / 'prep/P55/report.json').read_bytes())
    stone = json.loads((work / 'prep/P29/FirstStone.json').read_bytes())
    require(report['authorized'] == 0 and report['proposalOnly'] == stone, 'proposal drift')
    return ''.join(f'{pins[k]}  {k}\n' for k in sorted(pins)).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=TMP / 'p4-j30/Project',
                        help='read-only J30 project (candidate.sha256 in parent directory)')
    parser.add_argument('--write', action='store_true', help='refresh only P104 evidence after review')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'redirected workspace')
    work = Path(tempfile.mkdtemp(prefix='replay-', dir=WORK))
    print(work, flush=True)
    inputs = stage(args.project.resolve(strict=True), work)
    runpy.run_path(str(work / 'next/G08/check.py'))['compile_and_run'](work)
    results = json.loads((work / 'result.json').read_bytes())
    require(not results['authorized'] and not results['defaultOn'], 'unauthorized activation')
    results['inputDigest'] = sha256(inputs).hexdigest()
    for path, data in [('inputs.sha256', inputs), ('report.json', (json.dumps(results, ensure_ascii=False,
            indent=2) + '\n').encode()), ('replay.tsv', (work / 'replay.tsv').read_bytes())]:
        dest = HERE / path
        require(dest.resolve().parent == HERE and not dest.is_symlink(), 'redirected evidence')
        if args.write:
            dest.write_bytes(data)
        else:
            require(dest.read_bytes().replace(b'\r\n', b'\n') == data, 'evidence drift: ' + path)
    print('PASS P104', len(inputs.splitlines()), 'inputs', results['inputDigest'])


if __name__ == '__main__':
    main()
