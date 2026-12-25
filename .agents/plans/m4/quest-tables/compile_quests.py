"""Join the existing chapter ledger to playable intents. No player state or Unity writes."""

from itertools import accumulate
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
BRIDGE = M4 / 'data-bridge'
BASE = BRIDGE / 'candidate'
sys.dont_write_bytecode = True
sys.path[:0] = [str(BRIDGE), str(M4 / 'regions')]
from merge import rows, index, require, parts
from verify import check_graph, replay


def upstream():
    """Require the reviewed sources, not stale stage trees, generated fixtures or old drops."""
    source = {
        'ExperienceLedger': ['chapter-encounters/chapter1-experience-ledger', 'regions/experience-ledger'],
        'EncounterC1': ['chapter-encounters/chapter1-encounters'],
        'RouteC1': ['chapter-encounters/chapter1-route-rewards'],
        'Region': ['regions/regions'], 'Node': ['regions/nodes'], 'EnemyPlan': ['regions/enemies'],
        'FirstClear': ['equipment/FirstClear'],
    }
    tables = {}
    for table, paths in source.items():
        folder = 'Config' if table == 'FirstClear' else 'Planning'
        tables[table] = rows(BASE / folder / (table + '.csv'))
        originals = [r for name in paths for r in rows(M4 / (name + '.csv'))]
        require(tables[table] == originals, f'{table}: bridge source drift')
    for table in ('WorldInteractable', 'WorldRoute', 'CharacterProgression'):
        tables[table] = rows(BASE / 'Config' / (table + '.csv'))
    return tables


# A hub opens a panel or the route map. It is never sufficient proof of completion.
PANELS = {'claim:' + trigger: 'notice_board' for trigger in
          ('patrol_report', 'slope_survey', 'tower_route', 'chapter_close')}
PANELS['claim:mine_close'] = 'workshop'
C1_STEPS = ('clear:C1-01', 'claim:patrol_report', 'clear:C1-02', 'claim:slope_survey',
            'clear:C1-03', 'claim:tower_route', 'claim:tower_briefing', 'clear:C1-04', 'claim:chapter_close')
C1_ANCHORS = ('01', '01', '02', '02', '03', '03', '04', '04', '04')


def legacy_credits(triggers):
    # Paid values are frozen by LegacyBridge; never derive migration amounts from live DropTable.
    text = (M4 / 'integration/LegacyBridge.cs').read_text(encoding='utf-8')
    floors = re.findall(r'Cleared\((\d+), "([^"]+)", (\d+)\);', text)
    require(floors == [('1', 'clear:C1-01', '60'), ('2', 'clear:C1-02', '90'),
                       ('3', 'clear:C1-04', '120')], 'legacy proof changed')
    require('discoveredEvents.Contains(WorldService.HiddenEventId)) Credit("resolve:C1-H1", 0)' in text,
            'legacy rescue proof changed')
    result = []
    for floor, trigger, paid in [*floors, ('', 'resolve:C1-H1', '0')]:
        row = triggers[trigger]
        diff = int(row['XP']) - int(paid)
        require(diff >= 0, f'{trigger}: negative credit')
        result.append(dict(ProofCollection='claimedRewards' if floor else 'world.discoveredEvents',
                           ProofKey='floor:' + floor if floor else 'hidden.lamplighter',
                           RewardId=row['RewardId'], HistoricalXP=paid, MissingKeyXP=str(diff),
                           RestoreClearFlag=trigger if floor else ''))
    return result


