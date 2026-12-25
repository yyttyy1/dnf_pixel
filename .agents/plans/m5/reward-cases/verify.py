"""Read synthetic audit traces only. No game, storage or transport dependencies."""
import json
import sys
from collections import Counter
from pathlib import Path


class Invalid(ValueError):
    def __init__(self, step, code, detail):
        super().__init__(f'{step}: {code}: {detail}')
        self.code = code
        self.step = step


def audit(data, rows):
    step = 'setup'

    def check(ok, code, detail):
        if not ok:
            raise Invalid(step, code, detail)

    def read(frame):
        names = frame.split()
        check(len(names) == len(data['slots']), 'snapshot', frame)
        return {slot: Counter(data['snapshots'][name])
                for slot, name in zip(data['slots'], names)}

    grants = {tuple(g['key']): g for g in data['authority']}
    check(len(grants) == len(data['authority']), 'authority', 'duplicate award key')
    for key in grants:
        run, player, event = key
        check(player in data['rosters'][run] and event.strip(), 'authority', key)

    current = read(data['initial'])
    for slot in current:
        check(current[slot]['owner:' + slot] == 1, 'owner', slot)
    opened, receipts, pending = set(), set(), {}
    active, phase = None, 'ready'
    ids, batches = set(), {}
    for row in rows:
        step = row['id']
        check(step not in ids, 'step', 'duplicate id')
        ids.add(step)
        op = row['op']
        disk = read(row['saved'])
        memory = read(row.get('memory', row['saved']))
        check(disk == memory, 'partial-write', 'memory differs from saved state')
        # Compare all profiles, including the character not seated in this run.
        delta = {}
        for slot in current:
            diff = disk[slot].copy()
            diff.subtract(current[slot])
            if any(diff.values()):
                delta[slot] = diff

        if op == 'start':
            active = row['run']
            check(phase == 'ready' and active not in opened, 'run', active)
            roster = data['rosters'][active]
            check(len(roster) == len(set(roster.values())) == 2, 'roster', active)
            opened.add(active)
            phase = 'playing'
        elif op == 'town':
            check(phase == 'playing' and not pending, 'blocked-town', list(pending))
            phase = 'town'
        elif op == 'reload':
            check(phase == 'town', 'reload', phase)
            phase = 'ready'
        elif op in ('retry-fight', 'reconnect'):
            check(phase == 'playing' and not pending, 'phase', phase)
        elif op != 'deliver':
            raise Invalid(step, 'operation', op)

        if op != 'deliver':
            check(not delta, 'checkpoint', delta)
            continue

        check(phase == 'playing', 'phase', phase)
        key = tuple(row['key'])
        run, player, event = key
        grant = grants.get(key)
        result = row['result']
        target = data['rosters'][active].get(player)
        fault = row.get('fault')
        wanted = {}
        # Two contenders observed the same pre-commit state. Audit the resulting
        # serialization, not two independent changes computed from that old view.
        if 'submitted' in row:
            group = (active, grant['type'], grant.get('facility', event))
            before, actors = batches.setdefault(group, (current, set()))
            check(before == read(row['submitted']) and row['by'] not in actors,
                  'submission', group)
            actors.add(row['by'])
        is_drop = grant and grant['type'] == 'drop'
        eligible = run == active and grant and row['by'] == player
        check(row.get('visible', []) == ([player] if eligible and is_drop else []),
              'visibility', key)
        if run != active:
            expected = 'stale'
        elif not eligible:
            expected = 'denied'
        elif key in receipts:
            expected = 'duplicate'
        else:
            check(pending.get(player, key) == key, 'changed-retry', key)
            kind = grant['type']
            check(kind in ('facility', 'first', 'stage', 'drop'), 'kind', kind)
            once = None
            if kind == 'facility':
                target = 'team'
                once = f"open:{run}:{grant['facility']}"
                items = Counter({once: 1, 'supply': -1})
                check(current[target][once] or current[target]['supply'] > 0, 'supply', key)
            else:
                items = Counter(grant['items'])
                if kind == 'first':
                    once = grant['clear']
                    items[once] += 1
                    if not current[target][grant['xp']]:
                        items[grant['xp']] += 1
            if once and current[target][once]:
                expected = 'already'
            elif fault:
                check(fault in ('full', 'write-failed'), 'fault', fault)
                expected = fault
                pending[player] = key
            else:
                expected = 'committed'
                wanted[target] = items
                receipts.add(key)
                pending.pop(player, None)

        check(expected == result, 'result', f'{key}: expected {expected}, got {result}')
        check(not (delta.keys() - {target}), 'wrong-profile', list(delta))
        check(delta == wanted, 'delta', f'{key}: expected {wanted}, got {delta}')
        current = disk

    check(phase == 'ready' and opened == set(data['rosters']), 'unfinished', phase)
    check(len(batches) == 3 and all(len(actors) == 2 for _, actors in batches.values()),
          'incomplete-pair', list(batches))
    return len(receipts)


def read_json(name):
    return json.loads(Path(__file__).with_name(name).read_text(encoding='utf-8'))


def main():
    data = read_json('cases.json')
    rows = read_json('trace.json')
    count = audit(data, rows)
    print(f'PASS {len(rows)} records, {len(data["rosters"])} runs, {count} commits')
    tests = read_json('negative.json')
    if len(sys.argv) > 1:
        if len(sys.argv) != 2 or sys.argv[1] not in tests:
            raise ValueError('usage: verify.py [negative case id]')
        tests = {sys.argv[1]: tests[sys.argv[1]]}
    for name, test in tests.items():
        bad = [row | test['change'] if row['id'] == test['at'] else row for row in rows]
        try:
            audit(data, bad)
        except Invalid as exc:
            if len(sys.argv) > 1 or (exc.step, exc.code) != (test['at'], test['expect']):
                raise
            print(f'REJECT {name}: {exc.step}/{exc.code}')
        else:
            raise ValueError(f'accepted bad record: {name}')
    print(f'PASS {len(tests)} negative cases rejected at expected step and reason')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(f'FAIL {exc}')
