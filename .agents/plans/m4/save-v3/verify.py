"""Rehearse the storage migration entirely inside a fresh private copy."""
import csv
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = HERE.parents[3]
PROG = 'Assets/Scripts/Progression/'
sys.dont_write_bytecode = True


def mirror(tree):
    prefix = tree.relative_to(ROOT).as_posix()
    skills = runpy.run_path(str(M4 / 'skill-unlock/verify.py'))
    skills['prepare'](tree)  # level-cap and draft skills, the source tables remain untouched
    skills['apply_unlocks'](tree)
    shutil.copytree(ROOT / 'Assets/Scripts/Adventure', tree / 'Assets/Scripts/Adventure',
                    ignore=shutil.ignore_patterns('*.meta'))

    def apply(path, *args, data=None):
        subprocess.run(['git', 'apply', '--whitespace=error', '--directory=' + prefix, *args,
                        str(path) if data is None else '-'], input=data, cwd=ROOT, check=True)

    apply(M4 / 'slot-adapter/slot-adapter.patch')
    # Only the storage part is needed; the rest changes settlement gameplay.
    apply(M4 / 'settlement/settlement.patch', '--include=' + prefix + '/' + PROG + 'ProfileStorage.cs')
    if 'AcquireWriter()' not in (tree / PROG / 'ProfileStorage.cs').read_text(encoding='utf-8'):
        raise RuntimeError('Missing settlement storage integration')
    apply(HERE / 'save-v3.patch')
    apply(HERE / 'save-v3-tests.patch')
    apply(M4 / 'capacity/candidate.diff')
    apply(HERE / 'capacity-bridge.patch')
    loadout = M4 / 'skill-loadout/skill-loadout.patch'
    # Both groups append a check to ValidateProgress. Keep both, in this order.
    data = loadout.read_text(encoding='utf-8')
    anchor = '+            if (profile.skillLoadout != SkillLoadout.Empty)'
    if data.count(anchor) != 1:
        raise ValueError('Review skill-loadout/slot-adapter merge')
    data = data.replace(anchor, '             foreach (var preset in profile.presets) ValidatePreset(profile, preset);\n' + anchor)
    apply(loadout, '--recount', data=data.encode('utf-8'))
    for src in ('skill-loadout/SkillLoadout.cs', 'integration/LegacyBridge.cs', 'claim/ChapterClaims.cs'):
        shutil.copyfile(M4 / src, tree / PROG / Path(src).name)
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, check=True)
    output = tree / 'Assets/Data/CombatConfig.json'
    config = json.loads(output.read_text(encoding='utf-8'))
    with (M4 / 'equipment/Slot.csv').open(encoding='utf-8-sig', newline='') as src:
        slots = [{k[:1].lower() + k[1:]: int(v) if k == 'Level' else v for k, v in row.items()}
                 for row in csv.DictReader(src)]
    config['equipmentSlots'] = slots
    for row in slots:
        unlocks = config['progression'][row['level'] - 1]['unlocks']
        if row['unlock'] and row['unlock'] not in unlocks:
            unlocks.append(row['unlock'])
        # A unique equipment definition per slot for the full v3 round trip only.
        config['items'].append(dict(id='fixture_' + row['slot'], kind='equipment', slot=row['slot'],
                                    requiredLevel=row['level'], baseStats=[], effectIds=[]))
    output.write_text(json.dumps(config), encoding='utf-8')


def history(tree):
    for version, commit in ((1, 'b716d4a'), (2, '855361f')):
        # Compile unmodified historical writers in separate namespaces, independent of the proposed codec.
        for name in ('ProfileModels', 'ProfileCodec', 'SaveJson'):
            source = subprocess.check_output(['git', 'show', commit + ':' + PROG + name + '.cs'], cwd=ROOT)
            (tree / f'Version{version}{name}.cs').write_bytes(
                source.replace(b'namespace DnfPixel.Progression', b'namespace HistoricalV%d' % version))


def run(tree):
    mirror(tree)
    history(tree)
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE / 'Run-Tests.ps1'), '-Tree', str(tree)],
                   cwd=tree, env=env, check=True)


if __name__ == '__main__':
    sandbox = Path(tempfile.mkdtemp(prefix='run-', dir=HERE)).resolve()
    if sandbox.parent != HERE or not sandbox.name.startswith('run-'):
        raise ValueError(sandbox)
    try:
        run(sandbox)
    finally:
        if '--keep' in sys.argv:
            print('Isolated tree:', sandbox)
        elif sandbox.resolve() == sandbox and sandbox.parent == HERE and sandbox.name.startswith('run-'):
            shutil.rmtree(sandbox)
