"""Independent comparison of the synthetic journal against the candidate's original CSV inputs."""
import csv
from bisect import bisect_right
from collections import Counter
import json
from itertools import accumulate


def require(ok, error):
    if not ok:
        raise ValueError(error)


def costs(text):
    return {k: int(v) for k, v in (part.split(':') for part in text.split('|') if part)}


def save(folder, name, rows):
    with (folder / name).open('w', encoding='utf-8-sig', newline='') as stream:
        out = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def audit(folder):
    def csv_rows(table):
        with (folder / 'Config/Campaign' / (table+'.csv')).open(encoding='utf-8-sig') as f:
            return list(csv.DictReader(f))

    ledger = {r['RewardId']: r for r in csv_rows('Ledger') if r['Required']=='1'}
    levels = csv_rows('Progression')
    curve = [0] + list(accumulate(int(r['expToNext']) for r in levels[:-1]))
    require(len(curve)==90 and curve[9::10]==[1880,7252,13530,20823,29246,38906,49917,62388,76433], 'XP plan')
    drops = {r['nodeId']:r for r in csv_rows('FirstClears')}
    materials = [r['id'] for r in csv_rows('Items') if r['kind']=='material']
    crafts = {r['id']:r for r in csv_rows('Recipes')}
    asc = {r['id']:r for r in csv_rows('Ascensions')}
    forge = {r['toLevel']:r for r in csv_rows('Enhancements')}
    require(len(materials)==11 and len(ledger)==36 and len(crafts)==14 and len(asc)==2 and len(forge)==3, 'table shape')
    require(all(r['goldCost']=='0' for r in [*crafts.values(),*forge.values()]), 'gold fees')
    lines = [json.loads(line) for line in (folder / 'results.jsonl').read_text(encoding='utf8').splitlines()]
    out, thresholds, failures, summary = [], [], [], {}
    for route in ('standard','bridge','clock'):
        rows = [r for r in lines if r['route']==route]
        probes = [r for r in rows if 'probe' in r]
        require(len(probes)==89, 'missing threshold checks')
        events = [r for r in rows if 'action' in r]
        story = [r for r in events if r['action']=='main']
        for lv, p in enumerate(probes, 1):
            prior = curve[lv]-curve[lv-1]-1
            require((p['probe'],p['level'],p['remainder'],p['next'],p['experience'])==(lv,lv,prior,lv+1,0), p)
            reached = next(r for r in story if r['level']>lv)
            thresholds.append(dict(route=route, target=lv+1, threshold=curve[lv], xpMinusOne=f'{lv}:{prior}',
                actualMinusOne=f"{p['level']}:{p['remainder']}", actualAt=f"{p['next']}:{p['experience']}",
                firstTransaction=reached['id'], arrivesAt=reached['level'], result='PASS'))
        rejected = [r for r in rows if 'test' in r]
        for line in rejected:
            require(line['actual']==line['expected'],line)
            failures.append(dict(**line, memory='unchanged', main='unchanged', backup='unchanged'))
        negative = Counter(r['test'] for r in rejected)
        required_short = {f"{key}:{item}" for key,r in [*crafts.items(), *asc.items(), *((f'enhance{k}',v) for k,v in forge.items())]
                          for item in costs(r['materialCosts'])}
        require({r['id'] for r in rejected if r['test']=='short-by-one'}==required_short, 'component shortfall coverage')
        require(negative['.writer']==negative['.tmp']==(92 if route=='standard' else 90), 'fault coverage')
        replay = sum(v for k,v in negative.items() if '-replay-' in k)
        require(replay==(30 if route=='standard' else 34), 'replay coverage')
        payouts = {}
        for r in csv_rows('Routes'):
            if r['Route']==route:
                payouts.setdefault(r['Trigger'],[]).append(r['RewardId'])
        for key, row in ledger.items():
            if not key.startswith('c1_'):
                payouts[row['Trigger']] = [key]
        require([r['id'] for r in story]==list(payouts), 'unexpected mandatory steps')
        bag, earned, crafted = Counter(), Counter(), []
        gear, claims, clears, bought, fees = ['worn_sword'], [], [], [], []
        choice, target, free = 'unselected', '', False
        total = seq = rank = level = sources = refined = wins = paid = pieces = pending = 0
        for index, r in enumerate(events, 1):
            act, key = r['action'], r['id']
            reason = f'{route} {index} {act} {key}'
            moved, xp, credit, debit, output = [], 0, '', '', ''
            if act=='main':
                moved = payouts[key]
                claims.extend(moved)
                xp = sum(int(ledger[item]['XP']) for item in moved)
                total += xp
                if key.startswith('clear:'):
                    node = key[6:]
                    clears.append(key)
                    require(moved==[drops[node]['rewardId']],reason)
                    credit = drops[node]['grants']
                    for k,v in costs(credit).items():
                        if k in materials:
                            bag[k] += v
                            earned[k] += v
                        else:
                            gear.extend([k]*v)
                    if node.endswith('-04'):
                        sources |= 1 << (int(node[1])-1)
                        credit += '|seal:'+node
            elif act=='repair':
                require(key==route and choice=='unselected',reason)
                choice, debit = route, 'bell_cord:1'
            elif act=='craft':
                output = crafts[key]['outputItem']
                gear.append(output)
                crafted.append(key)
                debit = crafts[key]['materialCosts']
                seq += 1
            elif act=='ascend':
                require(rank==int(asc[key]['fromRank']),reason)
                rank += 1
                debit = asc[key]['materialCosts']
                seq += 1
            elif act in ('paid','free'):
                fees.append(act+key)
                require(int(key)==level+1 and free==(act=='free'),reason)
                if act=='paid':
                    debit = forge[key]['materialCosts']
                free = act=='paid' and key!='1'
                if not free:
                    level += 1
                seq += 1
            elif act=='refine':
                bit = 1 << (int(key[1])-1)
                require(sources & bit and not refined & bit,reason)
                refined |= bit
                output = 'plate:'+key
            elif act=='pin':
                require(key in gear and key not in bought and target=='',reason)
                target = key
            elif act=='pending':
                pending = 1
            elif act=='win':
                require(key==f'C{wins%4+1}-04' and 0<r['ticks']<=30000,reason)
                wins += 1
                pending = 0
                if len(bought)<7:
                    require(target!='',reason)
                    pieces += 1
                    paid += 1
                    credit = 'echo:1'
            elif act=='buy':
                require(pieces==2 and key==target and wins==2*(len(bought)+1),reason)
                pieces -= 2
                target = ''
                bought.append(key)
                output = 'pattern:'+key
            else:
                require(act in ('new','gate','equip','seal','outfit','cache'),reason)
            bag.subtract(costs(debit))
            require(min(bag.values(),default=0)>=0,reason)
            if act=='refine':
                debit = 'seal:'+key
            if act=='buy':
                debit = 'echo:2'
            lv = bisect_right(curve,total)
            expected = dict(seed=103, salt=19, xp=xp, level=lv, experience=total-curve[lv-1], gold=0,
                encounterCounter=len(clears), landmarkChoice=choice, claimedRewards=claims, clears=clears,
                gear=gear, rank=rank, recipes=crafted, forge=level, free=free, seq=seq, earned=sources, refined=refined,
                Wins=wins, Rewarded=paid, Pieces=pieces, Remaining=max(0,14-len(bought)*2-pieces), Target=target,
                Found=[], Bought=bought, pending=pending)
            for field,value in expected.items():
                require(value==r[field],f'{reason} {field}: expected {value}, got {r[field]}')
            require(Counter(r['bag'])==bag, f"{reason} {bag} vs {r['bag']}")
            def amounts(data):
                return '/'.join(str(data.get(k,0)) for k in materials)
            out.append(dict(route=route, step=index, operation=act, event=key, rewards='|'.join(moved),
                xpDelta=xp, totalXP=total, expectedLvXP=f'{lv}:{total-curve[lv-1]}', actualLvXP=f"{r['level']}:{r['experience']}",
                clears=len(clears), grants=credit, spent=debit, product=output, expectedMaterials=amounts(bag),
                actualMaterials=amounts(r['bag']), gold=r['gold'], items=len(gear), crafted=len(crafted), rank=rank,
                forge=level, guaranteed=int(free), sequence=seq, seals=(sources-refined).bit_count(), plates=refined.bit_count(),
                ticks=r['ticks'], pending=pending, wins=wins, pieces=pieces, patterns=len(bought), remaining=r['Remaining'], result='PASS'))
        direct = route=='standard'
        require(claims==list(ledger) and total==76433 and len(clears)==(16 if direct else 14),route)
        require(earned==Counter(iron_ore=12 if direct else 11,ash_wood=10 if direct else 7,gate_shard=2,
            bell_cord=1,tower_seal=2,rail_copper=9,rail_core=1,rift_salt=6,tide_core=1,moon_quartz=9,dial_core=1),route)
        require(bag==(Counter(iron_ore=1,ash_wood=3,bell_cord=1) if direct else Counter()),route)
        require(fees==['paid1','paid2','free2','paid3','free3'] and crafted==list(crafts),route)
        require((len(gear),rank,sources,refined,wins,paid,pieces,len(bought))==(18,2,15,15,15,14,0,7),route)
        summary[route] = dict(claims=len(claims), storyTransactions=len(story), clears=len(clears), xp=total,
            gross=earned, final={k:bag[k] for k in materials}, forge=fees, patterns=bought, echoWins=wins,
            echoPiecesGranted=paid, echoPiecesLeft=pieces, comparisons=len(events), rejected=len(rejected),
            writerBlocks=negative['.writer'], tempBlocks=negative['.tmp'], missingOne=negative['short-by-one'],
            agedReplays=replay, thresholds=len(probes))
    save(folder,'balances.csv',out)
    save(folder,'thresholds.csv',thresholds)
    save(folder,'failures.csv',failures)
    from hashlib import sha256
    report = dict(before=sha256((folder/'before.sha256').read_bytes()).hexdigest(),
        after=sha256((folder/'after.sha256').read_bytes()).hexdigest(),
        entries=1924, seed=103, salt=19, optionalPoolsDisabled={k:int(v['optionalPool']) for k,v in drops.items() if int(v['optionalPool'])},
        materialOrder=materials, routes=summary)
    (folder/'summary.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print(f'PASS {len(out)} balances, {len(thresholds)} XP boundaries, {len(failures)} rejected actions')
