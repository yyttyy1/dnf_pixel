"""Run the profile-to-trial tests on a disposable, self-contained M4 tree."""
import os
from pathlib import Path
import runpy
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as name:
        tree = Path(name).resolve()
        if tree.parent != HERE or not tree.name.startswith('run-'):
            raise ValueError(tree)
        for package in ('profile-join', 'battle-join', 'trial-gate'):
            builder = runpy.run_path(str(HERE.parent / package / 'assemble.py'))
            builder['install'](tree)
        builder['install_tests'](tree)
        env = dict(os.environ, TMP=name, TEMP=name, TMPDIR=name)
        subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'run.ps1', '-Tree', tree],
                       cwd=tree, env=env, check=True)


if __name__ == '__main__':
    main()
