"""G09: independent ledger from Config/Campaign, with separate actual and projected coverage."""
import csv
import json
from bisect import bisect_right
from collections import Counter
from itertools import accumulate


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def write(folder, filename, data):
    with (folder / filename).open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(data)


STAFF = dict(worn_sword='worn_staff', watchman_blade='watchman_staff',
             tempered_blade='tempered_staff', gatebreaker_edge='gatebreaker_staff')
FACES = 'rail_trousers signal_belt pulley_bracelet tide_ring dial_compass reflection_stone moon_earring'.split()
EARLY = dict(build_a='tempered_blade', build_b='gatebreaker_edge', build_c='echo_charm')
LANES = ('standard', 'bridge', 'clock')
JOBS = ('swordsman', 'summoner')


def costs(s):
    return {k: int(v) for k, v in (part.split(':') for part in s.split('|') if part)}


def project(folder, stage):
    # Validate the actual profession projection before making any forecast for gated chapters.
    sword, staff = [json.loads((folder / (j + '.json')).read_text(encoding='utf8')) for j in JOBS]
    for section in ('ascensions', 'enhancements'):
        require(sword[section] == staff[section], section)
    for section in ('recipes', 'firstClears', 'items', 'progression'):
        for a, b in zip(sword[section], staff[section], strict=True):
            if section == 'recipes':
                a['outputItem'] = STAFF.get(a['outputItem'], a['outputItem'])
            elif section == 'firstClears':
                require(a['optionalPool'] == 0, a)
                for grant in a['grants']:
                    grant['itemId'] = STAFF.get(grant['itemId'], grant['itemId'])
            elif section == 'items' and a['id'] in STAFF:
                a['id'] = STAFF[a['id']]
                a['name'] = b['name']
            elif section == 'progression':
                for job, row in zip(JOBS, (a, b)):
                    tokens = row['unlocks'] or []
                    require(all(t.startswith('skill.' + job + '_') for t in tokens if t.startswith('skill.')), row)
                    row['unlocks'] = [t for t in tokens if not t.startswith('skill.')]
            require(a == b, (section, a, b))


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def audit(folder, stage, pin):
    project(folder, stage)
    def table(name):
        return read(folder / 'Config/Campaign' / (name + '.csv'))
    ledger = {r['RewardId']: r for r in table('Ledger') if r['Required'] == '1'}
    drops = {r['nodeId']: r for r in table('FirstClears')}
    mats = [i['id'] for i in table('Items') if i['kind'] == 'material']
    crafts = {r['id']: r for r in table('Recipes')}
    asc = {r['id']: r for r in table('Ascensions')}
    forge = {r['toLevel']: r for r in table('Enhancements')}
    curve = [0] + list(accumulate(int(r['expToNext']) for r in table('Progression')[:-1]))
    require(len(curve)==50 and [curve[i-1] for i in (10,20,35,50)]==[1880,17043,44236,76433], 'curve')
    require(len(ledger)==36 and len(mats)==11 and len(crafts)==14 and len(asc)==2 and len(forge)==3, 'shape')
    require(all(r['goldCost']=='0' for r in [*crafts.values(), *forge.values()]), 'gold cost')
    journal = [json.loads(line) for line in (folder / 'ledger.jsonl').read_text(encoding='utf8').splitlines()]
    expected, comparison, totals = [], [], []
    for lane in LANES:
        first, later = {}, {}
        for r in table('Routes'):
            if r['Route'] == lane:
                first.setdefault(r['Trigger'], []).append(r['RewardId'])
        for key, r in ledger.items():
            if not key.startswith('c1_'):
                later[r['Trigger']] = [key]
        payouts = first | later
        for plan, early in EARLY.items():
            actions = []
            for key in first:
                if key == 'claim:route_survey':
                    actions.append(('repair',lane))
                actions.append(('story',key))
            actions.append(('craft',early))
            first_len = 1 + len(actions)
            actions.extend(('story',key) for key in later)
            actions.extend(('craft',key) for key in crafts if key != early)
            actions.extend(('ascend',key) for key in asc)
            actions.extend([('paid','1'),('paid','2'),('free','2'),('paid','3'),('free','3')])
            actions.extend(('refine',f'C{i}-04') for i in range(1,5))
            actions.append(('preset',plan))
            for i, face in enumerate(FACES):
                actions.extend([('pin',face), ('win',f'C{i%2*2+1}-04'), ('win',f'C{i%2*2+2}-04'), ('buy',face)])
            actions.extend([('win','C3-04'), ('faces',plan)])
            for job in JOBS:
                limited = stage=='j23' and job=='summoner'
                records = [r for r in journal if (r['job'],r['lane'],r['plan'])==(job,lane,plan)]
                require(len(records)==(first_len if limited else len(actions)+1), (job,lane,plan,'row count'))
                def convert(item):
                    return STAFF.get(item,item) if job=='summoner' else item
                bag, claims, clears, gear = Counter(), [], [], [convert('worn_sword')]
                recipes, bought, target, choice = [], [], '', 'unselected'
                xp = rank = upgrade = seq = earned = refined = wins = pieces = rewarded = 0
                free = False
                for i, (action, key) in enumerate([('start',job)] + actions):
                    credit, debit, entitlement = '', '', []
                    if action=='story':
                        entitlement = payouts[key]
                        claims.extend(entitlement)
                        xp += sum(int(ledger[r]['XP']) for r in entitlement)
                        if key.startswith('clear:'):
                            clears.append(key)
                            drop = drops[key[6:]]
                            require(entitlement==[drop['rewardId']], key)
                            credit = '|'.join(f'{convert(k)}:{v}' for k,v in costs(drop['grants']).items())
                            for k,v in costs(credit).items():
                                if k in mats:
                                    bag[k] += v
                                else:
                                    gear.extend([k]*v)
                            if key.endswith('-04'):
                                earned |= 1 << (int(key[7])-1)
                    elif action=='repair':
                        choice, debit = lane, 'bell_cord:1'
                    elif action=='craft':
                        recipes.append(key)
                        output = convert(crafts[key]['outputItem'])
                        gear.append(output)
                        credit, debit = output+':1', crafts[key]['materialCosts']
                        seq += 1
                    elif action=='ascend':
                        require(int(asc[key]['fromRank'])==rank, key)
                        rank += 1
                        seq += 1
                        debit = asc[key]['materialCosts']
                    elif action in ('paid','free'):
                        require(free==(action=='free') and int(key)==upgrade+1, key)
                        if not free:
                            debit = forge[key]['materialCosts']
                        free = key!='1' and action=='paid'
                        if not free:
                            upgrade += 1
                        seq += 1
                    elif action=='refine':
                        bit = 1 << (int(key[1])-1)
                        require(earned & bit and not refined & bit, key)
                        refined |= bit
                    elif action=='pin':
                        require(not target and key in gear and key not in bought, key)
                        target = key
                    elif action=='win':
                        wins += 1
                        if wins<=14:
                            pieces += 1
                            rewarded += 1
                            credit = 'echo:1'
                    elif action=='buy':
                        require(pieces==2 and target==key, key)
                        pieces, target = 0, ''
                        bought.append(key)
                    if debit:
                        bag.subtract(costs(debit))
                    require(min(bag.values(),default=0)>=0, (job,lane,key,bag))
                    level = bisect_right(curve,xp)
                    rem = xp-curve[level-1]
                    base = dict(job=job,lane=lane,plan=plan,step=i+1,action=action,id=key)
                    expected.append(dict(**base,rights='|'.join(entitlement),xp=xp,level=level,remainder=rem,
                        claims=len(claims),firstWins=len(clears),credit=credit,debit=debit or ('echo:2' if action=='buy' else ''),
                        **{m:bag[m] for m in mats},gear=len(gear),rank=rank,forge=upgrade,free=int(free),seq=seq,
                        seals=refined,wins=wins,pieces=pieces,patterns=len(bought),target=target))
                    if i>=len(records):
                        comparison.append(dict(**base,status='J23_GATED',actualLevel='',actualClaims='',actualPieces='',ticks=''))
                        continue
                    r = records[i]
                    test = dict(action=action,id=key,level=level,experience=rem,encounterCounter=len(clears),
                        landmarkChoice=choice,rank=rank,forge=upgrade,free=free,seq=seq,earned=earned,refined=refined,
                        Wins=wins,Pieces=pieces,Rewarded=rewarded,Target=target,Found=[],Bought=bought)
                    for field,value in test.items():
                        require(r[field]==value, (base,field,r[field],value))
                    for field,value in [('gear',gear),('claimedRewards',claims),('clears',clears),('recipes',recipes),('bag',bag)]:
                        require(Counter(r[field])==Counter(value),(base,field,r[field],value))
                    require((0<r['ticks']<=30000) if action=='win' else r['ticks']==0,base)
                    comparison.append(dict(**base,status='MATCH',actualLevel=r['level'],actualClaims=len(r['claimedRewards']),
                         actualPieces=r['Pieces'],ticks=r['ticks']))
                require(xp==76433 and len(claims)==len(set(claims))==36 and len(clears)==(16 if lane=='standard' else 14)
                    and len(gear)==18 and len(bought)==7 and seq==21 and pieces==0 and rewarded==14, (job,lane,plan))
                require(+bag==(Counter(iron_ore=1,ash_wood=3,bell_cord=1) if lane=='standard' else Counter()),bag)
                last = records[-1]
                totals.append(dict(job=job,lane=lane,plan=plan,expectedLevel=level,expectedXP=xp,expectedClaims=len(claims),
                    expectedFirstWins=len(clears),expectedActions=1+len(actions),expectedRecipes=len(recipes),expectedPatterns=len(bought),
                    expectedOre=bag['iron_ore'],expectedWood=bag['ash_wood'],expectedCord=bag['bell_cord'],
                    observedLevel=last['level'],observedClaims=len(last['claimedRewards']),observedFirstWins=len(last['clears']),
                    observedActions=len(records),observedRecipes=len(last['recipes']),observedPatterns=len(last['Bought']),
                    echoTicks=sum(r['ticks'] for r in records),status='J23_C1_ONLY' if limited else 'FULL_ACCOUNT'))
    require(len(journal)==sum(r['observedActions'] for r in totals),'extra records')
    write(folder,'expected.csv',expected)
    write(folder,'comparison.csv',comparison)
    write(folder,'routes.csv',totals)
    seats = read(folder/'seats.csv')
    faces = read(folder/'faces.csv')
    partners = read(folder/'partners.csv')
    require(all(p['actual']==p['expected'] for p in partners) and len(partners)>=52, 'partner inputs')
    require(len(seats)==9 and len(faces)==(189 if stage=='j23' else 378),'seat/face count')
    if stage=='full':
        sword = [r for r in faces if r['job']=='swordsman']
        staff = [dict(r,job='swordsman') for r in faces if r['job']=='summoner']
        require(sword==staff,'mismatched profession effects')
    summary = dict(stage=stage,sha256=pin,expectedRows=len(expected),matchedRows=len(journal),gatedRows=len(expected)-len(journal),
        expectedRoutes=len(totals),endgameAccounts=sum(r['observedLevel']==50 for r in totals),pairs=len(seats),
        faceTests=len(faces),partnerChecks=len(partners),signals=len(read(folder/'signals.csv')),
        echoBattles=sum(r['action']=='win' for r in journal),echoTicks=sum(r['ticks'] for r in journal))
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    print(summary)
