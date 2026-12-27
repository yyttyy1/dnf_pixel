"""Offline only: originals on the V11..15 runtime, then one private V15 trial."""
import argparse
import csv
import io
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parents[1]/'prep'
AG = HERE.parents[3]
TMP = AG/'tmp'
WORK = TMP/'p4-game-v20trace'
RT = Path('Assets/Campaign/Runtime')
G08 = PREP.parent/'next/G08/check.py'
P105 = PREP/'P105'
PINS = {
    'V11':'1fa153fe78d33879b6a81067c9112a236ccc5f1786de32dea39738764b2c11bf',
    'V12':'a49965a75a2540892a3239ca768f4965cf2431c32fe67566bf1b17065574f236',
    'V13':'c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4',
    'V14':'b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421',
    'V15':'c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3',
    'Fix':'b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253',
}
FIX = TMP/'p4-game-v15/Fix/Project'
inputs = {}


def digest(raw): return sha256(raw).hexdigest()
def read(path): return json.loads(path.read_bytes())
def need(ok, what):
    if not ok: raise ValueError(what)


def take(path, pin=None):
    data=path.read_bytes().replace(b'\r\n',b'\n')
    h=digest(data)
    need(pin is None or h==pin,path)
    inputs[path.relative_to(AG).as_posix()]=h
    return data.decode('utf8')


def once(text,key,value):
    need(text.count(key)==1,'anchor: '+key)
    return text.replace(key,value)


def save(path,text):
    need(path.resolve()==path and path.is_relative_to(WORK),path)
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(text.encode() if isinstance(text,str) else text)


