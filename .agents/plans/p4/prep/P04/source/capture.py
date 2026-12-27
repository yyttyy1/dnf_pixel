"""Replay the existing J11 fixtures on J16 sources in our own temp area.
Only the observer gets more capture points; no battle or renderer edits.
"""
from pathlib import Path
import os, shutil, subprocess

PACKAGE = Path(__file__).resolve().parents[1]
AGENTS = PACKAGE.parents[3]
BASE = AGENTS / 'tmp/p4-j16/Project'
TEMP = AGENTS / 'tmp/p4-prep-p04'
CHECKS = PACKAGE.parents[1] / 'next/J11/Checks'

def record():
    out = TEMP/'combat'
    out.mkdir(parents=True,exist_ok=True)
    for f in ('Draw.cs','check.ps1'):
        shutil.copyfile(CHECKS/f,out/f)
    observer = (CHECKS/'Check.cs').read_text(encoding='utf8')
    observer = observer.replace('e.IsAlive,poses[i]', 'e.IsAlive,e.InstanceId,e.StateMs,e.Phase,e.AttackResolved,State=e.State.ToString(),poses[i]')
    observer = observer.replace('id,tick,name,overlay,actors,','id,tick,name,overlay,actors,b.MinePinY,b.MineChainCut,b.MineCounterExposure,b.ElapsedMs,')
    mark = 'if (b.MineVentResponse!=response)'
    assert observer.count(mark)==1
    observer = observer.replace(mark, '''if (id.StartsWith("C2-A-pit-guard-") &&
         (id.EndsWith("carts") || id.EndsWith("Jumped") || id.EndsWith("Parried") || id.EndsWith("Escaped")) &&
         ((tick>=124 && tick<248) || (tick>=1480 && tick<1780)) && tick%4==0) Capture("fx");
        '''+mark)
    (out/'Check.cs').write_text(observer,encoding='utf8')
    for sub in ['Assets/Campaign/Runtime','Assets/Data']:
        for src in (BASE/sub).rglob('*.cs' if sub.endswith('Runtime') else 'Campaign.json'):
            dest = out/src.relative_to(BASE)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dest)
    subprocess.run(['pwsh','-NoProfile','-NonInteractive','-File',out/'check.ps1'],
                   cwd=out,env=dict(os.environ,TEMP=str(out),TMP=str(out)),check=True)

if __name__=='__main__': record()
