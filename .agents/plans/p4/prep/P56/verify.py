"""Compile P56 in private J26; replay original two-job J43 probes and ferry cases."""
import hashlib
import importlib.util
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from apply import HERE, TEMP, ADVENTURE, apply

J43 = HERE.parents[1]/'next/J43'
SRC = TEMP/'p4-j26/Project'
WORK = TEMP/'p4-prep-p56'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def pin():
    for row in (HERE/'inputs.sha256').read_text().splitlines():
        key = row[66:]
        data = (TEMP.parent/key).read_bytes()
        if hashlib.sha256(data).hexdigest() != row[:64]:
            raise ValueError('input changed: ' + key)


def main():
    pin()
    sys.path.insert(0, str(J43))
    import merge
    from merge import text, replace, put, require, sha
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, 'redirect')
    merge.WORK = WORK
    merge.SRC = SRC
    case = Path(tempfile.mkdtemp(prefix='quay-', dir=WORK))
    print(case, flush=True)
    project = case/'Project'
    source = merge.fingerprint(SRC, project)
    require(merge.digest(source) == PIN and source == merge.fingerprint(project), 'J26 source')
    (case/'source.sha256').write_bytes(source)
    edited = apply(project)
    before = merge.fingerprint(project)
    (case/'patched.sha256').write_bytes(before)
    try:
        apply(project)
    except ValueError:
        require(before == merge.fingerprint(project), 'partial duplicate')
    else:
        raise ValueError('second install should be refused')
    print('J26', PIN, 'P56', merge.digest(before), len(edited), 'paths', flush=True)
    merge.compile_campaign(project)
    # The J43 recorder already tests the full five doors, campaign progression and HUD.
    runner = replace(text(J43/'run.py'), 'forge/ForgeBook',
                     'forge/ForgeBook j52/SummonPose j52/SignalTable hero/BattleHeroPose')
    runner = replace(runner, 'QuayHud TownAtlas', 'QuayHud TownAtlas ' +
                     ' '.join(f.stem for f in sorted((HERE/'Runtime').glob('*.cs'))))
    runner = replace(runner, 'run.DualDoors();', 'run.DualDoors(); run.FerryCases();')
    put(case/'probe.py', runner)
    put(case/'Cases.cs.in', text(J43/'Cases.cs.in') + '\n' + text(HERE/'Cases.cs.in'))
    for name in ('Dual.cs.in', 'Recorder.cs.in'):
        shutil.copyfile(J43/name, case/name)
    spec = importlib.util.spec_from_file_location('probe', case/'probe.py')
    suite = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(suite)
    suite.HERE = case
    suite.probe(case, True)
    require(before == merge.fingerprint(project), 'candidate write')
    require(source == merge.fingerprint(SRC), 'J26 drift')
    # Reverse the private overlay, including deterministic Unity .meta files, byte for byte.
    for path in edited:
        original = SRC/path.relative_to(project)
        if original.exists():
            shutil.copyfile(original, path)
        else:
            path.unlink()
    require(merge.fingerprint(project) == source, 'rollback')
    pin()
    print('PASS immutable J26, duplicate guard, rollback', flush=True)


if __name__ == '__main__':
    main()
