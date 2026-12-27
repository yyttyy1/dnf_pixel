"""Reduce per-tick snapshots. All tick ranges use end-of-tick states."""
from collections import Counter
import csv
import json
from pathlib import Path
from run import check, digest

OUT = Path('results')
OUT.mkdir(exist_ok=True)


def read(name):
    return json.loads(Path(name).read_bytes())


def sha(name):
    return digest(Path(name).read_bytes())


def write(name, rows):
    with (OUT/name).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows({k: round(v, 4) if type(v) is float else v for k, v in r.items()} for r in rows)


def norm(x):
    return abs(x) < .002


def first(frames, predicate):
    return next((d['t'] for d in frames if predicate(d)), None)


def load(key):
    fields = [json.loads(row) for row in Path(key+'.jsonl').read_bytes().splitlines()]
    check(all(t == d['t'] for t, d in enumerate(fields)), key + ' tick sequence')
    return fields


def check_pair(a, b, kind):
    # Enforce a single change to the *whole* serialized entry, not just the short labels.
    src, dst = read(a+'.profile'), read(b+'.profile')
    if kind == 'rank':
        for left, right in zip(src['inventory'], dst['inventory']):
            if left['itemId'] == 'rail_shoulders':
                check(left['rank'] < right['rank'], (a, b, 'shoulder'))
                left['rank'] = right['rank']
    elif kind == 'forge':
        check(src['weaponForge']['level'] == 0 and dst['weaponForge']['level'] == 3, 'forge')
        src['weaponForge']['level'] = 3
    elif kind == 'preset':
        check(src['activePresetId'] != dst['activePresetId'], 'preset')
        src['activePresetId'] = dst['activePresetId']
    else:
        left, right = src['presets'][0], dst['presets'][0]
        check(left[kind] != right[kind], (a, b, kind))
        left[kind] = right[kind]
    check(src == dst, (a, b, 'unexpected profile delta'))


def windows(node, f):
    # Full first mechanic window including hits on its closing tick. A tick uses the state
    # present BEFORE its hit; chimes/recoil are established at the end of the triggering tick.
    flags = {
        'C1-04': lambda d: d['bell'] == 'Exposed' and d['enemies'][0]['mode'] == 'Staggered',
        'C2-04': lambda d: d['MineExposed'],
        'C3-04': lambda d: d['RiftRebounded'] and d['enemies'][0]['mode'] == 'Staggered',
        'C4-04': lambda d: d['CourtCoreOpen'],
    }
    on = flags.get(node)
    if on:
        start = first(f, on)
        if start is not None:
            end = first(f[start+1:], lambda d: not on(d))
            check(end is not None, (node, 'unfinished window'))
            return start, end
    return None, None


