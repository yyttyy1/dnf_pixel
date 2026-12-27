"""Audit the frozen input or a J07 project copy. All scratch files stay in this package."""
import argparse
import csv
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SNAPSHOT = REPO / '.agents/tmp/p4-baseline-1226'
PIN = '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8'
PROJECT = ('Assets', 'Config', 'Packages', 'ProjectSettings', 'Tools')
RUNTIME = 'Assets/Campaign/Runtime/'
SCENES = {  # scene: build script suffix, behaviour
    'Campaign': ('Campaign', 'M4Game'), 'DuskTown': ('DuskTown', 'M3TownGame'),
    'ProgressionLoop': ('ProgressionSlice', 'M2AdventureGame'),
    'CombatSlice': ('CombatSlice', 'CombatSliceGame'), 'Main': ('Training', 'TrainingGame'),
}


def require(ok, description):
    if not ok:
        raise ValueError(description)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def stage(root, candidate):
    files = {}

    def collect(name, data):
        files[name] = digest(data)
        if (name.startswith(('Config/', 'Tools/', 'Assets/', 'ProjectSettings/')) and
                name.endswith(('.cs', '.mjs', '.asmdef', '.unity', '.json', '.meta', '.csv', '.prefab', '.asset'))
                or name.startswith('Assets/Resources/TownV02/') and name.endswith('.bytes')):
            target = (root / name).resolve()
            require(target.is_relative_to(root), name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

    if candidate is None:
        manifest = (SNAPSHOT / 'sources.sha256').read_bytes()
        require(digest(manifest) == PIN, 'sources.sha256 != dispatch.md')
        expected = {n: h for h, n in (line.split('  ', 1) for line in manifest.decode().splitlines())}
        with zipfile.ZipFile(SNAPSHOT / 'source.zip') as z:
            require(len(z.infolist()) == len(expected) == 2562 and set(z.namelist()) == expected.keys(), 'ZIP index')
            for path, value in expected.items():
                data = z.read(path)
                require(digest(data) == value, f'ZIP mismatch: {path}')
                if path.split('/', 1)[0] in PROJECT:
                    collect(path, data)
        print('snapshot files=2562 manifest=' + PIN)
    else:
        source = candidate.resolve(strict=True)
        require(source != REPO, 'Pass an isolated candidate, not the live project')
        for part in PROJECT:
            require((source / part).is_dir(), f'no {part}/ in candidate')
            for f in (source / part).rglob('*'):
                if f.is_file():
                    require(f.resolve().is_relative_to(source), str(f))
                    collect(f.relative_to(source).as_posix(), f.read_bytes())
    manifest = ''.join(f'{files[n]}  {n}\n' for n in sorted(files))
    print(f'project files={len(files)} sha256={digest(manifest.encode())}')
    return files


def read(path):
    return path.read_text(encoding='utf-8-sig')


def run(root, *args):
    p = subprocess.run(args, cwd=root, capture_output=True, encoding='utf8', errors='replace')
    require(p.returncode == 0, f'{args}: {p.stderr or p.stdout}')
    return p.stdout


def verify(root, files):
    print('node', run(root, 'node', '--version').strip())
    for switches, name in [(['--verify'], 'Assets/Data/Campaign.json'),
                           (['--tables', '--verify'], RUNTIME + 'Adventure/CampaignTables.cs')]:
        run(root, 'node', 'Tools/export-campaign.mjs', *switches)
        print('PASS', *switches, name, files[name])
    run(root, 'node', 'Tools/export-config.mjs', '--check')
    print('PASS old --check; CombatConfig.json', files['Assets/Data/CombatConfig.json'])


def packages(files):
    # Compare only the previous P4 packages' Runtime/*.cs. Replacement diffs are separate.
    manifest = SNAPSHOT / 'sources.sha256'
    if not manifest.exists():
        print('P4 package comparison skipped: manifest absent')
        return
    data = manifest.read_bytes()
    require(digest(data) == PIN, 'wrong P4 package manifest')
    sources = [line.split('  ', 1) for line in data.decode().splitlines()]
    matched = 0
    for value, name in sources:
        match = re.fullmatch(r'\.agents/plans/p4/(\w+)/Runtime/(.+\.cs)', name)
        if not match:
            continue
        target = RUNTIME + 'Features/' + match[1] + '/' + match[2]
        if files.get(target) == value:
            matched += 1
        else:
            print('P4 comparison:', 'changed' if target in files else 'absent', target)
    print(f'P4 Runtime/*.cs exact matches={matched}')


def scenes(root, files):
    guids = defaultdict(list)
    for name in files:
        if name.startswith('Assets/') and name.endswith('.meta'):
            match = re.search(r'^guid: ([0-9a-f]{32})$', read(root / name), re.M)
            if match:
                guids[match[1]].append(name[:-5])

    def resolve(guid):
        paths = guids[guid]
        require(len(paths) == 1 and paths[0] in files, f'unresolved/duplicate {guid}: {paths}')
        return paths[0]

    settings = read(root / 'ProjectSettings/EditorBuildSettings.asset')
    enabled = re.findall(r'enabled: 1\s+path: ([^\n]+)\s+guid: (\w+)', settings)
    require([s for s, g in enabled] == [f'Assets/Scenes/{n}.unity' for n in SCENES], 'build settings order')
    for path, guid in enabled:
        require(resolve(guid) == path, path)
        scene = Path(path).stem
        suffix, driver = SCENES[scene]
        code = read(root / f'Assets/Editor/Build{suffix}.cs')
        require(re.findall(r'"(Assets/Scenes/\w+\.unity)"', code) == [path] and
                re.search(r'scenes\s*=\s*new\[\]\s*\{\s*(?:ScenePath|"' + re.escape(path) + r'")\s*\}', code), suffix)
        refs = re.findall(r'^  (\w+): \{fileID: (-?\d+), guid: (\w+), type: \d+\}', read(root / path), re.M)
        data = [(k, fid, resolve(g)) for k, fid, g in refs if not g.startswith('0000000000000000')]
        want = 'Assets/Data/Campaign.json' if scene == 'Campaign' else 'Assets/Data/CombatConfig.json'
        require([(fid, p) for k, fid, p in data if k == 'combatConfig'] == [('4900000', want)], path + ' config')
        scripts = [p for k, fid, p in data if k == 'm_Script' and fid == '11500000']
        require(len(scripts) == 1 and Path(scripts[0]).stem == driver, path + ' driver')
        print(f'PASS {scene} -> {scripts[0]} + {want}; external={len(data)}')
        if scene != 'Campaign':
            require(not any(p.startswith('Assets/Campaign/') or p == 'Assets/Data/Campaign.json' for _, _, p in data), path)
            continue
        require(scripts[0] == RUNTIME + 'Adventure/M4Game.cs', scripts)
        source = read(root / scripts[0])
        fields = re.findall(r'\[SerializeField\]\s+\w+\s+([^;]+);', source)
        names = {f.strip() for group in fields for f in group.split(',')}
        require(names <= {k for k, _, _ in data}, 'missing serialized field')
        for key, file_id, name in data:
            if key == 'heroPrefab':
                require(f'--- !u!1 &{file_id}\n' in read(root / name), 'heroPrefab fileID')
            elif key not in {'m_Script', 'combatConfig'}:
                require(file_id == '21300000' and name.endswith('.png'), key)
            mode = 'script' if key == 'm_Script' else 'legacy' if key not in names else (
                'used' if len(re.findall(r'\b' + key + r'\b', source)) > 1 else 'declared-only')
            print(' ', mode, key, name)
    asm = json.loads(read(root / RUNTIME / 'DnfPixel.Campaign.asmdef'))
    shared = json.loads(read(root / 'Assets/Scripts/Characters/DnfPixel.Characters.asmdef'))
    require(asm['autoReferenced'] is False and asm['references'] == [shared['name']] == ['DnfPixel.Characters'], 'assembly boundary')
    print('PASS Campaign autoReferenced=false; DnfPixel.Characters shared')


def town(root):
    art = root / 'Assets/Resources/TownV02'
    source = root / RUNTIME / 'Adventure'
    walk = read(source / 'TownWalkV02.cs')
    hud = read(source / 'CampaignHud.cs')
    sites = re.findall(r'\("(\w+)",\s*(\d+),\s*(\d+)\)', walk)
    labels = re.findall(r'\("(\w+)",\s*"[^"]+",\s*(\d+),\s*(\d+)\)', hud)
    require(len(sites) == 9 and set(sites) <= set(labels), 'walk/StreetMap landmark mismatch')
    for key in ['broken', 'repaired']:
        mask = (art / f'{key}.bytes').read_bytes()
        require(len(mask) == 1536*864 and mask[728*1536+720] == 255 and
                (mask[466*1536+190] == 255) == (key == 'repaired'), key)
    def image(name, width, height):
        data = (art / f'{name}.bytes').read_bytes()
        require(data[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', data[16:24]) == (width, height), name)
    layers = re.search(r'Layers\s*=\s*\{([^}]+)\}', read(source / 'TownCanvas.cs'))[1]
    names = re.findall(r'"(\w+)"', layers)
    for key in names:
        image('town_' + key, 1536, 864)
    for look in ('base', 'sleeve', 'sword', 'both'):
        for n in range(5):
            image('Hero/' + look + (f'-{n}' if n else ''), 2048, 1536 if n else 1152)
    print(f'PASS town masks=2, hero=20, landmarks={len(sites)}, layers={len(names)}', ','.join(names))


def tables(root):
    path = root / 'Config/Campaign'
    def table(name):
        return list(csv.DictReader(read(path / (name + '.csv')).splitlines()))
    def by(name, key):
        return {row[key]: row for row in table(name)}
    nodes = by('Nodes', 'NodeId')
    rooms = by('ChapterRooms', 'nodeId')
    hints = by('Hints', 'NodeId')
    enemies = by('Enemies', 'id')
    bosses = {row['nodeId']: enemies[row['enemyId']]['name'] for row in table('ChapterSpawns')
              if enemies[row['enemyId']]['kind'] == 'boss'}
    require(len(rooms) == 16 and rooms.keys() == by('FirstClears', 'nodeId').keys(), 'rooms')
    require(len(table('EquipmentSlots')) == 12 and len(table('Skills')) == 8, 'slots/skills')
    paid = [r for r in table('Ledger') if r['Required'] == '1']
    require(len(paid) == 36 and sum(int(r['XP']) for r in paid) == 76433, 'main XP')
    print('PASS rooms=16 slots=12 skills=8 required=36 XP=76433')
    for route, count in [('standard', 4), ('bridge', 2), ('clock', 2)]:
        rows = [r for r in table('Routes') if r['Route'] == route]
        require(sum(r['Trigger'].startswith('clear:') for r in rows) == count, route)
        print(f'  {route}: {count+12} fights; survey XP rows={sum(r["GrantMode"] == "backfill" for r in rows)}')
    for i, origin in enumerate(['wall', 'C2-03', 'C3-04', 'C4-03'], 1):
        boss = f'C{i}-04'
        if i > 1:
            require([n for n in nodes if nodes[n]['Side'] == f'C{i}-H1'] == [origin], origin)
            require(all(nodes[n]['Name'] == rooms[n]['name'] for n in rooms if n.startswith(f'C{i}-')), boss)
        print(' ', boss, rooms[boss]['name'], bosses[boss], 'hidden via', origin, 'hint:', hints[boss]['Hint'])
    gate = table('Rules')[0]
    require([gate[k] for k in ('RequiredLevel', 'Clear', 'ClearReward', 'CloseReward')] ==
            ['90', 'C4-04', 'c4_c04_boss', 'c4_q05_close'], 'trial gate')
    require([r['Name'] for r in table('Cues')] == '起拍 错拍 倒流 折线 返照 留痕'.split(), 'trial cues')
    print('PASS trial gate + cues')
    outdated = []
    for name in ('WorldInteractables', 'WorldRoutes'):
        for i, row in enumerate(table(name), 2):
            for key, text in row.items():
                if re.search(r'四槽|4槽|双预设|两套预设|不扩展十二槽|M2|三层试炼|前两场普通遭遇', text):
                    print(f'  REVIEW {name}.csv:{i}:{key} {text}')
                    outdated.append(f'{name}:{i}:{key}')
    return outdated


def calls(root):
    rows = json.loads(run(root, 'pwsh', '-NoProfile', '-NonInteractive', '-File', str(HERE / 'methods.ps1'),
                          '-Root', str(root / RUNTIME)))
    declared = {r['name'] for r in rows if r['declaration']}
    methods = {r['name']: r for r in rows if not r['declaration']}
    require(len(methods) == sum(not r['declaration'] for r in rows), 'M4Game overloads: review graph keys')
    incoming = defaultdict(list)
    for m in methods.values():
        for edge in m['calls']:
            incoming[edge['target']].append((m['name'], edge['line'], edge['kind']))
    issues = [m['name'] + ':partial' for m in methods.values() if m['partial'] and m['name'] not in declared]
    roots = 'Awake Update OnGUI OnApplicationFocus OnDestroy'.split()
    require(all(k in methods for k in roots), 'M4Game lifecycle')
    chains = {name: name for name in roots}
    queue = deque(roots)
    while queue:
        name = queue.popleft()
        for edge in methods[name]['calls']:
            dest = edge['target']
            if dest in methods and dest not in chains:
                chains[dest] = chains[name] + ' > ' + dest
                queue.append(dest)
    groups = {
        'shell': 'TownHud StreetMap GearOverview CraftGuide Skills ShowJournal SettingsHud PauseHud PracticeHud FightHud ResultMenu TrialFightHud TrialFailureMenu',
        'features': 'DrawGuide DrawStory DrawResidents DrawCodex DrawBounty DrawForge DrawRoster DrawSaves DrawWardrobe DrawSword DrawSummon DrawLobby',
        'hooks': 'TickAtlas RosterSavePath ReloadRoster InitWardrobe ChangeOutfit ResidentClick ObserveBounty ObserveReport TickReport TickSword TickSummon TickLobby LobbyFight CloseLobby',
        'overlays': 'ShowBoss1 ShowBoss2 ShowBoss3 ShowBoss4 DrawReport DrawFinaleStage DrawFinaleHud',
    }
    for group, text in groups.items():
        print(f'[{group}] symbol | definition | incoming (caller:line:kind) | shortest static path')
        for name in text.split():
            m = methods.get(name)
            definition = f'{m["path"]}:{m["line"]}' if m else '-'
            refs = ','.join(f'{caller}:{ln}:{kind}' for caller, ln, kind in incoming[name])
            status = chains.get(name, 'NO PATH' if m else 'MISSING')
            if name not in chains and name != 'ChangeOutfit':
                issues.append(name + ':' + status)
            print(name, definition, refs or '-', status, sep=' | ')
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, help='read-only isolated Unity project (default: pinned source.zip)')
    parser.add_argument('--strict', action='store_true', help='exit 2 on wiring/copy review findings')
    args = parser.parse_args()
    (HERE / '.tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=HERE / '.tmp') as folder:
        root = Path(folder)
        files = stage(root, args.candidate)
        verify(root, files)
        packages(files)
        scenes(root, files)
        town(root)
        findings = tables(root) + calls(root)
    print(f'review findings={len(findings)}', '; '.join(findings))
    print('Static audit only; no Unity compiler, executable or player data used.')
    return 2 if findings and args.strict else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    sys.exit(main())
