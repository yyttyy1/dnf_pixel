"""G13 test model only. In-memory receipts and synthetic item IDs, no save data."""
from copy import deepcopy
from itertools import product
from math import prod

from probe import ensure


def step(progress, roll):
    """roll in integer percentiles [0,99]; None turns off early drops."""
    ensure(type(progress) is int and 0 <= progress <= 5, 'invalid progress')
    ensure(roll is None or type(roll) is int and 0 <= roll < 100, 'invalid roll')
    n = progress + 1
    return 0 if n == 6 or (n >= 4 and roll is not None and roll < 25) else n


def budget():
    counts = {4: 0, 5: 0, 6: 0}
    for r4, r5 in product(range(100), repeat=2):
        progress = 0
        for i, r in enumerate([0, 0, 0, r4, r5, 99], 1):
            progress = step(progress, r)
            if progress == 0:
                counts[i] += 1
                break
    ensure(list(counts.values()) == [2500, 1875, 5625], 'distribution')
    three = {}
    for rolls in product(counts, repeat=3):
        total = sum(rolls)
        three[total] = three.get(total, 0) + prod(counts[key] for key in rolls)
    ensure(sum(three.values()) == 10**12, 'three-drop mass')
    mean = sum(i * n for i, n in counts.items()) / 10000
    return {'firstOutOf10000': counts, 'threeOutOf1e12': three, 'expectedWins': mean,
            'expectedThreeWins': 3 * mean, 'boundaries': examples()}


def examples():
    # Two invented target IDs allow a direction change without proposing a second real stone.
    pool = {'mock_A': 'skill_A', 'mock_B': 'skill_B', 'mock_A2': 'skill_A'}
    state = dict(progress=0, gear={}, sand=0, active=[None]*3, other=[None]*3, receipts={})
    cases = []

    def transact(key, action, arg=None, roll=None, write=True):
        before = deepcopy(state)
        if key in state['receipts']:
            return 'replay' if state['receipts'][key] == [action, arg] else 'mismatch'
        if action in ('echo', 'raid'):
            # Only a final, eligible manual win reaches this branch. The key is personal.
            before['progress'] = step(before['progress'], roll)
            if before['progress'] == 0:
                before['gear'][key] = 'mock_A'
        elif action == 'grind':
            if arg in before['active'] + before['other']:
                return 'bound'
            if arg not in before['gear']:
                return 'missing'
            del before['gear'][arg]
            before['sand'] += 1
        elif action == 'select':
            if arg not in pool:
                return 'wrong-pool'
            if not before['sand']:
                return 'insufficient'
            before['sand'] -= 1
            before['gear'][key] = arg
        else:
            return 'ineligible'
        before['receipts'][key] = [action, arg]
        if not write:
            return 'preview-or-abort'
        state.update(before)
        return 'ok'

    def test(expected, *args, **kwargs):
        before = deepcopy(state)
        result = transact(*args, **kwargs)
        ensure(result == expected and (result == 'ok' or before == state), str(args))
        cases.append([*args, result, state['progress'], len(state['gear']), state['sand']])

    for i in range(1, 19):
        key = f'run{i}/p1/stone'
        channel = 'echo' if i % 2 else 'raid'
        if i == 6:
            for item in ('practice', 'optional-elite', 'afk', 'loss', 'disconnect', 'midnight'):
                test('ineligible', key, item)
            test('preview-or-abort', key, channel, write=False)
        test('ok', key, channel)
        ensure(state['progress'] == i % 6 and len(state['gear']) == i // 6, 'no early drop')
        if i in (5, 6, 18):
            test('replay', key, channel, roll=0)
    test('mismatch', key, 'echo')
    a, b, c = state['gear']
    state['active'][0], state['other'][2] = a, b
    test('bound', 'g1', 'grind', a)
    test('bound', 'g2', 'grind', b)
    test('insufficient', 's1', 'select', 'mock_B')
    test('ok', 'run19/p1/stone', 'echo')
    test('preview-or-abort', 'g3', 'grind', c, write=False)
    test('ok', 'g3', 'grind', c)
    test('replay', 'g3', 'grind', c)
    test('missing', 'g4', 'grind', c)
    for target in ('other_job', 'echo_shard', 'iron_ore', 'unknown'):
        test('wrong-pool', 's1', 'select', target)
    test('preview-or-abort', 's1', 'select', 'mock_B', write=False)
    test('ok', 's1', 'select', 'mock_B')
    test('replay', 's1', 'select', 'mock_B')
    test('mismatch', 's1', 'select', 'mock_A')
    test('insufficient', 's2', 'select', 'mock_B')
    ensure(state['progress'] == 1 and state['sand'] == 0 and len(state['gear']) == 3, 'conversion balance')

    def valid(slots):
        ids = [x for x in slots if x is not None]
        if len(slots) != 3 or not set(ids) <= state['gear'].keys():
            return False
        return len({pool[state['gear'][x]] for x in ids}) == len(ids)

    state['gear'][b] = 'mock_A2'  # two distinct stones for one skill
    ensure(valid([None]*3) and valid([a, 's1', None]), 'empty and compatible slots')
    for invalid in ([a,a,None], [a,b,None], [c,None,None], [a], [None]*4):
        ensure(not valid(invalid), 'invalid pool ' + str(invalid))
    return {'columns': 'key, action, [target], outcome, progress, itemCount, sand',
            'transactions': cases, 'slotScenarios': 7}
