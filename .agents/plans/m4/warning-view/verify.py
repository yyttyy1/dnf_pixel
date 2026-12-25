"""Build a disposable minimal Unity project. No real scenes, profile or settings loader."""
from pathlib import Path
import argparse
import difflib
import json
import shutil
import subprocess
import tempfile

here = Path(__file__).resolve().parent
root = here.parents[3]
args = argparse.ArgumentParser()
args.add_argument('--turns', action='store_true', help='also layer the isolated enemy-turns candidate')
args.add_argument('--unity', type=Path, default=Path('D:/Unity/2022.3.62f3/Editor/Unity.exe'))
options = args.parse_args()
src = root / 'Assets/Scripts'
view = 'Assets/Scripts/Adventure/CombatSliceView.cs'
before = (root / view).read_text(encoding='utf-8-sig')
after = (here / 'edit' / view).read_text(encoding='utf-8-sig')
patch = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), 'a/' + view, 'b/' + view))
if patch != (here / 'warning-view.patch').read_text(encoding='utf-8'):
    raise RuntimeError('View or patch drift')

report = here / ('turns' if options.turns else 'base')
report.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='probe-', dir=here) as folder:
    job = Path(folder)
    assets = job / 'Assets'
    for directory in [assets, job / 'ProjectSettings', job / 'Packages']:
        directory.mkdir()
    shutil.copy(root / 'ProjectSettings/ProjectVersion.txt', job / 'ProjectSettings')
    modules = ('animation', 'imageconversion', 'jsonserialize', 'physics', 'physics2d')
    (job / 'Packages/manifest.json').write_text(json.dumps({'dependencies': {
        'com.unity.modules.' + name: '1.0.0' for name in modules}}))
    for path in [*sorted((src / 'Combat').glob('*.cs')), src / 'World/WorldDefinition.cs',
                 src / 'Training/TrainingSprites.cs', src / 'Training/TrainingRoom.cs',
                 src / 'Characters/HeroIdle.cs', here / 'edit' / view, here / 'Probe.cs']:
        if options.turns and path.name == 'EnemyBrain.cs':
            path = here.parent / 'enemy-turns/edit/Assets/Scripts/Combat/EnemyBrain.cs'
        shutil.copy(path, assets)
    (assets / 'LegacyCombatSliceView.cs').write_text(before.replace('CombatSliceView', 'LegacyCombatSliceView'), encoding='utf-8')
    shutil.copy(root / 'Assets/Data/CombatConfig.json', job)
    log = job / 'unity.log'
    try:
        subprocess.run([options.unity, '-projectPath', job, '-batchmode', '-logFile', log,
                        '-executeMethod', 'Probe.Launch', '-output', report], cwd=job, timeout=250, check=True)
        print((report / 'result.txt').read_text())
    except Exception:
        messages = log.read_text(encoding='utf-8', errors='replace').splitlines()
        print('\n'.join(m for m in messages if any(k in m for k in ('Exception', 'error CS', 'Probe.', ' ; '))))
        raise
