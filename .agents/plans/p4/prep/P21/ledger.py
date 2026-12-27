"""Construct version-appropriate synthetic inputs and independently account for every field."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json

from oracle import costs, read, require, write

MATERIALS = ['iron_ore', 'ash_wood', 'gate_shard']
CREDIT = ['ore', 'wood', 'shard']
WEAPONS = ['worn_sword', 'watchman_blade', 'tempered_blade', 'gatebreaker_edge']
MISSING = ['ashguard_mail', 'reckless_boots']
EMPTY = dict(wins=0, rewarded=0, target='', found=[], bought=[], counters=[], faces=[], pending=[])


def text(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))


def digest(data):
    return sha256(data.encode()).hexdigest()


def counts(p):
    return Counter({m['itemId']: m['quantity'] for m in p['materials']})


def stacks(totals):
    return [dict(itemId=k, quantity=v) for k, v in totals.items() if v]


def new_item(n, item):
    return dict(instanceId=f'item_{n:04}', itemId=item, enhancement=0, rank=0)


def floors(seed):
    # Three old guaranteed payments consumed; no inventory or materials borrowed from G09.
    return dict(level=4, experience=0, gold=618, seed=103, encounterCounter=3, itemSequence=1,
                activePresetId='build_a', skills=seed['skills'][:4],
                features=['equipment.accessory', 'recipe.tempered_blade', 'weapon.enhancement.1'],
                claimedRewards=['floor:1', 'floor:2', 'floor:3'], processedRequests=['old:1'],
                inventory=[dict(instanceId='item_0001', itemId='worn_sword', enhancement=1)],
                materials=[], recipes=[], presets=[dict(id=f'build_{key}', name=key, weapon='item_0001',
                    top='', boots='', accessory='') for key in 'ab'],
                world=dict(landmarkChoice='unselected', questStage='arrival', worldFlags=[], openedRoutes=[],
                           teleports=[], discoveredEvents=[], claimedWorldRewards=[], facilities=[]))


def legacy(seed, version, level, full, stock):
    p = deepcopy(seed)
    if not full:
        p['echo'] = deepcopy(EMPTY)
    p['materials'] = stacks(Counter(iron_ore=1, ash_wood=2, gate_shard=1)) if stock else []
    p['features'] = [x for x in p['features'] if not x.startswith('weapon.enhancement.')]
    p['features'] += [f'weapon.enhancement.{x+1}' for x in range(level)]
    # Strongest weapon is not equipped. Two equal highs must never be added together.
    for i in p['inventory']:
        if i['itemId'] in WEAPONS:
            i['enhancement'] = [level, level, 0, max(0, level-1)][WEAPONS.index(i['itemId'])]
    p['processedRequests'] = [x for x in p['processedRequests'] if not x.startswith('forge:')]
    if version < 5:
        del p['echo'], p['refining']
    if version == 3:
        del p['weaponForge']
        missing = {i['instanceId'] for i in p['inventory'] if i['itemId'] in MISSING}
        p['inventory'] = [i for i in p['inventory'] if i['instanceId'] not in missing]
        p['recipes'] = [r for r in p['recipes'] if r['outputInstanceId'] not in missing]
        for preset in p['presets']:
            for slot in preset:
                if preset[slot] in missing:
                    preset[slot] = ''
    else:
        # Already migrated by an older build. Cap the outstanding voucher independently
        # from frozen historical costs. +1/+2 with a paid failure must resume for free.
        free = bool(full) and level in (1, 2)
        due = [(5, 2, 1), (4, 1, 1), (2, 0, 1), (0, 0, 0)][level + int(free)]
        bill = [max(0, n - counts(p)[k]) for k, n in zip(MATERIALS, due)]
        journal = [f'forge:{i+1}' for i in range(16 + level + int(free))]
        p['processedRequests'] += journal
        p['weaponForge'].update(level=level, requests=journal, guaranteed=free,
                                origin=4 if level == 3 else 3, **dict(zip(CREDIT, bill)))
    return p


def audit(folder, cases):
    table = folder / 'Config/Campaign'
    recipes = {r['id']: Counter(costs(r['materialCosts'])) for r in read(table / 'Recipes.csv')}
    fees = [Counter(costs(r['materialCosts'])) for r in read(table / 'Enhancements.csv')]
    require(len(recipes) == 14 and len(fees) == 3, 'review frozen economy')
    rows, matrix, actions = [], [], Counter()
    actual = [json.loads(s) for s in (folder / 'actual.jsonl').read_text(encoding='utf8').splitlines()]
    require({r['name'] for r in actual} == set(cases), 'missing or unrecognized input')
    for name, old in cases.items():
        events = [r for r in actual if r['name'] == name]
        version = int(name[1])
        initial = migrate(old, version, recipes, fees)
        expected = deepcopy(initial)
        pattern = [r['action'] for r in events]
        require(pattern[:3] == ['migration', 'reload', 'switch-back'] and pattern[-2:] == ['final', 'rollback'], name)
        require((len(events)-5) % 3 == 0, 'operation triples')
        for i in range(3, len(events)-2, 3):
            operation = pattern[i+1]
            require(pattern[i:i+3] == ['locked:'+operation, operation, 'replay:'+operation], 'order of operations')
        for i, event in enumerate(events):
            op, result = event['action'], event['result']
            real, voucher = Counter(), Counter()
            if op in MISSING + ['paid', 'free']:
                real, voucher = spend(expected, op, result, recipes, fees)
            elif op == 'rollback':
                require(result == 'RecoveredBackup', 'fallback')
                expected = initial
            elif op == 'final':
                final = deepcopy(expected)
                require(version == 2 or final['weaponForge']['origin'] == 4, 'unfinished legacy credit')
            state = json.loads(event['payload'])
            require(state == expected, (name, op, {k: (expected.get(k), state.get(k)) for k in set(state) | set(expected)
                                                 if expected.get(k) != state.get(k)}))
            actions[result] += 1
            f = state['weaponForge']
            def amounts(c):
                return '/'.join(str(c[m]) for m in MATERIALS)
            rows.append(dict(case=name, step=i, action=op, result=result, check='MATCH',
                             pay=amounts(real), redeem=amounts(voucher), stock=amounts(counts(state)),
                             credit='/'.join(str(f[k]) for k in CREDIT), tier=f['level'], free=int(f['guaranteed']),
                             seq=len(f['requests']), origin=f['origin'], payload=digest(event['payload'])))
        env = folder / 'fixtures' / (name+'.json')
        forge = initial['weaponForge']
        before = '/'.join(str(i['enhancement']) for i in old['inventory'] if i['itemId'] in WEAPONS)
        matrix.append(dict(case=name, oldVersion=version, sourceSha256=sha256(env.read_bytes()).hexdigest(),
            oldXP=f"{old['level']}+{old['experience']}", newXP=f"{initial['level']}+{initial['experience']}",
            oldWeapons=before, migratedTier=forge['level'], initialFree=int(forge['guaranteed']),
            initialCredit='/'.join(str(forge[k]) for k in CREDIT), afterTier=final['weaponForge']['level'],
            claims=len(initial['claimedRewards']), patterns=len(initial['echo']['bought']),
            reversed=sum(len(face['items']) for face in initial['echo']['faces']),
            operations=(len(events)-5)//3, blockedWrite='unchanged', original='read-only',
            crossSeat='unchanged', backup='restored', replayWithoutLocks='identical', first=digest(events[0]['payload']),
            final=digest(events[-2]['payload']), rollback=digest(events[-1]['payload'])))
    require(len(matrix) == 33 and actions['SaveFailed'] == actions['DuplicateRequest'] > 0, 'coverage')
    write(folder, 'cases.csv', matrix)
    write(folder, 'ledger.csv', rows)
    return dict(cases=len(cases), comparisons=len(rows), outcomes=actions, lockFreeReplay=actions['SaveFailed'],
                status='isolated synthetic migration only; no release build or ending run')


def spend(p, action, result, recipes, fees):
    forge = p['weaponForge']
    next_id = f"forge:{len(forge['requests'])+1}"
    forge['requests'].append(next_id)
    p['processedRequests'].append(next_id)
    if action in MISSING:
        require(result == 'Ok', action)
        bill = recipes[action]
        p['itemSequence'] += 1
        item = new_item(p['itemSequence'], action)
        p['inventory'].append(item)
        p['recipes'].append(dict(recipeId=action, outputInstanceId=item['instanceId']))
    else:
        free = forge['guaranteed']
        require(action == ('free' if free else 'paid'), 'unexpected fee')
        bill = Counter() if free else fees[forge['level']]
        require(result == 'Ok' or (not free and forge['level'] > 0 and result == 'EnhancementFailed'), 'forge outcome')
        forge['guaranteed'] = result != 'Ok'
        if not forge['guaranteed']:
            forge['level'] += 1
            p['features'].append('weapon.enhancement.' + str(forge['level']))
    # Fixed transaction order: spend overage above the remaining recipe reserve first.
    remaining = sum([recipes[k] for k in MISSING if not any(r['recipeId'] == k for r in p['recipes'])], Counter())
    inventory = counts(p)
    real = bill & (inventory - remaining)
    voucher = bill - real
    for k, m in zip(CREDIT, MATERIALS):
        forge[k] -= voucher[m]
        require(forge[k] >= 0, 'overdraw of ' + k)
    p['materials'] = stacks(inventory - real)
    if not remaining and forge['level'] == 3:
        forge['origin'] = 4
        require(not any(forge[k] for k in CREDIT), 'unspent voucher')
    return real, voucher


def fixtures(folder):
    seed = json.loads((folder / 'seed.v5.json').read_bytes())
    require(seed['checksum'] == digest(seed['payload']) and seed['version'] == 5, 'G09 seed')
    seed = json.loads(seed['payload'])
    cases = {'v2-floors': floors(seed)}
    for version in (3, 4, 5):
        for level, full, stock in product(range(4), range(2 if version == 5 else 1), range(2)):
            name = f'v{version}-L{level}-E{7*full}-S{stock}'
            cases[name] = legacy(seed, version, level, full, stock)
    inputs = folder / 'fixtures'
    inputs.mkdir()
    for name, p in cases.items():
        data = text(p)
        env = dict(format='dnf_pixel_save', version=int(name[1]), checksum=digest(data), payload=data)
        (inputs / (name + '.json')).write_bytes(text(env).encode())
    return cases


def migrate(old, version, recipes, fees):
    p = deepcopy(old)
    p.update(classId='swordsman', level=50)
    if version == 2:
        # 270 old XP + (60-60) + (120-90) + (280-120) = 460 = Lv5 + 40.
        p.update(level=5, experience=40, inventoryCapacity=24, itemSequence=3)
        p['features'].append('recipe.ashguard_mail')
        p['claimedRewards'] += ['c1_c01_clear', 'c1_c02_clear', 'c1_c04_boss']
        p['world']['worldFlags'] += ['chapter:C1:active', 'clear:C1-01', 'clear:C1-02', 'clear:C1-04']
        p['materials'] = stacks(Counter(iron_ore=3, ash_wood=5, tower_seal=2))
        p['inventory'][0]['rank'] = 0
        p['inventory'] += [new_item(2, 'windstep_boots'), new_item(3, 'watchman_blade')]
        p['presets'].append(dict(id='build_c', name='预设 C', weapon='', accessory=''))
        for preset in p['presets']:
            preset['necklace'] = preset.pop('accessory')
            for slot in 'top shoulder bottom belt boots bracelet ring sub_equipment magic_stone earring'.split():
                preset.setdefault(slot, '')
    if version < 5:
        p.update(echo=deepcopy(EMPTY), refining=dict(sources=1 if version == 2 else 15, crafted=0,
            slots=[dict(id=x['id'], front=0, back=0) for x in p['presets']]))
    if version < 4:
        level = max(i['enhancement'] for i in old['inventory'] if i['itemId'] in WEAPONS)
        salt = int.from_bytes(sha256(text(old).encode()).digest()[:8], 'little', signed=True)
        due = Counter()
        if version == 3:
            due = sum([recipes[k] for k in MISSING] + fees[level:], Counter()) - counts(p)
        p['weaponForge'] = dict(level=level, salt=salt, origin=2 if version == 2 else 3,
            requests=[], guaranteed=False, **{k: due[m] for m, k in zip(MATERIALS, CREDIT)})
    return p
