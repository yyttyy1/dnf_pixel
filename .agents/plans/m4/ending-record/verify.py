"""Check trial ending persistence in a private M4 tree; --journey runs the normal campaign instead."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

from assemble import HERE, M4, install, private_file, replace


def isolated(tree):
    for package in ('profile-join', 'battle-join', 'trial-gate'):
        module = runpy.run_path(str(M4 / package / 'assemble.py'))
        module['install'](tree)
    module['install_tests'](tree)
    install(tree)
    return [HERE / 'Run.ps1', '-Tree', tree]


def journey(tree):
    runpy.run_path(str(M4 / 'journey/verify.py'))['assemble'](tree)
    install(tree)
    script = private_file(tree, 'Run.ps1')
    runner = replace(script.read_text(encoding='utf-8-sig'), "$run.Parent.Name -ne 'journey'",
                     "$run.Parent.FullName -ne '" + str(HERE).replace("'", "''") + "'")
    script.write_bytes(runner.replace('Expected journey/run-*', 'Expected ending-record/run-*').encode('utf-8'))
    source = private_file(tree, 'Journey.cs')
    anchor = '                Check(gate.ReturnToTown() && region.Phase == ChapterPhase.Town, "Return to town failed");'
    text = replace(source.read_text(encoding='utf-8-sig'), anchor, '''                Check(gate.Ending == TrialDecision.PendingReview, "Unexpected review state");
                Check(gate.TryRecordEnding(gate.PendingEndingId, out string reason), reason);
''' + anchor)
    text = replace(text, '                cleared = true;', '''                Check(P.world.worldFlags.Contains(TrialGate.CompletionFlag), "Ending not saved");
                cleared = true;''')
    text = replace(text, 'trial victory signal only', 'trial victory with review-only ending record')
    source.write_bytes(text.encode('utf-8'))
    return [script]


def check_journey(tree):
    def read(name):
        return json.loads(private_file(tree, name).read_text(encoding='utf-8-sig'))

    result = read('result.json')
    if not result['ok'] or result['verified'] != 3:
        raise RuntimeError([(r['template'], r['node'], r['failure']) for r in result['runs']])
    for run in result['runs']:
        template = run['template']
        if not run['identicalRepeat'] or not run['cleared']:
            raise RuntimeError('Incomplete run: ' + template)
        for suffix in ('record', 'replay'):
            path = f'{template}-{suffix}.json'
            before = read(path + '.bak')
            after = read(path)
            expected = json.loads(before['payload'])
            flags = expected['world']['worldFlags']
            if before['version'] != 3 or after['version'] != 3 or 'ending:ENDGAME_TRIAL' in flags:
                raise RuntimeError('Unexpected starting save: ' + path)
            flags.append('ending:ENDGAME_TRIAL')
            if json.loads(after['payload']) != expected:
                raise RuntimeError('Unexpected ending side effects: ' + path)
        print('PASS journey', template, run['branches'], run['ticks'], 'ticks, record + replay + v3 reload')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--journey', action='store_true', help='Use the three normal journey replays')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as name:
        tree = Path(name).resolve()
        if tree.parent != HERE or not tree.name.startswith('run-'):
            raise ValueError(tree)
        runner = journey(tree) if args.journey else isolated(tree)
        env = dict(os.environ, TEMP=name, TMP=name, TMPDIR=name)
        subprocess.run(['pwsh', '-NoProfile', '-File', *runner], check=True, cwd=tree, env=env)
        if args.journey:
            check_journey(tree)


if __name__ == '__main__':
    main()
