"""Four-chapter economy projection. Reads existing C# journey evidence, never opens a save."""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import product
from pathlib import Path
import argparse, csv, hashlib, io, json, re, struct, sys

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = M4.parents[2]
DATA = M4 / 'data-bridge/candidate'
SRC = ROOT / 'Assets/Scripts'
sources = {}


def read(path):
    text = path.read_text(encoding='utf-8-sig')
    sources[path.relative_to(ROOT).as_posix()] = hashlib.sha256(text.encode()).hexdigest()
    return text


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def rows(name, folder=DATA / 'Config'):
    return [{k: v.strip() for k, v in row.items()}
            for row in csv.DictReader(io.StringIO(read(folder / (name + '.csv'))))]


def index(name, key='Id', folder=DATA / 'Config'):
    data = rows(name, folder)
    result = {r[key]: r for r in data}
    require(len(data) == len(result), f'Duplicate key in {name}')
    return result


def parts(spec):
    return spec.split('|') if spec else []


def parse(spec):
    return Counter({key: int(n) for key, n in (s.split(':') for s in parts(spec))})


def pack(counts):
    return '|'.join(f'{k}:{counts[k]}' for k in sorted(counts) if counts[k])


def csv_text(data):
    buf = io.StringIO()
    out = csv.DictWriter(buf, fieldnames=data[0].keys(), lineterminator='\n')
    out.writeheader()
    out.writerows(data)
    return buf.getvalue()


items = index('Item')
clear = index('FirstClear', 'NodeId')
grants = {k: parse(r['Grants']) for k, r in clear.items()}
recipes = index('Recipe', 'OutputItem')
ranks = index('Ascension')
slots = index('Slot', 'Slot')
presets = index('Preset')
prices = index('Enhancement', 'ToLevel')
costs = {int(k): parse(r['MaterialCosts']) for k, r in prices.items()}
shared = set().union(*costs.values())
materials = [k for k, v in items.items() if v['Kind'] == 'material']
world = index('WorldInteractable')
ledger = index('ExperienceLedger', 'RewardId', DATA / 'Planning')
nodes = index('Node', 'NodeId', DATA / 'Planning')
routes = defaultdict(list)
for r in rows('RouteC1', DATA / 'Planning'):
    routes[r['Route']].append(r)
levels = rows('CharacterProgression')
xp_thresholds, unlocks = [0], {}
for r in levels:
    if int(r['ExpToNext']):
        xp_thresholds.append(xp_thresholds[-1] + int(r['ExpToNext']))
    for flag in parts(r['Unlocks']):
        unlocks[flag] = int(r['Level'])
options = index('options', 'Variant', HERE)
report = json.loads(read(M4 / 'journey/report.json'))
plans = json.loads(read(M4 / 'journey/routes.json'))
branches = {p['template']: p['branches'] for p in plans['runs']}
default_seed = plans['seed']
evidence = {p['template']: p for p in report['runs']}
sources_to_check = ['profile-join/assemble.py', 'profile-join/profile.patch', 'workshop/workshop.patch',
                    'c1-grants/grants.patch', 'regional-claims/regional-claims.patch',
                    'regional-claims/v3-capacity.patch', 'journey/Journey.cs', 'save-v3/save-v3.patch',
                    'claim/ChapterClaims.cs', 'settlement/settlement.patch']
code = {name: read(M4 / name) for name in sources_to_check}
for name in ['Progression/ProgressionService.cs', 'Progression/DeterministicRng.cs',
             'Adventure/M3TownGame.cs', 'Progression/ProfileModels.cs']:
    code[name] = read(SRC / name)
capacity = int(re.search(r'DefaultCapacity = (\d+);', code['save-v3/save-v3.patch'])[1])
legacy_add = int(re.search(r'checked\(count \+ (\d+)\)', code['save-v3/save-v3.patch'])[1])
salts = {int(r['Layer']): int(r['SeedSalt']) for r in rows('DungeonRoom')}
pools = defaultdict(list)
for r in rows('DropTable'):
    if r['Guarantee'] == '0':
        require(r['FirstClearOnly'] == '1' and r['EntryKind'] == 'item', r)
        pools[int(r['Room'])].append(r)


