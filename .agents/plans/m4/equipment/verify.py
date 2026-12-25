"""Read-only M4 economy rehearsal. Optional --write replaces only our report.json."""
import argparse
import csv
import json
import re
from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = M4.parents[2]
CFG = ROOT / 'Config'


def check(condition, code, detail):
    if not condition:
        raise ValueError(f'{code}: {detail}')


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file)
        data = list(reader)
        check(data and len(set(reader.fieldnames)) == len(reader.fieldnames), 'CSV', path)
        for row in data:
            check(None not in row and None not in row.values(), 'CSV', path)
    return [{k: v.strip() for k, v in row.items()} for row in data]


def index(data, key='Id'):
    result = {r[key]: r for r in data}
    check('' not in result and len(result) == len(data), 'DUPLICATE_KEY', key)
    return result


def parts(field):
    return field.split('|') if field else []


def parse(text, signed=False):
    result = Counter()
    for pair in parts(text):
        name, amount = pair.split(':')
        check(name and name not in result and (signed or int(amount) > 0), 'BAD_AMOUNT', pair)
        result[name] = int(amount)
    return result


def load():
    tables = {}
    for name in ('Item', 'Recipe', 'Modifier'):
        original = index(rows(CFG / f'{name}.csv'))
        extra = index(rows(HERE / f'{name}.delta.csv'))
        for key in original.keys() & extra.keys():
            diff = {k for k, v in original[key].items() if v != extra[key][k]}
            check(name == 'Item' and diff <= {'Slot', 'RecipeId'}, 'LEGACY_OVERWRITE', key)
        tables[name] = original | extra
    for name, key in [('Slot', 'Slot'), ('Preset', 'Id'), ('Ascension', 'Id'),
                      ('FirstClear', 'NodeId'), ('Comparison', 'Before')]:
        tables[name] = index(rows(HERE / f'{name}.csv'), key)
    c1 = M4 / 'chapter-encounters'
    regions = M4 / 'regions'
    tables['Routes'] = rows(c1 / 'chapter1-route-rewards.csv')
    tables['Rewards'] = index(rows(c1 / 'chapter1-experience-ledger.csv') +
                              rows(regions / 'experience-ledger.csv'), 'RewardId')
    tables['Nodes'] = index(rows(regions / 'nodes.csv'), 'NodeId')
    tables['Regions'] = index(rows(regions / 'regions.csv'), 'Chapter')
    tables['Levels'] = rows(M4 / 'progression/CharacterProgression.draft.csv')
    tables['Random'] = [row for row in rows(CFG / 'DropTable.csv') if row['Guarantee'] == '0']
    tables['Enhance'] = rows(CFG / 'Enhancement.csv')
    tables['World'] = index(rows(CFG / 'WorldInteractable.csv'))
    service = (ROOT / 'Assets/Scripts/Progression/ProgressionService.cs').read_text(encoding='utf-8-sig')
    tables['Capacity'] = int(re.search(r'InventoryCapacity\s*=\s*(\d+)', service)[1])
    return tables


