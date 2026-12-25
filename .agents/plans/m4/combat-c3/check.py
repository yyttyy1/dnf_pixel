"""Compile a private export and replay fixed CombatCommands; no shared source writes."""
import csv
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REGIONS = HERE.parent / 'regions'
sys.dont_write_bytecode = True


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def edit(path, before, after):
    data = path.read_text('utf-8')
    if data.count(before) != 1:
        raise ValueError(f'{path.name}: review {before!r}')
    path.write_text(data.replace(before, after), encoding='utf-8')


def skyfall_gate():
    levels = rows(HERE.parent / 'progression/CharacterProgression.draft.csv')
    target, = [r for r in levels if 'skill.swordsman_skyfall' in r['Unlocks'].split('|')]
    threshold = sum(int(r['ExpToNext']) for r in levels if int(r['Level']) < int(target['Level']))
    ledger = rows(HERE.parent / 'chapter-encounters/chapter1-experience-ledger.csv') + rows(REGIONS / 'experience-ledger.csv')
    prior = [r for r in ledger if r['RewardId'].startswith(('c1_', 'c2_'))]
    story = [r for r in ledger if r['RewardId'].startswith('c3_') and r['Required'] == '1'
             and r['RewardId'] not in ('c3_c04_boss', 'c3_q05_close')]
    before = sum(int(r['XP']) for r in prior + story if r['Required'] == '1')
    entries = {before}
    for hidden in (r for r in prior if r['Required'] == '0'):
        entries |= {xp + int(hidden['XP']) for xp in entries}
    boss, = [r for r in ledger if r['RewardId'] == 'c3_c04_boss']
    node, = [r for r in rows(REGIONS / 'nodes.csv') if r['NodeId'] == 'C3-04']
    if (node['Side'] != 'C3-H1' or boss['Trigger'] != 'clear:C3-04' or int(target['Level']) != 60
            or len(entries) != 4 or not max(entries) < threshold <= min(entries) + int(boss['XP'])):
        raise ValueError('skyfall available early or not earned after C3-04')
    print(f'PASS C3-04 pre-XP {sorted(entries)} < skyfall {threshold} <= post-XP {before + int(boss["XP"])}', flush=True)
    return sorted(entries)


def prepare(tree):
    unlocks = runpy.run_path(str(HERE.parent / 'skill-unlock/verify.py'))
    unlocks['prepare'](tree)
    unlocks['apply_unlocks'](tree)
    runpy.run_path(str(HERE.parent / 'skill-runtime/verify.py'))['apply_runtime'](tree)
    subprocess.run([sys.executable, '-B', HERE.parent / 'c1-room/prepare.py', tree], check=True)
    for name in ['Enemy', 'EnemyAttack']:
        table = tree / 'Config' / (name + '.csv')
        delta = (HERE / (name + '.delta.csv')).read_text('utf-8').splitlines()
        base = table.read_text('utf-8').rstrip()
        if base.splitlines()[0] != delta[0]:
            raise ValueError(name + ' schema changed')
        table.write_text('\n'.join([base, *delta[1:], '']), encoding='utf-8')
    exporter = tree / 'Tools/export-config.mjs'
    edit(exporter, "'watcher', 'thrower', 'boss'", "'watcher', 'thrower', 'boss', 'area_lock', 'charge'")
    subprocess.run(['node', exporter], check=True, cwd=tree)
    combat = tree / 'Assets/Scripts/Combat'
    edit(combat / 'CombatConfig.cs', 'public ChapterRoomDefinition[] chapterRooms;',
         'public ChapterRoomDefinition[] chapterRooms; public RiftRule[] riftRules;')
    edit(combat / 'CombatEvents.cs', '        Victory', '        Victory, MpDrained')
    entry = combat / 'ChapterRoom.cs'
    edit(entry, 'StartEncounter(string nodeId)', 'StartEncounter(string nodeId, string branchId = null)')
    edit(entry, 'encounter = room;', 'BindRiftBranch(nodeId, branchId);\n            encounter = room;')
    sim = combat / 'BattleSimulation.cs'
    edit(sim, 'enemies = SpawnEncounter();', '{ enemies = SpawnEncounter(); InitializeRift(); }')
    edit(sim, 'if (!enemyAi) continue;', 'if (!enemyAi || TryUpdateRift(enemy, deltaMs)) continue;')
    old = 'enemy.Definition.kind == "watcher" ? 1100 : 900'
    # Capture the tell before DamageEnemy can consume it when crossing half HP.
    hit = 'DamageEnemy(enemy, Math.Min(damage, enemy.Health), "break");'
    edit(sim, hit, 'float openingMs = RiftOpenMs(enemy, ' + old + ');\n                    ' + hit)
    edit(sim, 'EnemyBrain.Interrupt(enemy, ' + old + ');', 'EnemyBrain.Interrupt(enemy, openingMs);')
    for end in [' &&', ')']:
        edit(sim, 'chaseWindowMs > 0' + end, 'Mp >= 20 && chaseWindowMs > 0' + end)
    edit(sim, 'if (Room != RoomCount - 1 ||', 'if (RiftBranch != null || Room != RoomCount - 1 ||')


