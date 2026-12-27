"""P75 / G12. Read a frozen P74 source tree; write only disposable synthetic accounts."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
P4 = PREP.parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p75'
P74 = PREP / 'P74'
P37 = PREP / 'P37'
P21 = PREP / 'P21'
G09 = P4 / 'next/G09'
PILOT = PREP / 'P13/Checks/RaidPilot.cs'
PIN = '4bc4904a07df0f29fe99d92048d0040ada0b80965ccbf9e54763e15301bf1048'
JOIN = 'bcab5d75b997bbcf0cb12dccadd1b7bf1ab251834c728399897b637030a79f88'
LOCKS = {
    P74/'prepare.py': '726425ae336bc7f29827832a7a03be2ffd24a614ec6808b3e3b7b5b1e4c38e9f',
    P74/'Join.patch': 'f5d099bd63aaec0659ee946607f001efdfd72c00ee09027707e70964e8bb4127',
    P74/'inputs.sha256': '77c3cd563247ef65548ed8e1ef0a9c672c96b0447cfe4c7eca514ca7bf4a621e',
    P74/'Expedition.patch': 'ec127900be4f8f72cfad152b74ec40591c189312077b6dcdf8578e3e54a7b75d',
    P37/'evidence.sha256': 'bd6bef5f2342616e6c0856cf4a5d2ec7f4e15392051a72df6001b5ff4c7b64e6',
    P21/'evidence.sha256': '85ebed7684d5c0348a00e70f5e7ded89162e4eae5c06502381fd7064ca7ebd2c',
    G09/'evidence.sha256': '27a78959b54165840398d663b5cfa0814b9a12ec7d5d0257cecfb6b4b239d279',
    PILOT: 'c6c33d4e65600a5f77dfd3493cce7cd7155c39b1a9d330343e9470ba0ad543c8',
}


def need(value, why):
    if not value:
        raise ValueError(why)


def sha(path):
    need(path.resolve(strict=True) == path and path.is_file(), path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pins():
    expected = dict(LOCKS)
    for upstream in (P37, P21, G09):
        manifest = upstream / 'evidence.sha256'
        need(sha(manifest) == expected[manifest], manifest)
        for row in manifest.read_text(encoding='utf8').splitlines():
            digest, name = row.split('  ', 1)
            expected[upstream/name] = digest
    for path, digest in expected.items():
        need(sha(path) == digest, 'input changed: ' + str(path))
    return expected


pins()
sys.path.insert(0, str(P21))
import run as old
journey = runpy.run_path(str(P37/'run.py'))


def inputs():
    old.check_inputs()
    refs = {**pins(), **journey['pins'](), **old.INPUTS}
    refs.update({p:sha(p) for p in (HERE/'run.py', HERE/'Runtime/Audit.cs', HERE/'Runtime/Transfer.cs')})
    return {path.relative_to(HERE.parents[3]).as_posix(): digest for path, digest in refs.items()}


def manifest(rows):
    return ''.join(f'{v}  {k}\n' for k,v in sorted(rows.items())).encode()


def project(source, pin, dest=None):
    need(source.name == 'Project' and source.is_relative_to(TMP) and source.resolve(strict=True) == source,
         'only ordinary, local Project copies under .agents/tmp are allowed')
    index = source.parent/'candidate.sha256'
    need(sha(index) == pin, 'expected P74 prepared source manifest ' + pin)
    raw = old.tools.fingerprint(source, pin, dest)
    need(raw == index.read_bytes() and len(raw.splitlines()) == 1488, 'wrong source set')
    return raw


def replay(root, base, pin):
    # Each executable has its own working directory, input files and synthetic player tree.
    one = shutil.copytree(base, root/'p21')
    for name in old.FILES:
        shutil.copyfile(P21/name, one/name)
    cases = old.fixtures(one)
    old.tools.compile_run(one, 'p21')
    ledger = old.audit(one, cases)
    for name in ('cases.csv', 'ledger.csv'):
        need(sha(one/name) == sha(P21/name), 'P21 drift: ' + name)

    two = shutil.copytree(base, root/'p37')
    for f in (P37/'Runtime').glob('*.cs'):
        shutil.copyfile(f, two/f.name)
    # Preserve freshness and directory checks in the relocated isolated fixture.
    target = two/'Journey.cs'
    text = target.read_text(encoding='utf8')
    guard = 'dir.Parent.Name=="p4-prep-p37" && dir.Name.StartsWith("j26-")'
    moved = ('dir.Parent.Parent.Name=="p4-prep-p75" && dir.Parent.Name.StartsWith("audit-") && '
             'dir.Name=="p37"')
    need(text.count(guard) == 1, 'fixture guard drift')
    target.write_bytes(text.replace(guard, moved).encode())
    tape = journey['REPLAY']/'evidence/full'
    for f in (journey['PILOT'], tape/'frames.rle.csv', tape/'journey.csv'):
        shutil.copyfile(f, two/f.name)
    adapter = two/'Assets/Campaign/Runtime/Input/UnityKeyboardAdapter.cs'
    parts = journey['KEYS'].read_bytes().split(b'internal sealed partial class Replay')
    need(len(parts) == 2, 'key tape adapter changed')
    adapter.write_bytes(parts[0])
    old.tools.compile_run(two, 'p37')
    story = journey['analyze'](two)
    for name in ('cases.csv', 'samples.zip'):
        need(sha(two/name) == sha(P37/name), 'P37 drift: ' + name)

    three = shutil.copytree(base, root/'g09')
    for f in (G09/'Accounts.cs', G09/'Partners.cs', journey['PILOT']):
        shutil.copyfile(f, three/f.name)
    old.tools.compile_run(three, 'full')
    old.tools.audit(three, 'full', pin)
    need(sha(three/'expected.csv') == sha(G09/'expected.csv'), 'changed economy')
    economics = json.loads((three/'summary.json').read_text('utf8'))
    need(economics['matchedRows'] == economics['expectedRows'] == 1650 and economics['echoBattles'] == 270,
         'incomplete economic replay')
    four = shutil.copytree(base, root/'p75')
    for f in (PILOT, HERE/'Runtime/Audit.cs', HERE/'Runtime/Transfer.cs'):
        shutil.copyfile(f, four/f.name)
    old.tools.compile_run(four, 'p75')

    def rows(name):
        shutil.copyfile(four/name, root/name)
        with (four/name).open(encoding='utf8') as stream:
            return list(csv.DictReader(stream))

    endings = rows('endings.csv')
    moves = rows('migration.csv')
    need(len(endings) == 24 and len({(e['input'],e['lane'],e['preset'],e['class']) for e in endings}) == 24,
         'missing or repeated solo run')
    need(len(moves) == 16 and {x['case'] for x in moves} == {c for c in cases if c.startswith('v5-')},
         'missing v5 transfer')
    counts = {name:sum(int(row[name]) for row in moves) for name in ('preAck','pendingEcho','ack')}
    need(counts == {'preAck':4, 'pendingEcho':8, 'ack':32}, counts)
    reports = ['p21/cases.csv','p21/ledger.csv','p37/cases.csv','p37/samples.zip','g09/comparison.csv',
               'g09/routes.csv','g09/seats.csv','g09/faces.csv','endings.csv','migration.csv']
    (root/'reports.sha256').write_bytes(manifest({k:sha(root/k) for k in reports}))
    return {'P21': {k:ledger[k] for k in ('cases','comparisons','lockFreeReplay')}, 'P37':story, 'G09':economics,
            'P75':dict(transfers=len(moves), **counts, rejectedImports=3, endings=len(endings), rematches=len(endings),
                       soloTicks=sum(int(r['firstTicks'])+int(r['replayTicks']) for r in endings))}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project', type=Path, help='P74 prepared/Project under .agents/tmp, with adjacent candidate.sha256')
    ap.add_argument('--baseline', choices=['export','joined'], help='build or require the selected P74 baseline (default build: joined)')
    ap.add_argument('--record', action='store_true', help='create new P75 evidence for this source without overwriting any files')
    opt = ap.parse_args()
    refs = inputs()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, 'redirected output root')
    root = Path(tempfile.mkdtemp(prefix='audit-', dir=WORK))
    print(root, flush=True)
    if opt.project:
        source = Path(os.path.abspath(opt.project))
    else:
        fixes = [] if opt.baseline == 'export' else ['--fix-join']
        subprocess.run([sys.executable, '-B', '-X', 'utf8', P74/'prepare.py', '--out', root/'build', *fixes], check=True)
        source = root/'build/prepared/Project'
    need(source.is_relative_to(TMP) and source.resolve(strict=True) == source, 'expected local scratch tree')
    pin = sha(source.parent/'candidate.sha256')
    tag = {PIN:'export', JOIN:'joined'}.get(pin)
    need(tag and (not opt.baseline or opt.baseline == tag), 'wrong P74 baseline: ' + pin)
    base = root/'source'
    before = project(source, pin, base)
    (root/'before.sha256').write_bytes(before)
    try:
        result = replay(root, base, pin)
    finally:
        after = project(source, pin)
        (root/'after.sha256').write_bytes(after)
        need(before == after and refs == inputs(), 'upstream drift')
    refs['candidate.sha256'] = pin
    for p in (root/'p37/Journey.cs', root/'p37/Assets/Campaign/Runtime/Input/UnityKeyboardAdapter.cs'):
        refs['offline/'+p.name] = sha(p)
    (root/'inputs.sha256').write_bytes(manifest(refs))
    result.update(baseline=tag, sourceFiles=len(before.splitlines()), candidateSources=len(list(base.rglob('*.cs'))),
                  status='offline synthetic source check; no player, network, or release acceptance')
    (root/'summary.json').write_bytes((json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
    files = ['inputs.sha256','reports.sha256','endings.csv','migration.csv','summary.json']
    (root/'evidence.sha256').write_bytes(manifest({name:sha(root/name) for name in files}))
    evidence = HERE/tag
    if opt.record:
        evidence.mkdir()
    for name in files+['evidence.sha256']:
        if opt.record:
            shutil.copyfile(root/name,evidence/name)
        need(sha(root/name)==sha(evidence/name),'different evidence: '+name)
    print('PASS', tag, result, sha(root/'evidence.sha256'), flush=True)


if __name__ == '__main__':
    main()
