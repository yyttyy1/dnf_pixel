"""Check the P29 proposal and P50 event index against the freshly compiled originals."""
import csv
from hashlib import sha256
import json
from math import ceil
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'P29'
TRACE = HERE.parent / 'P50'
BLADE = 'swordsman_edge_storm'
SWORDS = {'swordsman_star_lift', 'swordsman_far_arc'}
ORDERS = {'summoner_return_arc', 'summoner_step_wall'}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def read(file):
    return list(csv.DictReader(file.read_text('utf-8-sig').splitlines()))


def index(rows, *cols):
    result = {tuple(r[key] for key in cols): r for r in rows}
    need(len(result) == len(rows), f'duplicate identity: {cols}')
    return result


def verify_hits(events, origins):
    accepted, hits = {}, set()
    for row in events:
        skill, segment = row['skill'], row['segment']
        sword = skill.startswith('swordsman_')
        need((skill, segment) in origins or (sword and not segment and row['kind'] == 'free' and
             any(s == skill for s, _ in origins)), 'unknown segment or command label')
        identity = (row['run'], row['seat'], row['action'])
        if row['kind'] == 'accept':
            need(identity not in accepted, 'duplicate action')
            accepted[identity] = row
        first = accepted.get(identity)
        need(first and first['skill'] == skill and row['command'] == first['command'] and
             int(row['tick']) >= int(first['tick']), 'wrong action or command')
        if row['kind'] != 'hit':
            continue
        need(row['actor'] == origins[skill,segment]['actor'], 'wrong attack source')
        if row['actor'] == 'pet':
            need(row['pet'] == first['pet'] != '0', 'wrong pet')
        key = (*identity, row['command'], row['pet'], segment, row['attack'], row['target'])
        need(row['target'] and key not in hits, 'duplicate hit')
        hits.add(key)
    return len(hits)


def trace(rows, runs, commands):
    origins = index(read(TRACE / 'origins.csv'), 'skill', 'segment')
    need(origins.keys() == rows.keys(), 'trace inventory drift')
    events = read(TRACE / 'events.csv')
    results = index(read(TRACE / 'results.csv'), 'case', 'run', 'seat')
    hits = verify_hits(events, origins)
    for key, result in results.items():
        records = [e for e in events if (e['case'], e['run'], e['seat']) == key]
        need(result['sameState'] == result['sameReceipts'] == 'yes' and len(records) == int(result['events'])
             and sum(e['kind']=='hit' for e in records) == int(result['hits']), f'trace result drift: {key}')
    need(sum(int(r['events']) for r in results.values()) == len(events), 'orphan trace')
    for skill in SWORDS | {BLADE}:
        recorded = [e for e in events if e['case'] == skill]
        original = runs[skill,True]
        ticks = [ceil(e['wall'] * 120 / 1000) for e in original['events']]
        need([int(e['tick']) for e in recorded if e['kind']=='swing'] == ticks, skill + ' swing')
        need([int(e['tick']) for e in recorded if e['kind']=='hit'] == [t for t in ticks for _ in range(2)], skill + ' hits')
        need([int(e['tick']) for e in recorded if e['kind']=='free'] == [ceil(original['wall'] * 120 / 1000)], skill + ' free')
    for case, skill, seat in [('feather','summoner_feather','0'), ('return','summoner_return_arc','0'),
                              ('return','summoner_return_arc','1'), ('wall','summoner_step_wall','0')]:
        # Our hit receipt is aggregated; P50 uses one record per enemy. The feather fixture swaps
        # targets, so only compare its timing, attack and original command, not the two-target total.
        hit_rows = [e for e in events if e['case']==case and e['skill']==skill and e['seat']==seat and e['kind']=='hit']
        observed = {(int(e['tick']),e['phase'],int(e['command']),int(e['pet']),int(e['attack'])) for e in hit_rows}
        expected = {(e['tick'], e['Outcome'], e['CommandSequence'], e['PetInstanceId'], e['AttackSequence'])
                    for e in commands[skill,]['events'] if e['Kind'].startswith('summon.hit.') and e['CommandSequence']==2}
        need(observed == expected and observed, case + ' trace mismatch')
        if case != 'feather':
            need(sum(float(e['amount']) for e in hit_rows) == 20000 - commands[skill,]['enemyHp'], case + ' power')
    for reason in ('hurt','recall','timeout','focus','miss'):
        records = [e for e in events if e['case']=='feather-'+reason and e['skill']=='summoner_feather']
        need(not any(e['kind']=='hit' for e in records) and any(e['kind'] in ('cancel','expire') and
             e['phase']==reason for e in records), reason + ' late feather')
    sample = next(e for e in events if e['case']=='return' and e['kind']=='hit' and e['actor']=='pet')
    refusals = []
    for change in ({'actor':'owner'}, {'command':'999'}, {'pet':'2'}, {'seat':'9'}, {'segment':'out'}, {}):
        version = [dict(e, **change) if e is sample else e for e in events] if change else events + [sample]
        try:
            verify_hits(version, origins)
        except ValueError as exc:
            refusals.append(str(exc))
        else:
            raise ValueError('bad trace accepted: ' + str(change))
    need(verify_hits(events, origins) == hits, 'original restore')
    return origins, events, dict(cases=len(results), events=len(events), hits=hits, refused=refusals)


