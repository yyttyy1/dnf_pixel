"""Offline J26 solo trial and echoes, run with Python -B from D:/dnf."""
import argparse
import csv
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
J25 = HERE.parents[1] / 'J25'
TMP = HERE.parents[4] / 'tmp'
M4 = HERE.parents[3] / 'm4'
WORK = TMP / 'p4-j26-final'
SOURCE = TMP / 'p4-j26/Project'
LOCK = SOURCE.parent / 'candidate.sha256'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verified(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, f'changed: {path}')
    return raw


def fixture():
    for sub, pin in [('Echo', '8ccee60760ffa7d38c1798bb785146e031c14fc85898f5488d5ac8ebc8b4ea19'),
                     ('Trial', '1ea76611668aba253f06ef1322e2f317be65809f69f78ceebe307ed51d4acd64')]:
        src = J25 / sub
        for line in verified(src / 'evidence.sha256', pin).decode().splitlines():
            digest, name = line.split('  ')
            verified(src / name, digest)
    spec = importlib.util.spec_from_file_location('echo', J25 / 'Echo/check.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def trial(echo, root):
    # The patch touches only the old test driver on this disposable copy.
    shutil.copyfile(J25 / 'Trial/Checks/Replay.cs', root / 'Replay.cs')
    echo.run(root, 'keys', ['git', 'apply', '--whitespace=error', HERE / 'keys.patch'])
    script = verified(M4 / 'solo-trial/TrialChecks.cs',
                      'ddfeecd74017a02e8457e032cf5442c8ea869d278dac5197b199b436855f992b').decode('utf-8-sig')
    template = verified(M4 / 'trial-gate/TrialInputs.cs.in',
                        '50512a48e7e05776cfee3778bd314b5f8457e9cc5328fe782a10863be4e55632').decode('utf-8-sig')
    pilot = script[script.index('        static CombatCommand X()'):script.index('        static string Replay(')]
    (root / 'TrialInputs.cs').write_text(template.replace('// INPUTS', pilot), encoding='utf8', newline='\n')
    rsp = (root / 'compile.rsp').read_text(encoding='utf-8-sig')
    for old, new in [('EchoCheck.dll', 'Replay.dll'), ('EchoCheck.cs', 'Replay.cs'), ('EchoPilot.cs', 'TrialInputs.cs')]:
        require(rsp.count(old) == 1, old)
        rsp = rsp.replace(old, new)
    (root / 'trial.rsp').write_text(rsp, encoding='utf-8-sig')
    shutil.copyfile(root / 'EchoCheck.runtimeconfig.json', root / 'Replay.runtimeconfig.json')
    csc = max((Path(os.environ['ProgramFiles']) / 'dotnet/sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    echo.run(root, 'trial-compile', ['dotnet', csc, '/noconfig', '@trial.rsp'])
    base = root / 'trial'
    (base / 'Assets/Data').mkdir(parents=True)
    shutil.copyfile(root / 'Assets/Data/Campaign.json', base / 'Assets/Data/Campaign.json')
    for step in ('record', 'play'):
        out = base / step
        out.mkdir()
        echo.run(out, 'run', ['dotnet', root / 'Replay.dll', step])
    outputs = echo.manifest(out, out.glob('*.csv'))
    require(outputs == echo.manifest(base / 'record', (base / 'record').glob('*.csv')), 'trial drift')
    require((out / 'result.csv').read_bytes() == (J25 / 'Trial/Checks/result.csv').read_bytes(), 'trial vs J25')
    return outputs


def ledger(root, step, job):
    def read(name):
        save = json.loads((root / name).read_bytes())
        profile = json.loads(save['payload'])
        require(save['version'] == 6 and profile['level'] == 50 and profile['classId'] == job, name)
        return profile

    trial_save = f'trial/{step}/{job}.json'
    saved = read(trial_save)
    before = read(trial_save + '.bak')
    ending = 'ending:ENDGAME_TRIAL'
    flags = saved['world']['worldFlags']
    require(flags.count(ending) == 1, job)
    flags.remove(ending)
    require(saved == before, 'changes outside ending flag')
    receipt = read(f'{step}/{job}.json.bak')['echo']
    paid = read(f'{step}/{job}.json')['echo']
    recovered = read(f'{step}/{job}-recovery.json')['echo']
    require(receipt['wins'] == receipt['rewarded'] == 1 and len(receipt['pending']) == 1 and
            receipt['pending'][0]['number'] == 2 and receipt['pending'][0]['node'] == 'C2-04', 'registration')
    require(paid['wins'] == paid['rewarded'] == 2 and not paid['pending'], 'grant')
    require(recovered['wins'] == recovered['rewarded'] == 5 and not recovered['pending'] and
            recovered['counters'] == [f'C{i}-04' for i in range(1, 5)], 'post-recovery ledger')
    with (root / step / f'{job}-results.csv').open(encoding='utf8') as stream:
        wins = [r for r in csv.DictReader(stream) if r['result'] == 'clear']
    require([r['counter'] for r in wins] == ['True'] * 4 + ['False'], 'counter state')
    return dict(trialDelta=ending, pending=receipt['pending'], paid=paid['rewarded'], final=recovered,
                petHits=sum(int(r['petHits']) for r in wins), combos=sum(int(r['combos']) for r in wins),
                commands=sum(int(r['commands']) for r in wins))


def report(echo, root, first, second, archive):
    folder = root.parent / 'report'
    folder.mkdir()
    ledgers = {}
    for job in ('swordsman', 'summoner'):
        ledgers[job] = ledger(root, 'record', job)
        require(ledgers[job] == ledger(root, 'play', job), 'ledger mismatch')
    raw = dict(candidate=PIN, files=len(verified(LOCK, PIN).splitlines()),
               echoOutputs=sha256(first).hexdigest(), trialOutputs=sha256(second).hexdigest(), jobs=ledgers)
    (folder / 'ledger.json').write_bytes((json.dumps(raw, indent=2) + '\n').encode())
    inputs = [*root.rglob('*.cs'), root / 'Assets/Data/Campaign.json']
    (folder / 'inputs.sha256').write_bytes(echo.manifest(root, inputs))
    outputs = [p for f in (root, root / 'trial') for s in ('record', 'play') for p in (f / s).glob('*.csv')]
    (folder / 'outputs.sha256').write_bytes(echo.manifest(root, outputs))
    for path in ('record/swordsman-results.csv', 'record/summoner-results.csv', 'record/summoner-events.csv',
                 'trial/record/result.csv', 'trial/record/checks.csv'):
        shutil.copyfile(root / path, folder / Path(path).name)
    logs = [root / part / step / 'run.log' for part in ('', 'trial') for step in ('record', 'play')]
    (folder / 'runs.txt').write_bytes(b''.join(str(p.relative_to(root).as_posix()).encode() + b'\n' +
                                               p.read_bytes().replace(b'\r', b'') for p in logs))
    for f in ('verify.py', 'keys.patch'):
        shutil.copyfile(HERE / f, folder / f)
    evidence = echo.manifest(folder, folder.iterdir())
    (folder / 'evidence.sha256').write_bytes(evidence)
    if archive:
        require(not (HERE / 'evidence.sha256').exists(), 'already archived')
        for f in folder.iterdir():
            if f.suffix not in ('.py', '.patch'):
                shutil.copyfile(f, HERE / f.name)
    if (HERE / 'evidence.sha256').exists():
        for f in folder.iterdir():
            require(f.read_bytes() == (HERE / f.name).read_bytes(), f'archive drift: {f.name}')
    print('archive', sha256(evidence).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', action='store_true', help='archive verified evidence once')
    args = parser.parse_args()
    require(SOURCE.resolve(strict=True) == SOURCE and LOCK.resolve(strict=True) == LOCK, 'isolated J26 required')
    locked = verified(LOCK, PIN)
    echo = fixture()
    require(locked == echo.snapshot(SOURCE), 'J26 manifest mismatch')
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, WORK)
    dest = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(dest, flush=True)
    (dest / 'before.sha256').write_bytes(locked)
    root = dest / 'Project'
    echo.compile_check(SOURCE, locked, root)
    first = echo.play(root, 'record', 'joined')
    require(first == echo.play(root, 'play', 'joined'), 'echo drift')
    require(first == (J25 / 'Echo/evidence/joined/outputs.sha256').read_bytes(), 'echo vs J25')
    second = trial(echo, root)
    require(echo.snapshot(SOURCE) == verified(LOCK, PIN) == locked, 'J26 changed')
    (dest / 'after.sha256').write_bytes(locked)
    report(echo, root, first, second, args.archive)
    print('PASS J26 Final', PIN, len(locked.splitlines()), sha256(first).hexdigest(), sha256(second).hexdigest())


if __name__ == '__main__':
    main()
