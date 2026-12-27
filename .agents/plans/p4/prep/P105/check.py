"""D1 offline preflight. Read pinned source trees; compile only in P105 scratch."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP, AG = HERE.parent, HERE.parents[3]
TMP = AG / 'tmp'
WORK = TMP / 'p4-prep-p105'
RT = Path('Assets/Campaign/Runtime')
CASES = {
    'P80': ('p4-prep-p80/build-ad63cws_', 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'),
    'P95': ('p4-prep-p95/test-4c6ppffs', '88be8acd1e8f4afacb517fc70a9c021d14e025d7cceb8e6bdb6e2579dfe1c50c'),
    'P88': ('p4-prep-p88/full', 'c42dcda164f8c229d4d510bc5ba81b89eab49f353f25c13c19be7a6e42cef0b4'),
    'P88Close': ('p4-prep-p88/close', 'c5a7d38abc05712589a75c44f6685234f0d04b4949c2eae0f4f78d023f726446'),
}
P50, P55, P29 = [PREP / p for p in ('P50', 'P55', 'P29')]
G08 = PREP.parent / 'next/G08/check.py'
V2 = PREP.parents[1] / 'v2/shape-compat'


def need(value, msg):
    if not value:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def read_json(file):
    return json.loads(file.read_bytes())


def listing(data):
    rows = [line.split('  ', 1) for line in data.decode().splitlines()]
    result = {name: h for h, name in rows}
    need(len(rows) == len(result), 'duplicate manifest key')
    return result


def manifest(items):
    return ''.join(f'{h}  {name}\n' for name, h in sorted(items.items())).encode()


def stage(root, args):
    inputs, trees = {}, {}

    def take(file, pin=None, name=None):
        data = file.read_bytes()
        actual = digest(data)
        need(pin is None or actual == pin, f'input drift: {file}')
        inputs[name or file.relative_to(AG).as_posix()] = actual
        return data

    take(TMP / 'p4-j30/candidate.sha256', 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c')
    for folder, pin in [(P50, 'f493c2df67d237c61f2535b77f559bd8ff3d74779c81e1347bf9a4f1c219f1d9'),
                        (P55, 'b548283f966b35b8d7eab4462c93db3bc8503d06e7f692b9ead110fc7d305d88')]:
        for name, h in listing(take(folder / 'evidence.sha256', pin)).items():
            take(folder / name, h)
    for path in [P29 / n for n in ('probe.py','budget.py','check.py','Check.cs','FirstStone.json','report.json','conflicts.csv')] + [
            V2/'Probe.cs', V2/'check.py', G08, PREP/'P15/Verify/ExpeditionFixture.cs',
            PREP/'P54/Runtime/Budget.cs', PREP/'P54/Runtime/Conversion.cs', PREP/'P53/report.json']:
        take(path)
    for label, (source, pin) in CASES.items():
        project = getattr(args, label.lower()) or TMP/source/'Project'
        project = project.resolve(strict=True)
        files = listing(take(project.parent/'candidate.sha256', pin, label+'/candidate.sha256'))
        folder = root/label/'Project'
        for name, h in files.items():
            if not (name == 'Assets/Data/Campaign.json' or name.startswith('Config/Campaign/') and name.endswith('.csv') or
                    name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and name.endswith('.cs')):
                continue
            out = folder/name
            need(out.resolve().is_relative_to(folder) and (project/name).resolve() == project/name, name)
            out.parent.mkdir(exist_ok=True, parents=True)
            out.write_bytes(take(project/name, h, label+'/'+name))
        trees[label] = folder
    (root/'inputs.sha256').write_bytes(manifest(inputs))
    if not args.record:
        need(manifest(inputs) == (HERE/'inputs.sha256').read_bytes(), 'input inventory drift')
    return trees


def replace(text, anchor, value):
    need(text.count(anchor) == 1, f'stale fixture: {anchor}')
    return text.replace(anchor, value)


def compile_case(label, trees):
    folder = trees[label]
    assets = folder/'Assets'
    if not label.startswith('P88'):
        for name in ('MirrorFrame.cs','MirrorRun.cs'):
            (folder/RT/'Adventure'/name).write_bytes((trees['P88']/RT/'Adventure'/name).read_bytes())
        run_path(str(P50/'wire.py'))['apply'](folder)
    for source in [V2/'Probe.cs', P55/'Runtime/SegmentDiff.cs', PREP/'P54/Runtime/Budget.cs', PREP/'P54/Runtime/Conversion.cs']:
        (assets/source.name).write_bytes(source.read_bytes())
    for source, cls in [(P29, 'Check'), (P55, 'Originals'), (P50, 'FrameProbe')]:
        text = replace((source/'Check.cs').read_text('utf8'), 'static void Main()', 'public static void Probe()')
        if source == P50:
            text = replace(text, 'static class Check', 'static class FrameProbe')
        (assets/(cls+'.cs')).write_bytes(text.encode())
    probes = ['Originals.Probe();', 'FrameProbe.Probe();']
    if label.startswith('P88'):
        (assets/'ExpeditionFixture.cs').write_bytes((PREP/'P15/Verify/ExpeditionFixture.cs').read_bytes())
        (assets/'Sides.cs').write_bytes((HERE/'Sides.cs').read_bytes())
        probes.append('Sides.Run();')
    if label == 'P95':
        run_path(str(HERE/'trace.py'))['apply'](folder)
        (assets/'Chorus.cs').write_bytes((HERE/'Chorus.cs').read_bytes())
        probes.append('Chorus.Run();')
    (folder/'Check.cs').write_bytes(('static class Replay { static void Main() { '+' '.join(probes)+' } }').encode())
    print(label, flush=True)
    run_path(str(G08))['compile_and_run'](folder)
    for name in ('events.csv', 'origins.csv', 'results.csv', 'review.txt'):
        need((folder/name).read_bytes() == (P50/name).read_bytes(), label+' original trace drift: '+name)


def audit_base(folder, p29, p55):
    probe, review = [read_json(folder/n) for n in ['probe.json','review.json']]
    old, baseline, prior = [read_json(p/n) for p,n in [(P29,'report.json'),(P55,'report.json'),(P55,'originals.json')]]
    data = p29['tables'](folder)
    counts = p29['v2']['inspect'](data,iter(probe['runs']))['counts']
    items, windows, seat = p29['skill_rows'](data,probe,probe)
    gear, effects = p29['gear_rows'](data,probe)
    need(list(csv.reader((P29/'conflicts.csv').read_text('utf8').splitlines()))[1:] ==
         [list(map(str,row)) for row in gear], 'equipment changes')
    blade, = [s for s in data['skills'] if s['id']==p55['BLADE']]
    p29['eligible'](old['first']['proposal'],blade,seat)
    rejects = p29['rejects'](data,seat,blade,effects)
    need(windows==old['first']['comparisonMs'] and rejects==old['rejected'], 'P29 proposal drift')
    key = p55['index']
    runs = key(probe['runs'],'id','connect')
    echo = read_json(PREP/'P53/report.json')
    need(echo['authorized'] is False, 'P53 must not grant')
    for hit,name in [(True,'allHit'),(False,'allMiss')]:
        original = echo['rows'][name]['original']
        run = runs[p55['BLADE'],hit]
        need(original['callbacksQ']==[e['wall']*3 for e in run['events']] and
             original['FreeQ']==run['wall']*3 and sum(original['stopsQ'])==run['paused']*3, 'P53 original drift')
    commands = key(review['commands'],'id')
    originals = dict(timelines={s:{'allMiss':runs[s,False],'allHit':runs[s,True]} for s,h in runs if h},
                     commands={s:e for (s,),e in commands.items()},blade120Hz=probe['originalCast'])
    need(originals==prior and review['refusals']==baseline['refusals'], 'P55 original replay changed')
    rows = key(review['rows'],'skill','segment')
    expected = key(p55['read'](P55/'segments.csv'),'skill','segment')
    need(rows.keys()==expected.keys() and len(items)==len(rows), 'inventory drift')
    for item in items:
        k = item[1],item[10]
        row, ref = rows[k],expected[k]
        for i,col in enumerate('job skill name _ level slots _ _ mp cdTicks segment carrier durationMs events overrideSlots'.split()):
            if col!='_': need(str(item[i])==ref[col],f'{k} changed {col}')
        need(not row['Authorized'] and row['Declared']==(ref['carrierDeclared']=='true') and
             row['Proposal']==(ref['proposal']=='true'), 'permission drift '+str(k))
    # P50 freshly generated outputs were byte-compared before this step. P55 also checks forged traces.
    _,_,trace = p55['trace'](rows,runs,commands)
    need(trace==baseline['trace'], 'P50 event identity changed')
    info = dict(rows=len(rows),**counts, originalCommandsReplayedTwice=len(commands),
                legalLayouts=[j['sets'] for j in probe['jobs']],levelAndSlotChecks=sum(j['gates'] for j in probe['jobs']),
                gearRows=len(gear),p29Refusals=len(rejects),segmentRefusals=len(review['refusals']))
    need(info==baseline['stages']['P39'], 'P39 inventory mismatch')
    info.update(trace=trace,probe=digest((folder/'probe.json').read_bytes()),review=digest((folder/'review.json').read_bytes()))
    return info,expected,rows


def audit_forms(folder,p55,refs):
    records = p55['read'](folder/'forms.csv')
    signals = p55['read'](folder/'signals.csv')
    forms = read_json(folder/'forms.json')
    raw = [r for r in records if r['mode']=='1']
    fixed = [r for r in records if r['mode']=='2']
    need(len(forms)==4 and not any(v['Authorized'] for v in forms), 'extension grant')
    need(any(r['case']=='forms' and r['phase']=='miss' and r['tick']=='4' for r in raw) and
         not any(r['phase']=='summoner_stone_gap' for r in raw) and
         any(r['case']=='hart' and r['skill']=='summoner_tidehart' and r['kind']=='accept' and r['pet']=='0' for r in raw),
         'raw observer changed; review before keeping compatibility layer')
    origins = {**refs, ('summoner_tidehart',''):{'actor':'pet'}}

    def verify(events):
        hits = p55['verify_hits'](events, origins)
        starts = p55['index']([r for r in events if r['kind']=='accept'],'run','seat','action')
        for row in events:
            start = starts[row['run'],row['seat'],row['action']]
            need(start['pact']==row['pact'] and row['pact']!='0','wrong pact')
        groups = [s for s in signals if s['kind'].startswith('summon.hit.')]
        for s in groups:
            match = [r for r in events if r['kind']=='hit' and all(r[k]==s[k] for k in
                     ('case','tick','phase','command','pet','attack'))]
            need(len(match)==2 and sum(float(r['amount']) for r in match)==float(s['amount']), 'missing or altered pulse')
        need(hits==2*len(groups), 'orphan hit')
        return hits

    target = next(e for e in fixed if e['phase']=='echo' and e['kind']=='hit')
    refusals = {}
    for col,value in [('actor','owner'),('command','7'),('pet','1'),('pact','0'),('seat','9'),('segment','echo'),
                      ('amount','999'),('attack','1'),('duplicate',None),('missing',None)]:
        changed = (fixed+[target] if col=='duplicate' else [e for e in fixed if e is not target] if col=='missing'
                   else [dict(e,**{col:value}) if e is target else e for e in fixed])
        try:
            verify(changed)
        except ValueError as exc:
            refusals[col]=str(exc)
        else:
            raise ValueError('bad trace accepted: '+col)
    hits = verify(fixed)
    lengths = p55['read'](folder/'lengths.csv')
    need({e['case'] for e in fixed}=={r['case'] for r in lengths} and all(r['offEqualsRaw']==r['offEqualsProbe']=='yes'
         for r in lengths), 'incomplete replay')
    return forms, fixed, dict(cases=len(lengths),pairedTicks=sum(int(r['ticks']) for r in lengths),rawEvents=len(raw),
        observedEvents=len(fixed),hits=hits,refusals=refusals,rawFindings=['feather false miss','wall variant drops contacts','temporary pet absent at accept'])


def audit(root,trees,record):
    sys.path.insert(0,str(P29))
    p29,p55 = run_path(str(P29/'check.py')),run_path(str(P55/'compare.py'))
    stages = {}
    lines = []
    for label,folder in trees.items():
        info,refs,review = audit_base(folder,p29,p55)
        stages[label] = info
        for k,r in refs.items():
            lines.append([label,r['job'],r['skill'],r['segment'],'',r['name'],r['level'],r['mp'],r['cdTicks'],r['actor'],
                          r['carrier'],r['durationMs'],r['events'],r['end'],review[k]['Reason'],r['reason'],r['proposal'],'false',
                          '../P55/'+r['replay'],r['traceRows']])
    need(all(stage==stages['P80'] for stage in stages.values()), 'cross-version mismatch')
    need((trees['P88']/'sides.csv').read_bytes()==(trees['P88Close']/'sides.csv').read_bytes(), 'archive delta')
    forms, fixed, extra = audit_forms(trees['P95'],p55,refs)
    for form in forms:
        skill,id_ = form['source'],form['id']
        tide = id_==skill
        end = ('首岸后第36–359拍定次岸，18拍后回响；第360拍超时' if tide else
               f"{form['delay']}拍后按原指令判定")+'；受击、失焦、回哨、伙伴离场可中止'
        why = '独立临时契灵，无战役段；wave/echo 非段 ID' if tide else '变招沿用原指令，形态名不是独立技能或战役段'
        lines.append(['P95','summoner',skill,'',id_,form['name'],form['level'],form['mp'],form['cd'],'pet','','','',end,
                      'MISSING_SKILL' if tide else 'TRACE_LABEL_ONLY',why,'false','false','forms.csv#mode=2',
                      sum(e['skill']==skill for e in fixed)])
    header = 'version job skill segment form name level mp cdTicks actor carrier durationMs events end code reason proposal authorized replay traceRows'
    (root/'segments.csv').write_bytes(p29['csv_text'](header,lines).encode())
    for name,label in [('forms.csv','P95'),('signals.csv','P95'),('lengths.csv','P95'),('sides.csv','P88')]:
        (root/name).write_bytes((trees[label]/name).read_bytes())
    sides = p55['read'](root/'sides.csv')
    summary = dict(authorized=0,pool=[],candidates={k:v[1] for k,v in CASES.items()},stages=stages,extensions=forms,
                   observer=extra,sideSettlements=sum(r['first']=='Applied' for r in sides),
                   poolClosed=sum(r['eligibility']=='pool_closed' for r in sides),
                   excluded=sum(r['eligibility']=='ineligible' for r in sides),
                   shares=sum(int(r['progress']) for r in sides))
    (root/'report.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode())
    outputs = ['inputs.sha256','segments.csv','forms.csv','signals.csv','lengths.csv','sides.csv','report.json']
    evidence = {name:digest((root/name).read_bytes()) for name in outputs}
    for name in ['check.py','trace.py','Runtime/ChorusTrace.cs','Sides.cs','Chorus.cs']:
        evidence[name] = digest((HERE/name).read_bytes())
    (root/'evidence.sha256').write_bytes(manifest(evidence))
    for name in outputs+['evidence.sha256']:
        content = (root/name).read_bytes()
        if record:
            (HERE/name).write_bytes(content)
        else:
            need(content==(HERE/name).read_bytes(),'P105 replay drift: '+name)
    print('PASS',len(lines),'review rows, zero grants and shares;',digest(manifest(evidence)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for label in CASES:
        parser.add_argument('--'+label.lower(), type=Path, help='read-only pinned Project path')
    parser.add_argument('--record', action='store_true', help='refresh reviewed P105 evidence only')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, 'redirected workspace')
    root = Path(tempfile.mkdtemp(dir=WORK, prefix='run-'))
    print(root, flush=True)
    trees = stage(root, args)
    for label in trees:
        compile_case(label, trees)
    audit(root, trees, args.record)


if __name__ == '__main__':
    main()
