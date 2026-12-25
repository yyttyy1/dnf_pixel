"""Run negative controls on private copies only. No CSVs are written."""

import argparse
from copy import deepcopy
import json
import sys

from matrix import HERE, Campaign, Violation, Walk, audit, read_inputs


def require(ok, message):
    if not ok:
        raise ValueError(message)


def prove():
    source, fingerprint = read_inputs()
    former = deepcopy(source)
    nodes = {row['NodeId']: row for row in former['nodes']}
    require((nodes['C3-03']['Side'], nodes['C3-04']['Side']) == ('', 'C3-H1'), 'unexpected C3 Side')
    nodes['C3-03']['Side'], nodes['C3-04']['Side'] = 'C3-H1', ''
    incorrect = audit(former)
    witness = incorrect['shortestFailure']
    require(incorrect['failures'] == {'early_skyfall': incorrect['paths']['attempted'] // 2} and
            witness['failedAction'] == 'resolve:C3-H1', 'early skyfall counterexample not detected')

    controls = [
        ('nodes', 'NodeId', 'C2-B', 'RequiredLevel', '21', 'level_gate'),
        ('nodes', 'NodeId', 'C3-B', 'RewardIds', 'c3_q04_record', 'split_right'),
        ('later', 'RewardId', 'c4_q05_close', 'XP', '1540', 'chapter_xp'),
        ('later', 'RewardId', 'c3_c04_boss', 'RepeatPolicy', 'repeat', 'double_payment'),
        ('levels', 'Level', '70', 'Unlocks', '', 'milestone'),
        ('plans', 'SkillId', 'swordsman_parry', 'Gate', 'free', 'skill_gate'),
        ('plans', 'SkillId', 'swordsman_edge_storm', 'NoHiddenRewardId', 'c4_c03_clear', 'skill_trigger'),
        ('skills', 'Id', 'swordsman_whirlwind', 'Mp', '9999', 'skill_mp'),
    ]
    errors = []
    for table, field, target, column, value, code in controls:
        data = deepcopy(source)
        row = next(r for r in data[table] if r[field] == target)
        row[column] = value
        route = Walk(Campaign(data), ('clock', 2), 'BBB', 0)
        try:
            route.run()
        except Violation as exc:
            require(exc.code == code, f'{target}: expected {code}, got {exc.code}')
            errors.append(dict(change=f'{target}.{column}={value}', rejected=code, action=route.action))
        else:
            raise ValueError(f'{code}: mutation passed unexpectedly')
    require(read_inputs()[1] == fingerprint, 'input changed during test')
    return dict(inputSHA256=fingerprint['sha256'], scenario='counterfactual: open C3-H1 after C3-03 instead of C3-04',
                attempts=incorrect['paths']['attempted'], rejected=incorrect['failures'], shortestFailure=witness,
                otherMutationsRoute=route.name, otherMutations=errors)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-report', action='store_true')
    args = parser.parse_args()
    try:
        text = json.dumps(prove(), ensure_ascii=False, indent=2) + '\n'
        path = HERE / 'counterexample.json'
        if args.write_report:
            path.write_text(text, encoding='utf-8', newline='\n')
        else:
            require(path.read_text(encoding='utf-8') == text, 'stale counterexample.json')
        print(text)
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(str(exc))
