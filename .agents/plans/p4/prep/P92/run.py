"""P92: rebuild only verified J30 inputs, simulate against synthetic slots in a new workspace."""
import argparse, csv, hashlib, json, os, runpy, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
OUT = TMP/'p4-prep-p92'
J30 = TMP/'p4-j30'
P94 = HERE.parent/'P94'
PILOT = HERE.parents[1]/'next/J25/Replay/Pilot.cs'
RT = Path('Assets/Campaign/Runtime')
INPUT = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
BUILD = '7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def manifest(path, pin):
    if sha(path)!=pin: raise ValueError('unrecognized index: '+str(path))
    return {line[66:]:line[:64] for line in path.read_text('utf8').splitlines()}

def take(text, left, right):
    i=text.index(left)
    return text[i:text.index(right,i)]

def stage(root):
    if OUT.resolve()!=OUT: raise ValueError('linked output')
    OUT.mkdir(exist_ok=True)
    box=Path(tempfile.mkdtemp(dir=OUT,prefix='session-'))
    print(box,flush=True)
    project=box/'Project'
    build=manifest(J30/'compiled.sha256',BUILD)
    index=manifest(root.parent/'candidate.sha256',INPUT)
    extra=['Assets/Data/Campaign.json','Assets/Resources/TownV02/broken.bytes','Assets/Resources/TownV02/repaired.bytes']
    extra.extend(f'Assets/Resources/P4/j56/{job}/index.json' for job in ('summoner','swordsman'))
    extra.extend((RT/k).as_posix() for k in ('Adventure/SummonBar.cs','Adventure/CampaignHud.cs','Adventure/TrialCueHud.cs',
        'Adventure/TrialCues.cs','Features/wardrobe/WardrobeStore.cs','Features/wardrobe/WardrobeMirror.cs',
        'Features/monsters/EnemyPose.cs','Features/monsters/BattleScenery.cs','Features/guide/JourneyTips.cs','Features/codex/CodexBook.cs'))
    files={**build,**{'Project/'+r:index[r] for r in extra}}
    for name,pin in files.items():
        p=box/name
        if name.startswith('Project/'):
            src=root/name[8:]
            if index[name[8:]]!=pin: raise ValueError('index mismatch '+name)
        else: src=J30/name
        p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,p)
        if sha(p)!=pin: raise ValueError('source changed '+name)
    for p in [PILOT,P94/'wire.py',*sorted((P94/'Runtime').glob('*.cs*'))]:
        files[p.relative_to(HERE.parents[1]).as_posix()]=sha(p)
    pin=''.join(f'{v}  {k}\n' for k,v in sorted(files.items()))
    (box/'inputs.sha256').write_bytes(pin.encode())
    expected=HERE/'evidence/inputs.sha256'
    if expected.exists() and expected.read_text('utf8')!=pin: raise ValueError('unrecognized inputs')
    runpy.run_path(str(P94/'wire.py'))['apply'](project)
    # Reuse the J25 combat policy. No script that writes player state is imported.
    text=PILOT.read_text('utf8')
    pilot=text[:text.index('    bool TestChoices')]+text[text.index('    bool linked,'):]
    (box/'Pilot.cs').write_text(pilot,encoding='utf8')
    # Only read the original codex path resolver and the non-rendered mirror state machine.
    f=project/RT/'Features'
    scenery=(f/'monsters/BattleScenery.cs').read_text('utf8')
    mirror=(f/'wardrobe/WardrobeMirror.cs').read_text('utf8')
    logic=mirror[:mirror.index('            internal static Atlas Load')]+'        }\n'+take(mirror,'        readonly Atlas standing;', '        internal WardrobeMirror(string actor)')+take(mirror,'        internal WardrobeMirror(Atlas atlas)','        // Optional consumer')+take(mirror,'        internal void Advance(', '        internal void Draw(')+'    }\n    internal class BattleScenery {\n'+take(scenery,'        public static string PathFor','        public Sprite Resolve')+'    }\n}\n'
    (box/'Display.cs').write_text(logic,encoding='utf8')
    sources=[box/p for p in build]+[box/'Display.cs',box/'Pilot.cs',project/RT/'Combat/ManaRules.cs',f/'codex/CodexBook.cs',f/'guide/JourneyTips.cs',f/'monsters/EnemyPose.cs',f/'wardrobe/WardrobeStore.cs',*sorted(HERE.glob('*.cs'))]
    return box,sources

def compile_one(box,sources,variant):
    sdk=Path(os.environ['ProgramFiles'])/'dotnet'
    refs=sorted((sdk/'packs/Microsoft.NETCore.App.Ref/8.0.15/ref/net8.0').glob('*.dll'))
    csc=sdk/'sdk/8.0.408/Roslyn/bincore/csc.dll'
    opts=['/nologo','/nostdlib+','/utf8output','/langversion:9','/optimize+','/target:exe','/out:'+variant+'.dll',
        '/main:Replay','/define:P94_LIGHT','/nowarn:0649,0414']
    if variant=='relief': opts.append('/define:P92_MINE')
    rsp=opts+[f'/r:"{p}"' for p in refs]+[f'"{p}"' for p in sources]
    (box/'build.rsp').write_text('\n'.join(rsp),encoding='utf8')
    subprocess.run(['dotnet',str(csc),'@build.rsp'],cwd=box,check=True)
    cfg=dict(runtimeOptions=dict(tfm='net8.0',framework=dict(name='Microsoft.NETCore.App',version='8.0.0')))
    (box/(variant+'.runtimeconfig.json')).write_text(json.dumps(cfg),encoding='utf8')

