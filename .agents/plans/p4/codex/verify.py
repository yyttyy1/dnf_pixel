"""Build against the frozen game and load each guide page with Unity Mono."""
import os
from pathlib import Path
import subprocess
import tempfile
from PIL import Image

here = Path(__file__).resolve().parent
tmp = here.parents[2] / 'tmp'
work = tmp / 'p4-codex'
work.mkdir(exist_ok=True)
out = Path(tempfile.mkdtemp(dir=work))
base = tmp / 'm4-sound-win64/Project/Assets'
editor = Path('D:/Unity/2022.3.62f3/Editor/Data')
engine = editor / 'Managed/UnityEngine'
mono = editor / 'MonoBleedingEdge'
run = mono / 'bin/mono.exe'
compiler = mono / 'lib/mono/4.5/csc.exe'
env = dict(os.environ, TEMP=str(out), TMP=str(out), MONO_PATH=str(engine))
sources = [*sorted((base / 'Scripts').rglob('*.cs')), *sorted((here / 'Runtime').glob('*.cs')),
           here.parent / 'monsters/Runtime/EnemyPose.cs', here.parent / 'monsters/Runtime/BattleScenery.cs', here / 'Verify.cs']
refs = [f'-r:{p}' for p in sorted(engine.glob('UnityEngine*.dll'))]
refs.append('-r:' + str(mono / 'lib/mono/4.5/Facades/netstandard.dll'))
exe = out / 'test.exe'
build = subprocess.run([run, compiler, '-nologo', '-langversion:latest', '-nowarn:0169,0649', '-r:System.Web.Extensions.dll',
                '-out:' + str(exe), *refs, *sources], env=env, cwd=out)
if build.returncode: raise SystemExit(build.returncode)
subprocess.run([run, exe, base / 'Data/CombatConfig.json', out / 'paths.txt'], env=env, cwd=out, check=True)
files = set()
frames = 0
for key in (out / 'paths.txt').read_text(encoding='utf-8-sig').splitlines():
    if key in files:
        continue
    files.add(key)
    file = here.parent / key.split('/')[1] / 'Resources' / (key + '.png')
    with Image.open(file) as im:
        if '/beast' not in key:
            assert im.size == (1194, 672), file
            continue
        assert im.size in ((1024, 768), (2048, 1344)), file
        w, h = im.width // 8, im.height // 6
        for i in range(8):
            for row in ((5,) if key.endswith('_extra') else (2, 3) if key.endswith('_p2_wall') else (2, 3, 4)):
                cell = im.crop((w*i, h*row, w*(i+1), h*(row+1)))
                assert cell.getbbox(), (key, row, i)
                frames += 1
print(f'Validated {len(files)} texture files; {frames} nonempty tell, hit and recovery frames.')
