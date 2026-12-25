"""Copy only required C# sources, run original, apply the isolated fix, run the same host."""
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile
from subprocess import run
import sys

here = Path(__file__).resolve().parent
repo = here.parents[3]
with TemporaryDirectory(prefix='run-', dir=here) as folder:
    stage = Path(folder)
    for area in ('World', 'Combat', 'Input', 'Progression', 'Adventure'):
        for path in (repo / 'Assets/Scripts' / area).glob('*.cs'):
            dest = stage / path.relative_to(repo)
            dest.parent.mkdir(parents=True, exist_ok=True)
            copyfile(path, dest)
    # Isolate git apply from any enclosing working tree and index.
    run(['git','init','--quiet'],cwd=stage,check=True)
    cmd = ['pwsh','-NoProfile','-File',str(here / 'Run.ps1'),'-Stage',str(stage)]
    run(cmd,cwd=stage,check=True)
    if '--before-only' not in sys.argv:
        patch = str(here / 'reward-controls.patch')
        for mode in (['--check'], []):
            run(['git','apply','--whitespace=error',*mode,patch],cwd=stage,check=True)
        run(cmd+['-Candidate'],cwd=stage,check=True)
        # File-level compatibility only: install independent hunks in files touched by both packages.
        if '--check-neighbors' in sys.argv:
            run(['git','apply','--reverse',patch],cwd=stage,check=True)
            for rel,mask in [('settlement/settlement.patch','Progression/AdventureSession.cs'),
                             ('dev-panel/integration.patch','Adventure/M3Town*.cs')]:
                run(['git','apply','--include=Assets/Scripts/'+mask,str(here.parent / rel)],cwd=stage,check=True)
            run(['git','apply','--check','--whitespace=error',patch],cwd=stage,check=True)
            print('PASS file-level check after settlement (AdventureSession) + dev-panel (M3TownGame/Hud)')
