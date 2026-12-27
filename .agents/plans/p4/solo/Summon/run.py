"""Offline summoner replay. J30 and prior fixtures remain read-only."""
from pathlib import Path
import os, shutil, subprocess, tempfile, hashlib, sys, itertools, csv

HERE=Path(__file__).resolve().parent
AG=HERE.parents[3]
BASE=AG/'tmp/p4-j30'
P25=HERE.parents[1]/'next/J25/Replay'
OUT=AG/'tmp/p4-solo-summon'
PIN='ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'

def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def check(file,root,pin,count):
    if sha(file)!=pin: raise ValueError(file)
    source={}
    for line in file.read_text(encoding='utf8').splitlines():
        h,name=line.split('  ',1)
        f=root/name
        if not f.resolve().is_relative_to(root) or sha(f)!=h: raise ValueError(name)
        source[name]=h
    if len(source)!=count: raise ValueError('manifest count')
    return source

def candidate():
    return check(BASE/'candidate.sha256',BASE/'Project',PIN,2235)

def fixtures(dest):
    # Reuse only the original frame runner and combat assertions. No prebuilt test saves or profiles.
    src=P25/'Replay.cs'
    if sha(src)!='0091a9c3a76abdc2b94f380e1b86b6af8f4e416a35835c1286b89fa38baf840c': raise ValueError(src)
    s=src.read_text(encoding='utf8')
    def extract(a,b): return s[s.index(a):s.index(b)]
    out=extract('using System;', 'namespace DnfPixel.Input')+extract('internal sealed partial class Replay','    static int Main')+extract('    readonly string job','    Replay(string job')+extract('    void Check(bool','    void Load()')+extract('    void Milestone','    void Defeat()')+extract('    void Run()','    void Fight()')+'}\n'
    # Keep the official route selectors and chapter invariants; no forced retries, withdrawals or locks.
    fight='    void Fight()\n    {\n'+extract('        if (node=="C1-01")','        if(node.EndsWith("04"))')+'        Begin("main"); Run();\n'
    rest=s[s.index('        Check(game.Cleared && !game.Pending && clears==1'):]
    rest=rest.replace('retries==4 && locks==1','retries==0 && locks==0').replace('            game.PickSiteRow(index);','            LogMenu(title,index); game.PickSiteRow(index);')
    rest=rest.replace('            if(next%9==0)','            if(next%9==0)').replace('                int c=next/9;', '                int c=next/9; Console.WriteLine($"C{c} lv={P.level} xp={XP} wins={battles} claims={next} ready={ready}");')
    (dest/'ReplayBase.cs').write_text(out[:-2]+fight+rest,encoding='utf8')
    src=P25/'Pilot.cs'
    if sha(src)!='17b83d28ac123a1851aa315f91aa295d502b7ac68eb7dd9dcb7c261c0d709cb5': raise ValueError(src)
    s=src.read_text(encoding='utf8').replace('mage && route=="clock"','mage')
    (dest/'Pilot.cs').write_text(s,encoding='utf8')
    # J30 headless boundary represents down/held separately; derive the edge from consecutive samples.
    s=(BASE/'Check.cs').read_text(encoding='utf8')
    s=s.replace('internal static int X, Y;', '''internal static int X, Y;
        internal static void Set(int x,int y,InputKey key) {
            X=x; Y=y; Down=Held==key ? InputKey.None : key; Held=key;
        }''').replace('"events.csv"','"travel.csv"')
    (dest/'Check.cs').write_text(s,encoding='utf8')

def build():
    files=candidate()
    units=check(BASE/'compiled.sha256',BASE,'7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba',149)
    OUT.mkdir(exist_ok=True)
    if OUT.resolve()!=OUT: raise ValueError(OUT)
    dest=Path(tempfile.mkdtemp(prefix='replay-',dir=OUT))
    print(dest,flush=True)
    fixtures(dest)
    net=Path(shutil.which('dotnet')).resolve().parent
    compiler=sorted((net/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))[-1]
    refs=sorted((net/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414,0169','/langversion:9','/define:FULL','/target:exe','/out:Probe.dll','/main:Replay']
    args+=[f'/r:"{dll}"' for dll in sorted(refs.glob('*.dll'))]
    args+=[f'"{BASE/name}"' for name in units if name!='Check.cs']
    args+=['Check.cs','ReplayBase.cs','Pilot.cs',f'"{HERE / "Summon.cs"}"']
    (dest/'probe.rsp').write_text('\n'.join(args),encoding='utf8')
    shutil.copyfile(BASE/'Probe.runtimeconfig.json',dest/'Probe.runtimeconfig.json')
    env={**os.environ,'DOTNET_CLI_TELEMETRY_OPTOUT':'1','DOTNET_NOLOGO':'1','TMP':str(dest),'TEMP':str(dest)}
    subprocess.run(['dotnet',compiler,'@probe.rsp'],cwd=dest,env=env,check=True,timeout=55)
    return files,dest,env

if __name__=='__main__':
    files,dest,env=build()
    resume=sys.argv[1:]==['--continue-bridge']
    for route in (['bridge'] if resume else sys.argv[1:] or ['bridge','clock']):
        if route not in ['bridge','clock']: raise ValueError(route)
        case=dest/route
        case.mkdir()
        for key,h in files.items():
            if key!='Assets/Data/Campaign.json' and not (key.startswith('Assets/Resources/') and key.endswith(('.png','.bytes'))): continue
            f=case/'Project'/key
            f.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(BASE/'Project'/key,f)
            if sha(f)!=h: raise ValueError(key)
        if resume:
            old=OUT/'replay-soapvygn/bridge'
            shutil.copytree(old/'roster',case/'roster')
            (case/'parent.sha256').write_text((old/'saves.csv').read_text().splitlines()[-1].split(',')[-1])
        for mode in ('continue' if resume else 'start','restart'):
            p=subprocess.run(['dotnet',dest/'Probe.dll',route,mode],cwd=case,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=55)
            (case/(mode+'.txt')).write_bytes(p.stdout)
            print(p.stdout.decode('utf8'),flush=True)
            p.check_returncode()
    if candidate()!=files: raise ValueError('J30 drift')
    print('PASS: 2235 J30 files before + after')