def merge(tree):
    config = tree / 'Assets/Data/CombatConfig.json'
    data = json.loads(config.read_text('utf-8'))
    enemy = {e['id']: e for e in data['enemies']}
    moves = {e['id']: e for e in data['enemyAttacks']}
    nodes = {n['NodeId']: n for n in rows(REGIONS / 'nodes.csv') if n['AreaId'] == 'rift_vale' and n['Enemies']}
    budgets = {e['Id']: e for e in rows(REGIONS / 'enemies.csv') if e['AreaId'] == 'rift_vale'}
    rules = rows(HERE / 'RiftRule.csv')
    index = {(r['NodeId'], r['InstanceId']): r for r in rules}
    if len(index) != len(rules):
        raise ValueError('duplicate rule')
    data['riftRules'] = []
    for layout in rows(HERE / 'ChapterRoom.delta.csv'):
        node = layout['NodeId']
        origin = nodes.pop(node)
        spawns = []
        for key, instance, x, y in zip(origin['Enemies'].split('|'), layout['InstanceIds'].split('|'),
                                       layout['SpawnX'].split('|'), layout['SpawnY'].split('|'), strict=True):
            r = index.pop((node, instance))
            atk = moves[r['MainAttackId']]
            e, b = enemy[key], budgets[key]
            if (layout['Name'] != origin['Name'] or atk['enemyId'] != key or atk['id'] not in e['attacks']
                    or not atk['interruptible'] or e['maxHp'] != int(b['MaxHp'])
                    or atk['warningMs'] != int(b['MainTellMs']) or atk['recoveryMs'] != int(b['OpenMs'])
                    or not 68 + e['radius'] <= int(x) <= 1126 - e['radius']
                    or not 424 + e['depthRadius'] <= int(y) <= 582 - e['depthRadius']
                    or int(r['OpeningMs']) < 0 or int(r['DrainMp']) < 0):
                raise ValueError('invalid C3 layout/budget: ' + instance)
            spawns.append(dict(enemyId=key, instanceId=instance, x=int(x), y=int(y)))
            data['riftRules'].append(dict(nodeId=node, instanceId=instance, mainAttackId=atk['id'],
                                          openingMs=int(r['OpeningMs']), drainMp=int(r['DrainMp'])))
        data['chapterRooms'].append(dict(nodeId=node, name=origin['Name'], areaId=origin['AreaId'], spawns=spawns,
                                         roomIndex=len(data['chapterRooms'])))
    if index or nodes:
        raise ValueError('orphan C3 rule or missing combat room')
    config.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    entries = skyfall_gate()
    with TemporaryDirectory(prefix='run-', dir=HERE) as temp:
        run = Path(temp)
        (run / 'entry.json').write_text(json.dumps(entries), encoding='utf-8')
        prepare(run)
        merge(run)
        subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'Run-Rift.ps1', run], cwd=run, check=True)

