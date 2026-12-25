"""Run the mine probe against the assembled candidates; only instrument test drivers."""
from hashlib import sha256
import argparse
import csv
from io import StringIO
import json
import os
from pathlib import Path
import runpy
from statistics import median
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
M4 = HERE.parent


def adapt(tree, filename, *changes):
    path = tree / filename
    text = path.read_text(encoding='utf-8-sig')
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError(f'Review {filename}: {old}')
        text = text.replace(old, new)
    path.write_text(text, encoding='utf-8', newline='\n')


def assemble(tree):
    journey = runpy.run_path(str(M4 / 'journey/verify.py'))
    stamp = journey['assemble'](tree)
    # Exact same load, equip, craft, prefix fights, fork, receipts and XP validation.
    # Sample the actual pre-entrance saves; stop after the second boss.
    adapt(tree, 'Journey.cs',
          ('                int level = P.level, startXp = XP;', '''                if (id == "C2-03" || id == "C2-04")
                    MineProbe.Sample(data.config, path, route.template, id, "C2-" + route.branches[0]);
                int level = P.level, startXp = XP;'''),
          ('            void MainStory()', '            internal void MainStory()'),
          ('                    Bounds($"C{c}-exit");', '                    if (c == 2) return;\n                    Bounds($"C{c}-exit");'))
    path = tree / 'Journey.cs'
    text = path.read_text(encoding='utf-8')
    text = text[:text.index('            var runs = new List<object>();')] + '''            foreach (var r in plan.runs)
                foreach (var fork in new[] { "A", "B" })
                    new Campaign(data, r with { branches = fork + r.branches.Substring(1) }, "-" + fork).MainStory();
            MineProbe.Finish(root);
        }
    }
}
'''
    path.write_text(text, encoding='utf-8', newline='\n')
    # Same pilot in the control. For target swaps keep the 213-tick opener unchanged.
    adapt(tree, 'BattlePilot.cs',
          ('Next(BattleSimulation b, int tick)', 'Next(BattleSimulation b, int tick, string focus = null, int lateTurn = 0)'),
          ('var e = live.FirstOrDefault(x =>', 'var e = live.FirstOrDefault(x => x.InstanceId == focus)\n            ?? live.FirstOrDefault(x =>'),
          ('int turn = upper ? 32 : 46;', 'int turn = (upper ? 32 : 46) + lateTurn;'))
    adapt(tree, 'Run.ps1', ("-ne 'journey'", "-ne 'mine-balance'"),
          ('    Get-Item -LiteralPath "$PSScriptRoot/Tests/TrialInputs.cs"',
           '    Get-Item -LiteralPath "$PSScriptRoot/Tests/TrialInputs.cs", "$PSScriptRoot/MineProbe.cs"'))
    (tree / 'MineProbe.cs').write_bytes((HERE / 'MineProbe.cs').read_bytes())
    return stamp


