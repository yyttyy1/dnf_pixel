"""Validate the exact J25 patch only inside a fresh private directory. No user save inputs."""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
TMP = HERE.parents[3] / 'tmp'
SOURCE = TMP / 'p4-j25/Project'
WORK = TMP / 'p4-prep-p30'
PIN = '5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'
MAIN = Path('Assets/Campaign/Runtime/Adventure/M4Game.cs')
G09 = P4 / 'next/G09'
J16 = P4 / 'next/J16/merge.py'
SEED = HERE.parent / 'P21/seed.v5.json'
FILES = ['run.py', 'M4Game.patch', 'Runtime/CampaignDataFolder.cs', 'Runtime/CampaignDataFolder.cs.meta',
         'Checks/Profiles.cs', 'Checks/Scenarios.cs']
INPUTS = {
    G09 / 'run.py': '5a190cc8a552ab08e3af345740e55e60522f8708beaf61cef54f7be20263b7f5',
    G09 / 'oracle.py': 'bdedcadcc72f32c11cfab9a2d1da923436929ce133c4d0e475357b954648fe0b',
    J16: 'b758192203907585173c565f1f691d21bc87867ed558f6e146ebbfe64c6206e6',
    SEED: '362e428428d1d539f43bf2c5c13b095d5a454a8e507f99582d9d32939758abe8',
    SOURCE.parent / 'candidate.sha256': PIN,
    SOURCE / MAIN: '268478bdd5dcdb3a5cdb5728c0fd8addc9ee877a876b9e96ca9a3fb7d1d48f69',
}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    require(len(sys.argv) == 1, 'No external paths accepted')
    inputs = {**INPUTS, **{HERE / f: sha(HERE / f) for f in FILES}}
    for path, expected in inputs.items():
        require(path.resolve(strict=True) == path and sha(path) == expected, path)
    sys.path.insert(0, str(G09))
    tools, compile_tools = module(G09 / 'run.py'), module(J16)
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK and SOURCE.resolve() == SOURCE, 'redirected tree')
    root = Path(tempfile.mkdtemp(dir=WORK, prefix='run-'))
    print(root, flush=True)
    before = tools.fingerprint(SOURCE, PIN, root)
    require(before == (SOURCE.parent / 'candidate.sha256').read_bytes(), 'J25 manifest')
    (root / 'before.sha256').write_bytes(before)

    def patch(*flags):
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TEMP=str(root), TMP=str(root))
        subprocess.run(['git', 'apply', '--no-index', '--whitespace=error', *flags, HERE / 'M4Game.patch'],
                       cwd=root, env=env, check=True)

    try:
        patch('--check')
        patch()
        for file in FILES[2:4]:
            shutil.copyfile(HERE / file, root / MAIN.parent / Path(file).name)
        for file in FILES[4:]:
            shutil.copyfile(HERE / file, root / Path(file).name)
        shutil.copyfile(SEED, root / SEED.name)
        compile_tools.RT = root / 'Assets/Campaign/Runtime'
        compile_tools.WORK = root
        compile_tools.compile_campaign()  # offline compiler and the project's existing Win64 reference list
        tools.compile_run(root, 'p30')
        patch('--reverse', '--check')
        patch('--reverse')
        require(sha(root / MAIN) == INPUTS[SOURCE / MAIN], 'M4Game.cs rollback')
    finally:
        after = tools.fingerprint(SOURCE, PIN)
        (root / 'after.sha256').write_bytes(after)
        require(before == after and all(sha(file) == value for file, value in inputs.items()), 'input drift')
    manifest = ''.join(f'{digest}  {file.relative_to(HERE.parents[3]).as_posix()}\n'
                       for file, digest in inputs.items())
    (root / 'inputs.sha256').write_bytes(manifest.encode('utf8'))
    print('PASS J25 hash before/after, reverse patch and inputs', sha(root / 'inputs.sha256'))


if __name__ == '__main__':
    main()
