"""J16: one isolated, input-driven campaign, with no UI or live player files."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[4] / 'tmp'
WORK = TEMP / 'p4-j16-checks'
J16 = TEMP / 'p4-j16/Project'
REPLAY = TEMP / 'p4-j07-replay/run-ufdbcmuh'
REPLAY_PIN = 'b070aa14948140c107b02ae4049f0a58df651c1594fa17e9bed325eba9d233d0'


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def manifest(files):
    return ''.join(f'{files[name]}  {name}\n' for name in sorted(files)).encode()


def fingerprint(project, copy_to=None):
    require(project.resolve(strict=True) == project, f'Redirected project: {project}')
    hashes = {}
    for name in ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools'):
        tree = project/name
        require(tree.is_dir() and tree.resolve() == tree, tree)
        for src in tree.rglob('*'):
            require(not src.is_symlink() and not src.is_junction(), src)
            if src.is_file():
                raw = src.read_bytes()
                key = src.relative_to(project).as_posix()
                hashes[key] = digest(raw)
                if copy_to:
                    dest = copy_to/key
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(raw)
    return manifest(hashes)


def fixtures(case):
    # Reuse the exact pilots and single chase route from the verified J07 private replay.
    data = (REPLAY/'inputs.sha256').read_bytes()
    require(digest(data) == REPLAY_PIN, 'Changed J07 replay input list')
    files = {line[66:]: line[:64] for line in data.decode().splitlines()}

    def load(name):
        key = '.agents/plans/m4/' + name
        raw = (REPLAY/key).read_bytes()
        require(digest(raw) == files[key], key)
        return raw.decode('utf-8-sig')

    trial = load('solo-trial/TrialChecks.cs')
    actions = trial[trial.index('        static CombatCommand X()'):trial.index('        static string Replay(')]
    inputs = load('trial-gate/TrialInputs.cs.in')
    require(inputs.count('// INPUTS') == 1, 'Trial input anchor')
    (case/'TrialInputs.cs').write_bytes(inputs.replace('// INPUTS', actions).encode())
    (case/'BattlePilot.cs').write_bytes(load('battle-join/BattlePilot.cs').encode())
    (case/'route.json').write_bytes(load('journey/report.json').encode())
    for name in ('Check.cs', 'run.py', 'rules.ps1'):
        shutil.copyfile(HERE/name, case/name)


def run(args):
    source = J16
    pin = args.sha256.lower()
    require(WORK.resolve() == WORK, 'Redirected output')
    WORK.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(f'J16: {case}', flush=True)
    env = dict(os.environ, TEMP=str(case), TMP=str(case))
    project = case/'Project'
    before = fingerprint(source, project)
    (case/'source.sha256').write_bytes(before)
    print(f'{len(before.splitlines())} files, SHA-256 {digest(before)}', flush=True)
    require(digest(before) == pin, 'Five-directory input differs from the requested version')
    mirrored = fingerprint(project)
    require(before == mirrored, 'Mirror mismatch')
    (case/'mirror.sha256').write_bytes(mirrored)
    fixtures(case)
    inputs = manifest({p.name: digest(p.read_bytes()) for p in case.iterdir() if p.is_file()})
    (case/'inputs.sha256').write_bytes(inputs)
    print('Harness SHA-256 ' + digest(inputs), flush=True)
    cmd = ['pwsh', '-NoProfile', '-NonInteractive', '-File', case/'rules.ps1']
    with (case/'rules.log').open('xb') as log:
        result = subprocess.run(cmd, env=env, cwd=case, stdout=log, stderr=subprocess.STDOUT)
    text = (case/'rules.log').read_text(encoding='utf-8-sig', errors='replace')
    print(text, end='', flush=True)
    require(mirrored == fingerprint(project), 'Rules modified project copy')
    require(before == fingerprint(source), 'Source changed during run; discard evidence')
    result.check_returncode()
    require(text.count('STEP ') == 36 and text.count('TRIAL ') == 2 and 'COMPLETE fresh-to-reload' in text,
            'Incomplete run')
    message = f'J16 {pin} | identical original before/after | mirror {digest(mirrored)} | harness {digest(inputs)}\n'
    (case/'pass.txt').write_bytes(message.encode())
    print(message, end='')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sha256', required=True, help='J16 five-directory digest supplied by the integrator')
    run(parser.parse_args())