def check_tables(t):
    items, recipes, slots, grants = (t[k] for k in ('Item', 'Recipe', 'Slot', 'FirstClear'))
    check(Counter(r['Group'] for r in slots.values()) == dict(weapon=1, armor=5, jewelry=3, special=3),
          'SLOT_GROUPS', list(slots))
    check([int(r['Level']) for r in t['Levels']] == list(range(1, 91)), 'LEVELS', '1..90')
    unlocks = {key: int(r['Level']) for r in t['Levels'] for key in parts(r['Unlocks'])}
    for slot in slots.values():
        flag, lv = slot['Unlock'], int(slot['Level'])
        if flag not in {'equipment.belt', 'equipment.earring'}:
            check(unlocks.get(flag, 1 if not flag else 0) == lv, 'SLOT_UNLOCK', slot)
    gear = {k for k, v in items.items() if v['Kind'] == 'equipment'}
    check(15 <= len(gear) <= 20 and len(t['Preset']) == 3, 'SCALE', len(gear))
    for key in gear:
        item = items[key]
        check(item['Slot'] in slots and set(parts(item['EffectIds'])) <= t['Modifier'].keys(), 'BAD_GEAR', key)
        check(set(parse(item['BaseStats'], True)) <= {'Attack','MaxHp','MaxMp','Defense'}, 'BAD_STAT', key)
        check(not item['RecipeId'] or recipes[item['RecipeId']]['OutputItem'] == key, 'RECIPE_LINK', key)
    for p in t['Preset'].values():
        check(set(p) == {'Id','Name', *slots}, 'PRESET_SHAPE', p['Id'])
        for slot in slots:
            check(p[slot] in gear and items[p[slot]]['Slot'] == slot, 'PRESET_SLOT', (p['Id'], slot))
    core = {p[s] for p in t['Preset'].values() for s in slots}
    check(15 <= len(core) <= 20, 'CORE_COUNT', len(core))
    check(set(grants) == {f'C{c}-0{i}' for c in range(1,5) for i in range(1,5)}, 'REQUIRED_ONLY', list(grants))
    flags = set(unlocks)
    sources = {'worn_sword'}
    for node, g in grants.items():
        r = t['Rewards'][g['RewardId']]
        check(r['Required'] == '1' and r['RepeatPolicy'] == 'once' and r['Trigger'] == 'clear:' + node,
              'REWARD_LINK', node)
        stock = parse(g['Grants'])
        check(stock and stock.keys() <= items.keys(), 'GRANT_ITEM', node)
        sources.update(stock)
        for flag in parts(g['Blueprints']):
            check(flag not in flags, 'DUPLICATE_FLAG', flag)
            flags.add(flag)
    # Diagnose output cycles even before the narrower M2 material-kind constraint fires.
    edges = {r['OutputItem']: parse(r['MaterialCosts']) for r in recipes.values()}
    check(len(edges) == len(recipes), 'DUPLICATE_RECIPE', len(edges))

    def visit(name, path):
        check(name not in path, 'RECIPE_CYCLE', ' -> '.join(path + [name]))
        for dep in edges.get(name, {}):
            visit(dep, path + [name])

    for name in edges:
        visit(name, [])
    for r in [*recipes.values(), *t['Ascension'].values()]:
        if 'OutputItem' in r:
            check(r['GoldCost'] == '0' and r['Repeatable'] == '0' and r['OutputItem'] in gear and
                  items[r['OutputItem']]['RecipeId'] == r['Id'], 'RECIPE', r['Id'])
        else:
            check(r['Item'] in gear and int(r['ToRank']) == int(r['FromRank']) + 1, 'RANK', r['Id'])
        check(not r['UnlockFlag'] or r['UnlockFlag'] in flags, 'NO_BLUEPRINT', r['Id'])
        costs = parse(r['MaterialCosts'])
        check(costs and all(items.get(k, {}).get('Kind') == 'material' for k in costs), 'COST_TYPE', r['Id'])
    for m in (k for k in items if k not in gear):
        check(m in sources, 'NO_SOURCE', m)
    for g in gear:
        check(g in sources or g in edges or any(r['Entry'] == g for r in t['Random']), 'NO_SOURCE', g)
    return core


def power(t, ids, rank=0):
    stats, fx = Counter(), Counter()
    for key in ids:
        row = t['Item'][key]
        stats.update(parse(row['BaseStats'], True))
        for mod in parts(row['EffectIds']):
            m = t['Modifier'][mod]
            effect = m['Operation'] + m['Condition']
            fx[effect] = min(int(m['Cap']), fx[effect] + int(m['Value']))
    for r in t['Ascension'].values():
        if r['Item'] in ids and int(r['ToRank']) <= rank:
            stats['Attack'] += int(r['AttackDelta'])
    return dict(stats=stats, effects=fx)


