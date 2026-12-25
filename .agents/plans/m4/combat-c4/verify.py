"""Build an isolated copy under this package. Never patch a shared exporter or runtime."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
M4 = HERE.parent


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def replace(path, pairs):
    source = path.read_text(encoding='utf-8-sig')
    for before, after in pairs:
        if source.count(before) != 1:
            raise ValueError(f'{path.name}: stale integration point: {before}')
        source = source.replace(before, after)
    path.write_text(source, encoding='utf-8', newline='\n')


def adapt(tree):
    combat = tree / 'Combat'
    combat.mkdir()
    for file in (ROOT / 'Assets/Scripts/Combat').glob('*.cs'):
        shutil.copyfile(file, combat / file.name)
    shutil.copyfile(ROOT / 'Assets/Scripts/World/WorldDefinition.cs', combat / 'WorldDefinition.cs')
    shutil.copyfile(M4 / 'c1-room/ChapterRoom.cs', combat / 'ChapterRoom.cs')
    replace(combat / 'ChapterRoom.cs', [
        ('public void StartEncounter(string nodeId)',
         'public void StartEncounter(string nodeId) => StartEncounter(nodeId, null);\n'
         '        public void StartEncounter(string nodeId, string branch)'),
        ('            encounter = room;', '            SetCourtRoute(nodeId, branch);\n            encounter = room;'),
    ])
    replace(combat / 'CombatConfig.cs', [
        ('public DungeonRoomDefinition[] dungeons;', 'public DungeonRoomDefinition[] dungeons;\n'
         '        public ChapterRoomDefinition[] chapterRooms;'),
    ])
    replace(combat / 'BattleSimulation.cs', [
        ('public sealed class BattleSimulation', 'public sealed partial class BattleSimulation'),
        ('CurrentRoomName => Room == 0', 'CurrentRoomName => encounter != null ? encounter.name : Room == 0'),
        ('            Room = 0;', '            encounter = null;\n            Room = 0;'),
        ('            Room = room;', '            encounter = null;\n            Room = room;'),
        ('public void RetryRoom()\n        {', 'public void RetryRoom()\n        {\n            if (encounter != null) ElapsedMs = 0;'),
        ('if (Room + 1 >= RoomCount)', 'if (encounter != null || Room + 1 >= RoomCount)'),
        ('            if (Room == 0)', '            if (encounter != null) enemies = SpawnEncounter();\n            else if (Room == 0)'),
        ('0, X, Y, Room.ToString());', '0, X, Y, encounter?.nodeId ?? Room.ToString());'),
        ('"gatekeeper-1") };', '"gatekeeper-1") };\n            ResetCourt();'),
        ('private void UpdateEnemies(float deltaMs)\n        {',
         'private void UpdateEnemies(float deltaMs)\n        {\n            if (inCourt) { AdvanceCourt(deltaMs); return; }'),
        ('X = Clamp(X + command.Horizontal * dt * .29f, Left, Right);\n'
         '                Y = Clamp(Y + command.Depth * dt * .17f, Back, Front);',
         'CourtMove(Clamp(X + command.Horizontal * dt * .29f, Left, Right),\n'
         '                    Clamp(Y + command.Depth * dt * .17f, Back, Front));'),
        ('X = Clamp(X + Facing * 90, Left, Right);', 'CourtMove(Clamp(X + Facing * 90, Left, Right), Y);'),
        ('X = Clamp(X + away * 34, Left, Right);', 'CourtMove(Clamp(X + away * 34, Left, Right), Y);'),
        ('if (chase == null) return;', 'if (chase == null || Mp < 20) return;'),
        ('            TryStartBufferedAction(command);',
         '            if (!inCourt || EnemiesRemaining() > 0) TryStartBufferedAction(command);'),
        ('bool interrupted = false, blockedBreak = false;',
         'bool interrupted = false, blockedBreak = false;\n            if (inCourt) StrikeCourtProps(centerX, reach);'),
        ('if (Math.Abs(centerX - enemy.X) > reach + enemy.Radius) continue;',
         'if (Math.Abs(centerX - enemy.X) > reach + enemy.Radius) continue;\n'
         '                if (inCourt) { CourtPlayerHit(enemy, damage, ref landed, ref interrupted, ref blockedBreak); continue; }'),
    ])


def export(tree):
    (tree / 'Config').mkdir()
    (tree / 'Tools').mkdir()
    for file in (ROOT / 'Config').glob('*.csv'):
        shutil.copyfile(file, tree / 'Config' / file.name)
    for table in ['Enemy', 'EnemyAttack']:
        dst = tree / f'Config/{table}.csv'
        text = dst.read_text(encoding='utf-8-sig').rstrip()
        head, extra = (HERE / f'{table}.delta.csv').read_text(encoding='utf-8').split('\n', 1)
        if head != text.splitlines()[0]:
            raise ValueError(f'{table}: schema mismatch')
        dst.write_text(text + '\n' + extra, encoding='utf-8')
    exporter = tree / 'Tools/export-config.mjs'
    shutil.copyfile(ROOT / 'Tools/export-config.mjs', exporter)
    replace(exporter, [
        ("const ENEMY_KINDS = ['watcher', 'thrower', 'boss'];",
         "const ENEMY_KINDS = ['watcher', 'thrower', 'boss', 'front_guard', 'summon'];"),
        ("const ENEMY_SHAPES = ['circle', 'line'];",
         "const ENEMY_SHAPES = ['circle', 'line', 'arc', 'court_wall'];"),
    ])
    subprocess.run(['node', exporter], cwd=tree, check=True)
    cfg = json.loads((tree / 'Assets/Data/CombatConfig.json').read_text(encoding='utf-8'))
    foes = {e['id']: e for e in cfg['enemies']}
    attacks = {e['id']: e for e in cfg['enemyAttacks']}
    region = [r for r in rows(M4 / 'regions/enemies.csv') if r['AreaId'] == 'moon_court']
    assert len(region) == 3
    for row in region:
        foe = foes[row['Id']]
        actions = [attacks[a] for a in foe['attacks']]
        assert (foe['name'], foe['kind'], foe['maxHp']) == (row['Name'], row['Role'], int(row['MaxHp']))
        assert actions[0]['warningMs'] == int(row['MainTellMs']) and actions[-1]['recoveryMs'] == int(row['OpenMs'])
    assert foes['court_keeper']['attacks'] == ['court_arc', 'court_drain', 'court_seal']
    assert foes['court_keeper']['phaseThreshold'] == .5
    for key in ['court_seal', 'court_script']:
        assert (attacks[key]['shape'], attacks[key]['rangeDepth'], attacks[key]['rangeX']) == ('court_wall', 56, 24)
    nodes = {r['NodeId']: r for r in rows(M4 / 'regions/nodes.csv') if r['AreaId'] == 'moon_court' and r['Enemies']}
    cfg['chapterRooms'] = []
    for i, r in enumerate(rows(HERE / 'ChapterRoom.delta.csv'), 12):
        node = nodes.pop(r['NodeId'])
        assert node['Name'] == r['Name'] and not r['LegacyDungeonId']
        spawns = []
        for enemy, instance, x, y in zip(node['Enemies'].split('|'), r['InstanceIds'].split('|'),
                                         map(int, r['SpawnX'].split('|')), map(int, r['SpawnY'].split('|')), strict=True):
            f = foes[enemy]
            assert 68 + f['radius'] <= x <= 1126 - f['radius'] and 424 + f['depthRadius'] <= y <= 582 - f['depthRadius']
            assert instance and all(s['instanceId'] != instance for s in spawns)
            spawns.append(dict(enemyId=enemy, instanceId=instance, x=x, y=y))
        cfg['chapterRooms'].append(dict(nodeId=r['NodeId'], name=r['Name'], areaId=node['AreaId'],
                                        roomIndex=i, spawns=spawns, entrances=[]))
    assert not nodes and len(cfg['chapterRooms']) == 4
    cfg['progression'] = [dict(level=int(r['Level']), baseHp=int(r['BaseHp']), baseMp=int(r['BaseMp']),
                               baseAttack=int(r['BaseAttack'])) for r in rows(M4 / 'progression/CharacterProgression.draft.csv')]
    (tree / 'court.json').write_text(json.dumps(cfg), encoding='utf-8')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O for validation')
    with tempfile.TemporaryDirectory(prefix='scratch-', dir=HERE) as folder:
        tree = Path(folder)
        adapt(tree)
        export(tree)
        subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', tree], cwd=HERE, check=True)
