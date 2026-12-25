"""Replay draft XP from the four chapter ledgers. No calls to Unity, saves or exporters."""

from bisect import bisect_right
from collections import Counter
from itertools import accumulate, product
from pathlib import Path
import csv
import json
import sys

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
# Reuse the sibling validator in memory; its CLI would overwrite its own report.
sys.dont_write_bytecode = True
sys.path.insert(0, str(M4 / 'validator'))
import validate_m4 as upstream


def require(ok, message):
    if not ok:
        raise ValueError(message)


def index(rows, field):
    result = {}
    for row in rows:
        key = row[field]
        require(key and key not in result, f'duplicate or empty {field}: {key}')
        result[key] = row
    return result


def load():
    audit = upstream.validate()
    problems = [f['code'] for f in audit['findings'] if f['severity'] == 'blocker' and not f['ok']]
    require(not problems, f'upstream blockers: {problems}')
    read = upstream.read_csv
    return dict(growth=read(M4 / 'progression/CharacterProgression.draft.csv'),
                first=read(upstream.CHAPTER / 'chapter1-experience-ledger.csv'),
                routes=read(upstream.CHAPTER / 'chapter1-route-rewards.csv'),
                regions=read(HERE / 'regions.csv'), nodes=read(HERE / 'nodes.csv'),
                ledger=read(HERE / 'experience-ledger.csv'), enemies=read(HERE / 'enemies.csv'),
                upstream=audit['summary'])


def check_graph(regions, nodes, enemies, ledger, thresholds):
    expected = {'C2': (10, 35), 'C3': (35, 65), 'C4': (65, 90)}
    require(regions.keys() == expected.keys(), 'region coverage')
    index(regions.values(), 'AreaId')
    used = set()
    kinds = {'01': 'teaching', '02': 'combination', 'A': 'branch', 'B': 'branch',
             '03': 'elite', '04': 'boss', 'H1': 'hidden'}
    require(nodes.keys() == {f'{c}-{s}' for c in regions for s in kinds}, 'node coverage')
    for chapter, (start, end) in expected.items():
        region = regions[chapter]
        require((int(region['EntryLevel']), int(region['ExitLevel'])) == (start, end), f'{chapter} band')
        prefix = chapter + '-'
        require(region['EntryId'] == prefix + '01', f'{chapter} entry')
        exit_id = {'C2': 'C3-01', 'C3': 'C4-01', 'C4': 'ENDGAME_TRIAL'}[chapter]
        links = {'01': prefix + '02', '02': prefix + 'A|' + prefix + 'B', 'A': prefix + '03',
                 'B': prefix + '03', '03': prefix + '04', '04': exit_id, 'H1': ''}
        shared = nodes[prefix + 'A']['RewardIds']
        require(shared == nodes[prefix + 'B']['RewardIds'], f'{chapter} split entitlement')
        references = Counter()
        side_count = 0
        budget = thresholds[end-1] - thresholds[start-1]
        for suffix, kind in kinds.items():
            node_id = prefix + suffix
            node = nodes[node_id]
            require(node['AreaId'] == region['AreaId'] and node['EncounterKind'] == kind,
                    f'{node_id} type/area')
            require(node['Next'] == links[suffix], f'{node_id} wrong edge')
            require(start <= int(node['RequiredLevel']) < end, f'{node_id} level outside band')
            require(all(node[x].strip() for x in ('Name', 'TeachingPurpose', 'Warnings', 'PlayerSolutions',
                                                  'VisibleReturn')), f'{node_id} missing encounter detail')
            if node['Side']:
                require(suffix in ('03', '04') and node['Side'] == prefix + 'H1', f'{node_id} side')
                side_count += 1
            foes = node['Enemies'].split('|') if node['Enemies'] else []
            is_fight = kind not in ('branch', 'hidden')
            require(bool(foes) == is_fight, f'{node_id} fight')
            for foe in foes:
                require(foe in enemies and enemies[foe]['AreaId'] == region['AreaId'], f'{node_id} enemy {foe}')
                used.add(foe)
            require(sum(enemies[f]['Role'] == 'boss' for f in foes) == int(kind == 'boss'), f'{node_id} boss')
            ids = node['RewardIds'].split('|')
            references.update(ids)
            require(all(k.startswith(chapter.lower() + '_') and k in ledger for k in ids), f'{node_id} unknown reward')
            if is_fight:
                require(len(ids) == 2 and ledger[ids[0]]['Trigger'] == 'clear:' + node_id, f'{node_id} clear')
                lo, hi = {'boss': (20, 28), 'elite': (12, 16)}.get(kind, (8, 12))
                require(lo * budget <= 100 * int(ledger[ids[0]]['XP']) <= hi * budget, f'{node_id} combat share')
            else:
                require(len(ids) == 1, f'{node_id} one entitlement only')
            if kind == 'hidden':
                bonus = int(ledger[ids[0]]['XP'])
                require(ledger[ids[0]]['Trigger'] == 'resolve:' + node_id and
                        bonus == int(region['HiddenXP']) and 8 * budget <= bonus * 100 <= 12 * budget,
                        f'{node_id} hidden XP')
            else:
                require(ledger[ids[-1]]['Trigger'].startswith('claim:'), f'{node_id} missing task')
        require(side_count == 1, f'{chapter} hidden unreachable')
        keys = [k for k in ledger if k.startswith(chapter.lower() + '_')]
        require(references == Counter(keys + [shared]), f'{chapter} duplicate or unused rewards')
        require(sum(int(ledger[k]['XP']) for k in keys if ledger[k]['Required'] == '1') == budget,
                f'{chapter} main budget')
    require(used == enemies.keys(), 'unused enemies')
    for key, foe in enemies.items():
        require(all(int(foe[x]) > 0 for x in ('MaxHp', 'MainTellMs', 'OpenMs')), f'{key} stats')


