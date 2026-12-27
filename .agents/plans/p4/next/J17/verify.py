"""Check a complete J17 run, including the unmodified reference, and export compact evidence."""
import argparse
from collections import Counter, defaultdict
import csv
import itertools
import json
from pathlib import Path
import re
import tempfile
from run import HERE, WORK, EXPECTED, J07, PROJECT, digest, text, require

BUILDS = {'chase':'build_a', 'guard':'build_b', 'flow':'build_c'}
WAYS = ('standard','bridge','clock')
SKILLS = {'C1':'bell','C2':'vent','C3':'stamp','C4':'echo'}
ROUTES = {'-'.join((build, way, ''.join(forks))) for build, way, forks in
          itertools.product(BUILDS, WAYS, itertools.product('AB', repeat=3))}


def read(file):
    with file.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, records):
    with path.open('w', encoding='utf-8', newline='') as stream:
        w = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(records)


def profile(file):
    envelope = json.loads(text(file))
    require(envelope['version'] == 5, file)
    p = json.loads(envelope['payload'])
    # Generated independently for every new character and transaction.
    del p['weaponForge']['salt']
    p['processedRequests'] = [re.sub(r'(?<=:)[a-f0-9]{32}$', '*', key) if key.startswith('chapter:') else key
                              for key in p['processedRequests']]
    return p


def inputs(case, out):
    source = (case/'source.sha256').read_bytes()
    require(source == (case/'after.sha256').read_bytes() == (PROJECT.parent/'built-input.sha256').read_bytes() and
            len(source.splitlines()) == 1924 and digest(source) == EXPECTED, 'Missing or inconsistent fingerprints')
    hashes = {line[66:]:line[:64] for line in text(case/'inputs.sha256').splitlines()}
    for name, stamp in hashes.items():
        require(digest((case/name).read_bytes()) == stamp, name)
    hashes.update({'Project/'+line[66:]:line[:64] for line in source.decode().splitlines()})
    for mode in ('clean','trace','extra'):
        compiled = {Path(x['Path']).relative_to(case).as_posix():x['Hash'].lower()
                    for x in json.loads(text(case/mode/'compiled.json'))}
        require(all(hashes[name] == h for name,h in compiled.items()), mode)
        runtime = {name for name in compiled if name.startswith('Project/')}
        if mode == 'clean':
            clean = runtime
            require(len(clean) == 74, len(clean))
        elif mode == 'trace':
            hooks = {Path(name).name for name in clean-runtime}
            require(len(hooks)==6 and runtime <= clean and all('observe/'+f in compiled for f in hooks), hooks)
        else:
            require(runtime == clean, mode)
        J07['store'](out/(mode+'.sha256'), compiled)
    (out/'inputs.sha256').write_bytes((case/'inputs.sha256').read_bytes())


def results(case, out):
    clean, trace, extra = (case/mode for mode in ('clean','trace','extra'))
    for name in ('results.csv','signals.csv','ledger.csv'):
        data = (clean/name).read_bytes()
        require(data == (trace/name).read_bytes(), 'Observer divergence: '+name)
        (out/name).write_bytes(data)
    runs = read(out/'results.csv')
    require(len(runs)==72 and {r['run'] for r in runs} == ROUTES, 'Route matrix')
    grants = [r for r in read(case/'Project/Config/Campaign/Ledger.csv') if r['Required']=='1']
    logs = defaultdict(list)
    for r in read(out/'ledger.csv'):
        logs[r['run']].append(r)
    require(set(logs) == ROUTES, 'Missing ledger')
    for r in runs:
        route = r['run']
        require(r['state']=='PASS' and r['preset']==BUILDS[r['template']] and
                r['seed']=='20261224' and r['xp']=='76433' and r['level']=='90' and r['grants']=='36' and
                r['rooms']==('16' if r['way']=='standard' else '14') and r['firstEnd']==r['rematches']=='1' and
                r['receipt']=='unchanged' and int(r['trialTicks'])>0 and r['trialTicks']==r['rematchTicks'], r)
        prev = 0
        for entry in logs[route]:
            n = int(entry['cumulativeGrants'])
            require(n == prev + (4 if prev==2 and r['way']!='standard' else 1) and
                    entry['grants'].split('|') == [g['RewardId'] for g in grants[prev:n]] and
                    int(entry['xp']) == sum(int(g['XP']) for g in grants[:n]), entry)
            prev = n
        require(prev==36, route)
        for suffix in ('.json','.json.bak'):
            file = route+suffix
            require(profile(clean/file) == profile(trace/file), 'Different normalized profile ' + file)
    controls = read(extra/'results.csv')
    require(controls[0]['run']=='control' and len(controls)==10, controls)
    require(profile(extra/'control.json') == profile(clean/'chase-standard-AAA.json'), 'Control diverged')
    by_id = {r['run']: r for r in runs}
    for r in controls[1:]:
        require(r == by_id[r['run']], r)
        require(len(profile(extra/(r['run']+'.json'))['inventory']) < len(profile(clean/(r['run']+'.json'))['inventory']), r)
    require({(r['template'],r['way']) for r in controls[1:]} == set(itertools.product(BUILDS,WAYS)), 'Zero-pool cases')
    log = text(case/'extra.log')
    for phrase, count in [('PASS immediate-',4),('PASS postgame',4),('PASS damaged main:',1),
                          ('LIMIT corrupt pair:',1),('PASS stale session:',1),('wall +80 XP',3),
                          ('XP once',3),('replay safe',4),('four C1 optionalPool=0',3)]:
        require(log.count(phrase)==count,phrase)
    write(out/'zero.csv',controls[1:])
    (out/'samples.txt').write_bytes(log.encode())
    return by_id