def load(name):
    with name.open(encoding='utf8') as f: return list(csv.DictReader(f))

def save(name,rows):
    with name.open('w',encoding='utf8',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n'); wr.writeheader(); wr.writerows(rows)

def summarize(box):
    base=load(box/'light-rooms.csv'); walk=load(box/'light-walk.csv')
    def core(rows): return [r for r in rows if r['sample'] not in ('echo','retry')]
    if core(base)!=load(box/'off-rooms.csv'): raise ValueError('off variant drifted')
    relief=load(box/'relief-rooms.csv')
    def other(rows): return [r for r in rows if r['node']!='C2-03']
    if other(core(base))!=other(relief): raise ValueError('non-mine rooms changed')
    def add(rows,key): return sum(int(r[key]) for r in rows)
    sessions=[]; retries=[]
    for variant,rooms in [('light',base),('relief',relief)]:
        for job in ('swordsman','summoner'):
            for lane in 'AB':
                def matches(r): return r['job']==job and r['lane']==lane
                part=[r for r in rooms if matches(r)]
                def sample(*keys): return [r for r in part if r['sample'] in keys]
                story=sample('story'); idle=sample('idle')
                if len(story)!=16 or any(r['result']!='win' for r in story): raise ValueError('incomplete story')
                if len(idle)!=7 or any(r['result']!='loss' or int(r['edges']) for r in idle): raise ValueError('idle')
                if len(sample('mistake'))!=29 or len(sample('reentry'))!=1: raise ValueError('missing trial')
                for i,r in enumerate(part):
                    if r['sample'] in ('idle','method','mistake') and r['result']=='loss':
                        retry=part[i+1]; t=int(r['ticks']); u=int(retry['ticks'])
                        if retry['sample']!='recovery' or retry['result']!='win' or retry['variation']!=r['variation']+'-retry': raise ValueError('lost retry')
                        retries.append(dict(mode=variant,job=job,lane=lane,node=r['node'],sample=r['sample'],test=r['variation'],lostTicks=t,replayTicks=u,totalSeconds=round((t+u)/120,3)))
                if variant!='light': continue
                chain=sample('echo','retry'); repeat=sample('retry')
                low=[r for r in walk if matches(r) and r['activity']=='relax']
                high=[r for r in walk if matches(r) and r['activity']=='challenge']
                ticks=add(chain,'ticks'); wins=sum(r['result']=='win' for r in chain)
                if not (ticks-int(chain[-1]['ticks'])<216000<=ticks and wins==int(high[-1]['wins']) and int(low[-1]['claims'])==39): raise ValueError('session')
                if set(r['node'] for r in chain if r['result']=='win')!={f'C{i}-04' for i in range(1,5)}: raise ValueError('missing echo')
                wt=add(low,'walkTicks'); a=add(low,'menuActions'); c=add(low,'chars'); d=add(low,'choices')
                def budget(cps,action,choice): return round(wt/120+c/cps+a*action+d*choice,2)
                sessions.append(dict(job=job,lane=lane,first='challenge' if lane=='A' else 'relax',storyTicks=add(story,'ticks'),
                    battleTicks=add(sample('echo'),'ticks'),retryTicks=add(repeat,'ticks'),battleTotalSec=round(ticks/120,3),
                    attempts=len(chain),wins=wins,retries=len(repeat),counterWins=sum(int(r['counter']) for r in chain if r['result']=='win'),
                    battleMenu=add(high,'menuActions'),walkTicks=wt,menuUnits=a,chars=c,inspectionUnits=d,
                    skimSec=budget(8,.5,2),readSec=budget(5,1,4),inspectSec=budget(4,1,6)))
    save(box/'sessions.csv',sessions); save(box/'retry.csv',retries)
    for name in ['inputs.sha256','sessions.csv','retry.csv','light-rooms.csv','relief-rooms.csv','light-walk.csv']:
        ref=HERE/'evidence'/name
        if ref.exists() and (box/name).read_text('utf8')!=ref.read_text('utf8'): raise ValueError('evidence drift: '+name)
    print('Matched off vs plain, non-mine isolation, sessions, recovery:',box)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',type=Path,default=J30/'Project')
    args=p.parse_args()
    box,sources=stage(args.project.resolve(strict=True))
    for mode in ['light','off','relief']:
        if mode=='off': runpy.run_path(str(HERE/'wire.py'))['apply'](box/'Project')
        compile_one(box,sources,mode)
        subprocess.run(['dotnet',mode+'.dll',mode],cwd=box,check=True)
    summarize(box)

if __name__=='__main__': main()
