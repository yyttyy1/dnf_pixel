"""Run the real replay and queue probes in two isolated PowerShell processes."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[4] / 'Assets/Scripts/Progression/AdventureSession.cs'


def patched():
    source = SOURCE.read_text(encoding='utf-8-sig')
    hunk = (HERE / 'retry-events.patch').read_text(encoding='utf-8').splitlines(keepends=True)[4:]
    old = ''.join(line[1:] for line in hunk if line.startswith(' '))
    new = ''.join(line[1:] for line in hunk)
    if len(hunk) != 7 or source.count(old) != 1 or source.index(old) < source.index('public bool RetryRoom()'):
        raise ValueError('Cannot locate unique legacy retry hunk')
    return source.replace(old, new)


def run(directory, *args):
    env = dict(os.environ, TEMP=directory, TMP=directory, TMPDIR=directory)
    output = subprocess.check_output(['pwsh', '-NoProfile', '-File', str(HERE / 'Run-Cases.ps1'), *args],
                                     cwd=directory, env=env)
    result = json.loads(output)
    print(result)
    return result


with tempfile.TemporaryDirectory(dir=HERE, prefix='retry-') as temp:
    (Path(temp) / SOURCE.name).write_text(patched(), encoding='utf-8')
    before = run(temp)
    after = run(temp, '-Candidate')
    if (before['traceSha256'] != after['traceSha256'] or before['successStale'] != 2 or
            after['successStale'] != 0 or before['completedRetained'] != after['completedRetained']):
        raise SystemExit('Unexpected change in trace or queue')
    print('PASS replay: success clears stale events; rejected retries preserve inactive and victory queues')
