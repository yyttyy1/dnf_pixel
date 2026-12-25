"""Reproduce the old bug, apply the candidate only to a private copy, run unchanged suites."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BRAIN = Path('Assets/Scripts/Combat/EnemyBrain.cs')


def main():
    with tempfile.TemporaryDirectory(dir=HERE, prefix='check-') as directory:
        stage = Path(directory).resolve()
        assert stage.parent == HERE
        env = dict(os.environ, TMP=directory, TEMP=directory, TMPDIR=directory,
                   GIT_CEILING_DIRECTORIES=str(HERE))

        def run(*args):
            subprocess.run(args, check=True, cwd=stage, env=env)

        for folder in ['Combat', 'World', 'Progression', 'Input']:
            source = ROOT / 'Assets/Scripts' / folder
            dest = stage / 'Assets/Scripts' / folder
            dest.mkdir(parents=True)
            for file in source.glob('*.cs'):
                shutil.copyfile(file, dest / file.name)
        for name in ['Assets/Data/CombatConfig.json', 'Tools/Tests/*.ps1', 'Tools/Tests/*.cs']:
            for file in ROOT.glob(name):
                dest = stage / file.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, dest)

        powershell = ['pwsh', '-NoProfile', '-File']
        replay = powershell + [HERE / 'Replay.ps1', '-Project', stage, '-Mode']
        run(*replay, 'before')
        run('git', 'apply', '--whitespace=error', HERE / 'enemy-turns.patch')
        if (stage / BRAIN).read_text('utf-8') != (HERE / 'edit' / BRAIN).read_text('utf-8'):
            raise ValueError('Patch output differs from reviewed EnemyBrain.cs')
        run(*replay, 'after')
        for suite in ['Combat', 'Progression', 'M3']:
            run(*powershell, stage / f'Tools/Tests/Run-{suite}Tests.ps1')


if __name__ == '__main__':
    main()