def check(data):
    rows = {(r['key'], r['policy'], r['late']): r for r in data['rows']}
    if len(rows) != len(data['rows']) or len(rows) != 1368 or any(r['clipped'] for r in rows.values()):
        raise ValueError('Expected 1368 distinct scenarios with complete geometry checks')
    journey = json.loads((M4/'journey/report.json').read_text(encoding='utf-8-sig'))
    if not journey['ok'] or data['journeyInputsSha256'] != journey['inputsSha256']:
        raise ValueError('Recheck journey tree and report before comparing mine results')
    for run in journey['runs']:
        for node, tier in [('C2-03','entry'), ('C2-04','recommended')]:
            key = '/'.join([node, run['branches'][0], run['template'], tier])
            ref = next(x for x in run['rooms'] if x['node'] == node)
            trace = next(x for x in data['traces'] if x['key'] == key and x['policy'] == 'rear')
            row = rows[key,'rear',0]
            if (ref['trace']['inputSha256'] != trace['inputSha256'] or ref['ticks'] != row['ticks']
                    or abs(ref['Hp'] - row['hp']) > .001):
                raise ValueError('Journey drift ' + key)
    # JoinTests includes the 850ms victory transition; this probe stops at RoomCleared like Journey.
    with (M4/'battle-join/runs.csv').open(encoding='utf-8-sig', newline='') as f:
        controls = [r for r in csv.DictReader(f) if r['node'] == 'C2-03']
    for ref in controls:
        key = 'C2-03/' + ref['route'][-1] + '/starter/sword'
        row = rows[key,'rear',0]
        if row['hp'] != int(ref['hp']) or row['ticks'] + 103 != int(ref['ticks']):
            raise ValueError('Initial sword control drift ' + key)
    for key, policy, t in rows:
        if policy == 'defend':
            d, later, omit = (rows[key, p, t] for p in ['defend','lateD','omit'])
            if not (d['press'] == later['press'] == omit['press'] >= 0 and d['caught'] and later['caught'] and not omit['caught']):
                raise ValueError('Not a matched defensive opportunity: ' + key)
        if key.startswith('C2-04/A/'):
            row_b = rows[key.replace('/A/', '/B/'),policy,t]
            if dict(row_b, key=key) != rows[key,policy,t]:
                raise ValueError('Branch-dependent boss ' + key)
    pairs = []
    for build in ['chase', 'guard', 'flow']:
        key = f'C2-04/A/{build}/'
        for t in range(0, 25, 2):
            high, low = (rows[key+tier,'rear',t] for tier in ['recommended','lower'])
            gain = 100 * (high['firstX'] / low['firstX'] - 1)
            if min(high['hp'],low['hp']) <= 0 or not (15 <= gain <= 25):
                raise ValueError('Review shoulder comparison ' + build)
            pairs.append(dict(build=build, late=t, lowX=low['firstX'], highX=high['firstX'], gainPct=round(gain,2),
                              lowTicks=low['ticks'], highTicks=high['ticks'],
                              timeSavedPct=round(100 * (1 - high['ticks']/low['ticks']),2),
                              lowHp=low['hp'], highHp=high['hp']))
    return pairs


def table(rows):
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def summarize(rows):
    out = []
    for key, policy in sorted(set((r['key'],r['policy']) for r in rows)):
        grp = [r for r in rows if (r['key'],r['policy']) == (key, policy)]
        hp = [r['hp'] for r in grp]
        out.append(dict(key=key, policy=policy, trials=len(grp), failed=hp.count(0),
                        failPct=round(100 * hp.count(0)/len(hp), 2), hpMin=min(hp),
                        hpMedian=round(median(hp),3), hpMax=max(hp),
                        hpAtZero=hp[0] if grp[0]['late'] == 0 else '',
                        caught=sum(r['caught'] for r in grp),
                        **{name:sum(r[name] for r in grp) for name in ['rail1','rail2','ore','hammer','enemyShields','links']}))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write', action='store_true')
    args = ap.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as tmp:
        tree = Path(tmp).resolve(strict=True)
        if tree.parent != HERE or not tree.name.startswith('run-'):
            raise ValueError('Not a private run')
        stamp = assemble(tree)
        subprocess.run(['pwsh', '-NoProfile', '-File', 'Run.ps1'], cwd=tree, check=True,
                       env=dict(os.environ, TMP=tmp, TEMP=tmp, TMPDIR=tmp))
        data = json.loads((tree / 'mine.json').read_text(encoding='utf-8-sig'))
    data['journeyInputsSha256'] = stamp
    data['probeSha256'] = {f: sha256((HERE/f).read_bytes()).hexdigest() for f in ('verify.py', 'MineProbe.cs')}
    pairs = check(data)
    rows = data.pop('rows')
    outputs = {'report.json': json.dumps(data, ensure_ascii=False, indent=2) + '\n', 'runs.csv': table(rows),
               'summary.csv': table(summarize(rows)), 'comparison.csv': table(pairs)}
    for name, text in outputs.items():
        path = HERE / name
        if args.write:
            path.write_text(text, encoding='utf-8', newline='\n')
        elif not path.exists() or text != path.read_text(encoding='utf-8'):
            raise ValueError('DRIFT: review ' + name + ' before --write')
    print('PASS', len(rows), 'battles, 6 Journey tapes, starter controls, paired defenses, 39 paired boss comparisons')


if __name__ == '__main__':
    main()