def snapshots(root, old, p29):
    result = {}
    previous, prior_runs, prior_commands = {}, {}, {}
    new = {'J26': set(), 'P23': SWORDS, 'P39': ORDERS}
    layout = {'J26': [73,73], 'P23': [229,73], 'P39': [229,229]}
    for label in ('J26','P23','P39'):
        folder = root / label
        data = p29['tables'](folder)
        probe = json.loads((folder / 'probe.json').read_bytes())
        review = json.loads((folder / 'review.json').read_bytes())
        rows = index(review['rows'], 'skill', 'segment')
        runs = index(probe['runs'], 'id', 'connect')
        commands = index(review['commands'], 'id')
        v2 = p29['v2']['inspect'](data, iter(probe['runs']))
        gear, effects = p29['gear_rows'](data, probe)
        need(list(csv.reader((BASE / 'conflicts.csv').read_text('utf8').splitlines()))[1:] ==
             [list(map(str,row)) for row in gear], 'P29 equipment drift')
        need(probe['originalCast'] == old['j25']['cast120Hz'], 'P29 cost or cooldown drift')
        need([job['sets'] for job in probe['jobs']] == layout[label], label + ' slots')
        items, windows, seat = p29['skill_rows'](data, probe, probe)
        need(windows == old['first']['comparisonMs'], 'P29 callback drift')
        skill, = [s for s in data['skills'] if s['id']==BLADE]
        p29['eligible'](old['first']['proposal'], skill, seat)
        rejected = p29['rejects'](data, seat, skill, effects)
        need(rejected == old['rejected'], 'P29 rejections changed')
        skills = {(row[1],row[10]): row for row in items}
        need(len(items)==len(skills) and rows.keys()==skills.keys(), 'duplicate or missing target')
        if label == 'J26':
            # P29's 来源 column describes the earlier J23 -> J25 transition, not this review.
            historical = list(csv.reader((BASE / 'segments.csv').read_text('utf8').splitlines()))[1:]
            need([r[:3]+r[4:] for r in historical] == [list(map(str,r[:3]+r[4:])) for r in items], 'P29 skill drift')
        else:
            for original, current in [(previous, skills), (prior_runs, runs), (prior_commands, commands)]:
                need(original.keys() <= current.keys(), label + ' removed target')
                for key, value in original.items():
                    need(value == current[key], f'{label} changed original {key}')
            added = skills.keys() - previous.keys()
            need({s for s,_ in added} == new[label] and len(added)==(6 if label=='P23' else 2), 'unexpected additions')
        need([k for k,r in rows.items() if r['Proposal']] == [(BLADE,'wave')] and
             not any(r['Authorized'] for r in rows.values()), 'grant drift')
        result[label] = dict(rows=len(rows), **v2['counts'], originalCommandsReplayedTwice=len(commands),
                             legalLayouts=layout[label], levelAndSlotChecks=sum(j['gates'] for j in probe['jobs']),
                             gearRows=len(gear), p29Refusals=len(rejected), segmentRefusals=len(review['refusals']))
        previous, prior_runs, prior_commands = skills, runs, commands
    echo = json.loads((HERE.parent / 'P53/report.json').read_bytes())
    need(echo['authorized'] is False, 'P53 may not grant')
    for hit, name in ((False,'allMiss'),(True,'allHit')):
        original = echo['rows'][name]['original']
        actual = runs[BLADE,hit]
        need(original['callbacksQ'] == [e['wall'] * 3 for e in actual['events']] and
             original['FreeQ'] == actual['wall'] * 3 and sum(original['stopsQ']) == actual['paused'] * 3,
             name + ' P53 original drift')
    return result, rows, runs, commands, skills, review, probe


