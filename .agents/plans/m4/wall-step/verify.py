"""120 Hz mirror comparison. Never install candidates into the project."""
from pathlib import Path
import csv
import sys
import os
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TURNS = HERE.parent / 'enemy-turns'
SCENE = ROOT / '.agents/art/production-v1/scene-trial'


def verify_scene_replay(stock):
    def read(path, **options):
        with path.open(encoding='utf-8-sig', newline='') as source:
            return list(csv.DictReader(source, **options))

    observed = read(stock)
    records = read(SCENE / 'events.tsv', delimiter='\t')
    zones = {row['id']: row for row in read(SCENE / 'zones.tsv', delimiter='\t')}
    for side, direction, bounds in [('left', '-1', '(68, 457, 392, 543)'),
                                    ('right', '1', '(802, 457, 1126, 543)')]:
        if zones[f'33-{side}-rail']['bounds'] != bounds:
            raise RuntimeError(f'Scene trial {side} warning bounds changed')
        for event in ('EnemyAttack', 'WallStunned'):
            target = next(row for row in records if row['scene'] == f'p2-{side}' and row['event'] == event)
            actual = next(row for row in observed if row['case'] == 'scene' and row['dir'] == direction
                          and f'{event}:gate_wall_charge|' in row['events'])
            if (actual['tick'], actual['x']) != (target['tick'], target['x']):
                raise RuntimeError(f'Scene trial {side} {event} does not match stock replay')


def verify():
    with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as directory:
        stage = Path(directory).resolve()
        if stage.parent != HERE:
            raise RuntimeError('Need a private mirror')
        env = dict(os.environ, TMP=directory, TEMP=directory, TMPDIR=directory,
                   GIT_CEILING_DIRECTORIES=str(HERE), POWERSHELL_TELEMETRY_OPTOUT='1')

        def run(*cmd, data=None):
            subprocess.run(cmd, cwd=stage, env=env, input=data, check=True)

        def apply(patch):
            run('git', 'apply', '--whitespace=error', '-', data=patch.read_bytes().replace(b'\r\n', b'\n'))

        for folder in ('Combat', 'World', 'Progression', 'Input'):
            dest = stage / 'Assets/Scripts' / folder
            dest.mkdir(parents=True)
            for src in (ROOT / 'Assets/Scripts' / folder).glob('*.cs'):
                (dest / src.name).write_text(src.read_text(encoding='utf-8'), encoding='utf-8', newline='\n')
        for pattern in ('Assets/Data/CombatConfig.json', 'Tools/Tests/*.ps1', 'Tools/Tests/*.cs'):
            for src in ROOT.glob(pattern):
                dest = stage / src.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dest)
        for file in (HERE / 'WallStep.cs', HERE / 'replay.ps1', TURNS / 'EnemyTurnsTests.cs', TURNS / 'BellTurnsTests.cs'):
            shutil.copyfile(file, stage / file.name)
        ps = ('pwsh', '-NoProfile', '-File')
        actor = stage / 'Assets/Scripts/Combat/CombatActor.cs'
        brain = actor.with_name('EnemyBrain.cs')
        source = brain.read_bytes()
        actor_source = actor.read_bytes()
        for mode in ('stock', 'turns', 'fixed', 'joined'):
            if mode == 'fixed':
                if '--baseline' in sys.argv:
                    return
                brain.write_bytes(source)
                apply(HERE / 'wall-step.patch')
            if mode in ('turns', 'joined'):
                apply(TURNS / 'enemy-turns.patch')
            run(*ps, 'replay.ps1', '-Mode', mode)
            if mode == 'stock':
                verify_scene_replay(stage / 'stock.csv')
            for suite in ('enemy', 'bell'):
                if mode == 'fixed' and suite == 'enemy':
                    continue
                name = f'{mode}-{suite}.csv'
                if mode in ('fixed', 'joined'):
                    base = 'stock' if mode == 'fixed' else 'turns'
                    if (stage / name).read_bytes() != (stage / f'{base}-{suite}.csv').read_bytes():
                        raise RuntimeError(f'{name} diverged from {base}')
            shutil.copyfile(stage / f'{mode}.csv', HERE / f'{mode}.csv')
        joined = brain.read_bytes()
        brain.write_bytes(source)
        actor.write_bytes(actor_source)
        apply(TURNS / 'enemy-turns.patch')
        apply(HERE / 'wall-step.patch')
        if brain.read_bytes() != joined:
            raise RuntimeError('Merge order changed EnemyBrain.cs')
        run(*ps, 'Tools/Tests/Run-CombatTests.ps1')


if __name__ == '__main__':
    verify()
