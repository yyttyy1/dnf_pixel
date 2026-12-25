"""Project M4 reward paths; compare observed campaign checkpoints and scripted time. No player saves."""
import argparse
from bisect import bisect_right
from collections import Counter
import csv
from hashlib import sha256
from itertools import product
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
DATA = M4 / 'data-bridge/candidate'
USED = set()


def rows(path):
    USED.add(path)
    with path.open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def data(table, root='Config'):
    return rows(DATA / f'{root}/{table}.csv')


def index(rows, key):
    result = {r[key]: r for r in rows}
    assert len(result) == len(rows), key
    return result


def tokens(value):
    return list(filter(None, value.split('|')))


def quantities(value):
    return Counter({k: int(n) for k, n in (x.split(':') for x in tokens(value))})


class Campaign:
    def __init__(self):
        self.levels = data('CharacterProgression')
        self.draft = data('CharacterProgression.draft', 'Planning')
        assert [int(r['Level']) for r in self.levels] == list(range(1, 91))
        self.threshold = [0]
        for r in self.levels[:-1]:
            self.threshold.append(self.threshold[-1] + int(r['ExpToNext']))
        self.cap = self.threshold[-1]
        assert int(self.levels[-1]['ExpToNext']) == 0
        assert self.cap == 76433
        terms = index(data('ExperienceLedger', 'Planning'), 'RewardId')
        quests = index(rows(M4 / 'quest-tables/Config/Reward.csv'), 'RewardId')
        assert terms.keys() == quests.keys()
        assert all(r['XP'] == quests[k]['Quantity'] and quests[k]['EntryKind'] == 'xp' for k, r in terms.items())
        self.xp = {k: int(r['XP']) for k, r in terms.items()}
        self.dispatch = {r['Trigger']: k for k, r in terms.items()}
        self.c1 = data('RouteC1', 'Planning')
        self.c1_nodes = index(data('EncounterC1', 'Planning'), 'NodeId')
        self.nodes = index(data('Node', 'Planning'), 'NodeId')
        self.first = index(data('FirstClear'), 'NodeId')
        self.slot = index(data('Slot'), 'Slot')
        self.items = index(data('Item'), 'Id')
        self.recipes = index(data('Recipe'), 'Id')
        self.ascend = index(data('Ascension'), 'Id')
        self.skills = index(data('Skill'), 'Id')
        self.alt = rows(HERE / 'choice-delta.csv')
        self.clocks = rows(HERE / "timing-scenarios.csv")
        self.regions = data('Region', 'Planning')
        self.report = rows(M4 / 'quest-tables/Planning/QuestSource.csv')
        self.review = data('UnlockReview', 'Planning')
        self.journey_path = M4 / 'journey/report.json'
        USED.add(self.journey_path)
        self.journey = json.loads(self.journey_path.read_text(encoding='utf-8-sig'))
        assert self.journey['ok']
        assert all(r['OutputItem'] in self.items and int(r['GoldCost']) == 0 for r in self.recipes.values())
        # Never silently turn a previously obtained necklace into a high level ring.
        # Keep historical choices as evidence, not an inventory or reward overlay.
        assert {r['Item'] for r in self.alt} == {'watch_charm', 'moon_earring'}
        self.conflicts = []
        for r in self.alt:
            old = self.items[r['Item']]
            assert r['Source'] in self.first and old['Kind'] == 'equipment'
            self.conflicts.append(dict(id=r['Item'], slot=old['Slot'], proposedSlot=r['Slot'],
                level=int(old['RequiredLevel']), proposedLevel=int(r['RequiredLevel']),
                existingRecipe=r['Recipe'] in self.recipes, status='excluded: changes existing identity or effect'))
        assert [r['Level'] for r in self.draft] == [r['Level'] for r in self.levels]
        assert all(a < b for a, b in zip(self.threshold, self.threshold[1:]))
        self.required = {k for k, r in terms.items() if r['Required'] == '1'}
        assert sum(int(r['XP']) for r in terms.values() if r['Required'] == '1') == self.cap