def battle(key, node, f, b, until):
    count = Counter()
    opened, closed = windows(node, f)
    ready = []
    per_hit = []
    for prev, now in zip(f, f[1:until+1]):
        t = now['t']
        changes = {e['id']:e['hp']-n['hp'] for e,n in zip(prev['enemies'],now['enemies'])}
        events = now['events']
        attack = [e for e in events if e['kind'] == 'Hit']
        check(len(attack) <= 1, (key, t, 'simultaneous hit records'))
        cost = drain = refill = overflow = refund = 0
        mp = prev['Mp']

        def gain(amount):
            nonlocal mp, refill, overflow
            actual = min(b['maxMp']-mp, amount)
            mp += actual
            refill += actual
            overflow += amount-actual
            return actual

        for e in events:
            typ, detail = e['kind'], e['detail']
            if typ == 'WallStunned':
                changes[e['src']] -= e['value']
                count['mechanism'] += e['value']
            if typ == 'ActionStarted':
                detail = 'BasicAttack' if detail == 'basic' else detail
                count[detail+'Cast'] += 1
                if detail == 'Chase':
                    ready.append(t)
                if detail in ('Break','Chase'):
                    cost = 25 if detail == 'Break' else 20
                    mp -= cost
            if typ == 'Hit':
                count[detail+'Hits'] += 1
                if detail == 'BasicAttack':
                    amount = 8+b['basicHitMpBonus']
                    if prev['Hp']*100 >= b['highHpThresholdPercent']*b['maxHp']:
                        amount += b['basicHitHighHpBonus']
                    count['basicMp'] += gain(amount)
            if typ == 'PerfectBlocked':
                gain(25)
                count['perfect'] += 1
                count['lastPerfect'] = t
            if typ == 'Blocked' and e['src'] == 'player':
                gain(10)
            if typ == 'BreakFailed':
                count['armor'] += 1
            if typ == 'Interrupted' and e['src'] == 'world.gate_chime':
                gain(25)
            if typ == 'Interrupted' and detail == 'rift_rebound':
                check(gain(24) == now['RiftRestored'], (key,t,'rift restore'))
            if typ == 'MpDrained' or (typ == 'PlayerHurt' and detail == 'court_drain'):
                drain = e['value'] if typ == 'MpDrained' else min(mp,40)
                mp -= drain
        if prev['scd'] > 100 and now['scd'] == 0 and prev['action'] == 'Break':
            refund = min(b['maxMp']-mp, 25)
            mp += refund
        check(norm(mp-now['Mp']), (key,t,'unexplained MP',mp,now['Mp']))
        count.update(dict(spent=cost,drain=drain,refill=refill,overflow=overflow,refund=refund))
        target_hits = [(k, v) for k,v in changes.items() if not norm(v)]
        check(bool(attack) == bool(target_hits), (key, t, 'HP/event mismatch'))
        for enemy, paid in target_hits:
            skill, base = attack[0]['detail'], attack[0]['value']
            raw = base * (.45 if enemy == 'keeper-1' and not prev['CourtCoreOpen'] else 1)
            hp = next(e['hp'] for e in prev['enemies'] if e['id'] == enemy)
            check(norm(paid-min(hp,raw)), (key,t,'damage mismatch',paid,hp,raw))
            inside = opened is not None and opened < t <= closed
            count.update(dict(effective=paid, uncapped=raw, beforeCasing=base, targetHits=1))
            if inside:
                count.update(dict(openPaid=paid, openRaw=raw, openHits=1))
            if skill == 'Break' and count['lastPerfect']:
                count.update(dict(afterGuard=paid, afterGuardRaw=raw))
                count['breakAt'] = t
            per_hit.append(dict(id=key,tick=t,skill=skill,enemy=enemy,opening=int(inside),
                                effective=paid,uncapped=raw,beforeCasing=base,hpBefore=hp,
                                mpBefore=prev['Mp'],mpAfter=now['Mp'],cdAfter=now['cd']))
    check(norm(sum(e['hp'] for e in f[0]['enemies']) - sum(e['hp'] for e in f[until]['enemies']) -
               count['effective'] - count['mechanism']), (key,'target HP ledger'))
    row = {'id':key, 'node':node, 'endTick':until, 'level':read(key+'.profile')['level'], 'attack':10*b['attackScale'],
           'windowStart':opened, 'windowEnd':closed}
    for label in ('effective uncapped beforeCasing mechanism targetHits openPaid openRaw openHits BasicAttackCast '
                  'BasicAttackHits ChaseCast ChaseHits BreakCast BreakHits armor perfect lastPerfect breakAt afterGuard '
                  'afterGuardRaw spent refund drain basicMp refill overflow').split():
        row[label] = count[label]
    row.update(hpLost=f[0]['Hp']-f[until]['Hp'], hp=f[until]['Hp'], mp=f[until]['Mp'],
               chaseMiss=count['ChaseCast']-count['ChaseHits'], firstChase=ready[0] if ready else None,
               firstCDZero=first(f[ready[0]+1:until+1],lambda d:d['cd']==0) if ready else None,
               canChaseAgain=first(f[ready[0]+1:until+1],lambda d:d['CanChase']) if ready else None,
               nextChase=ready[1] if len(ready)>1 else None)
    return row, per_hit


