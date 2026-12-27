"""Run the J05 replay against the locked source.zip only."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3] / 'tmp/p4-baseline-1226'
WORK = HERE / '.work'
LOCK = '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8'
ROOT = 'Assets/Campaign/Runtime/'
P4 = '.agents/plans/p4/'
CONFIG = 'Assets/Data/Campaign.json'
PILOT = '.agents/plans/m4/battle-join/BattlePilot.cs'
ROUTE = '.agents/plans/m4/play-rescue/RescueProbe.cs'
CHARACTER = 'Assets/Scripts/Characters/HeroIdle.cs'
ADV = ('Campaign CampaignTables CampaignControls CampaignTown WorldDriver TownMotion '
       'TownWalkV02 CampaignSignals CampaignPreferences SettingsSession CampaignMixer SoundBank').split()


def extract(dest):
    manifest = (BASE / 'sources.sha256').read_bytes()
    if sha256(manifest).hexdigest() != LOCK:
        raise ValueError('J05 baseline changed')
    with ZipFile(BASE / 'source.zip') as archive:
        for line in manifest.decode().splitlines():
            digest, name = line.split('  ', 1)
            parts = (ROOT, P4+'hero/Runtime/', P4+'mobility/Replace/', P4+'mobility/Runtime/', P4+'summon/Runtime/')
            if not (name.startswith(parts) and name.endswith('.cs') or name in (CONFIG, PILOT, ROUTE, CHARACTER)):
                continue
            data = archive.read(name)
            if sha256(data).hexdigest() != digest:
                raise ValueError(name)
            path = dest / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


def read(path):
    return path.read_text(encoding='utf-8-sig')


def between(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


def runtime(src, enabled):
    root = src / ROOT
    files = {f.relative_to(root).as_posix(): f for f in root.rglob('*.cs')}
    if enabled:
        for group, folder in [('mobility/Replace', ''), ('mobility/Runtime', 'Features/mobility/'),
                              ('hero/Runtime', 'Features/hero/'), ('summon/Runtime', 'Features/summon/')]:
            path = src / P4 / group
            for f in path.rglob('*.cs'):
                files[folder + f.relative_to(path).as_posix()] = f
    sim = read(files['Combat/BattleSimulation.cs'])
    for hook in ['ResetBoss1();', 'if (enemyAi) StepBoss1(deltaMs);']:
        if [s.strip() for s in sim.splitlines()].count(hook) != 1:
            raise ValueError('Boss1 hook missing or duplicated: ' + hook)
    return files


def rules(src, paths, out):
    files = [p for name, p in paths.items() if name.startswith(('Combat/', 'Progression/', 'World/', 'SoloTrial/', 'Input/'))
             and p.stem not in ('KeyBindingOverlay', 'UnityKeyboardAdapter', 'MenuKeys')]
    files += [paths[f'Adventure/{name}.cs'] for name in ADV]
    files += [paths['Features/boss1/GateBellFight.cs'], paths['Features/hero/BattleHeroPose.cs'],
              paths['Features/summon/FamiliarTrial.cs'], src / PILOT, HERE / 'Replay.cs']
    # Compile the actual HUD's keyboard dispatcher and focus handler, omitting GUI calls.
    hud = read(paths['Features/summon/SummonHud.cs'])
    focus = read(paths['Adventure/M4Game.cs'])
    settings = read(paths['Adventure/SettingsHud.cs'])
    code = (between(hud, 'using DnfPixel.Input;', '        SummonHud summonHud;').replace('using UnityEngine;', '')
            + between(hud, '        void TickSummon(', '        void DrawSummon(')
            + between(focus, '        void OnApplicationFocus(', '        void OnDestroy(')
            + between(settings, '        void Fence()', '        void ToggleSfx()') + '    }\n}\n')
    (out / 'Callbacks.cs').write_text(code, encoding='utf-8')
    # Reuse the baseline's menu path. Observe each 120 Hz tick without changing the pilot.
    route = read(src / ROUTE).replace('sealed class RescueProbe', 'sealed partial class RescueProbe')
    route = route.replace('var c = BattlePilot.Next(g.Battle, t);', 'Observe(); var c = BattlePilot.Next(g.Battle, t);')
    (out / 'RescueProbe.cs').write_text(route, encoding='utf-8')
    return files + [out/'RescueProbe.cs', out/'Callbacks.cs']


def fix(paths, out):
    for name in ('Adventure/CampaignControls.cs', 'Combat/CombatActor.cs', 'Combat/BattleSimulation.cs'):
        file = out / ROOT / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(read(paths[name]), encoding='utf-8', newline='\n')
        paths[name] = file
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(out.parent))
    cmd = ['git', 'apply', '--no-index', HERE/'short-tap.patch']
    subprocess.run(cmd, cwd=out, env=env, check=True)
    subprocess.run(cmd + ['--reverse','--check'], cwd=out, env=env, check=True)


def run(folder, mode):
    src = folder / 'src'
    out = folder / mode
    out.mkdir()
    paths = runtime(src, mode != 'off')
    if mode == 'on':
        fix(paths, out)
    files = rules(src, paths, out)
    fingerprint = sha256()
    for name, file in sorted({**paths, CONFIG:src / CONFIG}.items()):
        fingerprint.update((name + '\n').encode() + sha256(file.read_bytes()).digest())
    print(out.name, 'runtime + campaign', fingerprint.hexdigest(), flush=True)
    (out/'files.txt').write_text('\n'.join(map(str, files)), encoding='utf-8')
    env = dict(os.environ, TEMP=str(out), TMP=str(out), DOTNET_CLI_HOME=str(out))
    subprocess.run(['pwsh', '-NoProfile', '-File', HERE/'run.ps1', out, src/CONFIG, folder/'legacy.json'],
                   cwd=out, env=env, check=True)
    if mode != 'original':
        return read(out/'trace.txt')


if __name__ == '__main__':
    WORK.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=WORK) as temp:
        folder = Path(temp)
        extract(folder/'src')
        print('sources.sha256', LOCK, flush=True)
        run(folder, 'original')
        off = run(folder, 'off')
        on = run(folder, 'on')
        if off != on:
            raise ValueError('First-chapter replay changed')
        print('PASS identical 3-route replay', sha256(on.encode()).hexdigest())
