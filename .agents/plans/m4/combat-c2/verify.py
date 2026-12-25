"""Compile the C2 module only in a private copy of the C1 single-node candidate."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
M4 = HERE.parent


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def require(test, message):
    if not test:
        raise ValueError(message)


def setup(tree):
    for rel, suffix in [('Config', '*.csv'), ('Tools', 'export-config.mjs'),
                        ('Assets/Scripts/Combat', '*.cs'), ('Assets/Scripts/World', 'WorldDefinition.cs')]:
        (tree / rel).mkdir(parents=True, exist_ok=True)
        for file in (ROOT / rel).glob(suffix):
            shutil.copyfile(file, tree / rel / file.name)
    subprocess.run([sys.executable, '-B', M4 / 'c1-room/prepare.py', tree], check=True)
    for name in ('Enemy', 'EnemyAttack'):
        path = tree / f'Config/{name}.csv'
        original = path.read_text(encoding='utf-8-sig').rstrip()
        header, data = (HERE / f'{name}.delta.csv').read_text(encoding='utf-8').split('\n', 1)
        require(header == original.split('\n')[0], f'{name}: incompatible schema')
        path.write_text(original + '\n' + data, encoding='utf-8')
    subprocess.run(['node', 'Tools/export-config.mjs'], cwd=tree, check=True, stdout=subprocess.DEVNULL)
    path = tree / 'Assets/Scripts/Combat/BattleSimulation.cs'
    code = path.read_text(encoding='utf-8')
    for old, new in [
        ('"gatekeeper-1") };', '"gatekeeper-1") };\n            BeginMineRoom();'),
        ('> reach + enemy.Radius) continue;', '> reach + enemy.Radius || MineBlocked(enemy)) continue;'),
        ('if (!enemyAi) continue;', 'if (!enemyAi || TryUpdateMine(enemy, deltaMs)) continue;'),
        ('enemy.Definition.kind == "watcher" ? 1100 : 900',
         'InMine ? enemy.Attacks[0].recoveryMs : enemy.Definition.kind == "watcher" ? 1100 : 900'),
    ]:
        require(code.count(old) == 1, 'Check adapter anchor: ' + old)
        code = code.replace(old, new)
    path.write_text(code, encoding='utf-8')


def bind(tree):
    path = tree / 'Assets/Data/CombatConfig.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    defs = {e['id']: e for e in data['enemies']}
    attacks = {a['id']: a for a in data['enemyAttacks']}
    for row in rows(M4 / 'regions/enemies.csv'):
        if row['AreaId'] != 'echo_mine':
            continue
        e = defs[row['Id']]
        a = attacks[e['attacks'][0]]
        require(e['name'] == row['Name'] and e['maxHp'] == int(row['MaxHp']) and
                a['warningMs'] == int(row['MainTellMs']) and a['recoveryMs'] == int(row['OpenMs']), row['Id'])
        if a['shape'] == 'line':
            require(a['speed'] * a['activeMs'] == 1000 * a['rangeX'], 'Cart preview and reach differ')
    nodes = {n['NodeId']: n for n in rows(M4 / 'regions/nodes.csv') if n['AreaId'] == 'echo_mine' and n['Enemies']}
    layouts = rows(HERE / 'ChapterRoom.delta.csv')
    require(len(layouts) == 4 and {r['NodeId'] for r in layouts} == set(nodes), 'Missing mine encounter')
    for index, r in enumerate(layouts, start=len(data['chapterRooms'])):
        n = nodes[r['NodeId']]
        names = r['InstanceIds'].split('|')
        require(r['Name'] == n['Name'] and all(names) and len(set(names)) == len(names), r['NodeId'])
        spawns = []
        for e, instance, x, y in zip(n['Enemies'].split('|'), names, r['SpawnX'].split('|'), r['SpawnY'].split('|'), strict=True):
            x, y = int(x), int(y)
            rx, ry = defs[e]['radius'], defs[e]['depthRadius']
            require(68 + rx <= x <= 1126 - rx and 424 + ry <= y <= 582 - ry, 'Spawn out of arena')
            spawns.append(dict(enemyId=e, instanceId=instance, x=x, y=y))
        data['chapterRooms'].append(dict(nodeId=r['NodeId'], name=r['Name'], areaId=n['AreaId'],
                                         roomIndex=index, spawns=spawns, entrances=[]))
    levels = rows(M4 / 'progression/CharacterProgression.draft.csv')
    require([int(nodes[f'C2-0{i}']['RequiredLevel']) for i in range(1, 5)] == [10, 15, 23, 30], 'Review build levels')
    data['progression'] = [dict(level=int(l['Level']), baseHp=int(l['BaseHp']), baseMp=int(l['BaseMp']),
                                baseAttack=int(l['BaseAttack'])) for l in levels]
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=HERE, prefix='.run-') as temp:
        folder = Path(temp).resolve()
        setup(folder)
        bind(folder)
        subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'Run-Mine.ps1', folder], check=True)
