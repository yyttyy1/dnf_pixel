"""Build and play the isolated four-chapter campaign in the current terminal."""
import argparse
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def assemble(tree):
    if tree.parent != HERE or not tree.name.startswith('run-'):
        raise ValueError(tree)
    for package in ('profile-join', 'battle-join', 'trial-gate'):
        runpy.run_path(str(HERE.parent / package / 'assemble.py'))['install'](tree)


def start(tree, slot, **io):
    args = ['pwsh', '-NoLogo', '-NoProfile', '-File', HERE / 'Run.ps1', '-Tree', tree, '-Slot', slot]
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
    return subprocess.run(args, cwd=tree, env=env, check=True, **io)


if __name__ == '__main__':
    options = argparse.ArgumentParser(description='暮铃镇 · 分章手操（仅本包存档）')
    options.add_argument('--slot', choices=['1', '2', '3'], default='1', help='选择独立档位，首次进入自动建档')
    with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as tmp:
        selected = options.parse_args().slot
        folder = Path(tmp).resolve()
        assemble(folder)
        start(folder, selected)
