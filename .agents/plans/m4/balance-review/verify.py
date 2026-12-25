"""Matched 2x2x2 numerical experiment. No writes outside this review directory."""
import argparse
from collections import Counter
from copy import deepcopy
import csv
from hashlib import sha256
import io
from itertools import product
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ECO = M4 / 'balance-economy'
J = runpy.run_path(str(M4 / 'journey/verify.py'))
read, rows, check = (J[k] for k in ('read','rows','expect'))
SECTIONS = {'balance-growth':'journeyInput', 'balance-skills':'inputsSha256',
            'balance-encounters':'sourceJourneySha256', 'balance-trial':'journeyFingerprint',
            'build-matchups':'journeyInputsSha256'}


def table(lines):
    f = io.StringIO(newline='')
    writer = csv.DictWriter(f, fieldnames=list(lines[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(lines)
    return f.getvalue()


def index(items, key):
    obj = {key(x): x for x in items}
    check(len(obj)==len(items),'Duplicate key')
    return obj


def audit(stamp):
    reports = {pkg:read(M4/pkg/'report.json') for pkg in SECTIONS}
    for pkg, field in SECTIONS.items():
        check(reports[pkg][field]==stamp,'Journey drift in '+pkg)
    g = reports['balance-growth']
    check(g['cap']==76433 and g['matrix']['paths']==384 and g['matrix']['emptyBandsByUpperLevel']=={'60':192}, 'Growth review required')
    s = reports['balance-skills']
    check([len(s[k]) for k in ('casts','loops','reach')]==[74,306,29], 'Skills coverage')
    casts = [x for x in s['casts'] if x['scene']=='single' and x['key']=='P']
    check({x['variant']:x['loss'] for x in casts}=={'base':16,'P20':20}, 'Skills drift')
    skill = [x for x in s['loops'] if x['seconds']==120 and x['scene']=='single' and x['policy'] in ('DPX','X')]
    e = reports['balance-encounters']
    check(e['baselineAndLowControlsReplay'] and len(e['rooms'])==96,'Room coverage')
    cases = index(read(M4/'balance-encounters/candidates.json'),lambda v:v['name'])
    check(all(v['sourceJourneySha256']==stamp for v in cases.values()),'Room candidate drift')
    t = reports['balance-trial']
    check(t['attempts']==34628 and t['retryCount']==18 and all(x['extraSkills']=='PendingReview' for x in t['profiles']), 'Trial review required')
    delays = [x for x in rows(M4/'balance-trial/ranges.csv') if x['step']=='-2' and x['variant'] in ('live','pulse185','pulse186')]
    check(len(delays)==9,'Trial window coverage')
    m = reports['build-matchups']
    check((len(m['entries']),len(m['tests']))==(78,786),'Matchups coverage')
    basic = [x for x in m['tests'] if x['style']=='skipS']
    check(len(basic)==72 and all(x['result']=='RoomCleared' and '/C2-' not in x['Id'] for x in basic),'Matchups reference')
    choices = {}
    for style in ('doubleA','core5','lateXX','singleA','guardLong','lateXXX'):
        winners=[]
        for branch in ('AAA','BBB'):
            pair=[x for x in m['tests'] if x['Id'].startswith(branch+'/ENDGAME_TRIAL/') and x['mode']=='fixed' and x['style']==style]
            check(len(pair)==3 and len({x['source'] for x in pair})==1,'Input mismatch')
            winners.append(sorted(x['Id'].split('/')[-1] for x in pair if x['result']=='Cleared'))
        check(winners[0]==winners[1],'Revisit endpoints')
        choices[style]=winners[0]
    return {'journey':stamp,'growth':g['matrix'],'skillLoops':skill,'trialDelay':delays,
            'matchupTrialWinners':choices,'encounterVariants':list(cases)}


def economy():
    model = runpy.run_path(str(ECO/'verify.py'))
    for name, content in model['calculate']().items():
        check((ECO/name).read_text(encoding='utf-8-sig')==content,'Economy drift: '+name)
    check(model['costs']=={1:Counter(iron_ore=1,ash_wood=1), 2:Counter(iron_ore=2,ash_wood=1),
                          3:Counter(iron_ore=2,gate_shard=1)},'Check enhancement prices')
    check([model['chance']('base',n) for n in (1,2,3)]==[1,.75,.5],'Check success rates')
    ledger=rows(ECO/'chapter-ledger.csv')
    check(len(ledger)==96,'Ledger count')
    odds=rows(ECO/'enhancement-odds.csv')
    for r in odds:
        if r['Variant'] not in ('base','wood') or r['Scenario']!='guarantee-only':continue
        shortcut = r['C1Route']!='standard'
        extra = int(r['Variant']=='wood')
        free = Counter(iron_ore=5 if shortcut else 6,ash_wood=(2 if shortcut else 5)+extra,gate_shard=1)
        check(model['parse'](r['FreeBudget'])==free,'Free budget mismatch')
        expected = [.25,.375,.375] if shortcut and not extra else [.0625,.5625,.375]
        check([float(r['NominalPlus'+str(i)]) for i in (1,2,3)]==expected,'Odds mismatch')
    seeds=rows(ECO/'fixed-seeds.csv')
    check(len(seeds)==2304,'Seed count')
    sample=[]
    for route,mode in product(('standard','bridge','clock'),('guarantee-only','fixed-draw')):
        def take(policy):
            return index([x for x in seeds if x['C1Route']==route and x['Scenario']==mode and x['Variant']==policy],lambda x:(x['Preset'],x['Seed']))
        base,wood=take('base'),take('wood')
        check(len(base)==96 and base.keys()==wood.keys(),'Unpaired seeds')
        changes=Counter(base[k]['WeaponPlus']+'>'+wood[k]['WeaponPlus'] for k in base)
        check(all(base[k]['Slots']==wood[k]['Slots'] for k in base),'Wood consumed slot')
        sample.append({'route':route,'scenario':mode,'transitions':dict(changes)})
    proof=read(ECO/'evidence.json')['legacyCompletedPlus1']
    check(proof['missing']=='iron_ore:1','Old budget changed')
    return {'pairedSeeds':sample,'legacyConditionalBudget':proof}


def replace(path,old,new):
    data=path.read_text(encoding='utf-8-sig')
    check(data.count(old)==1,'Review hook: '+old)
    path.write_text(data.replace(old,new),encoding='utf-8',newline='\n')


def patch_driver(tree):
    # Only the private test launcher and instrumentation are adapted. Combat and persistence run unchanged.
    replace(tree/'Run.ps1',"-ne 'journey'", "-ne 'balance-review'")
    trace=tree/'Trace.cs'
    replace(trace,'        internal void Observe(CombatEvent e)\n        {','''        internal readonly List<float> parryHits = new List<float>();
        internal void Observe(CombatEvent e)
        {
            if (e.Type == CombatEventType.Hit && e.Detail == "swordsman_parry") parryHits.Add(e.Damage);''')
    driver=tree/'Journey.cs'
    replace(driver,'profile = Tape.Profile(P) };','''profile = Tape.Profile(P),
                    bag = P.inventory.Count, wood = P.materials.Where(m => m.itemId == "ash_wood").Sum(m => m.quantity),
                    iron = P.materials.Where(m => m.itemId == "iron_ore").Sum(m => m.quantity),
                    shard = P.materials.Where(m => m.itemId == "gate_shard").Sum(m => m.quantity) };''')
    replace(driver,'won, trace = tape.Summary() });','won, trace = tape.Summary(), tape.parryHits });')
    text=driver.read_text(encoding='utf-8')
    offset=text.index('            var config = JsonSerializer.Deserialize<CombatConfig>')
    driver.write_text(text[:offset]+'''            var results = new List<object>();
            foreach (var file in Directory.GetFiles(root, "variant-*.json").OrderBy(f=>f))
            {
                var tag = Path.GetFileNameWithoutExtension(file).Substring(8);
                var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(file),
                    new JsonSerializerOptions { IncludeFields = true });
                var data = new Data(root, config, plan, ledger, routes, regions, nodes, rules, cues);
                foreach (var route in plan.runs)
                {
                    var session = new Campaign(data, route, "-review-" + tag);
                    Check(session.Play(), tag + ":" + route.template + ":" + Tape.Encode(session.Report(null, null)));
                    results.Add(new {tag, run = session.Report(null, null)});
                }
            }
            File.WriteAllText(Path.Combine(root, "review.json"), Tape.Encode(results));
        }
    }
}
''',encoding='utf-8',newline='\n')


def objects(data, marker, inside=False):
    if isinstance(data,dict):
        inside = inside or marker in data.values()
        if inside: yield data
        for k,v in data.items(): yield from objects(v,marker,inside or k==marker)
    elif isinstance(data,list):
        for v in data:yield from objects(v,marker,inside)


def variants(tree):
    raw = read(tree/'Assets/Data/CombatConfig.json')
    for cart,parry,wood in product((0,1),repeat=3):
        d=deepcopy(raw)
        for marker,old,new,on in [('mine_cart',46,44,cart),('swordsman_parry',16,20,parry)]:
            hits=[x for x in objects(d,marker) if x.get('damage')==old]
            check(len(hits)==1,'Expected one damage for '+marker+'; got '+str(len(hits)))
            if on:hits[0]['damage']=new
        grants,=[x['grants'] for x in objects(d,'C3-04') if x.get('rewardId')=='c3_c04_boss' and 'grants' in x]
        check([(v['itemId'],v['quantity']) for v in grants]==[('tide_core',1)],'C3-04 grant drift')
        if wood:grants.append(dict(grants[0],itemId='ash_wood'))
        tag=f'{cart}{parry}{wood}'
        (tree/('variant-'+tag+'.json')).write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')


def compare(results,origin):
    runs=index(results,lambda x:(x['run']['template'],x['tag']))
    check(len(runs)==24,'Three builds x eight toggles')
    samples=[]
    roomChanges=[]
    for ctrl in origin['runs']:
        build=ctrl['template']
        baseline=runs[build,'000']['run']
        for cp,ref in zip(baseline['checkpoints'],ctrl['checkpoints'],strict=True):
            check(all(cp[k]==v for k,v in ref.items()),'Baseline save drift: '+build+' '+ref['key'])
        for room,ref in zip(baseline['rooms'],ctrl['rooms'],strict=True):
            check(all(room[k]==v for k,v in ref.items()),'Baseline battle drift: '+build+' '+ref['node'])
        for bits in product('01',repeat=3):
            tag=''.join(bits)
            run=runs[build,tag]['run']
            check(run['cleared'] and len(run['rooms'])==17 and len(run['checkpoints'])==36,'Journey incomplete')
            check(all(run[k]==ctrl[k] for k in ('branches','operations','preset')),'Route or gear drift')
            wood=0
            for cp,ref in zip(run['checkpoints'],baseline['checkpoints'],strict=True):
                if cp['trigger']=='clear:C3-04':wood=int(tag[2])
                check(all(cp[k]==ref[k] for k in ('trigger','key','xp','level','iron','shard','bag')),'Settlement drift')
                check(cp['wood']==ref['wood']+wood,'Wood not credited exactly once: '+cp['trigger'])
                if not wood:check(cp['profile']==ref['profile'],'Pre-grant profile drift')
            check(wood==int(tag[2]) and cp['xp']==76433 and cp['level']==90,'Final checkpoint')
            rooms=index(run['rooms'],lambda x:x['node'])
            changed=[]
            for i,(room,ref) in enumerate(zip(run['rooms'],baseline['rooms'],strict=True)):
                n=room['node']
                isolated = tag[0]+'00' if n.startswith('C2-') else '0'+tag[1]+'0' if n=='C3-02' else '000'
                check(room==runs[build,isolated]['run']['rooms'][i],f'{build} {tag} {n}: interaction needs review')
                if room!=ref:
                    changed.append(n)
                    roomChanges.append(dict(build=build,branch=run['branches'],case=tag,node=n,hpBefore=ref['Hp'],hpAfter=room['Hp'],
                        ticksBefore=ref['ticks'],ticksAfter=room['ticks'],sameCommands=room['trace']['inputSha256']==ref['trace']['inputSha256'],
                        parryBefore=ref.get('parryHits'),parryAfter=room.get('parryHits')))
            mine,duel,trial=[rooms[n] for n in ('C2-03','C3-02','ENDGAME_TRIAL')]
            check(mine['trace']['inputSha256']==baseline['rooms'][6]['trace']['inputSha256'],'C2-03 controls changed')
            samples.append(dict(build=build,branches=run['branches'],case=tag,cart=44 if bits[0]=='1' else 46,
                parry=20 if bits[1]=='1' else 16,woodBonus=wood,mineHP=mine['Hp'],mineTicks=mine['ticks'],
                mineHurts=mine['trace']['eventCounts'].get('PlayerHurt',0),parryHits='|'.join(map(str,duel['parryHits'])),
                duelTicks=duel['ticks'],duelHP=duel['Hp'],duelMP=duel['Mp'],endWood=cp['wood'],xp=cp['xp'],level=cp['level'],
                trialTicks=trial['ticks'],trialHP=trial['Hp'],result=trial['result'],journeyTicks=run['ticks'],changedRooms='|'.join(changed)))
    return samples,roomChanges


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true',help='write the review reports only')
    args=parser.parse_args()
    origin=read(M4/'journey/report.json')
    stamp=origin['inputsSha256']
    evidence=audit(stamp)
    evidence.update(economy())
    print('Upstream OK:',stamp,flush=True)
    with tempfile.TemporaryDirectory(dir=HERE,prefix='run-') as tmp:
        tree=Path(tmp).resolve()
        check(tree.parent==HERE and tree.name.startswith('run-'),'Unexpected private directory')
        check(J['assemble'](tree)==stamp,'Assembled inputs changed')
        variants(tree)
        patch_driver(tree)
        env=dict(os.environ,TEMP=tmp,TMP=tmp,TMPDIR=tmp)
        proc=subprocess.run(['pwsh','-NoProfile','-File','Run.ps1'],cwd=tree,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if proc.returncode:raise RuntimeError(proc.stdout.decode('utf-8','replace')[:1400])
        records=read(tree/'review.json')
    samples,changes=compare(records,origin)
    evidence['reviewSha256']=sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()
    evidence['seed']=origin['seed']
    evidence['hz']=origin['ticksPerSecond']
    outputs={'matched.csv':table(samples),'changed-rooms.csv':table(changes),'audit.json':json.dumps(evidence,ensure_ascii=False,indent=2)+'\n'}
    for name,text in outputs.items():
        path=HERE/name
        if args.record:path.write_text(text,encoding='utf-8',newline='\n')
        check(path.read_text(encoding='utf-8')==text,'Review drift: '+name)
    print('PASS 24 matched journeys, 864 checkpoints, 384 rooms and 24 trials',evidence['reviewSha256'])
    print(table([x for x in samples if x['case'] in ['000','111']]))
    print(table([x for x in changes if x['case']=='111']))
    print(evidence['pairedSeeds'])


if __name__=='__main__': main()
