"""Offline by default. Build only the private Unity project; never launch the user's editor."""
import argparse
import csv
import hashlib
import json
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
WORK = ROOT / '.agents/tmp/m4-join-review'
PROJECT = WORK / 'Project'
UNITY = Path('D:/Unity/2022.3.62f3/Editor/Unity.exe')
DATA = UNITY.parent / 'Data'
SCRIPTS = Path('Assets/Scripts')


def write(path, data):
    path = WORK / path
    if not path.resolve().is_relative_to(WORK) or path.resolve() != path or (path.exists() and path.stat().st_nlink != 1):
        raise ValueError(path)
    if isinstance(data, str):
        data = data.encode('utf-8')
    path.parent.mkdir(exist_ok=True, parents=True)
    if not path.exists() or data != path.read_bytes():
        path.write_bytes(data)


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def tables(tree):
    """Generate typed data from the exact PowerShell projection used by journey, without a runtime CSV parser."""
    def rows(name):
        with (tree / f'Planning/{name}.csv').open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    def quote(value):
        return json.dumps(value, ensure_ascii=False)
    def encode(column, value):
        if column in 'XP Required Step EntryLevel ExitLevel RequiredLevel SpawnX CenterY TargetRadius OpenTick LastTick PulseEvery TargetX FarX DepthOffset'.split():
            return str(int(value))
        if column in 'MaxHp MaxMp AttackScale Defense BossHp PulseDamage'.split():
            return str(float(value)) + 'f'
        if column == 'Kind' and value in ('Beat', 'Drain', 'Fold', 'Core'):
            return 'Mechanic.' + value
        return quote(value)
    source = ['using DnfPixel.World; using M4.SoloTrial; using M4.ClaimPrototype;',
              'namespace DnfPixel.Adventure { internal static class CampaignTables {']
    for filename, target, variable, projection in [
        ('ExperienceLedger', 'RewardRow', 'Ledger', 'RewardId Trigger Kind XP Required RepeatPolicy'),
        ('RouteC1', 'RouteRow', 'Routes', ''), ('Region', 'RegionLink', 'Regions', 'Chapter AreaId EntryId EntryLevel ExitLevel'),
        ('Node', 'NodeLink', 'Nodes', 'NodeId AreaId EncounterKind Next Side RewardIds Name VisibleReturn RequiredLevel'),
        ('Trial', 'TrialRules', 'Rules', ''), ('Cue', 'Cue', 'Cues', '')]:
        source.append('internal static readonly ' + target + '[] ' + variable + ' = {')
        for item in rows(filename):
            fields = [k + ' = ' + encode(k, item[k]) for k in (projection.split() or item.keys())]
            source.append('new ' + target + ' { ' + ', '.join(fields) + ' },')
        source.append('};')
    source.append('internal static string Hint(string node) { switch (node) {')
    for item in rows('EncounterC1') + rows('Node'):
        source.append('case ' + quote(item['NodeId']) + ': return ' + quote(item['TeachingPurpose']) + ';')
    return '\n'.join(source) + '\ndefault: return ""; } } } }\n'