class Walk:
    def __init__(self, campaign, first, route, hidden):
        self.c, self.first, self.route, self.hidden = campaign, first, route, hidden
        self.learned = {}
        self.grants, self.gates, self.closed = [], [], {}
        self.used, self.clears, self.made, self.flags = set(), set(), set(), set()
        self.materials, self.ranks = Counter(), Counter()
        self.bag = {'worn_sword'}
        self.gross = 0
        self.beats = []
        self.mark(1, 'start')

    @property
    def level(self):
        return bisect_right(self.c.threshold, self.gross)

    def mark(self, level, point):
        for flag in tokens(self.c.levels[level - 1]['Unlocks']):
            self.flags.add(flag)
            if flag.startswith('skill.'):
                skill = flag[6:]
                assert skill in self.c.skills and skill not in self.learned
                self.learned[skill] = dict(level=level, atLevel=self.level, event=point,
                    threshold=self.c.threshold[level - 1], awardTotal=min(self.gross, self.c.cap))
                if level > 1:
                    self.beats.append({'level': self.level, 'point': point, 'id': skill, 'kind': 'skill'})

    def enter(self, node, level):
        assert self.level >= level, (node, self.level, level)
        self.gates.append({'node': node, 'level': self.level, 'required': level, 'xp': min(self.gross, self.c.cap)})

    def award(self, event, keys, actual=None, branch=False):
        previous = self.level
        total = 0
        for key in keys:
            assert key not in self.used, key
            total += self.c.xp[key]
            self.used.add(key)
        self.gross += total
        cap = self.c.cap
        self.grants.append({'event': event, 'keys': keys, 'actual': actual, 'startLevel': previous,
                            'level': self.level, 'nominalXp': total, 'xp': min(cap, self.gross)})
        for level in range(previous + 1, self.level + 1):
            self.mark(level, event)
        if branch:
            self.beats.append({'level': previous, 'point': event, 'id': event, 'kind': 'route'})
        if actual:
            assert actual not in self.clears
            self.clears.add(actual)
            first = self.c.first[actual]
            assert first['RewardId'] in keys
            self.flags.update(tokens(first['Blueprints']))
            for item, count in quantities(first['Grants']).items():
                if self.c.items[item]['Kind'] == 'material':
                    self.materials[item] += count
                else:
                    assert count == 1
                    self.receive(item, event)
        if event != 'resolve:C1-H1':
            self.craft(event)

    def receive(self, item, point):
        self.bag.add(item)
        new = self.c.items[item]
        slot = self.c.slot[new['Slot']]
        assert max(int(new['RequiredLevel']), int(slot['Level'])) <= self.level
        self.beats.append({'level': self.level, 'point': point, 'id': item,
                           'kind': 'unique_effect' if new['EffectIds'] else 'gear', 'slot': new['Slot']})

    def craft(self, point):
        for r in self.c.recipes.values():
            item = r['OutputItem']
            level = r.get('RequiredLevel') or self.c.items[item]['RequiredLevel']
            cost = quantities(r['MaterialCosts'])
            if item in self.bag or (r['UnlockFlag'] and r['UnlockFlag'] not in self.flags) or self.level < int(level):
                continue
            if cost <= self.materials:
                self.materials.subtract(cost)
                self.made.add(r['Id'])
                self.receive(item, point)
        for k, r in self.c.ascend.items():
            if r['Item'] in self.bag and int(r['FromRank']) == self.ranks[r['Item']] and r['UnlockFlag'] in self.flags and self.level >= int(r['RequiredLevel']):
                cost = quantities(r['MaterialCosts'])
                if cost <= self.materials:
                    self.materials.subtract(cost)
                    self.ranks[r['Item']] += 1
                    self.beats.append({'level': self.level, 'point': point, 'id': k, 'kind': 'upgrade'})

    def award_one(self, key, **kwargs):
        event = next(e for e, k in self.c.dispatch.items() if k == key)
        self.award(event, [key], **kwargs)

    def play(self):
        c = self.c
        source = sorted((r for r in c.c1 if r['Route'] == self.first), key=lambda r: int(r['Step']))
        backfill = [r['RewardId'] for r in source[2:6]]
        for r in source:
            event, key, step = r['Trigger'], r['RewardId'], int(r['Step'])
            actual = event[6:] if event.startswith('clear:') else None
            if r['GrantMode'] == 'backfill':
                if step == 3:
                    assert self.materials['bell_cord'] >= 1
                    self.materials['bell_cord'] -= 1
                    self.beats.append({'level': self.level, 'point': 'repair:' + self.first,
                                       'id': 'repair:' + self.first, 'kind': 'route'})
                    self.award(event, backfill)
                continue
            if actual:
                minimum, maximum = map(int, c.c1_nodes[actual]['LevelBand'].split('-'))
                assert self.level <= maximum
                self.enter(actual, minimum)
                if actual == 'C1-04' and 1 in self.hidden:
                    self.award_one(c.dispatch['resolve:C1-H1'])
            self.award(event, [key], actual=actual)
        self.close(1, 10)
        for num, fork in enumerate(self.route, start=2):
            region = next(r for r in c.regions if r['Chapter'] == f'C{num}')
            node = region['EntryId']
            while node and (node.startswith(f'C{num}-')):
                row = c.nodes[node]
                kind = row['EncounterKind']
                self.enter(node, int(row['RequiredLevel']))
                keys = tokens(row['RewardIds'])
                for key in keys:
                    self.award_one(key, actual=node if key.startswith(f'c{num}_c') else None, branch=kind == 'branch')
                if row['Side'] and num in self.hidden:
                    side = c.nodes[row['Side']]
                    self.enter(row['Side'], int(side['RequiredLevel']))
                    self.award_one(side['RewardIds'])
                route = tokens(row['Next'])
                node = route[0 if len(route) == 1 or fork == 'A' else 1]
            if num == 4:
                assert node == 'ENDGAME_TRIAL'
            self.close(num, int(region['ExitLevel']))
        self.enter('ENDGAME_TRIAL', 90)
        self.beats.append({'level': 90, 'point': 'enter:ENDGAME_TRIAL', 'id': 'ENDGAME_TRIAL', 'kind': 'activity'})
        assert 'C4-04' in self.clears and 'c4_q05_close' in self.used
        assert self.level == 90 and self.ranks['rail_shoulders'] == 2
        assert self.c.required <= self.used and self.learned.keys() == self.c.skills.keys()
        assert min(self.materials.values()) >= 0
        assert self.gross == sum(self.c.xp[k] for k in self.used)
        assert all(g['level'] >= g['required'] for g in self.gates)
        return self

    def close(self, chapter, level):
        assert self.level >= level
        self.closed[str(chapter)] = {'level': self.level, 'xp': min(self.gross, self.c.cap), 'gross': self.gross}

    def summarize(self):
        effective = {'skill', 'unique_effect', 'route', 'activity'}
        bands = {}
        for high in range(10, 91, 10):
            choices = [r for r in self.beats if high - 10 < r['level'] <= high]
            bands[str(high)] = {'actionable': [r for r in choices if r['kind'] in effective],
                                'gearOrStat': [r for r in choices if r['kind'] not in effective]}
        no_action = [int(key) for key, value in bands.items() if not value['actionable']]
        sleep = max((b['level'] - a['level'] - 1 for a, b in zip(self.beats, self.beats[1:])), default=0)
        effective_levels = sorted(set([1] + [r['level'] for r in self.beats if r['kind'] in effective]))
        pairs = list(zip(effective_levels, effective_levels[1:]))
        longest = max((b - a - 1 for a, b in pairs), default=0)
        real_pauses = {r['level'] for r in self.grants}
        return {'route': [self.first, self.route], 'hidden': sorted(self.hidden), 'closed': self.closed,
                'trials': self.gates[-1], 'realFights': len(self.clears), 'nominalEndXP': self.gross,
                'unspent': dict(+self.materials), 'equipmentWithoutOptional': len(self.bag),
                'worstCaseBag': len(self.bag) + sum(bool(self.c.first[n]['OptionalPool']) for n in self.clears),
                'actions': self.grants, 'gates': self.gates, 'bands': bands, 'learned': self.learned,
                'emptyBands': no_action, 'longestAnyRewardLevelGap': max(0, sleep),
                'longestChoiceLevelGap': longest,
                'longestChoiceGapSpans': [[a + 1, b - 1] for a, b in pairs if b - a - 1 == longest],
                'longestChoiceGapActionLevels': [[n for n in sorted(real_pauses) if a < n < b]
                                                  for a, b in pairs if b - a - 1 == longest]}


