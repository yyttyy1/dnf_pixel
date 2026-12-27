"""Build the campaign sources in a new private directory; no Unity or profile files."""
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

here = Path(__file__).resolve().parent
baseline = here.parents[3] / 'tmp/p4-baseline-1226'
manifest = (baseline / 'sources.sha256').read_bytes()
digest = hashlib.sha256(manifest).hexdigest()
if digest != '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8':
    raise SystemExit('Unexpected baseline manifest: ' + digest)
hashes = {s[66:]:s[:64] for s in manifest.decode().splitlines()}
args = argparse.ArgumentParser()
args.add_argument('--extract', action='store_true')
args.add_argument('--growth', action='store_true', help='apply G02, G01 and the matching quote adapter to this private copy')
args.add_argument('--candidate', type=Path, help='read-only J07 root with J03 and growth patches applied')
opts = args.parse_args()
tmp = here / '.tmp'
tmp.mkdir(exist_ok=True)
out = Path(tempfile.mkdtemp(dir=tmp))
if opts.candidate:
    source = opts.candidate.resolve(strict=True)
else:
    source = out
    with zipfile.ZipFile(baseline/'source.zip') as zip_file:
        for f, digest in hashes.items():
            if (f == 'Assets/Data/Campaign.json' or f.startswith(('Assets/Campaign/Runtime/',
                    'Assets/Scripts/Characters/')) and f.endswith('.cs')):
                if hashlib.sha256(zip_file.read(f)).hexdigest() != digest:
                    raise SystemExit('Snapshot mismatch: ' + f)
                zip_file.extract(f, out)
    if opts.extract:
        print(out)
        raise SystemExit(0)
    if opts.growth:
        for group in ['G02', 'G01']:
            subprocess.run([sys.executable,'-B',here.parent/group/'apply.py',out],cwd=out,check=True)
    mode = [] if opts.growth else ['--baseline']
    subprocess.run([sys.executable,'-B',here/'apply.py',out,*mode],cwd=out,check=True)

editor = Path('D:/Unity/2022.3.62f3/Editor/Data')
engine = editor/'Managed/UnityEngine'
mono = editor/'MonoBleedingEdge'
runner = mono/'bin/mono.exe'
compiler = mono/'lib/mono/4.5/csc.exe'
env = dict(os.environ, TEMP=str(out), TMP=str(out), MONO_PATH=str(engine), DOTNET_PROCESSOR_COUNT='2')
sources = sorted((source/'Assets/Campaign/Runtime').rglob('*.cs')) + sorted((source/'Assets/Scripts/Characters').glob('*.cs'))
if not opts.candidate:
    # Baseline only: these unrelated overlays still await the parent wiring/color casts.
    for f in ('boss1/GateBellHud.cs','boss2/ForemanHud.cs','summon/SummonHud.cs'):
        sources.remove(source/'Assets/Campaign/Runtime/Features'/f)
    host = out/'Assets/TestOnly.cs'
    host.write_text('''namespace DnfPixel.Adventure {
        public sealed partial class M4Game {
            bool TickAtlas() => throw new System.NotSupportedException();
            void ReloadRoster() => throw new System.NotSupportedException();
        }
    }''')
    sources.append(host)
config = source/'Assets/Data/Campaign.json'
fingerprint = hashlib.sha256()
for file in [config, *sources]:
    fingerprint.update(file.relative_to(source).as_posix().encode() + b'\0' + hashlib.sha256(file.read_bytes()).digest())
print('Campaign input digest:',fingerprint.hexdigest(),flush=True)
refs = ['-r:'+str(p) for p in sorted(engine.glob('UnityEngine*.dll'))]
refs.append('-r:'+str(mono/'lib/mono/4.5/Facades/netstandard.dll'))
exe = out/'check.exe'
rsp = out/'build.rsp'
rsp.write_text('\n'.join('"'+str(p)+'"' for p in [*refs,*sources,here/'Check.cs']),encoding='utf-8-sig')
flags = ['-define:J03_GROWTH'] if opts.growth or opts.candidate else []
subprocess.run([runner,compiler,'-nologo','-langversion:latest','-r:System.Web.Extensions.dll',*flags,
               '-out:'+str(exe),'@'+str(rsp)],env=env,cwd=out,check=True)
subprocess.run([runner,exe,config],env=env,cwd=out,check=True)
