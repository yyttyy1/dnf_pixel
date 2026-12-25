"""Exercise the proposal validator in memory and check the chapter XP budget."""

import contextlib
import io
import json
import runpy
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path
from unittest.mock import patch


M4 = Path(__file__).resolve().parents[1]
CHAPTER = M4 / 'chapter-encounters'
validator = runpy.run_path(str(M4 / 'validator' / 'validate_m4.py'))
read = validator['read_csv']
rows = read(CHAPTER / 'chapter1-experience-ledger.csv')
growth = read(M4 / 'progression' / 'CharacterProgression.draft.csv')
thresholds = [0, *accumulate(int(row['ExpToNext']) for row in growth[:-1])]
amount = {row['RewardId']: int(row['XP']) for row in rows}
assert len(amount) == len(rows)
assert all(row['RepeatPolicy'] == 'once' for row in rows)
assert all(int(row['ExpToNext']) > 0 for row in growth[:-1])
assert all(int(row['ExpToNext']) == 500 + 8 * n + n * n // 18
           for n, row in enumerate(growth[9:-1]))
assert thresholds[9] == 1880 and thresholds[-1] == 76433
assert amount['c1_h01_lamplighter'] == 80
assert sum(int(row['XP']) for row in rows if row['Required'] == '1') == thresholds[9]


def proposed_read(path):
    data = read(path)
    if path.name == 'chapter1-encounters.csv':
        for row in data:
            for reward in rows:
                if reward['Trigger'] in {'clear:' + row['NodeId'], 'resolve:' + row['NodeId']}:
                    row['RewardSource'] = 'XP' + reward['XP'] + '+' + row['RewardSource'].partition('+')[2]
    return data


for label, reader in [('original', read), ('exact XP', proposed_read)]:
    output = io.StringIO()
    with patch.dict(validator['main'].__globals__, read_csv=reader), \
            patch.object(Path, 'write_text') as write, contextlib.redirect_stdout(output):
        code = validator['main']()
    report = json.loads(output.getvalue())
    assert json.loads(write.call_args.args[0]) == report
    print(label, 'exit', code, report['summary'])
    if label == 'exact XP':
        assert code == 0 and report['summary']['blockers'] == 0

opening = ['c1_c01_clear', 'c1_q01_patrol_report']
middle = ['c1_c02_clear', 'c1_q02_slope_survey', 'c1_c03_clear', 'c1_q03_tower_route']
rest = ['c1_q04_tower_briefing', 'c1_c04_boss', 'c1_q05_chapter_close']
assert set(opening + middle + rest) == {r['RewardId'] for r in rows if r['Required'] == '1'}


def level(xp):
    current = bisect_right(thresholds, xp)
    return current, xp - thresholds[current - 1]


def budget(keys):
    # The same entitlement can be claimed by a clear OR a shortcut; never both.
    return sum(amount[key] for key in set(keys))


print('without shortcut credits:', budget(opening + rest), level(budget(opening + rest)))
print('all story quests but no skipped clears:', level(budget(opening + middle[1::2] + rest)))
for route in ['standard', 'bridge', 'clock']:
    deltas = []
    for count in ([4] if route == 'standard' else range(5)):
        claimed = opening + middle[:count]
        credits = middle if route != 'standard' else []
        deltas.append(budget(claimed + credits) - budget(claimed))
        before = claimed + credits + rest[:1]
        assert level(budget(before)) == (8, 60)
        assert level(budget(before + rest[1:2])) == (9, 0)
        end = before + rest[1:]
        assert level(budget(end)) == (10, 0)
        assert level(budget(end + end + middle)) == (10, 0)
        assert level(budget(end + ['c1_h01_lamplighter'] * 2)) == (10, 80)
    print(route, 'unclaimed XP by standard path prefix:', deltas)
