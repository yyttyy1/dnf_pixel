"""Run J10 checks on a verified J07 copy, or read an already integrated candidate."""
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from apply import apply, baseline, here, patched

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--candidate', type=Path, help='read-only merged campaign root')
parser.add_argument('--g03', action='store_true', help='add G03 build rules and fixed outfits to the isolated J07 copy')
args = parser.parse_args()
if args.candidate and args.g03:
    parser.error('G03 is auto-detected in an integrated candidate')
tmp = here.parents[3]/'tmp/p4-j10'
tmp.mkdir(parents=True, exist_ok=True)
out = Path(tempfile.mkdtemp(dir=tmp))
source = args.candidate.resolve(strict=True) if args.candidate else out


def inputs(project):
    return [project/'Assets/Data/Campaign.json', *sorted((project/'Assets/Campaign/Runtime').rglob('*.cs')),
            *sorted((project/'Assets/Scripts/Characters').glob('*.cs'))]


def masks(project):
    return [project/'Assets/Resources/TownV02'/file for file in ['broken.bytes', 'repaired.bytes']]


if not args.candidate:
    manifest = (baseline.parent/'built-input.sha256').read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
    expected = {line[66:]: line[:64] for line in manifest.decode().splitlines()}
    files = inputs(baseline) + masks(baseline)
    for file in files:
        name = file.relative_to(baseline).as_posix()
        data = file.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected[name]:
            raise ValueError('Changed J07 input: ' + name)
        (out/name).parent.mkdir(exist_ok=True, parents=True)
        (out/name).write_bytes(data)
    print('J07 verified campaign inputs:', len(files), flush=True)
    apply(out)
    if args.g03:
        g03 = here.parent/'G03'
        rules = Path('Assets/Campaign/Runtime/Progression')
        factory = rules/'CombatBuildFactory.cs'
        (out/factory).write_bytes(patched(out, factory, g03/'build.patch'))
        for file in ['FixedOutfits.cs', 'BuildPreview.cs']:
            (out/rules/file).write_bytes((g03/rules/file).read_bytes())

config, *cs = inputs(source)
fingerprint = hashlib.sha256()
for path in [config, *cs, *masks(source)]:
    fingerprint.update(path.relative_to(source).as_posix().encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
print('Campaign code + data SHA-256:', fingerprint.hexdigest(), flush=True)
editor = Path('D:/Unity/2022.3.62f3/Editor/Data')
engine = editor/'Managed/UnityEngine'
mono = editor/'MonoBleedingEdge'
runner = mono/'bin/mono.exe'
compiler = mono/'lib/mono/4.5/csc.exe'
env = dict(os.environ, TMP=str(out), TEMP=str(out), MONO_PATH=str(engine), DOTNET_PROCESSOR_COUNT='2')
refs = ['-r:'+str(p) for p in sorted(engine.glob('UnityEngine*.dll'))]
refs.append('-r:'+str(mono/'lib/mono/4.5/Facades/netstandard.dll'))
rsp = out/'build.rsp'
rsp.write_text('\n'.join('"'+str(p)+'"' for p in [*refs, *cs, here/'Check.cs']), encoding='utf-8-sig')
flags = ['-define:J10_G03'] if any(f.name == 'FixedOutfits.cs' for f in cs) else []
subprocess.run([runner, compiler, '-nologo', '-langversion:latest', '-r:System.Web.Extensions.dll', *flags,
                '-out:check.exe', '@build.rsp'], env=env, cwd=out, check=True)
subprocess.run([runner, out/'check.exe', config, *masks(source)], env=env, cwd=out, check=True)
