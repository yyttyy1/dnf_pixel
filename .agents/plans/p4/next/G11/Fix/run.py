"""Play unmodified G11 first, then test both first-win backups on new synthetic rosters."""
import os, subprocess, sys, tempfile, zipfile
from pathlib import Path
sys.dont_write_bytecode=True
from common import BASE, HERE, WORK, driver, frozen, need, text, write, load

def compile_extra(case,rows):
    # Append one separate test entry in scratch. Never change the original or runtime inputs.
    s=text(BASE/'Faults.cs'); hook='internal static void Matrix()'
    need(s.count(hook)==1,'entry drift')
    s=s.replace(hook,'internal static void OriginalMatrix()')
    write(case/'Faults.cs',s+'\n'+text(HERE/'Recovery.cs'))
    write(case/'Fight.cs',text(BASE/'Fight.cs'))
    driver.HERE=case
    try: driver.compile_probe(case,rows)
    finally: driver.HERE=BASE

def archive(case,out):
    root,=case.glob('synthetic-*')
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted((case/'saves').glob('*.json')): z.write(p,'saves/'+p.name)
        for p in sorted(root.glob('*/Expedition/*')): z.write(p,p.parent.parent.name+'/'+p.name)
        if (case/'copies').exists():
            for p in sorted((case/'copies').glob('*')): z.write(p,'copies/'+p.name)
            for k in ('frames.csv.gz','recovery.csv'): z.write(case/k,k)

def run():
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1', DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true')
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,'redirected scratch')
    case=Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(case,flush=True)
    check=load(HERE/'verify.py')
    rows=frozen()
    driver.compile_probe(case,rows)
    subprocess.run(['dotnet','Probe.dll'],cwd=case,check=True,timeout=180)
    archive(case,case/'records.zip')
    check.original.validate(case)
    extra=case/'extra'; extra.mkdir()
    compile_extra(extra,rows)
    subprocess.run(['dotnet','Probe.dll'],cwd=extra,check=True,timeout=180)
    archive(extra,case/'recovery.zip')
    check.recovery(case)
    frozen()

if __name__=='__main__': run()
