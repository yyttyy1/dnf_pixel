"""Check an isolated J16 -> G50 -> J20 copy plus the actual G08 class projection."""
import hashlib
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import tempfile
from apply import apply, HERE, TEMP, RT


def main():
    work = TEMP / 'p4-j20'
    if work.resolve() != work:
        raise ValueError('Redirected work directory')
    work.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='check-',dir=work))
    print('J20 case', case, flush=True)
    project = case/'Project'
    base = TEMP/'p4-j16/Project'
    g50 = run_path(str(HERE.parent/'G50/apply.py'))
    j16 = run_path(str(HERE.parent/'J16/Checks/run.py'))
    before = g50['verify'](base,project)
    (case/'input.sha256').write_bytes(before)
    changed, levels = g50['apply'](project)
    if changed != (HERE.parent/'G50/changes.sha256').read_bytes():
        raise ValueError('Unrecognized G50 output')
    (case/'g50.sha256').write_bytes(levels)
    apply(project)
    growth = RT/'Progression/SummonGrowth.cs'
    src = HERE.parent/'G08'/growth
    shutil.copyfile(src, project/growth)
    print('G08 SummonGrowth', hashlib.sha256(src.read_bytes()).hexdigest(), flush=True)
    assembled = j16['fingerprint'](project)
    (case/'assembled.sha256').write_bytes(assembled)
    print('Assembled', hashlib.sha256(assembled).hexdigest(), flush=True)
    compile_cs = run_path(str(HERE.parent/'J16/merge.py'))['compile_campaign']
    compile_cs.__globals__.update(WORK=case,RT=project/RT)
    compile_cs()
    j16['fixtures'](case)
    for name in ['MigrationCheck.cs', 'RecoveryCheck.cs', 'RosterCheck.cs']:
        shutil.copyfile(HERE/name, case/name)
    shutil.copyfile(base/'Config/Campaign/Progression.csv',case/'old.csv')
    rules = (case/'rules.ps1').read_text('utf-8-sig').split('Get-FileHash -LiteralPath')[0]
    rules = rules.replace("'p4-j16-checks'", "'p4-j20'").replace("'finale/Homecoming'",
        "'finale/Homecoming','roster/CharacterRoster','roster/ProfileRecovery','saves/LegacyImport'")
    rules = rules.replace("'Check.cs'", "'Check.cs','MigrationCheck.cs','RecoveryCheck.cs','RosterCheck.cs'")
    rules += '''Add-Type -Path $files.FullName -CompilerOptions '/nowarn:0649,0414'
$profileDir = (New-Item -ItemType Directory -Path 'synthetic').FullName
[DnfPixel.Adventure.RosterCheck]::Run($profileDir)
'''
    (case/'rules.ps1').write_text(rules,encoding='utf-8')
    result = subprocess.run(['pwsh','-NoProfile','-NonInteractive','-File','rules.ps1'],cwd=case,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=dict(os.environ,TEMP=str(case),TMP=str(case)))
    (case/'checks.log').write_bytes(result.stdout)
    print(result.stdout.decode('utf8',errors='replace'),flush=True)
    result.check_returncode()
    if g50['verify'](base) != before or j16['fingerprint'](project) != assembled:
        raise ValueError('Source drift')
    print('J16 and assembled source unchanged', flush=True)


if __name__ == '__main__':
    main()