def csv_text(records):
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    return out.getvalue()


def check_limits(c):
    # Reward rows often span several levels. Probe both sides of every threshold.
    for lvl, xp in enumerate(c.threshold, start=1):
        assert bisect_right(c.threshold, xp) == lvl
        if xp:
            assert bisect_right(c.threshold, xp - 1) == lvl - 1
    assert bisect_right(c.threshold, c.cap + 1) == 90
    assert all(bisect_right(c.threshold, c.cap - c.xp[k]) < 90 for k in c.required)
    probe = Walk(c, 'clock', 'AAA', set()).play()
    before = (probe.gross, len(probe.grants), len(probe.used))
    try:
        probe.award_one('c1_c02_clear')
    except AssertionError as error:
        assert error.args == ('c1_c02_clear',)
    else:
        raise AssertionError('shortcut XP allowed a second claim')
    assert before == (probe.gross, len(probe.grants), len(probe.used))
    return dict(distinctThresholds=90, belowThresholdChecks=89, aboveCap=True,
                missingMandatoryWithoutSides=len(c.required), shortcutDuplicateRejected=True)


def check_journey(c):
    j = c.journey
    hz = int(j['ticksPerSecond'])
    assert hz == 120 and len(j['runs']) == 3
    assert {r['template'] for r in j['runs']} == {'chase', 'guard', 'flow'}
    chapters, timing, readiness, totals = [], [], [], []
    for run in j['runs']:
        name = run['template']
        assert run['cleared'] and run['identicalRepeat'] and run['lowerRun']['cleared']
        w = Walk(c, 'standard', run['branches'], set()).play()
        assert len(w.grants) == len(run['checkpoints']) == 36
        for a, b in zip(w.grants, run['checkpoints'], strict=True):
            assert (a['keys'], a['event'], a['level'], a['xp']) == ([b['key']], b['trigger'], b['level'], b['xp']), (a, b)
        rooms = run['rooms'][:-1]
        trial = run['rooms'][-1]
        assert trial['node'] == 'ENDGAME_TRIAL' and trial['result'] == 'Cleared'
        assert len(rooms) == 16 and sum(room['ticks'] for room in run['rooms']) == run['ticks']
        assert all(room['won'] and room['level'] == bisect_right(c.threshold, room['startXp']) for room in rooms)
        at = 0
        expected = [(10, 1880), (35, 17043), (65, 44236), (90, 76433)]
        for chapter, (level, xp) in enumerate(expected, start=1):
            prefix = f'C{chapter}'
            block = [r for r in rooms if r['node'].startswith(prefix + '-')]
            close = w.closed[str(chapter)]
            assert len(block) == 4 and (close['level'], close['xp']) == (level, xp)
            ticks = sum(room['ticks'] for room in block)
            chapters.append(dict(build=name, route=run['branches'], chapter=prefix,
                xpGain=xp - at, cumulativeXp=xp, level=level, ticks=ticks, seconds=round(ticks / hz, 3)))
            at = xp
        for skill, info in w.learned.items():
            first = next(r for r in rooms if r['startXp'] >= info['threshold'])
            assert first['level'] >= info['level']
            readiness.append(dict(build=name, skill=skill, name=c.skills[skill]['Name'], **info,
                firstEligibleRoom=first['node'], firstRoomLevel=first['level'],
                combatSecondsBeforeRoom=round(sum(r['ticks'] for r in rooms[:rooms.index(first)]) / hz, 3)))
        retry = sum(p['ticks'] for p in run['retryProbes'])
        totals.append(dict(build=name, ticks=run['ticks'], mainTicks=run['ticks'] - trial['ticks'],
            trialTicks=trial['ticks'], seconds=round(run['ticks'] / hz, 3), lowGearTicks=run['lowerRun']['ticks'],
            extraDefeatTicks=retry, checkpointCount=len(w.grants)))
        for mode in c.clocks:
            rate = float(mode['combatScale'])
            extra = float(mode['secondsPerCheckpoint'])
            losses = int(mode['extraDefeatProbes'])
            assert rate > 0 and extra >= 0 and losses >= 0
            combat = (run['ticks'] + losses * retry) * rate / hz
            overhead = len(w.grants) * extra
            timing.append(dict(build=name, **mode, combatSeconds=round(combat, 3),
                               assumedNonCombatSeconds=overhead, totalMinutes=round((combat + overhead) / 60, 3)))
    return chapters, timing, readiness, totals


