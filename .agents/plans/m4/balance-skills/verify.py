"""Run eight-skill probes against the isolated, assembled M4 combat candidate."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
JOURNEY = HERE.parent / 'journey'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


KEYS = 'XASDWPTB'
POLICIES = ('X', 'AX', 'SX', 'WX', 'TX', 'BX', 'DX', 'DPX', 'DSX', 'BTWSX', 'WTBSX',
            'BTWSAX', 'DPBTSX', 'DPWBSX', 'DPWTSX')
LOW_START = ('BTWSX', 'DPBTSX', 'DPWBSX', 'DPWTSX')
SCENES = ('single', 'stack', 'pincer', 'line', 'close')


def validate(result):
    # Check actual case membership, not a minimum row count that could hide missing probes.
    check(set(result) == {'casts', 'loops', 'reach'}, 'Unexpected probe sections')
    casts = {}
    for row in result['casts']:
        index = row['variant'], row['key'], row['scene']
        check(index not in casts, f'Duplicate probe: {index}')
        casts[index] = row
    expected = {('base', k, scene) for k in KEYS for scene in ('single', 'whiff', 'cdr25')}
    expected.update(('base', k, scene) for k in KEYS if k != 'D' for scene in SCENES[1:])
    expected.update(('base', k, 'interruptEarly') for k in 'WPTB')
    expected.update(('base', k, s) for k, s in [('A', 'refund800'), ('S', 'bossArmor'),
                    ('S', 'bossWarning'), ('B', 'interruptAfterFirst'), ('X', 'atCap')])
    expected.update(('base', 'D', scene) for scene in ('atCap', 'late', 'mixed', 'double', 'rear'))
    expected.update(('P20', 'P', scene) for scene in (*SCENES, 'whiff', 'cdr25', 'interruptEarly'))
    check(casts.keys() == expected, f'Cast coverage drift: {casts.keys() ^ expected}')
    for key in KEYS:
        single = casts['base', key, 'single']
        miss = casts['base', key, 'whiff']
        check(not miss['loss'] and not miss['hitTicks'], f'Whiff caused damage: {key}')
        if key != 'D':
            check(single['loss'] > 0, f'No damage in single-target case: {key}')
        check(casts['base', key, 'cdr25']['nextTicks'] <= single['nextTicks'], f'Longer wait with CDR: {key}')
    check(casts['base', 'D', 'single']['riposte'] and not casts['base', 'D', 'whiff']['riposte'],
          'Counter must require a block')
    for v, key, scene in expected:
        if v == 'P20':
            base, candidate = casts['base', key, scene], casts[v, key, scene]
            for field in ('hitTicks', 'delta', 'lockTicks', 'nextTicks'):
                check(base[field] == candidate[field], f'Parry {field} changed in {scene}')
    check(casts['P20', 'P', 'single']['loss'] > casts['base', 'P', 'single']['loss'],
          'Parry candidate did not increase single-target damage')
    check(len(result['reach']) == 29, 'Reach sweep coverage changed')
    expected_loops = {(v, scene, policy) for v in ('base', 'P20') for scene in (*SCENES, 'lowStart')
                      for policy in (LOW_START if scene == 'lowStart' else POLICIES)
                      if v == 'base' or 'P' in policy}
    groups = {}
    for row in result['loops']:
        index = row['variant'], row['scene'], row['policy']
        groups.setdefault(index, []).append(row)
    check(groups.keys() == expected_loops, f'Loop coverage drift: {groups.keys() ^ expected_loops}')
    for index, samples in groups.items():
        check(len(samples) == 3, f'Expected three checkpoints: {index}')
        check(sorted(r['seconds'] for r in samples) == [3, 30, 120], f'Checkpoint drift: {index}')


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-report', action='store_true', help='refresh report.json after reviewing changed inputs')
    args = parser.parse_args()
    journey = runpy.run_path(str(JOURNEY / 'verify.py'))
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as temp:
        tree = Path(temp).resolve()
        check(tree.parent == HERE and tree.name.startswith('run-'), 'Expected a private run tree')
        stamp = journey['assemble'](tree)
        check(stamp == read(JOURNEY / 'report.json')['inputsSha256'], 'Unreviewed journey inputs')
        env = dict(os.environ, TEMP=temp, TMP=temp, TMPDIR=temp)
        subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run.ps1'), '-Tree', str(tree)],
                       cwd=HERE, env=env, check=True)
        result = read(tree / 'probe.json')
    validate(result)
    result['inputsSha256'] = stamp
    result['summary'] = {
        'castRows': len(result['casts']),
        'loopRows': len(result['loops']),
        'reachRows': len(result['reach']),
        'skills': sorted({row['key'] for row in result['casts']}),
        'variants': sorted({row['variant'] for row in result['casts']}),
    }
    path = HERE / 'report.json'
    encoded = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
    if args.write_report:
        path.write_text(encoded, encoding='utf-8', newline='\n')
    else:
        check(path.is_file() and path.read_text(encoding='utf-8') == encoded,
              'Report drift; review the new probe before using --write-report')
    print('PASS eight skills:', result['summary'])


if __name__ == '__main__':
    run()