def compile_tables(data):
    ledger = index(data['ExperienceLedger'], 'RewardId')
    triggers = index(ledger.values(), 'Trigger')
    clears = index(data['FirstClear'], 'NodeId')
    index(clears.values(), 'RewardId')
    entries = index(data['WorldInteractable'], 'Id')
    paths = index(data['WorldRoute'], 'Id')
    c1 = index(data['EncounterC1'], 'NodeId')
    nodes = index(data['Node'], 'NodeId')
    regions = index(data['Region'], 'Chapter')
    thresholds = list(accumulate((int(r['ExpToNext']) for r in data['CharacterProgression'][:-1]), initial=0))
    require(len(ledger) == 40 and len(clears) == 16 and len(c1) == 5, 'incomplete chapters')
    for key, row in ledger.items():
        prefix, label = row['Trigger'].split(':')
        require(label and row['Kind'] == {'clear': 'encounter', 'claim': 'story', 'resolve': 'hidden'}[prefix]
                and row['Required'] == ('0' if prefix == 'resolve' else '1') and row['RepeatPolicy'] == 'once'
                and row['Notes'] and int(row['XP']) > 0, f'{key}: ledger policy')
        if prefix == 'clear':
            require(clears[label]['RewardId'] == key and clears[label]['Grants'], f'{key}: FirstClear link')
            require(label in c1 or not clears[label]['OptionalPool'], f'{label}: regional optional pool')
    check_graph(regions, nodes, index(data['EnemyPlan'], 'Id'), ledger, thresholds)

    quests, rewards, sources = [], [], []
    for key, row in ledger.items():
        panel = PANELS.get(row['Trigger'], 'gate')
        require(entries[panel]['OutcomeKind'] == 'panel' and entries[panel]['OutcomeValue'] == panel,
                f'{panel}: not a world panel')
        quests.append(dict(Id='quest_' + key, EntryId=panel, ResultFlag='claimedRewards:' + key, RewardId=key))
        rewards.append(dict(Id='xp_' + key, RewardId=key, EntryKind='xp', Entry='xp', Quantity=row['XP']))

    def source(key, route, node, action, after, *, path='', step='', survey=False):
        trigger = 'claim:route_survey' if survey else ledger[key]['Trigger']
        anchor = c1[node] if path and node else nodes[node] if node else None
        area = anchor['AreaId'] if anchor else paths[path]['Area']
        flag = event = proof = first = ''
        if action == 'Fight':
            proof = 'RoomCleared:' + node
            flag = 'clear:' + node
            first = node
            require(flag == trigger and clears[first]['RewardId'] == key, f'{key}: room mismatch')
        elif action == 'Rescue':
            proof, event, flag = 'C1-04:WallStunned:gate_wall_charge', 'hidden.lamplighter', 'event.lamplighter.rescued'
        elif action == 'Resolve':
            proof, event = 'OnInteraction', node
        elif action == 'Choose':
            proof, flag = 'OnInteraction', 'choice:' + node
        else:
            proof = 'ClaimChapter' if path else 'OnInteraction'
        sources.append(dict(QuestId='quest_' + key, RewardId=key, EntryId=PANELS.get(trigger, 'gate'),
                            Route=route, WorldRouteId=path, Step=step, AreaId=area, NodeId=node,
                            Action=action, Trigger=trigger, GrantMode='backfill' if survey else 'direct',
                            AfterRewardId=after, Proof=proof, FirstClearNodeId=first, WorldFlag=flag,
                            DiscoveredEvent=event))

    require(len(data['RouteC1']) == 27, 'C1 route coverage')
    for route in ('standard', 'bridge', 'clock'):
        steps = index([r for r in data['RouteC1'] if r['Route'] == route], 'Step')
        for i, (trigger, suffix) in enumerate(zip(C1_STEPS, C1_ANCHORS), 1):
            row = steps[str(i)]
            path = row['WorldRouteId']
            require((paths[path]['RequiredChoice'] or 'standard') == route, f'{route}: route choice')
            if route != 'standard':
                repair = entries[route]
                require(repair['RequirementValue'] == 'bell_cord' and repair['RequirementAmount'] == '1'
                        and repair['OutcomeFlag'] == paths[path]['RequiredFlag'] == paths[path]['EntryFlag'],
                        f'{route}: repair proof')
            survey = route != 'standard' and 3 <= i <= 6
            require(row['RewardId'] == triggers[trigger]['RewardId'] and
                    row['GrantMode'] == ('backfill' if survey else 'direct') and
                    row['Trigger'] == ('claim:route_survey' if survey else trigger), f'{route}/{i}: trigger')
            if route != 'standard' and i <= 2:
                continue  # Common start before selecting a route: one canonical source.
            previous = 2 if survey else i - 1
            after = steps[str(previous)]['RewardId'] if previous else ''
            action = 'Survey' if survey else 'Fight' if trigger.startswith('clear:') else 'Deliver'
            source(row['RewardId'], route, '' if survey else 'C1-' + suffix, action, after,
                   path=path, step=str(i), survey=survey)
        source(triggers['resolve:C1-H1']['RewardId'], route, 'C1-H1', 'Rescue', steps['7']['RewardId'], path=path)

    close = triggers['claim:chapter_close']['RewardId']
    for chapter in ('C2', 'C3', 'C4'):
        area = regions[chapter]['AreaId']
        for branch in ('A', 'B'):
            after = close
            for part in ('01', '02', branch, '03', '04'):
                node = chapter + '-' + part
                current = nodes[node]
                shared = part in ('01', '02')
                route = area if shared else chapter + '-' + branch
                for key in parts(current['RewardIds']):
                    if not shared or branch == 'A':
                        action = 'Choose' if part == branch else 'Fight' if ledger[key]['Kind'] == 'encounter' else 'Deliver'
                        source(key, route, node, action, after)
                    after = key
                if current['Side']:
                    require(part == ('04' if chapter == 'C3' else '03'), f'{chapter}: hidden timing')
                    side = nodes[current['Side']]
                    source(side['RewardIds'], route, side['NodeId'], 'Resolve', after)
        close = after

    require({s['RewardId'] for s in sources} == ledger.keys(), 'unreachable or foreign entitlement')
    proof = replay(data['RouteC1'], nodes, ledger, thresholds, {})
    proof['scope'] = 'merged XP and branch gates, not combat'
    return {'Config/Quest.csv': quests, 'Config/Reward.csv': rewards,
            'Planning/QuestSource.csv': sources, 'Planning/LegacyCredit.csv': legacy_credits(triggers)}, proof
