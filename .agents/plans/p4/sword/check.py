"""Compile against the frozen campaign source and exercise the practice engine without running Unity."""
from pathlib import Path
from subprocess import run

here = Path(__file__).resolve().parent
tmp = here.parents[2] / 'tmp'
out = tmp / 'p4-sword'
out.mkdir(exist_ok=True)
unity = Path('D:/Unity/2022.3.62f3/Editor/Data')
mono = unity / 'MonoBleedingEdge'
exe = mono / 'bin/mono.exe'
framework = mono / 'lib/mono/4.5'
compiler = [exe, framework / 'csc.exe', '/nologo']
base = tmp / 'm4-sound-win64/Project/Assets/Scripts'
runtime = here / 'Runtime'
run([*compiler, '/out:' + str(out/'Yard.exe'), here/'PracticeChecks.cs', runtime/'SwordYard.cs'], check=True)
run([exe, out/'Yard.exe'], check=True)
modules = ['/r:' + str(x) for x in (unity/'Managed/UnityEngine').glob('*.dll')]
run([*compiler, '/target:library', '/out:' + str(out/'Combined.dll'),
     '/r:' + str(framework / 'Facades/netstandard.dll'), *modules,
     *base.rglob('*.cs'), *runtime.glob('*.cs')], check=True)