def trial(key, f, b, tape):
    profile = read(key+'.profile')
    check(f[-1]['phase'] == 'Cleared' and f[-1]['BossHp'] == 0 and {d['Step'] for d in f} == set(range(6)), (key, 'victory'))
    check(f[-1]['events'] == [f"{f[-1]['t']}:Victory:ENDGAME_TRIAL"], key)
    check(not profile['refining']['crafted'] and not profile['echo']['faces'] and
          all(i['enhancement'] == 0 for i in profile['inventory']), (key, 'customization'))
    costs = {'Break':25, 'Chase':20}
    spent = raw = 0
    events = []
    for prev, now in zip(f,f[1:]):
        cast = prev['action'] != now['action'] and now['action'] != 'None'
        if cast and now['action'] in costs:
            check(prev['Mp']-now['Mp'] == costs[now['action']], (key,'spend',now['t']))
            spent += costs[now['action']]
        if now['BossHp'] < prev['BossHp']:
            damage = {'Chase':18,'BasicAttack':12,'Break':20*(1+b['perfectBlockBreakBonusPercent']/100)}[now['action']]
            check(norm(prev['BossHp']-now['BossHp']-min(prev['BossHp'],damage)), (key,now['t'],'trial hit'))
            raw += damage
        if cast or now['events'] or any(now[k] != prev[k] for k in ('Mp','BossHp','Step')):
            events.append(dict(id=key,tick=now['t'],step=now['Step'],x=now['X'],y=now['Y'],hp=now['Hp'],mp=now['Mp'],
                               action=now['action'],bossHp=now['BossHp'],signal='|'.join(now['events'])))
    check(spent == 45, (key, 'trial costs'))
    return dict(id=key, attackBefore=10*b['attackScale'], attackInRoom=10, forge=profile['weaponForge']['level'],
                rank=next(i['rank'] for i in profile['inventory'] if i['itemId']=='rail_shoulders'),
                tick=f[-1]['t'],effective=f[0]['BossHp'],uncapped=raw,spent=spent,hp=f[-1]['Hp'],mp=f[-1]['Mp'],
                tape=tape, trace=sha(key+'.jsonl')), events


def checks(rows):
    pairs = []
    for chapter, name in enumerate(['gate','mine','rift','court'], 1):
        lo, hi = rows[name+'-L'], rows[name+'-H']
        check(lo['level'] == hi['level'] == [8,30,58,84][chapter-1], name)
        check(hi['ChaseHits'] == lo['ChaseHits'] == 1 and hi['perfect'] and lo['perfect'], name)
        check(hi['canChaseAgain'] and lo['canChaseAgain'], name+' chase')
        for variant in 'LH':
            miss = rows[f'miss{chapter}-{variant}']
            check(miss['chaseMiss'] == miss['ChaseCast'] == 1 and miss['canChaseAgain'] and
                  miss['firstCDZero']-miss['firstChase'] == 480, (miss['id'],'whiff cooldown'))
            counter = rows[('counter1' if chapter==1 else name)+'-'+variant]
            check(0 < counter['lastPerfect'] < counter['breakAt'] and counter['afterGuard'] > 0, counter['id'])
    for name in ('gate','mine','mineStep','rift','court'):
        for low in ('L','W') if name in ('mine','rift','court') else ('L',):
            a, b = name+'-'+low, name+'-H'
            kind = 'weapon' if name=='gate' or low=='W' else 'shoulder' if name.startswith('mine') else 'rank'
            check_pair(a,b,kind)
            rates = {k:100*(rows[b][k]/rows[a][k]-1) for k in ('effective','uncapped','openPaid','openRaw')}
            label = 'weapon-only' if low=='W' else 'knockback' if name=='mine' else 'step-in' if name=='mineStep' else 'band'
            if label != 'weapon-only':
                check(15 <= rates['openPaid'] <= 25 and 15 <= rates['openRaw'] <= 25, (a,'opening ratio'))
                if label != 'knockback':
                    check(15 <= rates['effective'] <= 25 and 15 <= rates['uncapped'] <= 25, (a,'10s ratio'))
            pairs.append(dict(low=a,high=b,field=kind,**rates,disposition=label))

    def at(key,t):
        return load(key)[t]

    check(rows['mine-H']['effective']/rows['mine-L']['effective'] > 1.25, 'C2 outlier changed')
    check(any(e['kind']=='PlayerHurt' and e['detail']=='mine_hammer' for e in at('mine-L',1083)['events']), 'hammer')
    for key in ('mine-H','mine-L','mineStep-H','mineStep-L'):
        d = at(key,1099)
        reach = d['enemies'][0]['x'] - d['X']
        ok = key != 'mine-L'
        check((reach<=112) == ok and any(e['kind']=='Hit' for e in d['events']) == ok, (key,'reach'))
    for name in ('combo1','combo2','combo3','combo4','rear','recoil','early','drain'):
        for v in 'BC':
            check_pair(name+'-A', name+'-'+v, 'preset')
    for v in 'ABC':
        for n in range(1,5):
            check(rows[f'combo{n}-{v}']['openHits'] > 0, (n,v,'missing window'))
        check(at('recoil-'+v,980)['MineCounterExposure'], 'hot rail reaction')
        check(at('early-'+v,1051)['MineCounterExposure'] and
              any(e['kind']=='BreakFailed' for e in at('early-'+v,1051)['events']), 'early S must fail in recoil')
        check(rows['recoil-'+v+'-full']['lastPerfect'] == 959 and rows['recoil-'+v+'-full']['breakAt']==1381, 'counter')
        check(rows['drain-'+v]['drain'] == 70, 'drain')
        check(rows['rear-'+v]['ChaseHits'] == (2 if v=='A' else 1), 'rear chase')
    check(rows['rear-A']['effective'] > max(rows['rear-B']['effective'],rows['rear-C']['effective']), 'A')
    check(rows['recoil-B-full']['afterGuardRaw'] > max(rows['recoil-A-full']['afterGuardRaw'],rows['recoil-C-full']['afterGuardRaw']), 'B')
    check(rows['early-B-full']['armor'] == 1 and rows['early-B-full']['refund'] == 25 and
          rows['early-B-full']['afterGuardRaw']*2 == rows['recoil-B-full']['afterGuardRaw'], 'early S')
    check(rows['drain-C']['basicMp'] > max(rows['drain-A']['basicMp'],rows['drain-B']['basicMp']), 'C')
    check(at('drain-C',781)['Mp'] == at('drain-C',0)['Mp'], 'C four hits')
    write('pairs.csv',pairs)


