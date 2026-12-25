"""Run each controller/HUD suite in a fresh PowerShell process against the staged runtime."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess
import sys
from run import HERE, WORK, PROJECT, checked, digest, local_env

SUITES = ('campaign', 'routes', 'parry', 'practice', 'rescue', 'journal', 'gear', 'craft', 'tabs')


def probe(name):
    log = checked(WORK / f'{name}.log')
    with log.open('wb') as stream:
        result = subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', '-Suite', name],
                                env=local_env(), stdout=stream, stderr=subprocess.STDOUT, timeout=150)
    print(name, result.returncode, log.read_text(encoding='utf-8', errors='replace')[-1150:], flush=True)
    return result.returncode


if __name__ == '__main__':
    suites = sys.argv[1:] or SUITES
    if not set(suites).issubset(SUITES):
        raise ValueError(suites)
    for path, sha in json.loads(checked(WORK / 'inputs.json').read_bytes())['files'].items():
        if path.startswith(('Assets/Scripts/', 'Assets/Data/')) and digest(checked(PROJECT / path).read_bytes()) != sha:
            raise ValueError(path)
    with ThreadPoolExecutor(max_workers=2) as pool:
        sys.exit(int(any(list(pool.map(probe, suites)))))
