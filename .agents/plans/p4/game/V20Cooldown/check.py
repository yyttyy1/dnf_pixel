"""Replay the V20Trace cartridge on a private copy of V15 Fix. No Unity process."""
import argparse
import difflib
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TRACE = HERE.parent / 'V20Trace'
AG = HERE.parents[3]
WORK = AG / 'tmp/p4-game-v20cooldown'
FIX = AG / 'tmp/p4-game-v15/Fix/Project'
PARENT = 'b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253'
EVIDENCE = '5acef652c5b89a79aab4357e2bd5b168c5ce5d8db5cbf64eba155a8b71e5adb1'


def need(test, msg):
    if not test:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def load(path):
    return path.read_bytes().replace(b'\r\n', b'\n')


def verify(path, pin, base):
    data = load(path)
    need(digest(data) == pin, path)
    for line in data.decode().splitlines():
        h, name = line.split('  ', 1)
        need(digest(load(base/name)) == h, name)


def wait_for_tail(trace, project):
    """Only the copied trial owns a switch. No extra clock or cooldown grant."""
    patch = []
    edits = {
        'Assets/Tests/Flight.cs': [
            ('internal bool Closed;', 'internal bool Closed;\n            internal bool HoldLast, Finishing;'),
            ('int index=Array.IndexOf', 'if (t.Finishing) return false; // no later contacts after the terminal hit\n                int index=Array.IndexOf'),
            ('t.Stops.Add(landed?', 'if (t.HoldLast && landed && EnemiesRemaining()==0) t.Finishing=true;\n                t.Stops.Add(landed?'),
            ('if (t.Flight.SegmentId==Segment) return;', 'if (t.Finishing ? t.Flight.IsCasting : t.Flight.SegmentId==Segment) return;'),
        ],
        'Assets/Campaign/Runtime/Combat/BattleSimulation.cs': [
            ('if (RoomActive && EnemiesRemaining() == 0 && action == CombatAction.None)',
             'if (RoomActive && EnemiesRemaining() == 0 && action == CombatAction.None &&\n                !(Trial?.Finishing == true && Trial.Flight != null))'),
        ],
    }
    for name, pairs in edits.items():
        before = after = load(project/name).decode()
        for old, new in pairs:
            after = trace['once'](after, old, new)
        trace['save'](project/name, after)
        patch.extend(difflib.unified_diff(before.splitlines(True), after.splitlines(True), 'a/'+name, 'b/'+name))
    return ''.join(patch).encode()


def run():
    verify(TRACE/'evidence.sha256', EVIDENCE, TRACE)
    verify(TRACE/'inputs.sha256', '5fd51f0d3ce23d2df7603393923023d874fb2933c7eb62b8391066cd876f5ad3', AG)
    trace = run_path(str(TRACE/'check.py'))
    need(trace['PINS']['Fix'] == PARENT, 'unexpected parent')
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, 'workspace redirected')
    root = Path(tempfile.mkdtemp(prefix='room-', dir=WORK))
    print(root, flush=True)
    trace['stage'].__globals__['WORK'] = root
    project = root/'Project'
    used, _ = trace['stage'](FIX, 'Fix', project)
    need(len(used) == 352, 'Fix input count')
    trace['add_probes'](project, 'Fix')
    trace['wire'](project)
    save = trace['save']
    save(root/'tail.diff', wait_for_tail(trace, project))
    save(project/'Check.cs', 'static class Replay { static void Main() { BladeCheck.Experiment(); BladeCheck.Rooms(); } }')
    save(project/'Assets/Tests/Rooms.cs', load(HERE/'Rooms.cs'))
    run_path(str(trace['G08']))['compile_and_run'](project)
    need(load(project/'flight.json') == load(TRACE/'flight.json'), 'V20Trace parity')
    return root, project


def audit(rows):
    counts = {'times': 8, 'presses': 36, 'exits': 4, 'late': 8}
    need({k: len(v) for k, v in rows.items()} == counts, 'missing route')
    for kind, items in rows.items():
        def route(mode):
            return [{k: v for k, v in row.items() if k != 'mode'} for row in items if row['mode'] == mode]
        need(route('original') == route('tail') and route('flight') == route('off') and
             len(route('tail')) == len(route('off')) == len(items)//4, 'reversion '+kind)
    for row in rows['times']:
        base = row['mode'] in ('original', 'tail')
        need(row['Kill'] == 32 and row['Clear'] == (107 if base else 56) and row['Entry'] == row['Clear'] + 103
             and row['ready'] == 1788 and row['relative'] == (1578 if base else 1629)
             and row['availability'] == 'Ready', row)
    reference = json.loads(load(TRACE/'flight.json'))
    clear = {r['enabled']: r['CooldownMs'] for r in reference['rows'] if r['Name'] == 'clear'}
    need(clear[True] - clear[False] == 425 and all(r['ClearingCd'] == clear[r['mode'] in ('flight', 'off')]
         for r in rows['times']), 'V20Trace 120-tick CD changed')
    for row in rows['presses']:
        base = row['mode'] in ('original', 'tail')
        if row['press'] < 0:
            need(row['accepted'] == 1788, row)
        else:
            ready = 1578 if base else 1629
            tap = row['press']
            expected = None if tap < ready - 16 else max(ready, tap)
            need(row['roomTick'] == expected and row['kills'] == int(row['approach'] and base), row)
    for row in rows['exits']:
        need(row['grantsAt80'] == int(row['mode'] in ('flight', 'off')), 'settlement boundary')
    need({r['Kill'] for r in rows['late']} == {51, 70}, 'late contact coverage')


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--record', action='store_true', help='refresh isolated local evidence only')
    options = args.parse_args()
    root, project = run()
    data = json.loads(load(project/'rooms.json'))
    audit(data)
    files = {'report.json': (json.dumps({'parent': PARENT, 'trace': EVIDENCE, **data}, indent=2)+'\n').encode(),
             'tail.diff': load(root/'tail.diff')}
    sealed = {name: load(HERE/name) for name in ('check.py', 'Rooms.cs')}
    sealed.update(files)
    files['evidence.sha256'] = ''.join(f'{digest(v)}  {name}\n' for name, v in sorted(sealed.items())).encode()
    for name, value in files.items():
        dst = HERE/name
        need(dst.resolve() == dst and (not dst.exists() or dst.stat().st_nlink == 1), dst)
        if options.record:
            dst.write_bytes(value)
        need(load(dst) == value, 'replay drift '+name)
    print('PASS isolated cooldown and revert', digest(files['evidence.sha256']))


if __name__ == '__main__':
    main()