def validate():
    require(report['ok'] and report['seed'] == default_seed and set(presets) == set(evidence) == set(branches), 'Journey inputs')
    require(len(clear) == 16 and len(slots) == 12 and len(recipes) == 14 and len(ranks) == 2, 'Revisit content scope')
    require(all(r['Repeatable'] == '0' and r['GoldCost'] == '0' for r in recipes.values()), 'Recipe currency')
    require(all(r['GoldCost'] == '0' and r['FailureLoss'] == 'materials_only' for r in prices.values()), 'Enhancement cost')
    require(all(not set(parse(r['MaterialCosts'])) & shared for r in ranks.values()), 'Rank competes with enhancement; review reserve')
    for name, key in [('FirstClear', 'NodeId'), ('Preset', 'Id'), ('Ascension', 'Id'), ('Slot', 'Slot')]:
        require(index(name, key, M4 / 'equipment') == index(name, key), f'{name} differs from equipment draft')
    for name in ('Recipe', 'Item'):
        merged = index(name, 'Id', ROOT / 'Config') | index(name + '.delta', 'Id', M4 / 'equipment')
        require(merged == index(name), f'Data bridge differs from merged {name}')
    for name in ('Enhancement', 'DropTable', 'DungeonRoom'):
        require(rows(name, ROOT / 'Config') == rows(name), f'Review {name} bridge changes')
    for node, row in clear.items():
        require(ledger[row['RewardId']]['Trigger'] == 'clear:' + node, node)
        require(node.startswith('C1') or not row['OptionalPool'], 'Regional pools not supported')
    for v, row in options.items():
        require(not row['Node'] or row['Node'] in clear, v)
        require(all(k in shared and n >= 0 for k, n in parse(row['ExtraGrants']).items()), v)
        require(not row['ChanceTo2'] or 0 <= float(row['ChanceTo2']) <= 1, v)
    for c in '234':
        require(nodes[f'C{c}-A']['RewardIds'] == nodes[f'C{c}-B']['RewardIds'], f'C{c} split economics')


# SplitMix64, followed by the same float32 weighted draw as C1 FirstWin.TryGrant/PickDrop.
def next64(seed):
    mask = (1 << 64) - 1
    x = (seed + 0x9E3779B97F4A7C15) & mask
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & mask
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & mask
    return x ^ (x >> 31)


def f32(x):
    return struct.unpack('f', struct.pack('f', x))[0]


def draw(seed, count, pool):
    n = next64(seed + count * 104729 + salts[pool] + pool * 7919) % 1000000
    total = 0
    for r in pools[pool]:
        total = f32(total + f32(float(r['Weight'])))
    roll = f32(f32(n / 1000000) * total)
    for r in pools[pool]:
        w = f32(float(r['Weight']))
        if roll < w:
            break
        roll = f32(roll - w)
    return r['Entry'], int(r['Quantity'])


def pool_order(route):
    return [int(clear[r['Trigger'][6:]]['OptionalPool']) for r in routes[route] if r['Trigger'].startswith('clear:')]


def draws(seed, route):
    return tuple(draw(seed, i, p) for i, p in enumerate(pool_order(route))) if seed is not None else ()


def reserve(stock, owned):
    need = Counter()
    for item, recipe in recipes.items():
        if item not in owned:
            need.update({k: n for k, n in parse(recipe['MaterialCosts']).items() if k in shared})
    return stock & need


def schedule(route, branch):
    # A route survey pays four XP rows in one transaction. No encounter, no optional draw.
    for trigger in dict.fromkeys(r['Trigger'] for r in routes[route]):
        yield 1, trigger, [r['RewardId'] for r in routes[route] if r['Trigger'] == trigger]
    for ch, pick in enumerate(branch, 2):
        for suffix in ['01', '02', pick, '03', '04']:
            for key in parts(nodes[f'C{ch}-{suffix}']['RewardIds']):
                yield ch, ledger[key]['Trigger'], [key]


def gear_at(node, template, route):
    # Same preparation windows as Journey.Prepare, moving the skipped windows immediately before C1-04.
    plan = presets[template] if template != 'all' else presets['chase']
    chase = template in ('chase', 'all')
    start = 'C1-02' if route == 'standard' else 'C1-04'
    mail = 'C1-03' if route == 'standard' else 'C1-04'
    if node == start and chase:
        yield from ['tempered_blade', 'reckless_boots']
    if node == mail:
        yield 'ashguard_mail'
    if node == 'C2-01':
        if template == 'all':
            yield from ['gatebreaker_edge', 'echo_charm', 'duelist_charm']
        else:
            yield from [plan[slot] for slot in ('weapon', 'boots', 'necklace')]
    yield from {'C2-02': ['pit_shoulders', plan['bottom']], 'C2-03': [plan['belt']],
                'C2-04': [plan['bracelet'], plan['shoulder']], 'C3-03': [plan['ring']],
                'C3-04': ['rift_temper'], 'C4-02': [plan['sub_equipment']],
                'C4-03': [plan['magic_stone']], 'C4-04': ['moon_temper'],
                'ENDGAME_TRIAL': [plan['earring']]}.get(node, [])