def report():
    c = Campaign()
    bounds = check_limits(c)
    chapters, times, skills, totals = check_journey(c)
    levels = [dict(level=i, xp=c.threshold[i - 1], xpToNext=r['ExpToNext'],
        hp=r['BaseHp'], mp=r['BaseMp'], attack=r['BaseAttack'], unlocks=r['Unlocks'])
        for i, r in enumerate(c.levels, start=1)]
    cases = {'main': ('standard', 'AAA', set()), 'shortcut': ('bridge', 'BBB', set()),
             'side': ('standard', 'ABA', {1, 2, 3, 4})}
    base = {k: Walk(c, *args).play().summarize() for k, args in cases.items()}
    assert [len(base[k]['actions']) for k in cases] == [36, 33, 40]
    assert base['shortcut']['closed'] == base['main']['closed']
    assert base['side']['nominalEndXP'] == 83553
    paths, empty, unlocked = [], Counter(), {}
    for first in ('standard', 'bridge', 'clock'):
        for forks in map(''.join, product('AB', repeat=3)):
            for bits in product((0, 1), repeat=4):
                hidden = {n for n, on in enumerate(bits, start=1) if on}
                walk = Walk(c, first, forks, hidden).play()
                o = walk.summarize()
                assert len(walk.used - c.required) == len(hidden)
                assert len(walk.clears) == (16 if first == 'standard' else 14)
                assert len(walk.used) == len(c.required) + len(hidden)
                assert o['trials']['level'] == 90 and o['trials']['xp'] == c.cap
                assert walk.gross - c.cap == sum(c.xp[k] for k in walk.used - c.required)
                empty.update(o['emptyBands'])
                at_cap = next(a for a in walk.grants if a['level'] == 90)
                rows_out = dict(route=first, branches=forks, sideMask=''.join(map(str, bits)),
                    fights=len(walk.clears), awards=len(walk.grants), uniqueClaims=len(walk.used),
                    nominalXp=walk.gross, creditedXp=o['trials']['xp'], excessXp=walk.gross - c.cap,
                    firstCapEvent=at_cap['event'], cappedBeforeClose=int('c4_q05_close' not in at_cap['keys']),
                    emptyChoiceBands='|'.join(map(str, o['emptyBands'])), longestChoiceGap=o['longestChoiceLevelGap'])
                for chapter, close in walk.closed.items():
                    rows_out['c' + chapter + 'Xp'] = close['xp']
                    rows_out['c' + chapter + 'Level'] = close['level']
                for skill, item in walk.learned.items():
                    if item['level'] == 1:
                        continue
                    rows_out[skill] = item['atLevel']
                    unlocked.setdefault(skill, set()).add(item['atLevel'])
                paths.append(rows_out)
    assert len(paths) == 384
    result = dict(scope='Guaranteed XP projection; not randomized loot, playtime or Unity. Inventory opportunity assumes crafting at the next safe workbench.',
        cap=c.cap, baseline=base, excludedProposals=c.conflicts, edges=bounds, scriptedCombat=totals,
        matrix=dict(paths=len(paths), emptyBandsByUpperLevel=dict(empty),
                    cappedBeforeClose=sum(p['cappedBeforeClose'] for p in paths),
                    maxChoiceLevelGap=max(p['longestChoiceGap'] for p in paths),
                    skillAwardLevels={k: sorted(v) for k, v in unlocked.items()}),
        journeyInput=c.journey['inputsSha256'],
        draftOnly={i: sorted(set(tokens(c.draft[i - 1]['Unlocks'])) - set(tokens(c.levels[i - 1]['Unlocks']))) for i in range(10, 91, 10)},
        sha256={p.relative_to(M4).as_posix(): sha256(p.read_bytes()).hexdigest() for p in sorted(USED)})
    return result, {'levels.csv': levels, 'chapters.csv': chapters, 'skill-unlocks.csv': skills,
                    'paths.csv': paths, 'duration.csv': times}


def main():
    if not __debug__:
        raise RuntimeError('Checks require Python without -O')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--write', action='store_true')
    args = cli.parse_args()
    result, tables = report()
    contents = {name: csv_text(records) for name, records in tables.items()}
    contents['report.json'] = json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True) + '\n'
    for name, data in contents.items():
        path = HERE / name
        if args.write:
            path.write_text(data, encoding='utf-8', newline='\n')
        elif not path.is_file() or path.read_text(encoding='utf-8') != data:
            raise ValueError(f'{name}: review drift before --write')
    print('PASS growth:', result['matrix'], result['scriptedCombat'])


if __name__ == '__main__':
    main()