def main():
    rows, hits, trials, signals, metadata, samples = {}, [], {}, [], [], []
    source = {s[66:]:s[:64] for s in Path('before.sha256').read_text(encoding='utf8').splitlines()}
    files = read('compiled.json')
    for record in files:
        path = Path(record['Path']).relative_to(Path.cwd()).as_posix()
        expected = sha('Replay.cs') if path == 'Replay.cs' else source[path]
        check(expected == record['Hash'].lower() == sha(path), path)
    config = 'Assets/Data/Campaign.json'
    check(source[config] == sha(config), config)
    print('Matched J16:',len(files)-1,'C# + Campaign.json')
    for line in Path('inputs.txt').read_text(encoding='utf8').splitlines():
        tokens = line.split('#')[0].split()
        if not tokens:
            continue
        name, node, length, variants = tokens[:4]
        tape = sha(name+'.tape')
        for variant in variants.split(','):
            key = name+'-'+variant
            p, b, f = read(key+'.profile'), read(key+'.build'), load(key)
            check(p['seed'] == 20261226, key+' seed')
            metadata.append(dict(id=key, node=node, level=p['level'], seed=p['seed'], inputTicks=length,
                                 tape=tape, profile=sha(key+'.profile'), build=sha(key+'.build'), trace=sha(key+'.jsonl')))
            if node == 'ENDGAME_TRIAL':
                trials[key], events = trial(key, f, b, tape)
                if len(variant)==1:
                    signals.extend(events)
                continue
            check(len(f)==int(length)+1 and len(f)>1200, key+' length')
            rows[key], detail = battle(key,node,f,b,1200)
            if len(f)>1201:
                full, detail = battle(key,node,f,b,len(f)-1)
                full['id'] += '-full'
                rows[full['id']] = full
            for prev, d in zip(f, f[1:]):
                if (d['events'] or d['Mp']!=prev['Mp'] or d['CanChase']!=prev['CanChase'] or
                        (prev['cd']>0 and d['cd']==0) or prev['MineCounterExposure']!=d['MineCounterExposure']):
                    samples.append(dict(id=key, tick=d['t'], x=d['X'],y=d['Y'],targetX=d['enemies'][0]['x'],
                                        hp=d['Hp'],mp=d['Mp'],chaseCD=d['cd'],canChase=int(d['CanChase']),
                                        breakCD=d['scd'],boost=int(d['EmpoweredBreakReady']),recoil=int(d['MineCounterExposure']),
                                        event='|'.join(e['kind']+':'+str(e['detail'] or '') for e in d['events'])))
            hits.extend(detail)
    for v in 'ABC':
        a = 'trial-'+v
        for suffix, kind in (('2','rank'),('F','forge')):
            b = a + suffix
            check_pair(a,b,kind)
            check(trials[a]['attackBefore'] < trials[b]['attackBefore'] and trials[a]['forge'] == 0, a+' attack')
            check(Path(a+'.jsonl').read_bytes() == Path(b+'.jsonl').read_bytes(), b+' trial desync')
    checks(rows)
    write('combat.csv', list(rows.values()))
    write('hits.csv',hits)
    write('events.csv',samples)
    write('trial.csv',list(trials.values()))
    write('trial-events.csv',signals)
    write('traces.csv',metadata)
    print('OK:',len(metadata),'runs;',len(trials),'six-stage trial clears;',len(hits),'target hits')


if __name__ == '__main__':
    main()
