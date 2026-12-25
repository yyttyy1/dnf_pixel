"""Verify only in a unique m4-play-town-actions/run-* directory. No Editor or Player."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import uuid

sys.dont_write_bytecode = True
from apply import HERE, WORK, TMP, install, private

PIN = 'a9e3978808a0460085962e86106ad4ab9cba801ecde110560aa5ad852f5679dd'
BASE = TMP / 'm4-play-build-next'
DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reject(path):
    try:
        private(path)
    except ValueError:
        return
    raise RuntimeError(f'Expected rejection: {path}')


def run():
    raw = (BASE / 'inputs.json').read_bytes()
    if digest(raw) != PIN:
        raise RuntimeError('Unknown build snapshot')
    if WORK.resolve() != WORK or TMP.resolve(strict=True) != TMP:
        raise RuntimeError('Private workspace required')
    WORK.mkdir(exist_ok=True)
    probe = WORK / ('run-' + uuid.uuid4().hex)
    probe.mkdir()
    print('Private probe:', probe, flush=True)
    project = probe / 'Project'
    scripts = project / 'Assets/Scripts'
    for name, expected in json.loads(raw)['files'].items():
        if not (name == 'Assets/Data/CombatConfig.json' or
                name.startswith('Assets/Scripts/') and name.endswith('.cs')):
            continue
        data = (BASE / 'Project' / name).read_bytes()
        if digest(data) != expected:
            raise ValueError(f'Input changed: {name}')
        out = project / name
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open('xb') as stream:
            stream.write(data)
    reject(HERE.parents[3] / 'Assets/Scripts')
    reject(BASE / 'Project/Assets/Scripts')
    reject(scripts / 'Adventure')
    src = scripts / 'Adventure/Campaign.cs'
    link = probe / 'linked.cs'
    link.hardlink_to(src)
    reject(scripts)
    link.unlink()
    install(scripts)
    reject(scripts)
    print('PASS pinned inputs, refused source/prior build/wrong depth/hardlink/reinstall', flush=True)
    env = dict(os.environ, TEMP=str(probe), TMP=str(probe), DOTNET_CLI_TELEMETRY_OPTOUT='1',
               DOTNET_PROCESSOR_COUNT='2', DOTNET_CLI_HOME=str(probe))
    refs = [DATA / 'NetStandard/ref/2.1.0/netstandard.dll', *(DATA / 'Managed/UnityEngine').glob('UnityEngine*.dll')]
    args = ['-nologo', '-nostdlib', '-langversion:9', '-target:library', '-out:Campaign.dll', '-nowarn:0649']
    args.extend(f'-r:"{ref}"' for ref in refs)
    args.extend(str(p.relative_to(probe)) for p in sorted(scripts.rglob('*.cs')))
    (probe / 'compile.rsp').write_text('\n'.join(args), encoding='utf-8')
    subprocess.run([DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll', '@compile.rsp'],
                   cwd=probe, check=True, env=env)
    print('PASS Roslyn C#9 full runtime assembly', flush=True)
    subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File', HERE / 'verify.ps1', probe],
                   cwd=probe, check=True, env=env)


if __name__ == '__main__':
    run()
