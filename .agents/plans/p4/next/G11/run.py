"""Run the frozen J30 sources with an isolated G11 fault driver, then reconcile the new evidence."""
import hashlib, importlib.util, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORK = HERE.parents[3] / 'tmp' / 'p4-g11'
J31 = HERE.parent / 'J31' / 'run.py'
if hashlib.sha256(J31.read_bytes()).hexdigest() != '4c6b322d1e2200d464bf3b5bb80561cccd6c151da6bdbab3b1bb019e320d4632':
    raise RuntimeError('J31 compile inputs changed')
spec = importlib.util.spec_from_file_location('j31', J31)
j31 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(j31)
frozen, need, sha, text, write = j31.frozen, j31.need, j31.sha, j31.text, j31.write
SRC = j31.SRC

def lobby():
    # J31 already extracts J30's menu/roster/travel test helpers, excluding the game itself.
    s = j31.lobby()
    old = 'profile.materials.Add(new MaterialStack { itemId="bell_cord", quantity=1 });'
    need(s.count(old) == 1 and '"127.0.0.1"' in s, 'unexpected menu driver')
    return s.replace(old, 'Prepare(profile, name);').replace('Route(((ExpeditionHall)pair[host].expedition).Port)',
                                                            '((ExpeditionHall)pair[host].expedition).Port')

def compile_probe(case, rows):
    for name in ('Resources','Data'):
        sub = Path('Project/Assets') / name
        shutil.copytree(SRC/sub, case/sub)
    write(case/'Lobby.cs', lobby())
    sdk, parent = subprocess.check_output(['dotnet','--list-sdks'],text=True).splitlines()[-1].split(' [')
    sdk = Path(parent[:-1])/sdk
    refs = sorted((sdk.parents[1]/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
            '/out:Probe.dll','/main:DnfPixel.Adventure.J30Probe']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))]
    args += [f'"{SRC/p}"' for p in rows if p!='J30Probe.cs']
    args += ['Lobby.cs',f'"{HERE / "Faults.cs"}"',f'"{HERE / "Fight.cs"}"']
    write(case/'probe.rsp','\n'.join(args)+'\n')
    write(case/'Probe.runtimeconfig.json','{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}')
    subprocess.run(['dotnet',sdk/'Roslyn/bincore/csc.dll','@probe.rsp'],cwd=case,check=True)

def run():
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK and SRC.resolve()==SRC, 'redirected workspace')
    case = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(case, flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1', DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true')
    compile_probe(case, frozen())
    subprocess.run(['dotnet','Probe.dll'],cwd=case,check=True,timeout=180)
    frozen()
    root, = case.glob('synthetic-*')
    with zipfile.ZipFile(case/'records.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted((case/'saves').glob('*.json')): z.write(p,'saves/'+p.name)
        for p in sorted(root.glob('*/Expedition/*')): z.write(p,p.parent.parent.name+'/'+p.name)
    from verify import validate
    validate(case)

if __name__=='__main__': run()