def rehearse(t, route, branches, capacity, rank_limit=2):
    stock, earned, spent = Counter(), Counter(), Counter()
    inventory = {'worn_sword': 'item_0001'}
    flags, done, claimed = set(), set(), set()
    rank, xp, level, drops = 0, 0, 1, 0
    snapshots, comparisons, crafted = [], [], {}
    items, levels = t['Item'], t['Levels']

    def grant(key):
        check(key not in inventory, 'DUPLICATE_GEAR', key)
        inventory[key] = f'item_{len(inventory)+1:04d}'

    def spend(cost):
        check(stock >= cost, 'SHORTAGE', cost - stock)
        stock.subtract(cost)
        spent.update(cost)

    def require(key, slot):
        check(key in inventory, 'NOT_OBTAINED', f'{route}: {key}, Lv.{level}, stock={+stock}')
        item = items[key]
        check(slot == item['Slot'] and level >= max(int(item['RequiredLevel']), int(t['Slot'][slot]['Level'])),
              'CANNOT_EQUIP', (key, slot, level))

    def compare(node):
        r = t['Comparison'][node]
        for name in parts(r['Presets']):
            p = t['Preset'][name]
            common = parts(r['CommonSlots'])
            check(r['Slot'] not in common and len(common) == len(set(common)), 'OVERLAP', node)
            for slot in common:
                require(p[slot], slot)
            attacks = []
            for side in ('Lower','Recommended'):
                key = r[side]
                require(key, r['Slot'])
                target = int(r[side+'Rank'])
                check(target <= rank, 'NOT_UPGRADED', key)
                build = power(t, [key, *(p[s] for s in common)], target)
                attacks.append(int(levels[level-1]['BaseAttack']) + build['stats']['Attack'])
            lower, recommended = attacks
            gap = 100 * (recommended-lower) / lower
            check(15 <= gap <= 25, 'POWER_GAP', (node, name, gap))
            comparisons.append(dict(before=node, level=level, preset=name, lowAttack=lower,
                                    recommendedAttack=recommended, gapPercent=round(gap, 2)))

    def settle(reward, direct):
        nonlocal level, xp, rank, drops
        r = t['Rewards'][reward]
        check(reward not in claimed and r['Required'] == '1' and r['RepeatPolicy'] == 'once', 'ONCE', reward)
        claimed.add(reward)
        node = r['Trigger'][6:] if direct and r['Trigger'].startswith('clear:') else ''
        if node:
            if node.endswith('-04') and rank_limit == 2:
                compare(node)
            g = t['FirstClear'][node]
            check(g['RewardId'] == reward, 'CLEAR_MISMATCH', reward)
            flags.update(parts(g['Blueprints']))
            for key, qty in parse(g['Grants']).items():
                if items[key]['Kind'] == 'material':
                    stock[key] += qty
                    earned[key] += qty
                else:
                    check(qty == 1, 'ITEM_STACK', key)
                    grant(key)
            if g['OptionalPool']:
                pool = [d for d in t['Random'] if d['Room'] == g['OptionalPool'] and float(d['Weight']) > 0]
                check(pool and all(d['FirstClearOnly'] == '1' for d in pool), 'BAD_POOL', node)
                # Worst bag use, never credit its contents toward any guarantee.
                drops += max([int(d['Quantity']) for d in pool if d['Entry'] in items and
                              items[d['Entry']]['Kind'] == 'equipment'] or [0])
        xp += int(r['XP'])
        while level < 90 and xp >= sum(int(row['ExpToNext']) for row in levels[:level]):
            level += 1
            flags.update(parts(levels[level-1]['Unlocks']))
        for key, recipe in t['Recipe'].items():
            output = recipe['OutputItem']
            cost = parse(recipe['MaterialCosts'])
            if key in done or (recipe['UnlockFlag'] and recipe['UnlockFlag'] not in flags):
                continue
            if int(items[output]['RequiredLevel']) <= level and stock >= cost:
                spend(cost)
                done.add(key)
                grant(output)
                crafted[output] = reward
        for step in t['Ascension'].values():
            if rank < rank_limit and rank == int(step['FromRank']) and step['UnlockFlag'] in flags:
                require(step['Item'], items[step['Item']]['Slot'])
                check(level >= int(step['RequiredLevel']), 'RANK_LEVEL', step['Id'])
                spend(parse(step['MaterialCosts']))
                rank = int(step['ToRank'])
                crafted[step['Id']] = reward
        check(len(inventory) + drops <= capacity, 'FULL_BAG', (reward, len(inventory) + drops, capacity))
        if node.endswith('-04'):
            snapshots.append(dict(after=node, level=level, earned=+earned, spent=+spent,
                                  remaining=+stock, instances=len(inventory), maxOptional=drops, rank=rank))

    path = sorted((r for r in t['Routes'] if r['Route'] == route), key=lambda r: int(r['Step']))
    check(len(path) == 9, 'C1_PATH', route)
    for row in path:
        if row['Step'] == '3' and route != 'standard':
            fix = t['World'][route]
            spend(Counter({fix['RequirementValue']: int(fix['RequirementAmount'])}))
        settle(row['RewardId'], row['GrantMode'] == 'direct')
    check(level == 10 and xp == 1880, 'C1_EXIT', xp)
    for chapter, branch in enumerate(branches, start=2):
        area = t['Regions'][f'C{chapter}']
        check(level == int(area['EntryLevel']), 'ENTRY', chapter)
        path = [f'C{chapter}-{step}' for step in ('01','02',branch,'03','04')]
        for i, node in enumerate(path):
            row = t['Nodes'][node]
            check(row['AreaId'] == area['AreaId'] and level >= int(row['RequiredLevel']), 'NODE', node)
            if i:
                check(node in parts(t['Nodes'][path[i-1]]['Next']), 'EDGE', node)
            for reward in parts(row['RewardIds']):
                settle(reward, True)
        check(level == int(area['ExitLevel']), 'EXIT', chapter)
    check(xp == 76433 and done == t['Recipe'].keys() and rank == rank_limit, 'INCOMPLETE', (xp, done, rank))
    builds = {}
    for p in t['Preset'].values():
        for slot in t['Slot']:
            require(p[slot], slot)
        refs = {s: inventory[p[s]] for s in t['Slot']}
        builds[p['Id']] = dict(instances=refs, **power(t, [p[s] for s in t['Slot']], rank))
    check(len({json.dumps(b['effects'], sort_keys=True) for b in builds.values()}) == 3, 'IDENTICAL_BUILDS', builds)
    check(+earned == spent + stock and not (-stock), 'BALANCE', stock)
    return dict(xp=xp, earned=earned, spent=spent, remaining=+stock, milestones=snapshots, crafted=crafted,
                instances=len(inventory), maxBag=len(inventory)+drops, builds=builds, comparisons=comparisons)