def stage(project,version,folder):
    need(project.name=='Project' and project.resolve(strict=True)==project,project)
    manifest=(project.parent/'candidate.sha256').read_bytes()
    need(digest(manifest)==PINS[version],version+' manifest changed')
    files={name:h for h,name in (row.split('  ',1) for row in manifest.decode().splitlines())}
    need(len(files)==len(manifest.splitlines()),'duplicate candidate row')
    used={}
    for name,h in files.items():
        if not (name=='Assets/Data/Campaign.json' or name.startswith('Config/Campaign/') and name.endswith('.csv')
            or name.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/')) and name.endswith('.cs')):
            continue
        src=project/name
        need(src.is_relative_to(project) and src.resolve(strict=True)==src,name)
        data=src.read_bytes()
        need(digest(data)==h,version+' drift '+name)
        save(folder/name,data)
        used[name]=h
    print(version,len(used),'verified inputs',flush=True)
    return used,files


def add_probes(folder,version):
    def emit(name,text): save(folder/'Assets/Tests'/name,text)
    def probe(name,cls='Check',partial=False):
        text=once(take(PREP/name/'Check.cs'),'static void Main()','internal static void Probe()')
        if cls!='Check':
            text=once(text,'static class Check','static '+('partial ' if partial else '')+'class '+cls)
        return text
    emit('Probe.cs',take(PREP.parents[1]/'v2/shape-compat/Probe.cs'))
    emit('SegmentDiff.cs',take(PREP/'P55/Runtime/SegmentDiff.cs'))
    emit('P29.cs',probe('P29'))
    emit('P55.cs',probe('P55'))
    run=['Originals.Probe();']
    if version in ('V15','Fix'):
        emit('P50.cs',probe('P50','FrameProbe'))
        emit('P53.cs',take(PREP/'P53/Runtime/EchoBench.cs'))
        emit('Observer.cs',take(PREP/'P100/Runtime/BladeObserver.cs'))
        emit('P100.cs',probe('P100','BladeCheck',True))
        # P87 already made the observer partial. Feed exactly the P50 base to the P105 adapter.
        recorder=folder/RT/'Combat/TraceRecorder.cs'
        text=once(recorder.read_text('utf8'),'public sealed partial class TraceRecorder :','public sealed class TraceRecorder :')
        need(text==take(PREP/'P50/Runtime/TraceRecorder.cs'),'V15 recorder differs from P50')
        save(recorder,text)
        tool=folder.parent/'trace.py'
        save(tool,once(take(P105/'trace.py'),"WORK = HERE.parents[3] / 'tmp/p4-prep-p105'",'WORK = HERE.parent'))
        save(tool.parent/'Runtime/ChorusTrace.cs',take(P105/'Runtime/ChorusTrace.cs'))
        run_path(str(tool))['apply'](folder)
        emit('P105.cs',take(P105/'Chorus.cs'))
        run+=['FrameProbe.Probe();','BladeCheck.Probe();','Chorus.Run();']
    elif version!='V11':
        # Before V15 there was no native recorder. Run P105 inputs and native signals only.
        text=take(P105/'Chorus.cs').replace('using DnfPixel.MirrorTrace;','')
        text=text[:text.index('        var trace=')]+text[text.index('        for (tick='):]
        text=text[:text.index('        if (trace==null)')]+'        return replay;\n    }\n'+text[text.index('    public static void Run()'):]
        text=once(text,'for (int mode=1; mode<=2; mode++)','for (int mode=1; mode<=1; mode++)')
        text=text[:text.index('            counts.Add(')]+'''        }
        File.WriteAllText("signals.csv",string.Join("\\n",raw)+"\\n");
    }
}'''
        emit('Chorus.cs',text)
        run.append('Chorus.Run();')
    save(folder/'Check.cs','static class Replay { static void Main() { '+' '.join(run)+' } }')


def wire(folder):
    """Only the verified, temporary test copy may run these extra hooks."""
    need(folder.is_relative_to(WORK) and folder.name=='Project' and not (folder.parent/'candidate.sha256').exists(),folder)
    def patch(name,changes):
        src=folder/name
        need(src.resolve()==src and src.stat().st_nlink==1,src)
        text=src.read_text('utf8')
        for old,new in changes: text=once(text,old,new)
        save(src,text)
    patch(RT/'Combat/SkillTimeline.cs',[
        ('        public void Reset()', '''        internal SkillTimeline ForkRecovery(CombatConfig config)
        {
            if (phaseIndex!=1 || nextHit!=0 || IsFrozen || skill.id!="swordsman_edge_storm" ||
                phases.Length!=3 || phases[2].Data.id!="recovery" || phases[2].Hits.Length!=0)
                throw new InvalidOperationException("unsafe transfer boundary");
            var tail=new SkillTimeline(config,skill.id);
            tail.EnterPhase(2);
            tail.elapsedMs=elapsedMs; // include the fraction of the tick after 220 ms
            return tail;
        }

        public void Reset()''')])
    patch(RT/'Combat/BattleSimulation.cs',[
        ('case CombatAction.EquippedSkill: return casting.Timeline;',
         'case CombatAction.EquippedSkill: return Trial?.Recovery ?? casting.Timeline;'),
        ('timeline.Advance(deltaMs, null);','''if (ReferenceEquals(timeline,Trial?.Flight)) AdvanceWave(deltaMs);
                else timeline.Advance(deltaMs, null);'''),
        ('active = current.Advance(deltaMs, ResolvePlayerHit);', '''active = current.Advance(deltaMs, ResolvePlayerHit);
                if (Trial!=null) HandOff(current);'''),
        ('                    casting = null;\n                    if (action == CombatAction.Break',
         '                    if (Trial?.Recovery==current) Trial.Recovery=null;\n                    casting = null;\n                    if (action == CombatAction.Break'),
        ('casting.Timeline.CancelCurrent();','''ActiveTimeline.CancelCurrent();
                if (Trial!=null && EquippedSkillId=="swordsman_edge_storm")
                {
                    if (Trial.Transfers==0) CloseWave();
                    else Trial.Recovery=null;
                }'''),
        ('Math.Abs(Y - enemy.Y) > 32 || Math.Abs(centerX - enemy.X) > reach + enemy.Radius',
         'OrdinaryMiss(Y,enemy,centerX,reach)'),
        ('            Review?.Dispose();','            CloseWave();\n            trialOpening=true;\n            Review?.Dispose();'),
        ('            Review?.BeginTick();','            trialOpening=false;\n            Review?.BeginTick();'),
        ('            Review?.EndTick(ActiveTimeline);','            Review?.EndTick(ActiveTimeline);\n            if (!RoomActive) CloseWave();')])
    patch(RT/'Progression/AdventureSession.cs',[
        ('else if (!progression.SaveNow(out message)) return false;',
         'else if (!progression.SaveNow(out message)) return false;\n            Battle?.CloseWave();')])
    patch('Assets/Tests/P100.cs',[
        ('if (t.Name == "gear" && i == 147) Press(InputKey.A);', '''if (t.Name == "gear" && i == 147 || t.Name == "chain" && i == 88) Press(InputKey.A);
            if (t.Name == "break" && i == 57) Press(InputKey.S);''')])
    for name in ('Flight.cs','Trial.cs'):
        save(folder/'Assets/Tests'/name,take(HERE/name))
    patch('Check.cs',[('Chorus.Run();','Chorus.Run(); BladeCheck.Experiment();')])


def listing(records):
    return ''.join(f'{h}  {k}\n' for k,h in sorted(records.items())).encode()


def check_flight(report,reference):
    rows={(r['Name'],r['enabled']):r for r in report['rows']}
    need(len(rows)==40 and report['resumed']==6 and report['rejected']==24 and report['stale']==90,'incomplete trials')
    for (name,on),row in rows.items():
        if name not in reference['rows']: continue
        old=reference['rows'][name]
        expected=old['simulation' if on else 'original']
        need(abs(expected['damage']-row['damage'])<.001,name+' damage')
        if name in ('leave','retry','defeat','clear'): continue
        offset=row['Tick']-1
        def relative(k): return None if row[k] is None else row[k]-offset
        need(expected['firstInputTick']==relative('free') and expected['FirstWalkTick']==relative('walk') and
             expected['BasicTick']==relative('basic') and expected['pulseTicks']==[i-offset for i in row['pulses']]
             and (not on or expected['stopMs']==row['stops']),name+' timing')
        need(abs(expected['CooldownMs']-row['CooldownMs'])<.01,name+' CD')
    need(rows['moving',True]['stops']==[25,0,45] and rows['moving',True]['damage']==324,'moving target')
    need(rows['clear',True]['CooldownMs']-rows['clear',False]['CooldownMs']==425,'clear CD delta')


def review(trees,data):
    originals=json.loads(take(PREP/'P55/originals.json'))
    reference=json.loads(take(PREP/'P100/report.json'))
    reference.pop('inputDigest')
    take(PREP/'P55/compare.py')
    take(P105/'check.py')
    p55=run_path(str(PREP/'P55/compare.py'))
    audit_forms=run_path(str(P105/'check.py'))['audit_forms']
    refs={(r['skill'],r['segment']):r for r in csv.DictReader(io.StringIO(take(PREP/'P55/segments.csv')))}
    forms=json.loads(take(P105/'report.json'))
    probes={}
    versions={}
    matrix={}
    previous={}
    for version,folder in trees.items():
        info=read(folder/'probe.json')
        result=read(folder/'review.json')
        extension=version!='V11'
        expected=15 if extension else 13
        skills={s['id']:s for j in info['jobs'] for s in j['skills']}
        stage={}
        active=set()
        cmds={r['id']:r for r in result['commands']}
        swords={}
        for row in info['runs']:
            swords.setdefault(row['id'],{})['allHit' if row['connect'] else 'allMiss']=row
        need(swords==originals['timelines'] and info['originalCast']==originals['blade120Hz'],version+' sword cast drift')
        need(len(cmds)==expected and all(x==originals['commands'][k] for k,x in cmds.items()),version+' commands')
        need(len(result['rows'])==30+expected and len(result['refusals'])==12+expected,version+' rows')
        for r in result['rows']:
            key=(r['skill'],r['segment'])
            ref=refs[key]
            s=skills[key[0]]
            need(not r['Authorized'] and r['Proposal']==(ref['proposal']=='true') and
                 (ref['name'],int(ref['mp']),int(ref['cdTicks']),int(ref['level']),ref['overrideSlots'])==
                 (s['name'],s['mp'],round(120*s['cooldown']),s['level'],'|'.join(s['overrideSlots'])),key)
            if r['segment']:
                replay=swords[key[0]]['allHit']
                verdict='原时间轴'+str(replay['wall'])+'ms，段内命中事件'+ref['events']
            else:
                command=cmds[key[0]]
                receipts=[str(e['tick']) for e in command['events'] if e['Kind']=='summon.command.'+key[0][9:]]
                need(receipts,key)
                verdict='实际受理拍 '+ '/'.join(receipts)+'，重试一致'
            gate=s['initial'] or ('满共鸣长按' if key[0]=='summoner_rally' else '固定动作')
            stage[key+('',)]=[r['job'],*key,'',s['name'],s['level'],ref['slots'],s['preferred'],gate,s['mp'],
                round(120*s['cooldown']),ref['actor'],ref['carrier'],ref['durationMs'],ref['events'],verdict,
                r['Reason'],ref['reason'],str(r['Proposal']).lower(),'false']
        if extension:
            need((folder/'signals.csv').read_text('utf8')==take(P105/'signals.csv'),version+' signal drift')
            extras=read(folder/'forms.json')
            need(extras==forms['extensions'],version+' extras')
            for item in extras:
                skill,form=item['source'],item['id']
                hart=skill==form
                need(not item['Authorized'],form)
                stage[skill,'',form]=['summoner',skill,'',form,item['name'],item['level'],
                    '独立按键' if hart else '沿用原指令','None','场内伙伴' if hart else '选择变招+装配原令+伙伴',
                    item['mp'],item['cd'],'pet','','','','主浪/回响38/56拍' if hart else '延迟'+str(item['delay'])+'拍',
                    'MISSING_SKILL' if hart else 'TRACE_LABEL_ONLY',
                    '临时契灵，无战役段和字段白名单' if hart else '变招不是技能段，不可替换原令载体','false','false']
        for k,row in stage.items():
            need(matrix.setdefault(k,row)==row,version+' definition changed '+str(k))
            active.add(k)
        probes[version]=active
        files=data[version]
        changed=[k for k in sorted(previous.keys()|files.keys()) if previous.get(k)!=files.get(k)] if previous else []
        need(not any(k.startswith('Config/Campaign/') or k=='Assets/Data/Campaign.json' for k in changed),version+' data change')
        previous=files
        keyfiles=[k[len(RT.as_posix())+1:] for k in changed if k.startswith(RT.as_posix()+'/') and
            (k.startswith((f'{RT.as_posix()}/Combat/',f'{RT.as_posix()}/Progression/')) or
             any(n in k for n in ('Chorus','ArchiveFence','SkillBook','Expedition','MirrorPairEntry')))]
        versions[version]=dict(parent=PINS[version],inputs=len(files),filesHash=digest(listing(files)),
            skillRows=len(active),commands=len(cmds),layoutCounts=[j['sets'] for j in info['jobs']],
            levelChecks=sum(j['gates'] for j in info['jobs']),refusals=len(result['refusals']),
            relevantChanges=keyfiles,originals=digest((folder/'probe.json').read_bytes()),
            review=digest((folder/'review.json').read_bytes()))
        if version not in ('V15','Fix'): continue
        for name in ('events.csv','origins.csv','results.csv','review.txt','forms.csv','lengths.csv'):
            source=P105 if name in ('forms.csv','lengths.csv') else PREP/'P50'
            need((folder/name).read_text('utf8')==take(source/name),version+' '+name)
        _,_,observed=audit_forms(folder,p55,refs)
        need(observed==forms['observer'],version+' ownership drift')
        need(read(folder/'comparison.json')==reference,version+' P100 originals/simulation drift')
        check_flight(read(folder/'flight.json'),reference)
    need(len(matrix)==49 and len(probes['V11'])==43 and all(len(v)==49 for v in list(probes.values())[1:]),'inventory')
    need((trees['V15']/'flight.json').read_bytes()==(trees['Fix']/'flight.json').read_bytes(),'Fix replay changed')
    table=io.StringIO()
    out=csv.writer(table,lineterminator='\n')
    out.writerow('job skill segment form name level slots preferred initial mp cdTicks actor carrier durationMs events original code reason trialOnly authorized'.split()+list(trees))
    for key,row in matrix.items():
        def status(v):
            if key not in probes[v]: return '无此项'
            if key[2]: return '章节' if v=='V12' else '章节/夜航'
            return '有原配'
        out.writerow(row+[status(v) for v in trees])
    summary=dict(versions=versions,authorized=0,defaultOn=False,observer=observed,
        controls=20,transferSegment='swordsman_edge_storm/wave',trace='flight.json')
    return summary,table.getvalue()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=FIX,help='pinned V15 or Fix Project (both replayed)')
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,'workspace redirected')
    root=Path(tempfile.mkdtemp(prefix='cast-',dir=WORK))
    print(root,flush=True)
    project=args.project.resolve(strict=True)
    pin=digest((project.parent/'candidate.sha256').read_bytes())
    need(pin in (PINS['V15'],PINS['Fix']),'unexpected Project')
    trees={}
    data={}
    manifests={}
    for version in PINS:
        source=FIX if version=='Fix' else TMP/('p4-game-'+version.lower())/'Project'
        if PINS[version]==pin: source=project
        trees[version]=root/version/'Project'
        data[version],manifests[version]=stage(source,version,trees[version])
    delta=[k for k in set(manifests['Fix'])|set(manifests['V15']) if manifests['Fix'].get(k)!=manifests['V15'].get(k)]
    need(delta==[(RT/'MirrorPairEntry.cs').as_posix()],delta)
    take(G08,'bf4524d1216823e1a69eee7a435a6bc9e26fc7485ad9452a8e575fdd581b5297')
    compile_case=run_path(str(G08))['compile_and_run']
    for version,folder in trees.items():
        add_probes(folder,version)
        if version in ('V15','Fix'): wire(folder)
        compile_case(folder)
    summary,table=review(trees,data)
    take(HERE/'check.py')
    results={'report.json':(json.dumps(summary,indent=2,ensure_ascii=False)+'\n').encode(),
             'compatibility.csv':table.encode(),'inputs.sha256':listing(inputs),
             'flight.json':(trees['Fix']/'flight.json').read_bytes(),
             'forms.csv':(trees['Fix']/'forms.csv').read_bytes()}
    results['evidence.sha256']=listing({k:digest(v) for k,v in results.items()})
    for name,value in results.items():
        save(root/name,value)
        dst=HERE/name
        need(dst.resolve()==dst and (not dst.exists() or dst.stat().st_nlink==1),dst)
        if args.record: dst.write_bytes(value)
        else: need(value==dst.read_bytes(),name+' replay drift')
    print('PASS V11..15 and Fix: 49 addresses; 20 actual trial pairs, no grants',digest(results['evidence.sha256']))


if __name__=='__main__': main()
