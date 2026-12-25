"""Independent, offline M4 campaign contract. No imports from sibling packages."""

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import hashlib
import io
from itertools import accumulate, product
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
TABLES = {
    'levels': 'progression/CharacterProgression.draft.csv',
    'encounters': 'chapter-encounters/chapter1-encounters.csv',
    'first': 'chapter-encounters/chapter1-experience-ledger.csv',
    'routes': 'chapter-encounters/chapter1-route-rewards.csv',
    'regions': 'regions/regions.csv',
    'nodes': 'regions/nodes.csv',
    'later': 'regions/experience-ledger.csv',
    'plans': 'skill-drafts/SkillPlan.csv',
    'skills': 'skill-drafts/Skill.draft.csv',
}
SKILLS = {20: 'swordsman_whirlwind', 40: 'swordsman_parry', 60: 'swordsman_skyfall', 80: 'swordsman_edge_storm'}
CHOICES = {
    10: 'feature.chapter_2 equipment.head equipment.bottom',
    20: 'feature.mountain_pass', 30: 'equipment.bracelet equipment.necklace recipe.forge_steel',
    40: 'feature.elite_rooms', 50: 'equipment.ring feature.set_effects',
    60: 'feature.boss_phase_2', 70: 'equipment.sub_equipment equipment.magic_stone',
    80: 'feature.final_route', 90: 'feature.endgame_trial feature.new_game_plus',
}
OPENINGS = [(route, 0) for route in ('standard', 'bridge', 'clock')] + list(product(('bridge', 'clock'), range(1, 5)))


def read_inputs():
    data, hashes = {}, {}
    for name, relative in TABLES.items():
        raw = (HERE.parent / relative).read_bytes()
        hashes[relative] = hashlib.sha256(raw).hexdigest()
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
        data[name] = list(reader)
        if not data[name] or len(set(reader.fieldnames)) != len(reader.fieldnames) or any(
                None in row or None in row.values() for row in data[name]):
            raise ValueError(f'Invalid CSV: {relative}')
    digest = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    return data, {'sha256': digest, 'files': hashes}


class Violation(ValueError):
    def __init__(self, code, detail):
        self.code = code
        super().__init__(detail)


def check(ok, code, detail):
    if not ok:
        raise Violation(code, detail)


def index(rows, field):
    result = {row[field]: row for row in rows}
    check(len(rows) == len(result) and '' not in result, 'identity', field)
    return result


class Campaign:
    def __init__(self, data):
        self.c1 = index(data['encounters'], 'NodeId')
        self.areas = index(data['regions'], 'Chapter')
        self.nodes = index(data['nodes'], 'NodeId')
        self.plans = index(data['plans'], 'SkillId')
        self.skills = index(data['skills'], 'Id')
        self.rewards = index(data['first'] + data['later'], 'RewardId')
        self.events = index(list(self.rewards.values()), 'Trigger')
        self.required = {k for k, r in self.rewards.items() if r['Required'] == '1'}
        self.chapter_keys = {ch: {k for k in self.required if k.startswith(ch.lower() + '_')}
                             for ch in ('C1', 'C2', 'C3', 'C4')}
        self.xp = {k: int(r['XP']) for k, r in self.rewards.items()}
        check(all(r['Required'] in ('0', '1') for r in self.rewards.values()) and min(self.xp.values()) > 0,
              'rewards', 'Invalid reward flag or amount')
        self.routes = {name: sorted((r for r in data['routes'] if r['Route'] == name), key=lambda r: int(r['Step']))
                       for name in ('standard', 'bridge', 'clock')}
        self.levels = sorted(data['levels'], key=lambda row: int(row['Level']))
        check([int(row['Level']) for row in self.levels] == list(range(1, 91)), 'level_curve', 'Need levels 1..90')
        increments = [int(row['ExpToNext']) for row in self.levels]
        check(min(increments[:-1]) > 0 and increments[-1] == 0, 'level_curve', 'Invalid level cap or XP increment')
        self.thresholds = list(accumulate(increments[:-1], initial=0))
        self.cap = self.thresholds[-1]
        self.unlocked = [set()]
        for row in self.levels:
            self.unlocked.append(self.unlocked[-1] | set(filter(None, row['Unlocks'].split('|'))))
        check(self.plans.keys() == self.skills.keys() == set(SKILLS.values()), 'skill_set', 'SkillPlan / Skill.draft IDs')

    def level(self, xp):
        return bisect_right(self.thresholds, xp)