def audit(t):
    core = check_tables(t)
    examples = {}
    routes = ('standard','bridge','clock')
    runs = 0
    for route in routes:
        for branches in product('AB', repeat=3):
            result = rehearse(t, route, branches, 24)
            check(result == examples.setdefault(route, result), 'BRANCH_DRIFT', branches)
            runs += 1
    sample = deepcopy(examples['standard'])
    for other in examples.values():
        check(other['builds'] == sample['builds'] and other['comparisons'] == sample['comparisons'],
              'C1_DRIFT', 'presets or power')
    # Reserve the entire old crafting line before any success or loss roll.
    reserve = sum((parse(t['Recipe'][r]['MaterialCosts']) for r in
                   ('tempered_blade','ashguard_mail','reckless_boots')), Counter())
    first = parse(t['FirstClear']['C1-01']['Grants'])
    attempt = parse(t['Enhance'][0]['MaterialCosts'])
    check(first >= reserve and not first - reserve >= attempt, 'RESERVE', reserve)
    optional = sum((parse(r['MaterialCosts']) for r in t['Enhance']), Counter())
    check(all(e['remaining'] >= optional for e in examples.values()), 'OPTIONAL_BUDGET', optional)
    for rank in (0,1):
        lower = rehearse(t, 'bridge', 'AAA', 24, rank)
        for p in sample['builds']:
            check(lower['builds'][p]['instances'] == sample['builds'][p]['instances'], 'LOST_INSTANCE', p)
    for other in examples.values():
        for k in ('builds','crafted','comparisons'):
            other.pop(k, None)
    return dict(routes=runs, core=sorted(core), equipment=sum(r['Kind']=='equipment' for r in t['Item'].values()),
                slots=len(t['Slot']), recipes=len(t['Recipe']), capacityCurrent=t['Capacity'],
                capacityDraft=24, optionalEnhancement=t['Enhance'], oneAttemptEach=optional,
                reservedOnFirstClear=reserve, examples=examples,
                comparisons=sample['comparisons'], builds=sample['builds'], craftedOnStandard=sample['crafted'])


def counterexamples(t):
    rejected = {}

    def reject(label, code, change, capacity=24):
        bad = deepcopy(t)
        change(bad)
        try:
            check_tables(bad)
            rehearse(bad, 'standard', 'AAA', capacity)
            rehearse(bad, 'bridge', 'BBB', capacity)
        except ValueError as e:
            check(str(e).startswith(code + ':'), 'UNEXPECTED_ERROR', e)
            rejected[label] = str(e)
            return
        raise ValueError(f'FALSE_POSITIVE: {label}')

    def no_gate(d):
        d['Item']['gatebreaker_edge']['RecipeId'] = ''
        d['Recipe'].pop('gatebreaker_edge')

    def cycle(d):
        d['Recipe']['gatebreaker_edge']['MaterialCosts'] = 'echo_charm:1'
        d['Recipe']['echo_charm']['MaterialCosts'] = 'gatebreaker_edge:1'

    reject('originalGatebreaker', 'NO_SOURCE', no_gate)
    reject('twoRecipes', 'RECIPE_CYCLE', cycle)
    reject('missingBlueprint', 'NO_BLUEPRINT', lambda d: d['FirstClear']['C2-04'].update(Blueprints=''))
    reject('sealsSpentTwice', 'NOT_OBTAINED', lambda d: d['FirstClear']['C1-04'].update(
        Grants='gate_shard:1|tower_seal:1|windstep_boots:1|watchman_blade:1'))
    reject('shortcutNoWood', 'NOT_OBTAINED', lambda d: d['FirstClear']['C1-01'].update(
        Grants='iron_ore:6|ash_wood:4|bell_cord:1'))
    reject('currentCapacity', 'FULL_BAG', lambda d: None, t['Capacity'])
    reject('hugeGap', 'POWER_GAP', lambda d: d['Ascension']['moon_temper'].update(AttackDelta='90'))
    return rejected