def trial_key(r):
    return r['run'], r['mode'], r['node'], r['branch']


def observations(case, out, by_id):
    folder = case/'trace'
    rooms = read(folder/'rooms.csv')
    moves = read(folder/'moves.csv')
    signals = Counter((m['run'],m['node'],m['tick'],m['phase'],m['event'],m['detail'])
                      for m in read(out/'signals.csv') if m['event'] in ('EnemyAttack','EnemyWarning'))
    steps = Counter()
    for r in read(folder/'input.csv'):
        k = trial_key(r)
        require(int(r['first']) == steps[k]+1 and int(r['count'])>0, r)
        steps[k] += int(r['count'])
    attacks = defaultdict(list)
    for m in moves:
        k = trial_key(m)
        attacks[k].append(m)
        require(int(m['seq']) == len(attacks[k]), m)
        if int(m['check']):
            require(0 < int(m['first']) <= int(m['lock']) <= int(m['activation']) <= int(m['check']) <=
                    int(m['lastCheck']) <= int(m['end']), m)
        else:
            require(m['cancel'], m)
        if m['mode']=='natural':
            for field, event in [('warning','EnemyWarning'),('activation','EnemyAttack')]:
                if m[field]!='0':
                    key = m['run'], m['node'], m[field], m['phase'], event, m['attack']
                    require(signals[key]>0, key)
                    signals[key]-=1
    require(not any(signals.values()), 'Missing unmodified reference signals')
    require(len(rooms)==len(steps)==len(attacks)==len({trial_key(r) for r in rooms}), 'Probe count')
    seen = set()
    focus = defaultdict(list)
    for r in rooms:
        k = trial_key(r)
        run,mode,node,branch = k
        ch = node[:2]
        require(int(r['ticks'])==steps[k] and attacks[k], k)
        p2 = [m for m in attacks[k] if m['phase']=='2']
        skills = [m for m in p2 if m['kind']==SKILLS[ch]]
        if mode == 'natural':
            require((run,ch) not in seen and by_id[run][ch.lower()+'Ticks']==r['ticks'], k)
            seen.add((run,ch))
            expected = by_id[run]['way'] if ch=='C1' else ch+'-'+by_id[run]['forks'][int(ch[1])-2]
            require(branch==expected and r['reason']=='victory' and r['rescue']=='False' and
                    0 < int(r['phase2']) < int(r['bossDied']) <= int(r['ticks']) and
                    int(r['bossDied'])-int(r['phase2'])==int(r['phaseTicks']), r)
            require(r['specialChecked']==r['specialWarn']=='1' and len(skills)==1 and
                    skills[0]['result']=='PlayerHurt' and int(skills[0]['check'])>0, r)
            if ch=='C1':
                s = skills[0]
                require(s['attack']=='gate_wall_charge' and s['first']==r['phase2'] and
                        0<int(r['preview'])<int(s['first'])<int(s['track'])<int(s['lock'])<=int(s['activation'])-86 and
                        int(s['activation'])<int(s['check'])<=int(s['response'])<int(r['bossDied']), s)
            for phase in ('1','2'):
                group = [m for m in attacks[k] if m['phase']==phase]
                for field in ('warning','activation','check'):
                    r['p'+phase+field.capitalize()] = sum(int(m[field])>0 for m in group)
            continue
        focus[mode,ch].append(r)
        if mode in ('idle','retry'):
            require(r['reason']=='defeat' and r['phase2']=='0', r)
        elif mode in ('counter','guard'):
            require(r['specialCounter']=='1' and r['rescue']=='False', r)
        elif mode=='evade':
            require(any(m['result']=='no-hit' for m in skills), k)
        elif mode=='break':
            require(any(m['cancel']=='break' and m['check']=='0' for m in p2), k)
        elif mode=='cross':
            require(r['ticks']==r['phase2'], k)
        elif mode in ('fast','burst'):
            require(r['reason']=='victory' and r['bossDied']!='0', r)
            if not int(r['specialChecked']):
                require(skills and all(m['cancel'] in ('break','boss-death') for m in skills), k)
        elif mode=='linger':
            require(len(skills)>=2 and int(r['specialChecked'])>=2, k)
        elif mode=='quake':
            require(any(m['kind']=='quake' and m['result']=='no-hit' for m in p2), k)
        elif mode=='tower':
            require(r['tower']!='0' and r['rescue']=='False' and skills[0]['cancel']=='tower-bell', k)
        elif mode.startswith(('edge','wall')):
            wall = mode.startswith('wall')
            require((int(r['wall'])>0)==(r['rescue']=='True')==wall and (int(r['bell'])>0)!=wall, k)
    require(seen==set(itertools.product(ROUTES,SKILLS)), 'Expected 288 chapter observations')
    for ch in SKILLS:
        branches = set(WAYS) if ch=='C1' else {ch+'-A',ch+'-B'}
        for mode in ('idle','retry','break','counter','cross','evade','linger','fast'):
            runs = focus[mode,ch]
            for branch in branches:
                subset = [r for r in runs if r['branch']==branch]
                require(len(subset)==(3 if mode=='fast' else 2) and
                        (mode=='fast' or len({r['attackScale'] for r in subset})==2), (mode,ch,branch))
    for mode,count in [('burst',6),('quake',6),('wall',6),('wallR',6),('edge',6),('edgeR',6),('tower',2),('guard',4)]:
        require(len(focus[mode,'C2' if mode=='guard' else 'C1'])==count, mode)
    for name, group in [('rooms',rooms),('moves',moves)]:
        write(out/(name+'.csv'), [r for r in group if r['mode']=='natural'])
        write(out/('focus-'+name+'.csv'), [r for r in group if r['mode']!='natural'])
    summary=[]
    for key in sorted({(m['node'],m['phase'],m['attack'],m['kind']) for m in moves}):
        n,phase,attack,kind = key
        selected = [m for m in moves if (m['node'],m['phase'],m['attack'],m['kind'])==key]
        natural = [m for m in selected if m['mode']=='natural']
        follow = [m for m in selected if m['mode']!='natural' and m['check']!='0']
        skipped = Counter(m['cancel'] for m in natural if m['check']=='0')
        require(follow and not (set(skipped)-{'phase-change','boss-death','break'}), key)
        summary.append(dict(node=n,phase=phase,attack=attack,kind=kind,
            warnings=sum(m['warning']!='0' for m in natural), activations=sum(m['activation']!='0' for m in natural),
            checked=sum(m['check']!='0' for m in natural), phaseChange=skipped['phase-change'],
            killed=skipped['boss-death'], interrupted=skipped['break'], focusChecked=len(follow),
            example=follow[0]['run']+':'+follow[0]['mode']+'#'+follow[0]['seq']))
    write(out/'summary.csv', summary)
    return f'72 routes, {len(seen)} bosses, {len(rooms)-len(seen)} focused, {len(moves)} moves, 9 no-pool'