def compare(root, old, p29, record):
    result, rows, runs, commands, skills, review, probe = snapshots(root, old, p29)
    origins, events, evidence = trace(rows, runs, commands)
    why = {'PROPOSAL_ONLY':'仅允许 P29 离线载体对照；无正式目标表', 'KEEP_OWNER':'本体段，无独立命中；保留原载体',
           'NO_TARGET_GRANT':'字段可寻址，无该命中段的目标授权', 'NO_SEGMENTS_OR_SLOTS':'指令无战役段和字段白名单；事件标签不可覆盖'}
    lines = []
    for (skill,segment), row in rows.items():
        src = skills[skill,segment]
        origin = 'P23' if skill in SWORDS else 'P39' if skill in ORDERS else 'J26'
        change = 'unchanged' if origin=='J26' else 'added'
        actor = origins[skill,segment]
        records = [e for e in events if e['skill']==skill and e['segment']==segment]
        replay = 'commands' if not segment else 'timelines'
        flag = lambda name: str(row[name]).lower()
        lines.append([row['job'], skill, segment, origin, change, why[row['Reason']], flag('Proposal'), flag('Authorized'),
                      src[2], src[4],src[5],src[8],src[9],src[11],src[12],src[13],src[14],flag('Declared'),
                      actor['actor'],actor['end'],f'originals.json#{replay}/{skill}',len(records)])
    csv_text = p29['csv_text']('job skill segment origin delta reason proposal authorized name level slots mp cdTicks carrier durationMs events overrideSlots carrierDeclared actor end replay traceRows', lines)
    originals = dict(timelines={s:{'allMiss':runs[s,False],'allHit':runs[s,True]} for s,h in runs if h},
                     commands={s:row for (s,),row in commands.items()}, blade120Hz=probe['originalCast'])
    summary = dict(scope='只读预检，未加载正式授权表。职业槽位不等于护石槽位。', authorized=0,
                   proposalOnly=old['first']['proposal'], stages=result, trace=evidence,
                   P53Original='allMiss/allHit equal', refusals=review['refusals'])
    for file, obj in [('report.json',summary), ('originals.json',originals)]:
        (root / file).write_bytes((json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode())
    (root / 'segments.csv').write_bytes(csv_text.encode())
    outputs = ['inputs.sha256','segments.csv','originals.json','report.json']
    files = {name:root / name for name in outputs}
    files.update({name:HERE / name for name in ['Runtime/SegmentDiff.cs','Check.cs','check.py','compare.py']})
    manifest = ''.join(f'{sha256(path.read_bytes()).hexdigest()}  {name}\n' for name,path in sorted(files.items()))
    (root / 'evidence.sha256').write_bytes(manifest.encode())
    for name in outputs + ['evidence.sha256']:
        data = (root / name).read_bytes()
        if record:
            (HERE / name).write_bytes(data)
        else:
            need((HERE / name).read_bytes() == data, 'P55 evidence drift: ' + name)
    print('PASS', len(lines), 'targets; zero grants;', evidence['events'], 'events;', sha256(manifest.encode()).hexdigest())
