"""Compare snapshots after native Windows Player restarts and preserve log excerpts."""
from run import HERE, OUT, SRC, verify, digest, check
from pathlib import Path
import json
import re

case=OUT/'solo-748qzss5'
baseline=case/'driver-vuh4m6dx'
actual=case/'driver-i2y7xid6'
extra=case/'driver-z13pnfa8'

def snapshot(folder):
    return {path.relative_to(folder).as_posix():digest(path) for path in folder.rglob('*') if path.is_file()}

def evidence():
    hashes=verify(SRC)
    changed=[name for name,sha in hashes.items() if not (case/'Project'/name).is_file() or digest(case/'Project'/name)!=sha]
    assets=[name for name in changed if name.startswith(('Assets/','Config/','Tools/'))]
    check(not assets,assets)
    lines=[f'Five-directory source: {len(hashes)} entries. Changed/missing in build copy vs source: {changed}.']
    log_files=[]
    for run in [baseline,actual,extra]:
        if not run.is_dir(): continue
        lines.append(f'\n{run.name} DLL SHA256 {digest(run/"DnfPixel.Campaign.dll")}')
        for a,b in [('fresh','reopen'),('extend','reload'),('deliver','readc2'),('chapter2','readc3')]:
            before,after=[run/('profile-'+k) for k in (a,b)]
            if not before.exists() or not after.exists(): continue
            left,right=snapshot(before),snapshot(after)
            check(left and left==right, (before,after))
            lines.append(f'{a} -> {b} {len(left)} exact files (including backup, default character and input.json)')
            lines.extend(f'  {k} {v}' for k,v in left.items() if k.startswith('Characters/') and k.endswith('save.json'))
        for name in ('fresh','reopen','extend','reload','deliver','readc2','chapter2','readc3'):
            log=run/(name+'.log')
            if not log.exists(): continue
            log_files.append(log)
            data=log.read_text(encoding='utf-8-sig',errors='replace').splitlines()
            lines.append(f'\n{run.name}/{log.name} SHA256 {digest(log)}')
            for i,s in enumerate(data,1):
                if re.search(r'Initialize engine version|^Forcing GfxDevice|FMOD initialized|M4 campaign ready|Exception|SOLO FAIL|SpriteRenderer.get_sprite|CombatSliceView.Dispose|M4Game.OnDestroy|^SOLO .* (scene=|paused menu|F2 opened|no IMGUI|stone x=|row=|disk=current|PASS |defeat=|R retry=|retreated after|wins=)',s):
                    lines.append(f'{i}: {s}')
    (HERE/'evidence.txt').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(*[line for line in lines if 'exact files' in line or 'Changed/missing' in line or 'Exception' in line],sep='\n')

if __name__=='__main__': evidence()