@dataclass(frozen=True)
class Save:
    gross: int = 0
    claimed: frozenset = frozenset()
    cleared: frozenset = frozenset()
    choices: frozenset = frozenset()


def settle(c, saved, keys, clear='', choice='', *, failed=False):
    """A single commit: failure discards the entire candidate, including route choice."""
    if choice and any(p[:2] == choice[:2] and p != choice for p in saved.choices):
        return saved
    delta = sum(c.xp[k] for k in keys if k not in saved.claimed or c.rewards[k]['RepeatPolicy'] != 'once')
    candidate = Save(saved.gross + delta, saved.claimed.union(keys),
                     saved.cleared.union([clear] if clear else []), saved.choices.union([choice] if choice else []))
    return saved if failed else candidate


class Walk:
    def __init__(self, campaign, opening, forks, mask):
        self.c = campaign
        self.route, self.prefix = opening
        self.forks = forks
        self.hidden = {f'C{i}-H1' for i in range(1, 5) if mask & (1 << (i-1))}
        self.name = f'{self.route}+{self.prefix}/{forks}/{mask:04b}'
        self.saved = Save()
        self.trace, self.action = [], 'start'
        self.pending = None
        self.learned, self.milestones, self.gates = {}, {}, {}
        self.probes = Counter()

    @property
    def level(self):
        return self.c.level(self.saved.gross)

    def gate(self, node, required, flags=()):
        self.action = 'enter:' + node
        check(self.level >= required, 'level_gate', f'{node}: need Lv{required}, got Lv{self.level}')
        missing = set(flags) - self.c.unlocked[self.level]
        check(not missing, 'entry_choice', f'{node}: missing {sorted(missing)}')
        self.gates[node] = (self.saved.gross, self.level, required)

    def learn(self, start, end, reward):
        c = self.c
        for level in range(start + 1, end + 1):
            new = c.unlocked[level] - c.unlocked[level-1]
            for expected, skill in SKILLS.items():
                if 'skill.' + skill in new:
                    check(level == expected, 'skill_level', f'{skill}: Lv{level}, expected {expected}')
            if level not in CHOICES:
                continue
            missing = set(CHOICES[level].split()) - new
            check(not missing, 'milestone', f'Lv{level}: missing new choices {sorted(missing)}')
            self.milestones[level] = reward
            if level not in SKILLS:
                continue
            skill = SKILLS[level]
            plan = c.plans[skill]
            check('skill.' + skill in new and int(plan['Level']) == level and
                  plan['CompanionUnlock'] == CHOICES[level], 'skill_unlock', skill)
            check(0 <= int(c.skills[skill]['Mp']) <= int(c.levels[level-1]['BaseMp']), 'skill_mp', skill)
            parry = level == 40
            gate = ('after_perfect_guard', 300) if parry else ('free', 0)
            check((plan['Gate'], int(plan['WindowMs'])) == gate and
                  (not parry or 'skill.swordsman_guard' in c.unlocked[level-1]), 'skill_gate', skill)
            if not self.hidden:
                check(plan['NoHiddenRewardId'] == reward, 'skill_trigger', f'{skill}: crossed on {reward}')
            if level == 60:
                check(reward == 'c3_c04_boss', 'early_skyfall', f'Lv60 threshold {c.thresholds[59]} crossed on {reward}')
            self.learned[skill] = reward

    def commit(self, event, keys=(), choice=''):
        self.action = event
        c, before = self.c, self.saved
        clear = event[6:] if event.startswith('clear:') else ''
        args = (keys, clear, choice)
        expected = settle(c, before, *args)
        self.pending = expected.gross
        rollback = settle(c, before, *args, failed=True)
        check(rollback == before, 'rollback', event)
        retried = settle(c, rollback, *args)
        check(retried == expected and set(keys) <= retried.claimed and
              (not choice or choice in retried.choices), 'retry', event)
        check(settle(c, retried, *args) == retried, 'double_payment', event)
        check(retried.gross == sum(c.xp[k] for k in retried.claimed), 'xp_delta', event)
        self.probes['rollbackRetryAndDuplicate'] += 1
        if clear:
            self.probes['clearRetry'] += 1
        if clear == 'C1-04' and 'C1-H1' in self.hidden:
            rescue = c.events['resolve:C1-H1']['RewardId']
            check(rescue in rollback.claimed and 'C1-04' not in rollback.cleared, 'rescue_rollback', event)
            self.probes['rescueSurvivedBossFailure'] += 1
        if keys:
            self.learn(self.level, c.level(retried.gross), keys[0] if len(keys) == 1 else event)
        self.saved = retried
        self.pending = None
        self.trace.append(event)

    def grant(self, key, event=None, choice=''):
        row = self.c.rewards[key]
        event = event or row['Trigger']
        self.action = event
        check(row['Trigger'] == event and key not in self.saved.claimed and self.c.xp[key] > 0,
              'entitlement', key)
        check((key in self.c.required) != event.startswith('resolve:'), 'optional_flag', key)
        self.commit(event, (key,), choice)

    def first_chapter(self):
        c, route = self.c, self.route
        base, rows = c.routes['standard'], c.routes[route]
        check([int(r['Step']) for r in rows] == list(range(1, 10)), 'c1_steps', route)

        def direct(row):
            event = row['Trigger']
            check(row['GrantMode'] == 'direct', 'direct', event)
            if event.startswith('clear:'):
                node = event[6:]
                low, high = map(int, c.c1[node]['LevelBand'].split('-'))
                self.gate(node, low)
                check(self.level <= high, 'c1_recommendation', node)
                if node == 'C1-04' and 'C1-H1' in self.hidden:
                    self.gate('C1-H1', int(c.c1['C1-H1']['LevelBand'].split('-')[0]))
                    self.grant(c.events['resolve:C1-H1']['RewardId'])
            self.grant(row['RewardId'], event)

        for row in rows[:2]:
            direct(row)
        middle = tuple(r['RewardId'] for r in base[2:6])
        actual = 4 if route == 'standard' else self.prefix
        for row in base[2:2+actual]:
            direct(row)
        if route != 'standard':
            check('C1-01' in self.saved.cleared, 'bell_cord', route)
            self.commit('repair:' + route, choice='C1-' + route)
            other = 'C1-' + ('clock' if route == 'bridge' else 'bridge')
            check(settle(c, self.saved, (), choice=other) == self.saved, 'double_repair', route)
            self.action = 'claim:route_survey'
            keys = tuple(r['RewardId'] for r in rows[2:6])
            check(keys == middle and all(r['Trigger'] == self.action and r['GrantMode'] == 'backfill'
                                         for r in rows[2:6]), 'backfill_keys', route)
            before = self.saved
            self.commit(self.action, keys)
            self.backfill = self.saved.gross - before.gross
            check(self.backfill == sum(c.xp[k] for k in middle[actual:]) and before.cleared == self.saved.cleared,
                  'backfill_state', route)
            for key in middle:
                event = c.rewards[key]['Trigger']
                revisit = settle(c, self.saved, (key,), clear=event[6:] if event.startswith('clear:') else '')
                check(revisit.gross == self.saved.gross, 'revisit_xp', key)
        for row in rows[6:]:
            direct(row)
        self.close('C1', 10)

    def close(self, chapter, end):
        self.action = 'exit:' + chapter
        check(self.complete(chapter), 'chapter_close', f'{chapter}: missing claim, choice or actual victory')
        main = sum(self.c.xp[k] for k in self.saved.claimed & self.c.required)
        check(main == self.c.thresholds[end-1], 'chapter_xp', f'{chapter}: {main} vs {self.c.thresholds[end-1]}')
        self.gate(chapter + '-exit', end)

    def complete(self, chapter):
        prefix = chapter + '-'
        shortcut = chapter == 'C1' and self.route != 'standard'
        fights = ('01', '04') if shortcut else ('01', '02', '03', '04')
        choice = chapter == 'C1' or len({prefix + 'A', prefix + 'B'} & self.saved.choices) == 1
        return (choice and self.c.chapter_keys[chapter] <= self.saved.claimed and
                all(prefix + suffix in self.saved.cleared for suffix in fights))

    def visit(self, node_id, flags=()):
        c = self.c
        node = c.nodes[node_id]
        self.gate(node_id, int(node['RequiredLevel']), flags)
        keys = node['RewardIds'].split('|')
        if node_id == 'C3-04':
            check('skill.swordsman_skyfall' not in c.unlocked[self.level] and self.level < 60,
                  'early_skyfall', node_id)
        if node['EncounterKind'] == 'branch':
            other = node_id[:3] + ('A' if node_id[3] == 'B' else 'B')
            check(len(keys) == 1 and keys[0] == c.nodes[other]['RewardIds'], 'split_right', node_id)
            check(c.rewards[keys[0]]['Trigger'].startswith('claim:'), 'branch_claim', node_id)
            self.grant(keys[0], choice=node_id)
            check(settle(c, self.saved, keys, choice=other) == self.saved and
                  settle(c, self.saved, keys) == self.saved, 'branch_reselect', other)
            self.probes['branchReselect'] += 1
        elif node['EncounterKind'] == 'hidden':
            check(len(keys) == 1 and not node['Next'] and not node['Side'], 'side_return', node_id)
            self.grant(keys[0], 'resolve:' + node_id)
        else:
            check(len(keys) == 2 and c.rewards[keys[1]]['Trigger'].startswith('claim:'), 'encounter_claim', node_id)
            self.grant(keys[0], 'clear:' + node_id)
            if node_id == 'C3-04':
                check('skill.swordsman_skyfall' in c.unlocked[self.level], 'late_skyfall', node_id)
            if node_id == 'C4-04' and self.level == 90:
                check(not self.complete('C4'), 'premature_trial', 'Lv90 before close must not open trial')
                self.probes['cappedButTrialLocked'] += 1
            self.grant(keys[1])
        return node

    def run(self):
        self.first_chapter()
        c = self.c
        current = c.areas['C2']['EntryId']
        for num, fork in enumerate(self.forks, 2):
            chapter = 'C' + str(num)
            area = c.areas[chapter]
            self.gate(chapter + '-entry', int(area['EntryLevel']), ['feature.chapter_2'] if num == 2 else [])
            check(current == area['EntryId'], 'region_entry', current)
            for suffix in ('01', '02', fork, '03', '04'):
                self.action = 'enter:' + current
                check(current == chapter + '-' + suffix, 'edge', f'{current}: expected {chapter}-{suffix}')
                flags = ['feature.mountain_pass'] if num == 2 and suffix == fork else []
                if current == 'C4-03':
                    flags.append('feature.final_route')
                node = self.visit(current, flags)
                if suffix == '04':
                    self.close(chapter, int(area['ExitLevel']))
                side = node['Side']
                if side:
                    self.action = 'open:' + side
                    check(side == chapter + '-H1', 'side_chapter', side)
                    if side in self.hidden:
                        self.visit(side)
                        check(suffix == ('04' if num == 3 else '03'), 'side_order', current)
                edges = node['Next'].split('|')
                if suffix == '02':
                    check(sorted(edges) == [chapter + '-A', chapter + '-B'], 'missing_branch', current)
                    current = chapter + '-' + fork
                else:
                    check(len(edges) == 1, 'extra_edge', current)
                    current = edges[0]
        self.gate(current, 90, ['feature.endgame_trial'])
        extras = {c.events['resolve:' + node]['RewardId'] for node in self.hidden}
        check(current == 'ENDGAME_TRIAL' and self.saved.claimed == c.required | extras,
              'exit_entitlements', f'{current}: missing {sorted((c.required | extras) - self.saved.claimed)}')
        check(self.saved.gross == c.cap + sum(c.xp[k] for k in extras), 'final_xp', self.saved.gross)
        check(len(self.milestones) == 9 and len(self.learned) == 4, 'choices', self.name)


