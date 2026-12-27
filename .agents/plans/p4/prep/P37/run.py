"""J26 only. Rebuild synthetic cases without accepting any player path."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
P21 = HERE.parent / 'P21'
TMP = HERE.parents[3] / 'tmp'
SRC = TMP / 'p4-j26/Project'
WORK = TMP / 'p4-prep-p37'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
REPLAY = P4 / 'next/J26/Replay'
KEYS = P4 / 'next/J25/Replay/Replay.cs'
PILOT = P4 / 'next/J25/Echo/EchoPilot.cs'
IMPORT = HERE.parent / 'P30/Runtime/CampaignDataFolder.cs'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def pins():
    checks = {
        SRC.parent/'candidate.sha256': PIN,
        P21/'evidence.sha256': '85ebed7684d5c0348a00e70f5e7ded89162e4eae5c06502381fd7064ca7ebd2c',
        REPLAY/'evidence.sha256': '1f5288e849feb922ec4966664049e8c192f4110071b64340b50665160041e47f',
        KEYS: '0091a9c3a76abdc2b94f380e1b86b6af8f4e416a35835c1286b89fa38baf840c',
        PILOT: '6e68c2fac437fa966487918841439b175b222b75780c2150365c48853a74576f',
        IMPORT: '31f9a4ce8c06455371f075655ec4d56f091ede59373bb842c6e869548f236daf',
    }
    for root in [P21, REPLAY]:
        manifest = root/'evidence.sha256'
        need(checks[manifest] == sha(manifest), manifest)
        for line in manifest.read_text().splitlines():
            digest, name = line.split('  ')
            if root == P21 or name in ['evidence/full/' + f for f in ('frames.rle.csv', 'journey.csv')]:
                checks[root/name] = digest
    for path, pin in checks.items():
        need(path.resolve(strict=True) == path and sha(path) == pin, path)
    return checks


def p21_replay(folder, old):
    folder.mkdir()
    old.tools.fingerprint(SRC, PIN, folder)
    for f in old.FILES:
        shutil.copyfile(P21/f, folder/f)
    cases = old.fixtures(folder)
    old.tools.compile_run(folder, 'p21')
    summary = old.audit(folder, cases)
    for f in ('cases.csv', 'ledger.csv'):
        need(sha(P21/f) == sha(folder/f), 'P21 audit differs: '+f)
    return {k: summary[k] for k in ('cases', 'comparisons', 'lockFreeReplay')}


def analyze(folder):
    rows = [json.loads(s) for s in (folder/'actual.jsonl').read_text(encoding='utf8').splitlines()]
    counts = Counter(r['kind'] for r in rows)
    need(counts == {'victory':24, 'delivery':24, 'gap':24, 'upgrade':12, 'survey':4, 'backfill':8, 'echo':6}, counts)
    need(len(set((r['route'], r['id']) for r in rows)) == len(rows), 'duplicate case ID')
    cases = folder/'cases'
    with ZipFile(folder/'samples.zip', 'w') as z:
        for path in sorted(cases.rglob('save.json*')):
            info = ZipInfo(path.relative_to(cases).as_posix(), (2026,12,26,0,0,0))
            info.create_system = 0
            z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    for row in rows:
        group = cases/row['route']/row['id']
        for side in ('before', 'after'):
            path = group/side/'save.json'
            env = json.loads(path.read_text(encoding='utf8'))
            need(hashlib.sha256(env['payload'].encode()).hexdigest() == env['checksum'], path)
            p = json.loads(env['payload'])
            need(len(set(p['claimedRewards'])) == len(p['claimedRewards']), 'double claim')
            need(p.get('classId', 'swordsman') == row['route'].split('-')[0], 'wrong class')
            row[side] = sha(path)
        need(len(p['claimedRewards']) == row['claims'] and p['level'] == row['level'], 'result drift')
        if row['kind'] in ('delivery','gap','upgrade'):
            c = row['chapter']
            need(row['claims'] == 9*c and (row['level'], row['xp']) == [(10,1880),(20,17043),(35,44236),(50,76433)][c-1], row)
            need(row['objective'].startswith(f'C{c+1}-01 ' if c<4 else '终局试炼'), row)
        if row['kind'] == 'gap':
            need(sha(group/'before/save.json.bak') == sha(group.parent/f"C{row['chapter']}-delivery/before/save.json"), 'backup drift')
    with (folder/'cases.csv').open('w', newline='', encoding='utf8') as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    return dict(routes=6, cases=len(rows), kinds=counts, switchedPairs=12, dualLoss=6, futureVersion=6,
                lockedVictoryTicks=sum(r['ticks'] for r in rows if r['kind']=='victory'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='only replace P37 evidence after a verified run')
    args = parser.parse_args()
    upstream = pins()
    sys.path.insert(0, str(P21))
    import run as old
    upstream.update(old.INPUTS)
    upstream.pop(SRC.parent/'candidate.sha256')
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK and SRC.resolve(strict=True) == SRC, 'redirected root')
    folder = Path(tempfile.mkdtemp(prefix='j26-', dir=WORK))
    print(folder, flush=True)
    before = old.tools.fingerprint(SRC, PIN, folder)
    need(before == (SRC.parent/'candidate.sha256').read_bytes(), 'wrong J26 input')
    (folder/'before.sha256').write_bytes(before)
    own = [HERE/'run.py', *sorted((HERE/'Runtime').glob('*.cs'))]
    inputs = {p.relative_to(folder).as_posix(): sha(p) for p in folder.rglob('*') if p.is_file()}
    inputs.update({p.relative_to(P4).as_posix(): h for p, h in upstream.items()})
    for f in own:
        dst = folder/f.relative_to(HERE)
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(f, dst)
    for src in (PILOT, IMPORT, REPLAY/'evidence/full/frames.rle.csv', REPLAY/'evidence/full/journey.csv'):
        shutil.copyfile(src, folder/src.name)
    # Substitute only the physical keyboard. Retain CampaignControls, InputRouter and all storage code.
    adapter = folder/'Assets/Campaign/Runtime/Input/UnityKeyboardAdapter.cs'
    adapter.write_bytes(KEYS.read_bytes().split(b'internal sealed partial class Replay')[0])
    inputs['offline/UnityKeyboardAdapter.cs'] = sha(adapter)
    (folder/'inputs.sha256').write_bytes(''.join(f'{h}  {p}\n' for p, h in sorted(inputs.items())).encode())
    try:
        old.tools.compile_run(folder, 'p37')
        summary = analyze(folder)
        summary['P21'] = p21_replay(folder/'p21', old)
    finally:
        after = old.tools.fingerprint(SRC, PIN)
        (folder/'after.sha256').write_bytes(after)
        need(before == after, 'J26 changed')
        pins()
        old.check_inputs()
        for src in own:
            need(sha(src) == sha(folder/src.relative_to(HERE)), src)
    summary.update(digest=PIN, candidateFiles=len(before.splitlines()), inputs=sha(folder/'inputs.sha256'))
    (folder/'summary.json').write_bytes((json.dumps(summary, indent=2)+'\n').encode())
    files = ['inputs.sha256', 'cases.csv', 'summary.json', 'samples.zip']
    evidence = [p.relative_to(HERE).as_posix() for p in own] + files
    (folder/'evidence.sha256').write_bytes(''.join(f'{sha(folder/p)}  {p}\n' for p in evidence).encode())
    for name in files+['evidence.sha256']:
        if args.record:
            shutil.copyfile(folder/name, HERE/name)
        need(sha(HERE/name) == sha(folder/name), name+' drift')
    print('PASS', summary, sha(folder/'evidence.sha256'))


if __name__ == '__main__':
    main()
