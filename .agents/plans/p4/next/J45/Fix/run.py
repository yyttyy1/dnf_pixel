"""Compile the frozen J30/Fix sources with an isolated map fault driver. No Unity or external network."""
import hashlib, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORK = HERE.parents[4]/'tmp'/'p4-j45-fix'
SRC = WORK.parent/'p4-j30-fix'
PIN = '69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
COMPILED = '47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047'

def need(ok, reason):
    if not ok: raise ValueError(reason)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def text(p): return p.read_text(encoding='utf-8-sig')
def put(p, body): p.write_bytes(body.encode())

def frozen():
    for name,pin,root,count in [('candidate',PIN,SRC/'Project',2235),('compiled',COMPILED,SRC,149)]:
        path=SRC/(name+'.sha256')
        need(sha(path)==pin, path)
        files={k:h for h,k in (line.split('  ',1) for line in text(path).splitlines())}
        need(len(files)==count, name)
        if name=='candidate':
            need({p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}==files.keys(), name)
        for k,h in files.items(): need(sha(root/k)==h,k)
    need(files['J30Probe.cs']=='419d17b35c4b5d969000f6d7febd27152a63a8f6d3e4d7d5ac2214efdaed51d3','driver drift')
    return files

def lobby():
    s=text(SRC/'J30Probe.cs').replace('sealed class Loopback','sealed partial class Loopback')
    # Retain J30 Open, Solo (game.Trial.Sample), Connect, KeyBoth, Win and its C# entry point.
    for a,b in [('void Tick()', 'void Wait('), ('void Trace(', 'string[] Connect()'), ('void Travel()', 'void Win()')]:
        s=s[:s.index('            '+a)]+s[s.index('            '+b):]
    return s[:s.index('            void Exit()')]+'        }\n    }\n}\n'

def compile_probe(case,files):
    for folder in ('Data','Resources'):
        k=Path('Project/Assets')/folder
        shutil.copytree(SRC/k,case/k)
    put(case/'Lobby.cs',lobby())
    sdk,parent=subprocess.check_output(['dotnet','--list-sdks'],text=True).splitlines()[-1].split(' [')
    sdk=Path(parent[:-1])/sdk
    refs=sorted((sdk.parents[1]/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
          '/out:Probe.dll','/main:DnfPixel.Adventure.J30Probe']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))]
    args += [f'"{SRC/k}"' for k in files if k!='J30Probe.cs']
    args += ['Lobby.cs',f'"{HERE / "Faults.cs"}"']
    put(case/'probe.rsp','\n'.join(args)+'\n')
    put(case/'Probe.runtimeconfig.json','{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    subprocess.run(['dotnet',sdk/'Roslyn/bincore/csc.dll','@probe.rsp'],cwd=case,check=True)

def run():
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK and SRC.resolve()==SRC,'redirected work folder')
    case=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(case,flush=True)
    compile_probe(case,frozen())
    with (case/'results.txt').open('wb') as out:
        try: subprocess.run(['dotnet','Probe.dll'],cwd=case,stdout=out,stderr=-2,timeout=180,check=True)
        finally: print(text(case/'results.txt')[-2000:],flush=True)
    frozen()
    from verify import archive,validate
    archive(case)
    validate(case)

if __name__=='__main__': run()
