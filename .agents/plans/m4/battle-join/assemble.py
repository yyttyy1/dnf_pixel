"""Assemble genuine chapter combat on a private profile-join or skill-combined mirror."""
import argparse
import os
from pathlib import Path
import runpy
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
M4 = HERE.parent
SCRIPTS = Path('Assets/Scripts')
COMBAT = SCRIPTS / 'Combat'
WORLD = SCRIPTS / 'World'
CHAPTERS = ('combat-c2', 'combat-c3', 'combat-c4')


def env(tree):
    return dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree),
                GIT_CEILING_DIRECTORIES=str(tree.parent))


def apply(tree, patch, *options):
    subprocess.run(['git', 'apply', '--whitespace=error', *options, '-'], cwd=tree, env=env(tree),
                   input=patch.read_bytes().replace(b'\r\n', b'\n'), check=True)


def read(path):
    return path.read_text(encoding='utf-8-sig')


def save(path, text):
    path.write_text(text, encoding='utf-8', newline='\n')


def base(tree):
    # Call only on fresh disposable copies. Never write through a junction or a linked file.
    if tree.parent.parent != M4 or not tree.name.startswith('run-') or not tree.is_dir():
        raise ValueError('Expected a private M4/<task>/run-* mirror')
    for folder in ['Assets', 'Config', 'Tools', 'Planning', 'prototype']:
        root = tree / folder
        for item in [root, *root.rglob('*')]:
            if item.resolve() != item or (item.is_file() and item.stat().st_nlink != 1):
                raise ValueError(f'Expected private file: {item}')
    if 'GetSkillAvailability(' not in read(tree / COMBAT / 'BattleSimulation.cs'):
        raise ValueError('Apply the skill-runtime and skill-combined source patches first')
    retry = read(tree / SCRIPTS / 'Progression/AdventureSession.cs').split('public bool RetryRoom()', 1)[1].split('\n        }', 1)[0]
    if not retry.count('Battle.RetryRoom();') or retry.count('combatEvents.Clear();') != retry.count('Battle.RetryRoom();'):
        raise ValueError('Expected exactly one event clear per AdventureSession retry path')
    for file in [tree / COMBAT / 'BattleSimulation.cs', tree / COMBAT / 'SkillTimeline.cs', tree / COMBAT / 'EnemyBrain.cs']:
        save(file, read(file))
    apply(tree, M4 / 'enemy-turns/enemy-turns.patch')
    apply(tree, M4 / 'combat-input/combat-input.patch')
    runpy.run_path(str(M4 / 'c1-room/prepare.py'))['install'](tree)
    for plan, runtime in [('EncounterC1', 'ChapterEncounter'), ('RouteC1', 'ChapterRouteStep')]:
        if read(tree / f'Planning/{plan}.csv') != read(tree / f'Config/{runtime}.csv'):
            raise ValueError(f'C1 planning drift: {plan}')
    for name in ['ChapterGraph.cs', 'ChapterRoute.cs']:
        save(tree / WORLD / name, read(M4 / 'chapter-route' / name))
    apply(tree, M4 / 'combat-input/chapter-route.patch')
    for package, name in zip(CHAPTERS, ['MineEncounter.cs', 'RiftBattle.cs', 'CourtEncounter.cs']):
        save(tree / COMBAT / name, read(M4 / package / name))
    for name in ['Enemy', 'EnemyAttack', 'ChapterRoom']:
        out = tree / 'Config' / ('RegionalRoom.csv' if name == 'ChapterRoom' else name + '.csv')
        lines = [] if name == 'ChapterRoom' else read(out).splitlines()
        for package in CHAPTERS:
            delta = read(M4 / package / (name + '.delta.csv')).splitlines()
            if lines and lines[0] != delta[0]:
                raise ValueError(f'Unexpected {package}/{name} schema')
            lines.extend(delta[1:] if lines else delta)
        save(out, '\n'.join(lines) + '\n')
    save(tree / 'Config/RiftRule.csv', read(M4 / 'combat-c3/RiftRule.csv'))
    save(tree / 'Tools/regional.mjs', read(HERE / 'regional.mjs'))
    save(tree / 'Tools/campaign.mjs', read(tree / 'Tools/campaign.mjs'))
    save(tree / WORLD / 'ChapterBattle.cs', read(HERE / 'ChapterBattle.cs'))


def install(tree):
    tree = Path(tree).resolve(strict=True)
    base(tree)
    apply(tree, HERE / 'battle.patch')
    if (tree / SCRIPTS / 'Progression/ChapterRoomAdapter.cs').exists():
        runpy.run_path(str(M4 / 'profile-join/assemble.py'))['lock_route'](tree)
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, env=env(tree), check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    install(parser.parse_args().tree)
