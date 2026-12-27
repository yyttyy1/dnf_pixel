"""J33: frozen reports + J30/P74 admission and join controls. All new state stays in J33 scratch."""
from pathlib import Path
import hashlib, os, runpy, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
BASE = AGENTS/'tmp/p4-j30'
PREP = AGENTS/'tmp/p4-prep-p74'
WORK = AGENTS/'tmp/p4-j33'
RT = 'Assets/Campaign/Runtime/'
JOIN = RT+'Adventure/QuayWorld.cs'
PATCH = HERE.parents[1]/'prep/P74/Join.patch'
JOBS = ('J31', 'J32', 'G11', 'J45')

def need(value, key):
    if not value: raise ValueError(str(key))

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return path.read_text(encoding='utf-8-sig')
def write(path, value): path.write_bytes(value.encode('utf8'))

def verify(root, listing, exact=False):
    rows = {}
    for line in read(listing).splitlines():
        h, k = line.split('  ',1)
        p = root/k
        need(k not in rows and p.resolve()==p and p.is_relative_to(root) and sha(p)==h, p)
        rows[k] = h
    if exact: need(rows.keys()=={f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()},root)
    return rows

def reports(case):
    lines = []
    for job in JOBS:
        folder = HERE.parent/job
        listing = folder/'evidence.sha256'
        items = verify(folder,listing)
        need('verify.py' in items and 'progress.md' in items and sha(BASE/'candidate.sha256') in read(folder/'progress.md'),job)
        lines.append(f'{job} {len(items)} files {sha(listing)}')
        if job=='J32':
            # The ordinary J32 command writes under J32. Redirect only its scratch path.
            mod = runpy.run_path(str(folder/'verify.py'))
            mod['replay'].__globals__['WORK']=case/'solo'
            result=mod['replay']()
            for key in mod['PROOF']: need(sha(result/key)==items['evidence/'+key],key)
            lines.append('PASS J32 six reports matched fresh J33 replay byte for byte')
        else:
            lines.append(subprocess.check_output([sys.executable,'-B','-X','utf8',folder/'verify.py'],
                         cwd=case,encoding='utf8',timeout=55).strip())
        print(lines[-1],flush=True)
    return '\n'.join(lines)+'\n'

def trees(case):
    verify(AGENTS,HERE/'inputs.sha256')
    units = verify(BASE,BASE/'compiled.sha256')
    pins = {'J30':BASE, 'P74':PREP/'export/prepared', 'fixed':PREP/'joined/prepared'}
    rows = {mode:verify(p/'Project',p/'candidate.sha256',True) for mode,p in pins.items()}
    need(len(units)==149 and len(rows['J30'])==2235,'J30')
    details = []
    for tier in ('','prepared'):
        old,new = (PREP/branch/tier for branch in ('export','joined'))
        a,b = (verify(p/'Project',p/'candidate.sha256',True) for p in (old,new)) if not tier else (rows['P74'],rows['fixed'])
        need(a.keys()==b.keys() and [k for k in a if a[k]!=b[k]]==[JOIN],tier+' delta')
        need(a[JOIN]==rows['J30'][JOIN], 'source changed before fix')
        details.append(f'{tier or "source"} {len(a)} files / only {JOIN}: {a[JOIN]} -> {b[JOIN]}')
    # Verify the actual patch and its inverse on a fresh local copy of that one file.
    dst = case/'patch'/JOIN
    dst.parent.mkdir(parents=True)
    shutil.copyfile(BASE/'Project'/JOIN,dst)
    for flags,mode in (([], 'fixed'), (['--reverse'], 'J30')):
        subprocess.run(['git','apply','--no-index',*flags,PATCH], cwd=case/'patch',check=True)
        need(sha(dst)==rows[mode][JOIN],mode+' patch mismatch')
    details.append('PASS Join.patch forward and reverse')
    return units,pins,rows,'\n'.join(details)+'\n'

def probe(case,mode,project,units,files):
    run=case/mode
    run.mkdir()
    for k in files:
        if k=='Assets/Data/Campaign.json' or k.startswith('Assets/Resources/TownV02/') and k.endswith(('.png','.bytes')):
            dest=run/'Project'/k
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(project/k,dest)
    # Keep J30's synthetic roster, controller and map harness; use the selected build's real runtime scripts.
    sources=[BASE/k if not k.startswith('Project/') else project/k[8:] for k in units if k not in ('LobbyLogic.cs','J30Probe.cs')]
    if mode!='J30':
        sources += [project/RT/k for k in ('Adventure/JournalTasks.cs','Features/bounty/BountyBook.cs')]
    lobby=read(project/RT/'Features/lobby/LobbyPage.cs').split('        bool LobbyButton(')[0]
    lobby=lobby.replace('GUIStyle lobbyField, lobbyHead, lobbyText, lobbyHint, lobbyAction;', '')
    lobby=lobby.replace('lobbyAddress, lobbyPort);','lobbyAddress, lobbyPort,"127.0.0.1");')
    lobby=lobby.replace('string[] addresses = LanPeer.LocalAddresses();','string[] addresses = new[]{"127.0.0.1"};')
    write(run/'Lobby.cs',lobby+'    }\n}\n')
    write(run/'Harness.cs',read(BASE/'J30Probe.cs').replace('sealed class Loopback','sealed partial class Loopback'))
    sources += [run/'Lobby.cs',run/'Harness.cs',HERE/'Boundary.cs']
    sdk = Path(shutil.which('dotnet')).resolve().parent
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args=['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
          '/main:DnfPixel.Adventure.J33Probe','/out:Probe.dll']
    args += [f'/r:"{f}"' for f in sorted(refs.glob('*.dll'))] + [f'"{s}"' for s in sources]
    write(run/'probe.rsp','\n'.join(args)+'\n')
    shutil.copyfile(BASE/'Probe.runtimeconfig.json',run/'Probe.runtimeconfig.json')
    env=dict(os.environ,TMP=str(run),TEMP=str(run),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',DOTNET_CLI_HOME=str(run))
    for name,cmd in [('compile',[csc,'/noconfig','@probe.rsp']),('result',['Probe.dll',mode])]:
        p=subprocess.run(['dotnet',*cmd],cwd=run,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=55)
        (run/(name+'.txt')).write_bytes(p.stdout)
        output=p.stdout.decode('utf8','replace').replace('\r\n','\n')
        if name=='result' or p.returncode: print(output,flush=True)
        p.check_returncode()
    need('REPRODUCED '+mode+' ' in output and output.count('BLOCK '+mode+' ')==2,mode)
    return output

def main():
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,'scratch redirect')
    case=Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(case,flush=True)
    units,pins,rows,delta=trees(case)
    write(case/'sources.txt',delta)
    write(case/'reports.txt',reports(case))
    for mode,folder in pins.items():
        probe(case,mode,folder/'Project',units,rows[mode])
    verify(AGENTS,HERE/'inputs.sha256')
    for folder in pins.values(): verify(folder/'Project',folder/'candidate.sha256',True)
    for key in ('sources.txt','reports.txt','J30/result.txt','P74/result.txt','fixed/result.txt'):
        need(read(case/key)==read(HERE/'evidence'/key),key)
    print('J33 evidence reproduced. BLOCK J30: first-win ACK can outlive the restored save. No hardware sign-off.')

if __name__=='__main__': main()