def stage():
    if WORK.resolve() != WORK or (PROJECT / 'Temp/UnityLockfile').exists():
        raise ValueError('Busy or linked private project')
    WORK.mkdir(parents=True, exist_ok=True)
    files = {}
    def take(path, origin=None):
        path = Path(path)
        files[path] = (origin or ROOT / path).read_bytes()
    for pattern in ['ProjectSettings/*', 'Assets/Scenes/DuskTown.unity', 'Assets/Art/Characters/Swordsman/**/*.png',
                    'Assets/Art/Characters/Swordsman/Hero*', 'Assets/Art/Training/TrainingDummy.png',
                    'Assets/Art/World/DuskTown/*.png', 'Assets/Scripts/Input/*.cs', 'Assets/Scripts/Audio/CombatAudio.cs',
                    'Assets/Scripts/Characters/HeroIdle.cs', 'Assets/Scripts/Training/TrainingRoom.cs',
                    'Assets/Scripts/Training/TrainingSprites.cs']:
        for p in ROOT.glob(pattern):
            if p.is_file() and p.suffix != '.meta':
                take(p.relative_to(ROOT))
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as name:
        tree = Path(name).resolve()
        if tree.parent != HERE or not tree.name.startswith('run-'):
            raise ValueError(tree)
        stamp = runpy.run_path(str(M4 / 'journey/verify.py'))['assemble'](tree)
        runpy.run_path(str(M4 / 'ending-record/assemble.py'))['install'](tree)
        for group in ('Combat', 'Progression', 'Input', 'World', 'SoloTrial'):
            for p in (tree / SCRIPTS / group).glob('*.cs'):
                take(p.relative_to(tree), p)
        # Activate the ordinary chapter slots without changing profile or binding IDs.
        def adapt_input(filename, replacements):
            path = SCRIPTS / 'Input' / filename
            data = files[path].decode('utf-8')
            for old, new in replacements:
                if data.count(old) != 1:
                    raise ValueError(f'Review player skill binding in {filename}: {old}')
                data = data.replace(old, new)
            files[path] = data.encode('utf-8')
        adapt_input('InputActionCatalog.cs', [
            (f'技能槽 {key}（预留）", InputKey.{key}, false, "预留"',
             f'章节技能槽 {key}", InputKey.{key}, true, "战斗"') for key in 'FGH'])
        adapt_input('InputKey.cs', [
            ('key == InputKey.F || key == InputKey.G || key == InputKey.H ||', ''),
            ('这三格留给未来技能，数字', '数字')])
        adapt_input('KeyBindingOverlay.cs', [
            ('index / 7', 'index / 9'), ('index % 7', 'index % 9'),
            ('row * 58', 'row * 46'), ('x, y, 462, 48', 'x, y, 462, 41'),
            ('F/G/H 与 1–6 为后续槽位保留。', 'F/G/H 为章节技能槽，1–6 保留。'),
            ('F/G/H 是后续技能槽，1–6 是后续道具槽；这些键保留，不能绑定到当前动作', '1–6 为道具槽保留，不能绑定到当前动作'),
            ('A / S / D / Z / Esc', 'A / S / D / F / G / H / Z / Esc')])
        take('Assets/Data/CombatConfig.json', tree / 'Assets/Data/CombatConfig.json')
        files[SCRIPTS / 'Adventure/CampaignTables.cs'] = tables(tree).encode('utf-8')
    take(SCRIPTS / 'Adventure/CombatSliceView.cs', M4 / 'warning-view/edit/Assets/Scripts/Adventure/CombatSliceView.cs')
    for path in HERE.glob('*.cs.in'):
        target = Path('Assets/Editor') if path.name.startswith('Build') else SCRIPTS / 'Adventure'
        take(target / path.stem, path)
    # Preserve the existing bindings on the scene camera while replacing its single game controller.
    old = (ROOT / SCRIPTS / 'Adventure/M3TownGame.cs.meta').read_text().split('guid: ')[1].splitlines()[0]
    new = hash_bytes(b'M4 Private Campaign')[:32]
    scene = files.pop(Path('Assets/Scenes/DuskTown.unity')).decode('utf-8')
    if scene.count(old) != 1:
        raise ValueError('Review scene bindings')
    files[Path('Assets/Scenes/Campaign.unity')] = scene.replace(old, new).encode('utf-8')
    files[SCRIPTS / 'Adventure/M4Game.cs.meta'] = f'fileFormatVersion: 2\nguid: {new}\n'.encode('utf-8')
    for path in list(files):
        if path.parts[0] == 'Assets' and path.suffix != '.meta':
            while path != Path('Assets'):
                meta = path.with_name(path.name + '.meta')
                if (ROOT / meta).is_file() and meta not in files:
                    take(meta)
                path = path.parent
    modules = 'animation audio imageconversion imgui jsonserialize physics physics2d screencapture ui'
    dependencies = {'com.unity.modules.' + key: '1.0.0' for key in modules.split()}
    dependencies.update({'com.unity.ugui': '1.0.0', 'com.unity.2d.sprite': '1.0.0'})
    files[Path('Packages/manifest.json')] = json.dumps({'dependencies': dependencies}).encode()
    for path in (PROJECT / 'Assets').rglob('*.cs'):
        if path.relative_to(PROJECT) not in files:
            raise ValueError(f'Unexpected script in player: {path}')
    for path, data in files.items():
        write(PROJECT / path, data)
    manifest = {'journey': stamp, 'files': {p.as_posix():hash_bytes(b) for p,b in sorted(files.items())}}
    write('inputs.json', json.dumps(manifest, indent=2))
    print('Private player scripts:', len(list((PROJECT / SCRIPTS).rglob('*.cs'))), 'Journey:', stamp, flush=True)


def compile_offline():
    refs = [DATA / 'NetStandard/ref/2.1.0/netstandard.dll', *(DATA / 'Managed/UnityEngine').glob('UnityEngine*.dll')]
    args = ['-nologo', '-nostdlib', '-langversion:9', '-target:library', '-out:../Campaign.dll', '-nowarn:0649']
    args.extend('-r:"' + str(d) + '"' for d in refs)
    args.extend(str(p.relative_to(PROJECT)) for p in sorted((PROJECT / SCRIPTS).rglob('*.cs')))
    write('compile.rsp', '\n'.join(args))
    subprocess.run([DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll', '@../compile.rsp'],
                   cwd=PROJECT, check=True, env=dict(os.environ, TMP=str(WORK), TEMP=str(WORK), DOTNET_PROCESSOR_COUNT='2'))
    print('PASS Unity Roslyn + .NET Standard 2.1 runtime assembly', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    stage()
    compile_offline()
    if args.build:
        start = subprocess.STARTUPINFO()
        start.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        start.wShowWindow = subprocess.SW_HIDE
        subprocess.run([UNITY, '-batchmode', '-nographics', '-job-worker-count', '2', '-projectPath', PROJECT,
                        '-logFile', WORK / 'build.log', '-executeMethod', 'BuildCampaign.Build', '-quit'],
                       cwd=PROJECT, startupinfo=start, check=True, timeout=450)
        print('PASS private Windows player build', WORK / 'Player/Campaign.exe')


if __name__ == '__main__':
    main()