def legacy(t, old, capacity, disk_ok=True):
    """Candidate supplement AFTER legacy floor evidence mapping; no original rewards reissued."""
    if 'equipment:m4:v1' in old['claims']:
        return 'already', old
    p = deepcopy(old)
    for preset in p['presets']:
        if 'accessory' in preset:
            check('necklace' not in preset, 'LEGACY_COLLISION', preset)
            preset['necklace'] = preset.pop('accessory')
    for item in p['inventory'].values():
        item.setdefault('rank', 0)
    owned = {entry['id'] for entry in p['inventory'].values()}
    target = Counter()
    for floor, node, recipes in [('floor:1','C1-01',['tempered_blade','ashguard_mail','reckless_boots']),
                                 ('floor:3','C1-04',['gatebreaker_edge','echo_charm','duelist_charm'])]:
        if floor not in p['claims']:
            continue
        g = t['FirstClear'][node]
        p['flags'].update(parts(g['Blueprints']))
        for key, n in parse(g['Grants']).items():
            if t['Item'][key]['Kind'] == 'equipment' and key not in owned:
                if len(p['inventory']) >= capacity:
                    return 'full', old
                p['sequence'] += 1
                ref = f"item_{p['sequence']:04d}"
                check(ref not in p['inventory'], 'LEGACY_SEQUENCE', ref)
                p['inventory'][ref] = dict(id=key, enhancement=0, rank=0)
                owned.add(key)
        for key in recipes:
            r = t['Recipe'][key]
            if r['OutputItem'] not in owned:
                check(key not in p['recipes'], 'ORPHAN_RECIPE', key)
                target.update(parse(r['MaterialCosts']))
    # Repair only deficits for unowned products. No cord, rolls, XP or old recipe reset.
    p['materials'].update(target - p['materials'])
    p['claims'].add('equipment:m4:v1')
    return ('ok', p) if disk_ok else ('write_failed', old)


def compatibility(t):
    # Synthetic full inventory: never trim instance IDs to make a grant fit.
    base = dict(inventory={f'item_{i:04d}': dict(id='worn_sword', enhancement=1) for i in range(1,21)},
                sequence=20, flags=set(), recipes={'tempered_blade'}, materials=Counter(),
                claims={'floor:1','floor:3','route:sentry_route'},
                presets=[dict(weapon='item_0001',accessory='item_0002'),dict(weapon='item_0003')])
    base['inventory']['item_0001']['id'] = 'tempered_blade'
    base['inventory']['item_0002'] = dict(id='duelist_charm', enhancement=0)
    initial = deepcopy(base)
    check(legacy(t,base,21) == ('full', initial), 'PARTIAL_GRANT', 21)
    check(legacy(t,base,48,False) == ('write_failed', initial), 'PARTIAL_SAVE', 48)
    status, p = legacy(t,base,48)
    check(base == initial and status == 'ok' and len(p['inventory']) == 22, 'MIGRATION', status)
    check(p['materials'] == Counter(iron_ore=4,ash_wood=4,tower_seal=1,gate_shard=1), 'SUPPLEMENT', p['materials'])
    check(p['presets'][0]['necklace'] == 'item_0002' and p['inventory']['item_0001']['enhancement'] == 1 and
          p['claims'] >= base['claims'] and legacy(t,p,48) == ('already',p), 'LOST_RIGHTS', 'migration')
    unknown = deepcopy(base)
    unknown['claims'].clear()
    _, untouched = legacy(t,unknown,48)
    check(not untouched['materials'] and len(untouched['inventory']) == 20, 'NO_EVIDENCE', 'floor')
    return dict(fixture='synthetic', original=20, after=22, granted=p['materials'], fullRollback=True,
                failedWriteRollback=True, replay='already', unknownFloor='no grants', draftLegacyCapacity=48)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    tables = load()
    report = audit(tables)
    report['rejected'] = counterexamples(tables)
    report['legacy'] = compatibility(tables)
    text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    path = HERE / 'report.json'
    if args.write:
        path.write_text(text, encoding='utf-8')
    else:
        check(path.read_text(encoding='utf-8') == text, 'STALE_REPORT', path)
    print('PASS', {key: report[key] for key in ('routes','equipment','slots','recipes')},
          'core:', len(report['core']), 'negative:', len(report['rejected']))