def chance(variant, target):
    override = options[variant]['ChanceTo2'] if target == 2 else None
    return float(override or prices[str(target)]['SuccessChance'])


@lru_cache(None)
def project(route, template, bonus, variant='base', forge_seed=None):
    """Track committed balances. Base +0; optional policy upgrades the final weapon after each close from C2."""
    branch = branches.get(template, 'AAA')
    stock, owned = Counter(), ['worn_sword']
    flags, receipts = set(), set()
    worn = {}
    operations, checkpoints, snapshots = [], [], []
    xp = rank = requests = battles = enhancement = 0
    level = 1

    def gain(bundle, source):
        for item, qty in bundle.items():
            if item in materials:
                stock[item] += qty
                account[source][item] += qty
            else:
                owned.extend([item] * qty)
                account[source + 'Equip'][item] += qty
        require(len(owned) <= capacity, f'Capacity {route} {template} {node}')

    def spend(cost, kind):
        require(cost <= stock, f'{route} {template} {node}: {kind} lacks {cost-stock}')
        stock.subtract(cost)
        account[kind].update(cost)

    def prepare(node):
        nonlocal rank, requests
        for key in gear_at(node, template, route):
            if key in ranks:
                r = ranks[key]
                require(r['Item'] in owned and rank == int(r['FromRank']) and level >= int(r['RequiredLevel'])
                        and r['UnlockFlag'] in flags, f'Rank unavailable at {node}')
                spend(parse(r['MaterialCosts']), 'Ascend')
                rank = int(r['ToRank'])
                operations.append(f'{node}:ascend:{key}')
                requests += 1
                continue
            item = items[key]
            require(level >= max(int(item['RequiredLevel']), int(slots[item['Slot']]['Level'])), f'{node}: {key} level')
            if key not in owned:
                r = recipes[key]
                flag = r['UnlockFlag']
                require(not flag or flag in flags or unlocks.get(flag, 999) <= level, f'{node}: {flag}')
                spend(parse(r['MaterialCosts']), 'Craft')
                owned.append(key)
                require(len(owned) <= capacity, f'Capacity for {key}')
                account['Created'][key] += 1
                operations.append(f"{node}:craft:{r['Id']}")
                requests += 1
            if worn.get(item['Slot']) != key:
                worn[item['Slot']] = key
                operations.append(f'{node}:equip:{key}:item_{owned.index(key)+1:04d}')

    events = list(schedule(route, branch))
    for ch in range(1, 5):
        account = defaultdict(Counter)
        opening = stock.copy()
        tries = []
        for chapter, trigger, keys in events:
            if chapter != ch:
                continue
            node = trigger.split(':')[1]
            if trigger.startswith('clear:'):
                prepare(node)
                require(keys == [clear[node]['RewardId']], node)
                gain(grants[node], 'Fixed')
                if options[variant]['Node'] == node:
                    gain(parse(options[variant]['ExtraGrants']), 'Fixed')
                if clear[node]['OptionalPool'] and bonus:
                    key, n = bonus[battles]
                    gain({key: n}, 'Random')
                flags.update(parts(clear[node]['Blueprints']))
                battles += 1
            elif trigger == 'claim:route_survey':
                w = world[route]
                spend(Counter({w['RequirementValue']: int(w['RequirementAmount'])}), 'Repair')
                requests += 1
            for key in keys:
                require(key not in receipts and ledger[key]['Required'] == '1', key)
                receipts.add(key)
                xp += int(ledger[key]['XP'])
                level = bisect_right(xp_thresholds, xp)
                checkpoints.append((key, level, xp))
            requests += 1
        if ch == 4:
            prepare('ENDGAME_TRIAL')
        if forge_seed is not None and ch >= 2:
            require(presets[template]['weapon'] in owned, 'Final weapon not ready')
            while enhancement < 3:
                target = enhancement + 1
                if not costs[target] <= stock - reserve(stock, owned):
                    break
                # Projection only: M3TownGame.EnhanceSelected seed, journey-style no request ID on Equip.
                s = forge_seed + requests * 104729 + battles * 7919
                good = (next64(s) & 0xffffff) / 16777216 < f32(chance(variant, target))
                spend(costs[target], 'Enhance')
                tries.append(f"+{target}:{'ok' if good else 'fail'}@{s}")
                requests += 1
                enhancement += int(good)
        kept = reserve(stock, owned)
        budget = Counter({k: stock[k] - kept[k] for k in shared})
        for k in materials:
            earned = sum(account[kind][k] for kind in ['Fixed', 'Random'])
            used = sum(account[kind][k] for kind in ['Craft', 'Ascend', 'Repair', 'Enhance'])
            require(opening[k] + earned - used == stock[k] >= 0, f'Ledger mismatch: {k}')
        snapshots.append(dict(Chapter=f'C{ch}', XP=xp, Level=level, Opening=pack(opening),
            **{kind: pack(account[kind]) for kind in ['Fixed', 'Random', 'Repair', 'Craft', 'Ascend', 'Enhance']},
            Closing=pack(stock), Reserved=pack(kept), ForgeFree=pack(budget), FixedEquip=pack(account['FixedEquip']),
            RandomEquip=pack(account['RandomEquip']), CraftedEquip=pack(account['Created']),
            Occupied=len(owned), Spares=capacity-len(owned), Duplicates=len(owned)-len(set(owned)),
            ShoulderRank=rank, WeaponPlus=enhancement, Attempts='|'.join(tries)))
    needed = set(p[slot] for k, p in presets.items() if template in (k, 'all') for slot in slots)
    require(not needed.difference(owned) and rank == 2 and level == 90 and len(receipts) == 36, 'Missing goal')
    if route == 'standard' and template != 'all':
        e = evidence[template]
        require(checkpoints == [(t['key'], t['level'], t['xp']) for t in e['checkpoints']], 'XP drift')
        if bonus == draws(default_seed, route) and forge_seed is None:
            ref = [s for s in e['operations'] if ':craft:' in s or ':ascend:' in s or ':equip:' in s and ':worn_sword:' not in s]
            require(operations == ref, f'{template}: journey operation/instance drift {operations} != {ref}')
    return snapshots


