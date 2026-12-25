"""Refresh the embedded, offline GM catalogue from the isolated world-join build."""
import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[2] / 'tmp/m4-play-world-join/Project/Assets'
PLANS = HERE.parent / 'data-bridge/candidate/Planning'


def rows(name):
    with (PLANS / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def catalogue():
    config = json.loads((ASSETS / 'Data/CombatConfig.json').read_text(encoding='utf-8-sig'))
    table = (ASSETS / 'Scripts/Adventure/CampaignTables.cs').read_text(encoding='utf-8-sig')
    models = (ASSETS / 'Scripts/Progression/ProfileModels.cs').read_text(encoding='utf-8-sig')
    rewards = re.findall(r'RewardId = "(\w+)", Trigger = "clear:(C\d-\d+)", Kind = "encounter", XP = (\d+), Required = 1, RepeatPolicy = "once"', table)
    hints = dict(re.findall(r'case "(.+?)": return "(.+?)";', table))
    xp = {key: (node, int(value)) for key, node, value in rewards}
    capacity = int(re.search(r'DefaultCapacity = (\d+);', models)[1])
    details = {row['NodeId']: row for row in rows('EncounterC1') + rows('Node')}
    regions = [next(r['name'] for r in config['worldAreas'] if r['id'] == 'mountain_road')]
    regions.extend(row['Name'] for row in rows('Region'))
    items = {it['id']: it for it in config['items']}
    enemies = {it['id']: it['name'] for it in config['enemies']}
    book = {r['unlockFlag']: items[r['outputItem']]['name'] for r in config['recipes']}
    book.update({r['unlockFlag']: r['name'] for r in config['ascensions']})
    first = {r['nodeId']: r for r in config['firstClears']}
    rooms = []
    for room in config['chapterRooms']:
        key = room['nodeId']
        info = details[key]
        payout = first[key]
        check, value = xp[payout['rewardId']]
        assert check == key and info['AreaId'] == room['areaId']
        branches = []
        if not key.startswith('C1-') and key[-2:] in ('03', '04'):
            for branch in 'AB':
                fork = key[:3] + branch
                link = details[fork]
                assert link['EncounterKind'] == 'branch' and link['Next'] == key[:3] + '03'
                assert f'NodeId = "{fork}"' in table and f'Name = "{link["Name"]}"' in table
                branches.append(dict(id=fork, name=link['Name']))
        rooms.append(dict(id=key, name=room['name'], chapter=int(key[1]), kind=info['EncounterKind'],
                          level=info.get('LevelBand', info.get('RequiredLevel')), tip=hints[key], forks=branches,
                          mobs=[enemies[s['enemyId']] for s in room['spawns']], xp=value,
                          books=[book[f] for f in payout['blueprints']], pool=payout['optionalPool'],
                          grants={g['itemId']: g['quantity'] for g in payout['grants']}))
    events = [dict(id=r['outcomeValue'], name=r['name'], tip=r['description'])
              for r in config['worldInteractables'] if r['outcomeKind'] == 'clue']
    for key, row in details.items():
        if key.startswith('C1-') or row['EncounterKind'] != 'hidden':
            continue
        assert f'Trigger = "resolve:{key}"' in table
        events.append(dict(id=key, name=row['Name'], tip=row['Warnings']))
    levels = [{k: row[k] for k in ('level', 'baseHp', 'baseMp', 'baseAttack', 'unlocks')} for row in config['progression']]
    assert [r['level'] for r in levels] == list(range(1, 91))
    assert len(rooms) == len(rewards) == 16 and sum(max(1, len(r['forks'])) for r in rooms) == 22
    assert len(items) == 31 and sum(i['kind'] == 'equipment' for i in items.values()) == 20
    assert len(events) == 4 and capacity == 24
    return dict(rooms=rooms, regions=regions, items=items, levels=levels, events=events, capacity=capacity,
                skills={'skill.' + r['id']: r['name'] for r in config['skills']},
                slots={s['slot']: s['name'] for s in config['equipmentSlots']},
                salt={d['layer']: d['seedSalt'] for d in config['dungeons']},
                pool=[dict(pool=r['room'], id=r['entry'], w=r['weight'], n=r['quantity'])
                      for r in config['dropTable'] if not r['guarantee'] and r['firstClearOnly']])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    target = HERE / 'index.html'
    content = target.read_text(encoding='utf-8')
    start, end = '<script id="catalogue" type="application/json">', '</script>'
    head, old = content.split(start)
    previous, tail = old.split(end, 1)
    payload = json.dumps(catalogue(), ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    if args.check:
        assert payload == previous, 'snapshot differs from world-join'
    else:
        target.write_text(head + start + payload + end + tail, encoding='utf-8', newline='\n')
    print('OK: 16 rooms / 22 paths, 90 levels, 20 equipment + 11 materials, 4 events')
