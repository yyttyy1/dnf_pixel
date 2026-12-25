"""Headless matched-build probes. Inputs are assembled by journey/verify.py in our own private tree."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
JOURNEY = HERE.parent / 'journey'


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Review changed journey hook: ' + old)
    return source.replace(old, new)


def run():
    src = runpy.run_path(str(JOURNEY / 'verify.py'))
    with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as tmp:
        tree = Path(tmp).resolve()
        if tree.parent != HERE or not tree.name.startswith('run-'):
            raise ValueError(tree)
        stamp = src['assemble'](tree)
        harness = tree / 'Journey.cs'
        text = harness.read_text(encoding='utf-8-sig')
        text = replace(text, 'public static class Runner', 'public static partial class Runner')
        for anchor, arg in [('string[] enemies = battle.Enemies.', 'battle'),
                            ('var pilot = new TrialInputs(route.template);', 'null')]:
            text = replace(text, anchor, 'Capture(data, route, node, path, P, ' + arg + ');\n                ' + anchor)
        # Only replace the outer test matrix. Campaign still enters and clears all 16 rooms + trial.
        start = text.index('            var runs = new List<object>();')
        text = text[:start] + '            Compare(data);\n        }\n    }\n}\n'
        harness.write_text(text, encoding='utf-8')
        for path in sorted(HERE.glob('*.cs')):
            (tree / path.name).write_bytes(path.read_bytes())
        runner = tree / 'Run.ps1'
        ps = replace(runner.read_text(encoding='utf-8-sig'), "$run.Parent.Name -ne 'journey'", "$run.Parent.Name -ne 'build-matchups'")
        ps = replace(ps, '    Get-Item -LiteralPath "$PSScriptRoot/BattlePilot.cs", "$PSScriptRoot/Journey.cs", "$PSScriptRoot/Trace.cs"',
                     "    Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.cs' -File")
        runner.write_text(ps, encoding='utf-8')
        drivers = {p.name: sha256(p.read_bytes()).hexdigest() for p in [runner, *sorted(tree.glob('*.cs'))]}
        env = dict(os.environ, TMP=tmp, TEMP=tmp, TMPDIR=tmp)
        subprocess.run(['pwsh', '-NoProfile', '-File', 'Run.ps1'], cwd=tree, env=env, check=True)
        result = src['read'](tree / 'matchups.json')
    result.update(journeyInputsSha256=stamp, drivers=drivers)
    return result


def inspect(data):
    builds = ('chase', 'guard', 'flow')
    entries = {e['Id']: e for e in data['entries']}
    tests = {(t['Id'], t['mode'], t['style']): t for t in data['tests']}
    if len(entries) != 78 or len(tests) != len(data['tests']):
        raise ValueError('Missing entry or duplicate test')
    for path in ('AAA', 'BBB'):
        for build in builds:
            key = path + '/ENDGAME_TRIAL/' + build
            if entries[key]['level'] != 90 or len(entries[key]['gear']) != 12:
                raise ValueError('Missing equipped character ' + key)
        for style, winners in [('doubleA', ('chase',)), ('core5', ('guard',)), ('lateXX', ('flow',)),
                               ('singleA', builds), ('guardLong', builds), ('lateXXX', builds)]:
            batch = [tests[(path + '/ENDGAME_TRIAL/' + b, 'fixed', style)] for b in builds]
            if len({t['source'] for t in batch}) != 1 or tuple(b for b,t in zip(builds,batch) if t['result']=='Cleared') != winners:
                raise ValueError('Re-evaluate trial substitutions: ' + style)
    for chapter in ['C1-', 'C3-', 'C4-', 'ENDGAME']:
        for mode in ('adaptive', 'fixed'):
            rows = [t for t in tests.values() if chapter in t['Id'] and t['mode'] == mode]
            print(chapter, mode, dict(Counter(t['result'] for t in rows)))
            if chapter != 'ENDGAME' and mode == 'adaptive':
                print('  min MP:', min(t['minMp'] for t in rows))
                basic = [t for t in rows if t['style'] == 'skipS']
                if len(basic) != 24 or any(t['result'] != 'RoomCleared' or
                        any(k.startswith('cast:') and k not in ('cast:BasicAttack', 'cast:basic') for k in t['stats']) for t in basic):
                    raise ValueError('Re-evaluate X-only substitution ' + chapter)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-report', action='store_true')
    args = parser.parse_args()
    data = run()
    inspect(data)
    report = HERE / 'report.json'
    print('journey:', data['journeyInputsSha256'], 'entries:', len(data['entries']), 'probes:', len(data['tests']))
    if args.write_report:
        text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        report.write_text(text.replace('{"Id":', '\n{"Id":') + '\n', encoding='utf-8')
    elif json.loads(report.read_text(encoding='utf-8')) != data:
        raise SystemExit('DRIFT: verify upstream sources and results before refreshing the report')
    else:
        print('MATCH: all entries, commands and outcomes agree with report.json')