def audit(data):
    campaign = Campaign(data)
    counters, failed, probes = Counter(), Counter(), Counter()
    gates, milestones = defaultdict(set), defaultdict(Counter)
    skill_hits = defaultdict(Counter)
    backfills, cases = {}, {}
    shortest = None
    for opening, forks, mask in product(OPENINGS, product('AB', repeat=3), range(16)):
        route = Walk(campaign, opening, ''.join(forks), mask)
        group = 'switch' if route.prefix else 'base'
        counters['attempted'] += 1
        try:
            route.run()
        except (ValueError, KeyError, IndexError) as exc:
            code = getattr(exc, 'code', 'bad_input')
            failed[code] += 1
            if shortest is None or len(route.trace) < len(shortest['committed']):
                shortest = dict(code=code, detail=str(exc), route=route.name, xp=route.saved.gross,
                                level=route.level, committed=route.trace, failedAction=route.action,
                                candidateXP=route.pending)
            continue
        counters[group] += 1
        if not mask:
            counters[group + 'WithoutHidden'] += 1
        probes.update(route.probes)
        for node, values in route.gates.items():
            gates[node].add(values)
        for level, source in route.milestones.items():
            milestones[level][source] += 1
        if not mask:
            for skill, source in route.learned.items():
                skill_hits[skill][source] += 1
        if route.route != 'standard':
            backfills[f'{route.route}+{route.prefix}'] = route.backfill
        if route.route == 'standard' and route.forks == 'AAA':
            cases[f'{mask:04b}'] = dict(gross=route.saved.gross, capped=min(campaign.cap, route.saved.gross),
                                        preC3Boss=route.gates['C3-04'][0], skillSources=route.learned)

    result = dict(ok=shortest is None, paths=dict(counters), failures=dict(failed), shortestFailure=shortest)
    if shortest:
        return result
    cap = campaign.cap
    pre = sorted({values[0] for values in gates['C3-04']})
    result.update(
        requiredXP=cap, nominalMax=sum(campaign.xp.values()), probes=dict(probes), backfillXP=backfills,
        skyfall=dict(threshold=campaign.thresholds[59], preBossXP=pre, margin=campaign.thresholds[59]-max(pre)),
        entryBounds={node: dict(required=next(iter(values))[2], levels=[min(v[1] for v in values),
                          max(v[1] for v in values)], xp=[min(values)[0], max(values)[0]])
                     for node, values in sorted(gates.items())},
        milestoneSources=milestones, noHiddenSkillSources=skill_hits, examplesStandardAAA=cases,
    )
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--write-report', action='store_true', help='Write report.json inside route-matrix')
    mode.add_argument('--check', action='store_true', help='Compare the full recomputed result to report.json')
    args = cli.parse_args()
    try:
        data, fingerprint = read_inputs()
        result = audit(data)
        if read_inputs()[1] != fingerprint:
            raise ValueError('CSV inputs changed during audit; rerun on a stable snapshot')
        result['inputs'] = fingerprint
        result['scope'] = 'offline XP, chapter choices and skill unlock contract only'
        text = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
        report = HERE / 'report.json'
        if args.write_report:
            report.write_text(text, encoding='utf-8', newline='\n')
        if not result['ok']:
            print(text)
            return 1
        if args.check and text != report.read_text(encoding='utf-8'):
            raise ValueError('Stale report.json: inspect inputs and rerun --write-report')
        print(json.dumps({k: result[k] for k in ('ok', 'paths', 'probes', 'skyfall')}, indent=2))
        return 0
    except (OSError, csv.Error, ValueError, KeyError, IndexError) as exc:
        print(json.dumps(dict(ok=False, inputError=str(exc), shortestFailure=None)), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
