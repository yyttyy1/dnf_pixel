"""Offline check on the actual campaign, navigator, collision masks and Mono compiler."""
import os, subprocess, tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
tmp = here.parents[2]/'tmp'
base = tmp/'m4-sound-win64/Project/Assets'
work = tmp/'p4-guide'
work.mkdir(parents=True, exist_ok=True)
out = Path(tempfile.mkdtemp(dir=work))
editor = Path('D:/Unity/2022.3.62f3/Editor/Data')
engine = editor/'Managed/UnityEngine'
mono = editor/'MonoBleedingEdge'
runner = mono/'bin/mono.exe'
compiler = mono/'lib/mono/4.5/csc.exe'
env = dict(os.environ, TEMP=str(out), TMP=str(out), MONO_PATH=str(engine), DOTNET_PROCESSOR_COUNT='2')
sources = [*sorted((base/'Scripts').rglob('*.cs')), *sorted((here/'Runtime').glob('*.cs')), here/'GuideTests.cs']
refs = [f'-r:{p}' for p in sorted(engine.glob('UnityEngine*.dll'))]
refs.append('-r:'+str(mono/'lib/mono/4.5/Facades/netstandard.dll'))
exe = out/'test.exe'
subprocess.run([runner, compiler, '-nologo', '-langversion:latest', '-r:System.Web.Extensions.dll',
                '-out:'+str(exe), *refs, *sources], env=env, cwd=out, check=True)
subprocess.run([runner, exe, base], env=env, cwd=out, check=True)