def verify(case, export=False):
    require(case.resolve(strict=True)==case and case.parent==WORK and case.name.startswith('run-'), case)
    out = Path(tempfile.mkdtemp(prefix='check-', dir=case))
    inputs(case,out)
    runs = results(case,out)
    stats = observations(case,out,runs)
    raw = [case/'source.sha256',case/'after.sha256',*case.glob('*.log'),
           *(p for mode in ('clean','trace','extra') for p in (case/mode).glob('*.csv'))]
    J07['store'](out/'raw.sha256', {p.relative_to(case).as_posix():digest(p.read_bytes()) for p in raw})
    evidence = {p.name:digest(p.read_bytes()) for p in out.iterdir()}
    stamp = J07['store'](out/'outputs.sha256', evidence)
    if export:
        dest = HERE/'evidence'
        require(dest.resolve()==dest and not dest.exists(), dest)
        dest.mkdir()
        for p in out.iterdir():
            (dest/p.name).write_bytes(p.read_bytes())
    msg = f'{EXPECTED} | {stats}\nLIMIT: corrupt pair preserved; campaign unavailable\nEvidence {stamp}\n'
    (case/'verified.txt').write_bytes(msg.encode())
    print(out, msg, sep='\n',end='')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', help='Directory name under .agents/tmp/p4-j17')
    parser.add_argument('--export',action='store_true',help='Save one new evidence pack in next/J17')
    args=parser.parse_args()
    verify(WORK/args.run,args.export)
