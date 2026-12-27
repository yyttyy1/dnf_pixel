"""Run archived J25 routes and J23 tower rescues against one immutable J26 candidate."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TMP = HERE.parents[4] / 'tmp'
OUT = TMP / 'p4-j26-replay'
PROJECT = TMP / 'p4-j26/Project'
LOCK = PROJECT.parent / 'candidate.sha256'
BASES = {
    'J25': 'c287e0e0b91ca7ce6b5cb07045965bb8b4f872213c56ec1b28f1eaf63224e6af',
    'J23': 'e0b578530b37b66c5356d1001c03e20edc71a776e56dc85c3ef4ca60529e50e5',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def baseline(name):
    root = HERE.parents[1] / name / 'Replay'
    proof = (root / 'evidence.sha256').read_bytes()
    require(digest(proof) == BASES[name], 'changed archive: ' + name)
    for row in proof.decode().splitlines():
        h, rel = row.split('  ')
        require(digest((root / rel).read_bytes()) == h, 'changed fixture: ' + name + '/' + rel)
    spec = importlib.util.spec_from_file_location(name, root / 'run.py')
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    return fixture


def tower_source(root):
    # J23 tested a chapter-one-only summoner. The new offer must persist across rescue and reload.
    source = (root / 'Replay.cs').read_text(encoding='utf-8')
    a = source.index('        Check(game.FirstChapterOnly')
    b = source.index('    }\n    void Journey()', a)
    source = source[:a] + '        Check(c2,"missing C2 after first chapter");\n' + source[b:]
    return source.replace('{(mage?"closed":"offered")}', 'offered').encode()


def execute(fixture, out, *args):
    # Both runners make a unique subdirectory. Neither writes next to its own source.
    fixture.OUT = out
    old = sys.argv
    try:
        sys.argv = [fixture.__file__, *args]
        fixture.main()
    finally:
        sys.argv = old
    run, = out.glob('run-*')
    return run


def report(routes, old, full, tower, pin, archive):
    data = {'source.sha256': LOCK.read_bytes()}
    require(digest(data['source.sha256']) == pin, 'lock changed')
    data['baselines.sha256'] = ''.join(f'{value}  {name}/Replay/evidence.sha256\n'
                                       for name, value in BASES.items()).encode()
    data['tower/Replay.cs'] = tower_source(old)
    require(data['tower/Replay.cs'] == (tower / 'Replay.cs').read_bytes(), 'rescue fixture changed')
    table = ['suite,baseline,file,rows,before,after,comparison']
    for suite, name, fixture, run in [('full', 'J25', routes.HERE, full), ('tower', 'J23', old, tower)]:
        for key in ['source.sha256', 'after.sha256']:
            require((run / key).read_bytes() == data['source.sha256'], suite + ': source changed')
        inputs = (run / 'inputs.sha256').read_bytes()
        for row in inputs.decode().splitlines():
            h, path = row.split('  ')
            require(digest((run / path).read_bytes()) == h, 'input changed: ' + path)
        data[suite + '/inputs.sha256'] = inputs
        previous = fixture / 'evidence'
        rle = (previous / 'frames.rle.csv').read_bytes()
        out = []
        for row in (previous / 'outputs.sha256').read_text().splitlines():
            h, path = row.split('  ')
            source = routes.expand(rle) if path == 'frames.csv' else (previous / path).read_bytes()
            require(digest(source) == h, 'invalid baseline output: ' + path)
            expected, comparison = source, 'identical'
            if suite == 'tower' and path == 'results.csv':
                require(source.count(b',closed,PASS') == 3, 'unexpected J23 gate')
                expected = source.replace(b',closed,PASS', b',offered,PASS')
                comparison = '3 summoner C2 offers opened'
            value = (run / 'record' / path).read_bytes()
            require(value == (run / 'play' / path).read_bytes(), suite + ': replay mismatch ' + path)
            if expected != value:
                before, after = expected.splitlines(), value.splitlines()
                at = next((i for i, pair in enumerate(zip(before, after)) if pair[0] != pair[1]),
                          min(len(before), len(after)))
                raise ValueError(f'{suite}/{path} line {at+1}: {before[at:at+1]} -> {after[at:at+1]}')
            rows = value.count(b'\n') - 1
            table.append(f'{suite},{name},{path},{rows},{h},{digest(value)},{comparison}')
            out.append(f'{digest(value)}  {path}\n')
            if path == 'frames.csv':
                data[suite + '/frames.rle.csv'] = rle
            else:
                data[suite + '/' + path] = value
        proof = ''.join(out).encode()
        require(proof == (run / 'outputs.sha256').read_bytes(), 'changed output manifest')
        data[suite + '/outputs.sha256'] = proof
    data['comparison.csv'] = ('\n'.join(table) + '\n').encode()
    print(data['comparison.csv'].decode())
    if archive:
        files = [HERE / 'run.py']
        for key, value in data.items():
            dest = HERE / 'evidence' / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            require(dest.resolve() == dest and (not dest.exists() or dest.stat().st_nlink == 1), key)
            dest.write_bytes(value)
            require(dest.read_bytes() == value, 'archive changed: ' + key)
            files.append(dest)
        proof = routes.manifest(HERE, files)
        (HERE / 'evidence.sha256').write_bytes(proof)
        print('ARCHIVED', len(files), digest(proof))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pin', required=True, help='SHA-256 of the agreed candidate.sha256')
    parser.add_argument('--archive', action='store_true', help='export verified evidence beside this file')
    args = parser.parse_args()
    require(LOCK.is_file() and digest(LOCK.read_bytes()) == args.pin, 'missing or unexpected J26 lock')
    routes, rescue = (baseline(name) for name in BASES)
    OUT.mkdir(exist_ok=True)
    require(OUT.resolve() == OUT, 'unexpected output root')
    folder = Path(tempfile.mkdtemp(prefix='session-', dir=OUT))
    print(folder, flush=True)
    full = execute(routes, folder / 'full', '--stage', 'j26', '--j25-input', '--pin', args.pin)
    old = rescue.HERE
    rescue.PROJECT = PROJECT
    rescue.HERE = folder
    (folder / 'Replay.cs').write_bytes(tower_source(old))
    tower = execute(rescue, folder / 'tower', '--pin', args.pin)
    report(routes, old, full, tower, args.pin, args.archive)


if __name__ == '__main__':
    main()