def validate(data):
    growth = data['growth']
    thresholds = list(accumulate((int(row['ExpToNext']) for row in growth[:-1]), initial=0))
    require(all(growth[level-1]['Unlocks'] for level in range(10, 91, 10)), 'empty milestone')
    require('skill.swordsman_skyfall' in growth[59]['Unlocks'].split('|'), 'skyfall at Lv.60')
    ledger = index(data['first'] + data['ledger'], 'RewardId')
    index(ledger.values(), 'Trigger')
    for key, row in ledger.items():
        kind, _, target = row['Trigger'].partition(':')
        require(target and row['Kind'] == {'clear': 'encounter', 'claim': 'story', 'resolve': 'hidden'}.get(kind),
                f'{key} trigger')
        require(row['Required'] == ('0' if kind == 'resolve' else '1'), f'{key} required flag')
        require(row['RepeatPolicy'] == 'once' and int(row['XP']) > 0, f'{key} repeat or XP')
    regions = index(data['regions'], 'Chapter')
    nodes = index(data['nodes'], 'NodeId')
    check_graph(regions, nodes, index(data['enemies'], 'Id'), ledger, thresholds)
    return replay(data['routes'], nodes, ledger, thresholds, data['upstream'])


def replay(routes, nodes, ledger, thresholds, upstream_summary):
    main = {k for k, row in ledger.items() if row['Required'] == '1'}
    optional = {k: int(row['XP']) for k, row in ledger.items() if k not in main}
    cap = thresholds[-1]
    paths = {r: [s['RewardId'] for s in sorted(routes, key=lambda s: int(s['Step'])) if s['Route'] == r]
             for r in upstream.ROUTES}
    trace = []
    count = no_hidden = 0
    pre_boss = set()
    for route, forks, mask in product(paths, product('AB', repeat=3), range(16)):
        count += 1
        owned = set()
        gross = xp = 0

        def grant(key):
            nonlocal gross, xp
            if key not in owned:
                owned.add(key)
                gross += int(ledger[key]['XP'])
                xp = min(cap, gross)

        def settle(keys):
            for key in keys:
                require(key not in owned, f'{key} repeated on first pass')
                grant(key)
                before = gross
                grant(key)
                require(before == gross, f'{key} paid twice')

        def gate(node):
            level = bisect_right(thresholds, xp)
            require(level >= int(node['RequiredLevel']), f"{node['NodeId']} blocked at Lv.{level}")
            return level

        first = paths[route]
        settle(first[:7])
        if mask & 1:
            settle([upstream.HIDDEN])  # C1 phase two, before boss clear
        settle(first[7:])
        require(gross == 1880 + (mask & 1) * 80, f'{route} C1 payout')
        for key in paths['standard']:  # actual visits after shortcut: XP cannot repeat
            grant(key)
        node_id = 'C2-01'
        while node_id != 'ENDGAME_TRIAL':
            node = nodes[node_id]
            chapter = int(node_id[1])
            level = gate(node)
            before = xp
            keys = node['RewardIds'].split('|')
            if node_id == 'C3-04':
                pre_boss.add(xp)
                require(xp < thresholds[59] <= xp + int(ledger[keys[0]]['XP']), 'skyfall timing')
            settle(keys)
            if node['EncounterKind'] == 'branch':
                other = nodes[node_id[:3] + ('A' if node_id.endswith('B') else 'B')]
                paid = gross
                for key in other['RewardIds'].split('|'):
                    grant(key)
                require(gross == paid, f'{node_id} second branch paid')
            if count == 1:
                trace.append(dict(node=node_id, entry=level, exit=bisect_right(thresholds, xp),
                                  delta=xp-before, cumulative=xp))
            if node['Side'] and mask & (1 << (chapter-1)):
                side = nodes[node['Side']]
                gate(side)
                settle(side['RewardIds'].split('|'))
            choices = node['Next'].split('|')
            node_id = choices[0] if len(choices) == 1 or forks[chapter-2] == 'A' else choices[1]
        extras = {key for key in optional if mask & (1 << (int(key[1])-1))}
        require(owned == main | extras, 'wrong entitlement set')
        require(xp == cap and gross == cap + sum(optional[k] for k in extras), 'final XP')
        if not mask:
            no_hidden += 1
        for key in optional:  # late optional visits, even at level cap
            grant(key)
        require(owned == ledger.keys() and gross == cap + sum(optional.values()) and xp == cap,
                'late hidden payout')
    return dict(scope='draft XP only', upstream=upstream_summary, routes=count, noHidden=no_hidden,
                requiredXP=cap, optionalXP=sum(optional.values()), nominalMax=cap+sum(optional.values()),
                preC3BossXP=sorted(pre_boss), skyfallThreshold=thresholds[59], standardAAA=trace)


if __name__ == '__main__':
    try:
        print(json.dumps(validate(load()), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, csv.Error, OSError) as exc:
        sys.exit(f'ERROR: {exc}')
