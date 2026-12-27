"""Rebuild J04 synthetic fixtures and run the offline campaign against one input tree."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
BASE = ROOT / '.agents/tmp/p4-baseline-1226'
EXPECTED = '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8'
OLD = '.agents/plans/p4/regression/WriteLegacy.cs'
RUNTIME = 'Assets/Campaign/Runtime'
CAMPAIGN = 'Assets/Data/Campaign.json'
M3 = 'Assets/Data/CombatConfig.json'


def unpack(work, candidate):
    manifest = (BASE / 'sources.sha256').read_bytes()
    if sha256(manifest).hexdigest() != EXPECTED:
        raise RuntimeError('wrong sources.sha256')
    count = 0
    with ZipFile(BASE / 'source.zip') as archive:
        for line in manifest.decode().splitlines():
            digest, path = line.split('  ', 1)
            legacy = path in (OLD, M3) or (path.startswith('Assets/Scripts/') and path.endswith('.cs'))
            campaign = path == CAMPAIGN or (path.startswith(RUNTIME + '/') and path.endswith('.cs'))
            if not legacy and not (campaign and candidate is None):
                continue
            data = archive.read(path)
            if sha256(data).hexdigest() != digest:
                raise RuntimeError(f'baseline mismatch: {path}')
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            (work / path).write_bytes(data)
            count += 1
    print(f'Verified {count} extracted inputs against {EXPECTED}', flush=True)
    if candidate:
        # Only copy code/config. Never take a supplied profile or write into the candidate.
        for path in [candidate / CAMPAIGN, *(candidate / RUNTIME).rglob('*.cs')]:
            dest = work / path.relative_to(candidate)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)


def verify(work, args):
    unpack(work, args.candidate)
    if not args.baseline and not args.candidate:
        subprocess.run(['git', 'apply', '--no-index', '--whitespace=error',
                        '--directory=' + work.relative_to(ROOT).as_posix(), HERE / 'J04.patch'], cwd=ROOT, check=True)
    if args.with_g02:
        subprocess.run([sys.executable, '-B', HERE.parent / 'G02/apply.py', work], cwd=work, check=True)
    unity = args.editor.resolve() / 'Data'
    engine, mono = unity / 'Managed/UnityEngine', unity / 'MonoBleedingEdge'
    run, compiler = mono / 'bin/mono.exe', mono / 'lib/mono/4.5/csc.exe'
    env = dict(os.environ, TEMP=str(work), TMP=str(work), MONO_PATH=str(engine))
    refs = ['-r:' + str(p) for p in sorted(engine.glob('UnityEngine*.dll'))]
    refs.append('-r:' + str(mono / 'lib/mono/4.5/Facades/netstandard.dll'))
    fixture = work / '合成档'
    fixture.mkdir()

    def build(name, sources, data):
        rsp = work / (name + '.rsp')
        rsp.write_text('\n'.join(f'"{s}"' for s in [*refs, *sources]), encoding='utf-8-sig')
        exe = work / (name + '.exe')
        subprocess.run([run, compiler, '-nologo', '-langversion:latest', '-nowarn:0649,0169',
                        '-r:System.Web.Extensions.dll', '-out:' + str(exe), '@' + str(rsp)],
                       cwd=work, env=env, check=True)
        result = subprocess.run([run, exe, work / data, fixture], cwd=work, env=env)
        if result.returncode:
            raise SystemExit(result.returncode)

    scripts = work / 'Assets/Scripts'
    rules = [s for s in sorted(scripts.rglob('*.cs')) if s.parent.name in ('Combat', 'World', 'Progression', 'Input')]
    build('M3', [*rules, work / OLD, HERE / 'Generate.cs'], M3)
    sources = sorted((work / RUNTIME).rglob('*.cs')) + sorted((scripts / 'Characters').rglob('*.cs'))
    if not args.candidate:
        # Frozen snapshot predates the parent's Atlas and three unrelated HUD compile fixes.
        sources = [s for s in sources if s.name not in ('GateBellHud.cs', 'ForemanHud.cs', 'SummonHud.cs')]
        stub = work / 'AtlasStub.cs'
        stub.write_text('namespace DnfPixel.Adventure { public sealed partial class M4Game { '
                        'bool TickAtlas() => false; void ReloadRoster() => throw new System.NotSupportedException(); }}')
        sources.append(stub)
    key = sha256()
    for p in [*sources, work / CAMPAIGN]:
        key.update((p.relative_to(work).as_posix() + ' ' + sha256(p.read_bytes()).hexdigest() + '\n').encode())
    print('Campaign code + config SHA-256:', key.hexdigest(), flush=True)
    build('J04', [*sources, HERE / 'Checks.cs'], CAMPAIGN)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    exclusive = parser.add_mutually_exclusive_group()
    exclusive.add_argument('--baseline', action='store_true', help='run the unpatched snapshot (expected to fail)')
    exclusive.add_argument('--with-g02', action='store_true', help='also overlay G02 in a private compatibility run')
    exclusive.add_argument('--candidate', type=Path, help='read an already merged project, without test stubs or J04 overlay')
    parser.add_argument('--editor', type=Path, default=Path('D:/Unity/2022.3.62f3/Editor'))
    options = parser.parse_args()
    (HERE / 'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=HERE / 'tmp', prefix='run-') as path:
        verify(Path(path), options)
