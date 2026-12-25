"""Build a disposable level-cap + single-room tree and exercise the route candidate."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as tmp:
        tree = Path(tmp).resolve()
        if tree.parent != HERE:
            raise ValueError('Expected an isolated chapter-route run')
        runpy.run_path(str(HERE.parent / 'level-cap/verify.py'))['mirror'](tree)
        runpy.run_path(str(HERE.parent / 'c1-room/prepare.py'))['install'](tree)
        subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, check=True)
        subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'run.ps1'), str(tree)],
                       cwd=tree, check=True)
