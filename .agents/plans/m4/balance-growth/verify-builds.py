"""Replay the real fixed-seed three builds in a private tree. No item overrides."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
JOURNEY = HERE.parent / 'journey'


def main():
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as tmp:
        tree = Path(tmp).resolve()
        if tree.parent != HERE:
            raise ValueError('Expected a private tree')
        stamp = runpy.run_path(str(JOURNEY / 'verify.py'))['assemble'](tree)
        launcher = tree / 'Run.ps1'
        body = launcher.read_text(encoding='utf-8-sig')
        old = "-ne 'journey'"
        if body.count(old) != 1:
            raise ValueError('Review journey launch guard')
        body = body.replace(old, "-ne 'balance-growth'").replace('Expected journey/', 'Expected balance-growth/')
        launcher.write_text(body, encoding='utf-8', newline='\n')
        env = dict(os.environ, TMP=tmp, TEMP=tmp, TMPDIR=tmp)
        subprocess.run(['pwsh', '-NoProfile', '-File', 'Run.ps1'], cwd=tree, env=env, check=True)
        result = json.loads((tree / 'result.json').read_text(encoding='utf-8-sig'))
        result['inputsSha256'] = stamp
        if not result['ok'] or result != json.loads((JOURNEY / 'report.json').read_text(encoding='utf-8-sig')):
            raise ValueError('Journey drift: inspect source, data and replay evidence')
        print('PASS growth: isolated C# replay equals journey report', stamp)


if __name__ == '__main__':
    main()
