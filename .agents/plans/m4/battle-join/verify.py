"""Rebuild from candidate sources; test without modifying the profile-join package."""
from pathlib import Path
import json
import runpy
import subprocess
import tempfile

from assemble import HERE, M4, SCRIPTS, apply, env, install, read, save


def foundation(tree):
    skills = runpy.run_path(str(M4 / 'skill-combined/verify.py'))
    for path, data in skills['inputs']().items():
        if path.is_relative_to(skills['DATA']):
            dest = tree / path.relative_to(skills['DATA'])
        elif path.is_relative_to(skills['ROOT'] / 'Assets'):
            dest = tree / path.relative_to(skills['ROOT'])
        elif path == skills['LOADOUT']:
            dest = tree / SCRIPTS / 'Progression/SkillLoadout.cs'
        else:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data.replace(b'\r\n', b'\n') if path.suffix == '.cs' else data)
    for patch in skills['PATCHES']:
        apply(tree, patch, '--include=Assets/Scripts/**')


def fixtures(tree):
    # Only adapt call sites to the unified admission contract. Keep all upstream assertions.
    mine = read(M4 / 'combat-c2/MineTests.cs').replace('b.StartMineEncounter("C2-0" + n, branch);',
        'b.StartEncounter("C2-0" + n, n == 4 ? "C2-A" : branch);')
    court = read(M4 / 'combat-c4/CourtTests.cs').replace('b.StartEncounter(room, branch);',
        'b.StartEncounter(room, room == "C4-04" ? "C4-A" : branch);').replace(
        'b.StartEncounter("C4-04");', 'b.StartEncounter("C4-04", "C4-B");')
    save(tree / 'MineTests.cs', mine)
    save(tree / 'CourtTests.cs', court)
    xp = runpy.run_path(str(M4 / 'combat-c3/check.py'))['skyfall_gate']()
    save(tree / 'entry.json', json.dumps(xp))


def validate(tree):
    outputs = [tree / p for p in ('Assets/Data/CombatConfig.json', 'prototype/data/config.json', 'prototype/data/config.js')]
    before = [p.read_bytes() for p in outputs]
    unity, game = map(json.loads, before[:2])
    for key in ('chapterRooms', 'riftRules', 'progression'):
        if unity[key] != game[key]:
            raise ValueError('inconsistent outputs: ' + key)
    for name, original, wrong in [
        ('RegionalRoom', 'rail-1|ore-1|rail-2', 'rail-1|ore-1|rail-1'),
        ('RegionalRoom', '675|585', '1175|585'),
        ('RiftRule', 'rift_reflux,300', 'mine_cart,300'),
        ('Enemy', 'court_keeper,守晷人,boss,4700', 'court_keeper,守晷人,boss,4701'),
    ]:
        path = tree / f'Config/{name}.csv'
        data = read(path)
        if data.count(original) != 1:
            raise ValueError('stale negative fixture ' + original)
        try:
            save(path, data.replace(original, wrong))
            result = subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, env=env(tree), capture_output=True)
            if result.returncode == 0 or [p.read_bytes() for p in outputs] != before:
                raise ValueError('invalid data accepted or outputs changed: ' + wrong)
        finally:
            save(path, data)
    print('PASS 4 invalid edits refused; all 3 exports unchanged', flush=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as temp:
        mirror = Path(temp).resolve()
        foundation(mirror)
        install(mirror)
        validate(mirror)
        fixtures(mirror)
        subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'run.ps1', mirror],
                       cwd=mirror, env=env(mirror), check=True)
        if read(mirror / 'runs.csv') != read(HERE / 'runs.csv'):
            raise ValueError('Fixed inputs or results drifted; review the battle logs')
        print('PASS 24 locked inputs, 24 defeat/retries, 18 regional route dispatches')
