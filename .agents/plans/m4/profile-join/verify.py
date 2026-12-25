"""Exercise cross-package boundaries in a unique, private tree; no Unity or player files."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from assemble import DATA, HERE, M4, PROG, install


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify(tree):
    install(tree)
    env = dict(os.environ, TEMP=str(tree), TMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, env=env, check=True, capture_output=True)
    data = Path('Assets/Data/CombatConfig.json')
    if digest(tree / data) != digest(DATA / data):
        raise RuntimeError('Data bridge export drift')
    runpy.run_path(str(M4 / 'battle-join/assemble.py'))['install'](tree)
    runpy.run_path(str(M4 / 'save-v3/verify.py'))['history'](tree)
    sources = sorted((tree / PROG).glob('*.cs'))
    combined = '\n'.join(src.read_text(encoding='utf8') for src in sources)
    for marker in ('class ProfileStorage ', 'class SaveEnvelope', 'const int CurrentVersion = 3;',
                   'void ValidateProgress(GameProfile profile)', 'class SkillLoadout', 'class RegionalClaims'):
        if combined.count(marker) != 1:
            raise RuntimeError('Non-unique rule source: ' + marker)
    process = subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run.ps1'), str(tree)],
                             cwd=tree, env=env, stdout=subprocess.PIPE, encoding='utf8')
    print(process.stdout, end='')
    process.check_returncode()
    paths = [tree / data, *sources, *(tree / 'Assets/Scripts/World').glob('*.cs'),
             *(tree / 'Assets/Scripts/Combat').glob('*.cs'), *(tree / 'Assets/Scripts/Input').glob('*.cs'),
             *tree.glob('Version*.cs'), *(tree / 'Planning').glob('*.csv')]
    result = {'bridge': digest(DATA / data), 'checks': process.stdout.splitlines(),
              'files': {p.relative_to(tree).as_posix(): digest(p) for p in sorted(paths)}}
    return json.dumps(result, indent=2, ensure_ascii=False) + '\n'


if __name__ == '__main__':
    with TemporaryDirectory(dir=HERE, prefix='run-') as temp:
        report = verify(Path(temp).resolve())
    if '--write' in sys.argv:
        (HERE / 'evidence.json').write_text(report, encoding='utf8', newline='\n')
    elif report != (HERE / 'evidence.json').read_text(encoding='utf8'):
        raise RuntimeError('Integrated inputs or evidence changed; inspect before updating --write')
