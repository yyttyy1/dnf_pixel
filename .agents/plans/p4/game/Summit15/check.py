"""C# 9 compile and replay using only private synthetic files. No Unity process or Player."""
import argparse,json,os,subprocess
from pathlib import Path
from join import HERE,AG,BASE,RT,PREP,WORK,PARENT,read,write,sha,manifest,need,once,stage,verified,apply,listing

SDK=Path(os.environ['ProgramFiles'])/'dotnet'
CSC=max((SDK/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
REFS=max((SDK/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
ENGINE=Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
RSP=HERE.parent/'V14/references.rsp'
CONFIG=Path('Assets/Data/Campaign.json')
PREP_FILES=['P13/Checks/RaidPilot.cs','P16/Checks/RaidProfiles.cs','P82/Check.cs','P109/Check.cs']


def run(folder,label,*cmd):
    env=dict(os.environ,TEMP=str(folder),TMP=str(folder),APPDATA=str(folder),LOCALAPPDATA=str(folder),
             DOTNET_CLI_HOME=str(folder),DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1')
    proc=subprocess.run([SDK/'dotnet.exe',*cmd],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,timeout=720)
    b=proc.stdout.replace(b'\r',b'')
    write(folder/(label+'.log'),b)
    print(b.decode('utf8','replace'),flush=True)
    proc.check_returncode()
    return b


def harness(p,case,sources,mode):
    def emit(name,text):
        write(case/name,text.encode())
        sources.append(case/name)
    def src(name): return (p/RT/name).read_text('utf8')
    sources.extend(PREP/n for n in PREP_FILES[:2])
    sources.append(HERE/'Isolation.cs')
    if mode in ('disabled','baseline'):
        sources.append(PREP/'P82/Check.cs')
        emit('Control.cs','static class Control { public static void Main(){ Check.Main(); Isolation.Verify(); } }')
    else:
        emit('Sword.cs',once((PREP/'P82/Check.cs').read_text('utf8'),'new[]{"swordsman","summoner"}','new[]{"swordsman"}'))
    write(case/CONFIG,read(p/CONFIG))
    emit('Recorded.cs',once(src('Adventure/SoloAbilityHud.cs'),'public sealed partial class M4Game','internal sealed partial class Recorded'))
    if mode in ('disabled','baseline'): return
    probe=(PREP/'P109/Check.cs').read_text('utf8')
    probe=once(probe,'static class SoloReplay','static partial class SoloReplay')
    probe=once(probe,' && seat.Orders==null','') # No P81 network DTO in V15.
    probe=once(probe,'!text.Contains("停用")','!text.Contains("手令停用") && text.Contains("合奏与变招停用")')
    probe=probe.replace('ManaRules.Policy','Policy').replace('ManaRules.Light','SummonTariff.Solo.Light').replace('SummonPact.ChoiceCost(k)','SummonTariff.Solo.ChoiceCost(k)')
    probe=once(probe,'    static string context;', '    static string Policy => SummonTariff.Solo.Light ? "light" : "original";\n    static string context;')
    probe=once(probe,'        CounterExamples();','        CounterExamples();\n        More();')
    sources.append(HERE/'Probe.cs')
    adapter=src('Input/UnityKeyboardAdapter.cs')
    for method,edge in [('GetKeyDown','Down'),('GetKey','Held')]:
        adapter=once(adapter,'UnityEngine.Input.'+method+'(ToKeyCode(key))','SoloReplay.'+edge+'.Contains(key)')
    sources.remove(p/RT/'Input/UnityKeyboardAdapter.cs')
    emit('Keyboard.cs',adapter)
    hud=src('Adventure/TrialCueHud.cs')
    method=hud[hud.index('        void TrialSummonBar'):hud.index('        void TrialFailureMenu')]
    hud=src('Features/finale/HomecomingHud.cs')
    cue=next(s for s in hud.splitlines() if 'Key(Break)' in s and '开核' in s)
    emit('RecordedPets.cs','using DnfPixel.Combat; using static DnfPixel.Input.InputActionId; namespace DnfPixel.Adventure { internal sealed partial class Recorded {\n'+method+'\n        void Pass() {\n'+cue+'\n        }\n}}')
    emit('Replay.cs',probe)


def build(p,case,mode):
    case.mkdir(parents=True)
    sources=sorted((p/RT).rglob('*.cs'))
    args=['/nologo','/nostdlib+','/utf8output','/langversion:9','/out:Summit.dll','/nowarn:0649,0414']
    if mode in ('test','original','light'): args+=['/define:P109_SOLO_ORDERS']
    if mode in ('test','light'): args+=['/define:P109_SOLO_LIGHT']
    if mode in ('test','release'):
        args+=['/target:library']+[s for s in RSP.read_text('utf-8-sig').splitlines() if s.startswith(('-define:','-r:'))]
        need('-define:NET_STANDARD_2_1' in args and '-define:DEVELOPMENT_BUILD' not in args,'release flags')
        if mode=='test': args+=['/define:DEVELOPMENT_BUILD']
    else:
        args+=['/target:exe','/main:'+('Control' if mode in ('disabled','baseline') else 'SoloReplay')]
        args+=[f'/r:"{f}"' for f in sorted(REFS.glob('*.dll'))+sorted(ENGINE.glob('*.dll'))]
        sources+=sorted((p/'Assets/Scripts/Characters').rglob('*.cs'))
        harness(p,case,sources,mode)
        runtime={'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
        write(case/'Summit.runtimeconfig.json',json.dumps(runtime).encode())
    print(mode,len(sources),'sources',flush=True)
    args+=[f'"{f}"' for f in sources]
    write(case/'compile.rsp','\n'.join(args).encode('utf-8-sig'))
    log=run(case,'compile',CSC,'/noconfig','@compile.rsp')
    res=f'{mode}: {len(sources)} sources; {log.count(b"CS0169")} CS0169; 0 errors\n'.encode()
    if mode in ('test','release'): return res
    res+=run(case,'run','Summit.dll')
    if mode=='baseline':
        need(read(case/'matrix.csv')==read(PREP/'P82/matrix.csv'),'upstream P82 combat matrix')
        return res
    files=['matrix.csv','hud.txt'] if mode=='disabled' else [mode+'.csv',mode+'-hud.txt']
    ref=case.parent/'baseline' if mode=='disabled' else PREP/'P109/with-p107'
    for name in files: need(read(case/name)==read(ref/name),'reference mismatch '+name)
    return res+('identical to '+ref.name+': '+', '.join(files)+'\n').encode()


def inputs():
    refs=[HERE.parent/'V15/candidate.sha256',RSP,*[PREP/n for n in PREP_FILES],
          PREP/'P82/matrix.csv',PREP/'P81/join.py',PREP/'P94/wire.py',PREP/'P107/wire.py',PREP/'P107/Check.cs',
          PREP/'P109/wire.py',*sorted((PREP/'P109/Runtime').glob('*.cs*')),
          *sorted((PREP/'P109/with-p107').glob('*.csv')),*sorted((PREP/'P109/with-p107').glob('*-hud.txt'))]
    return listing({f.relative_to(AG).as_posix():sha(read(f)) for f in refs})


def files_check(p):
    before=manifest(HERE.parent/'V15/candidate.sha256',PARENT)
    expected=manifest(HERE/'candidate.sha256')
    delta=manifest(HERE/'delta.sha256')
    need(expected==before|delta and verified(p)==expected,'mismatched input')
    need(len(delta)==14 and len(delta.keys()-before.keys())==2,'change inventory')
    metas=[p/k for k in expected if k.endswith('.meta')]
    guids=[next(s.split()[1] for s in f.read_text('utf8').splitlines() if s.startswith('guid:')) for f in metas]
    need(len(set(guids))==len(guids),'duplicate GUID')
    return f'V15: {len(before)} → {len(expected)} ({len(delta)} entries); {len(guids)} unique GUIDs\n'.encode()


def comparisons(case):
    out={}
    for mode in ('baseline','disabled','original','light'):
        for filename in ('matrix.csv','hud.txt','raid.txt'):
            data=read(case/mode/filename)
            baseline=read(case/'baseline'/filename)
            if mode in ('original','light') and filename!='raid.txt':
                baseline=b''.join(line for line in baseline.splitlines(True) if not line.startswith(b'summoner'))
            need(data==baseline,mode+' drift in '+filename)
            out[mode+'/'+filename]=sha(data)
    return listing(out)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--existing',action='store_true',help='use the retained private project')
    cli.add_argument('--record',action='store_true',help='record initial evidence (new files only)')
    args=cli.parse_args()
    case=stage()
    print(case,flush=True)
    data={'inputs.sha256':inputs()}
    if not args.record: need(read(HERE/'inputs.sha256')==data['inputs.sha256'],'changed inputs')
    p=WORK/'Project' if args.existing else apply(case,BASE/'Project')
    results=files_check(p)
    restored=apply(case/'undo',p,undo=True)
    need(sha(read(restored.parent/'candidate.sha256'))==PARENT,'undo hash')
    results+=b'PASS actual rollback, all 1915 hashes match V15\n'
    for mode in ('release','test','baseline','disabled','original','light'):
        results+=build(restored if mode=='baseline' else p,case/mode,mode)
    data['comparison.sha256']=comparisons(case)
    results+=b'PASS V15 vs all modes: expedition version/rules, raw raid results and sword matrices identical\n'
    data['results.txt']=results
    data['raid.txt']=read(case/'baseline/raid.txt')
    for mode in ('original','light'):
        for name in (mode+'.csv',mode+'-hud.txt','panels.txt','thresholds.csv'):
            data[name if name.startswith(mode) else mode+'-'+name]=read(case/mode/name)
    for name,b in data.items():
        write(case/name,b)
        if args.record: write(HERE/name,b)
        else: need(read(HERE/name)==b,'output differs: '+name)
    print('Summit15 PASS',sha(results))


if __name__=='__main__': main()
