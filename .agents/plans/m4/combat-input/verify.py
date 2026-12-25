"""Replay stock, fixed and stacked C1 + M4 battle builds in disposable local trees."""
import argparse
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = HERE.parents[3]
SCRIPTS = Path('Assets/Scripts')
RUNTIME = Path('Assets/Data/CombatConfig.json')


def run(tree, mode):
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree),
               GIT_CEILING_DIRECTORIES=str(HERE))

    def command(*args, stdin=None):
        proc = subprocess.run(args, cwd=tree, env=env, input=stdin, stdout=subprocess.PIPE)
        output = proc.stdout.decode('utf-8-sig').replace('\r\n', '\n')
        print(output, end='', flush=True)
        proc.check_returncode()
        return output

    def copy(src, dest=None):
        target = tree / (dest or src.relative_to(ROOT))
        target.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        target.write_bytes(data.replace(b'\r\n', b'\n') if src.suffix == '.cs' else data)

    def patch(path):
        command('git', 'apply', '--whitespace=error', '--include=Assets/Scripts/**', '-',
                stdin=path.read_bytes().replace(b'\r\n', b'\n'))

    for part in ('Combat', 'Progression', 'World'):
        for src in (ROOT / SCRIPTS / part).glob('*.cs'):
            copy(src)
    for name in ('InputActionCatalog', 'ActionInputBuffer', 'InputKey', 'InputProfile',
                 'KeyBindingCapturePolicy', 'InputSettingsCodec', 'InputSettingsStore'):
        copy(ROOT / SCRIPTS / 'Input' / (name + '.cs'))
    for name in ('CombatCoreTests.cs', 'InputMappingTests.cs'):
        copy(ROOT / 'Tools/Tests' / name, name)
    copy(HERE / 'InputReplay.cs', 'InputReplay.cs')
    if mode == 'stack':
        bridge = M4 / 'data-bridge/candidate'
        for pattern in ('Config/*.csv', 'Planning/*.csv', 'Tools/*.mjs'):
            for src in bridge.glob(pattern):
                copy(src, src.relative_to(bridge))
        copy(M4 / 'skill-loadout/SkillLoadout.cs', SCRIPTS / 'Progression/SkillLoadout.cs')
        for part in ('level-cap', 'skill-unlock', 'skill-loadout', 'skill-runtime'):
            patch(M4 / part / (part + '.patch'))
        patch(M4 / 'skill-combined/entry.patch')
        patch(HERE / 'combat-input.patch')
        runpy.run_path(str(M4 / 'c1-room/prepare.py'))['install'](tree)
        patch(M4 / 'chapter-route/chapter-route.patch')
        patch(HERE / 'chapter-route.patch')
        copy(M4 / 'skill-combined/CombinedTests.cs', 'CombinedTests.cs')
        copy(M4 / 'chapter-route/ChapterRouteTests.cs', 'ChapterRouteTests.cs')
        command('node', 'Tools/export-config.mjs')
    else:
        copy(ROOT / RUNTIME)
        if mode == 'fixed':
            patch(HERE / 'combat-input.base.patch')
    return command('pwsh', '-NoProfile', '-File', str(HERE / 'run.ps1'), mode)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='Save the tested behavior after all runs pass')
    args = parser.parse_args()
    result = []
    for mode in ('original', 'fixed', 'stack'):
        print(f'[{mode}]', flush=True)
        with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as temp:
            tree = Path(temp).resolve()
            if tree.parent != HERE or not tree.name.startswith('run-'):
                raise ValueError(tree)
            result.append(f'[{mode}]\n' + run(tree, mode))
    if args.record:
        (HERE / 'report.txt').write_bytes('\n'.join(result).encode())