@lru_cache(None)
def distribution(free, variant, level=0):
    """Exact nominal success tree for repeated attempts until +3 or unaffordable."""
    target = level + 1
    stock = parse(free)
    if target not in costs or not costs[target] <= stock:
        return {level: Fraction(1)}
    remain = pack(stock - costs[target])
    p = Fraction(str(chance(variant, target)))
    odds = defaultdict(Fraction)
    for value, next_level in [(p, target), (1-p, level)]:
        if value:
            for result, likelihood in distribution(remain, variant, next_level).items():
                odds[result] += value * likelihood
    return dict(odds)


def calculate():
    validate()
    snapshots, fixed, ranges, comparisons = [], [], [], []
    for route in routes:
        chains = list(product(*[[(r['Entry'], int(r['Quantity'])) for r in pools[p]] for p in pool_order(route)]))
        for template in [*presets, 'all']:
            for label, bonus in [('guarantee-only', ()), ('fixed-draw', draws(default_seed, route))]:
                for row in project(route, template, bonus):
                    snapshots.append(dict(C1Route=route, Preset=template, Scenario=label, **row))
            extrema = [project(route, template, b)[-1] for b in chains]
            baseline = project(route, template, ())[-1]
            ranges.append(dict(C1Route=route, Preset=template, Branches=branches.get(template, 'AAA'),
                DrawCombinations=len(chains), SlotsWithoutDraw=baseline['Occupied'],
                MinSlots=min(r['Occupied'] for r in extrema), MaxSlots=max(r['Occupied'] for r in extrema),
                MaxDuplicates=max(r['Duplicates'] for r in extrema),
                MinSpares=min(r['Spares'] for r in extrema)))
            for variant, opt in options.items():
                for mode, bonus in [('guarantee-only', ()), ('fixed-draw', draws(default_seed, route))]:
                    terminal = project(route, template, bonus, variant)[-1]
                    d = distribution(terminal['ForgeFree'], variant)
                    comparisons.append(dict(Variant=variant, C1Route=route, Preset=template,
                        Scenario=mode, FreeBudget=terminal['ForgeFree'],
                        NominalPlus1=f'{float(d.get(1, 0)):.6f}', NominalPlus2=f'{float(d.get(2, 0)):.6f}',
                        NominalPlus3=f'{float(d.get(3, 0)):.6f}'))
                    if template != 'all':
                        for seed in [default_seed+i for i in range(32)]:
                            trial_bonus = draws(seed, route) if bonus else ()
                            checkpoints = project(route, template, trial_bonus, variant, seed)
                            fixed.append(dict(Variant=variant, C1Route=route, Preset=template, Scenario=mode, Seed=seed,
                                WeaponPlus=checkpoints[-1]['WeaponPlus'],
                                Attempts=';'.join(f"{row['Chapter']}:{row['Attempts']}" for row in checkpoints if row['Attempts']),
                                Closing=checkpoints[-1]['Closing'], Reserved=checkpoints[-1]['Reserved'],
                                ForgeFree=checkpoints[-1]['ForgeFree'], Slots=checkpoints[-1]['Occupied']))
    old_drops = defaultdict(Counter)
    for r in rows('DropTable', ROOT / 'Config'):
        if r['Guarantee'] == '1' and r['FirstClearOnly'] == '1' and r['EntryKind'] == 'item':
            old_drops[int(r['Room'])][r['Entry']] += int(r['Quantity'])
    old_by_node = {'C1-01': 1, 'C1-02': 2, 'C1-04': 3}
    legacy_raw = Counter()
    for node, room in old_by_node.items():
        old = old_drops[room]
        delta = + (grants[node] - old)
        require(not (old - grants[node]), f'Legacy guaranteed refund assumption changed: {node}')
        legacy_raw.update(old + delta)
    require(legacy_raw == sum((grants[n] for n in old_by_node), Counter()), 'Legacy receipt top-up mismatch')
    legacy = legacy_raw - costs[1]  # completed old +1 spent this exact historical fee.
    legacy_need = sum((parse(recipes[item]['MaterialCosts']) for item in ('tempered_blade', 'ashguard_mail', 'reckless_boots')), Counter())
    require(legacy_need - legacy == Counter(iron_ore=1), 'Review legacy-shortcut +1 counterexample')
    by_route = {r['C1Route']: r for r in ranges if r['Preset'] == 'all'}
    require(by_route['standard']['MaxSlots'] == 22 and by_route['bridge']['MaxSlots'] == by_route['clock']['MaxSlots'] == 20,
            'Review capacity envelope')
    mint = Counter({(r['Variant'], r['C1Route'], r['Scenario'], r['WeaponPlus']): 0 for r in fixed})
    mint.update((r['Variant'], r['C1Route'], r['Scenario'], r['WeaponPlus']) for r in fixed)
    summary = dict(analysis='Prototype data projection cross-checked against existing C# journey evidence; no new battle run',
        combinations=sum(r['DrawCombinations'] for r in ranges), fixedRuns=len(fixed),
        newCapacity=capacity, oldFullCapacity=max(capacity, 20+legacy_add),
        oldFullWorstSlots=20+max(r['MaxSlots'] for r in ranges),
        legacyCompletedPlus1=dict(oldFixedDrops=pack(sum((old_drops[v] for v in (1, 2, 3)), Counter())),
            migratedFixedBundle=pack(legacy_raw), paidPlus1=pack(costs[1]), afterPlus1=pack(legacy),
            earlyChaseNeed=pack(legacy_need), missing=pack(legacy_need-legacy)),
        defaultDraw={r: list(draws(default_seed, r)) for r in routes},
        finalRankCounts=[dict(Variant=v, Route=r, Scenario=s, Plus=k, Count=n) for (v,r,s,k), n in sorted(mint.items())],
        inputSha256=dict(sorted(sources.items())))
    opt, = [r for r in options.values() if r['Status'] == 'recommend']
    delta = clear[opt['Node']].copy()
    delta['Grants'] += '|' + opt['ExtraGrants']
    return {'chapter-ledger.csv': csv_text(snapshots), 'slots.csv': csv_text(ranges),
            'enhancement-odds.csv': csv_text(comparisons), 'fixed-seeds.csv': csv_text(fixed),
            'FirstClear.recommended.delta.csv': csv_text([delta]),
            'evidence.json': json.dumps(summary, ensure_ascii=False, indent=2) + '\n'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh reviewed reports')
    write = parser.parse_args().write
    try:
        outputs = calculate()
        for file, content in outputs.items():
            path = HERE / file
            if write:
                path.write_text(content, encoding='utf-8', newline='\n')
            else:
                require(path.read_text(encoding='utf-8') == content, f'DRIFT: {file}; review inputs before --write')
    except (ValueError, KeyError, OSError) as err:
        print(err, file=sys.stderr)
        return 1
    print('OK: 96 chapter ledgers, 396 loot/build combinations, 2,304 fixed-seed enhancement projections')
    return 0


if __name__ == '__main__':
    sys.exit(main())
