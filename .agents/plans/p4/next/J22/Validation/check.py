"""Build a clean J16 + J22 scratch copy; never launch the editor or game."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
PACK = HERE.parent
ROOT = PACK.parents[4]
WORK = ROOT / '.agents/tmp/p4-j22'
BASE = WORK.parent / 'p4-j16'
PROJECT = BASE / 'Project'
RUNTIME = Path('Assets/Campaign/Runtime')
DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')
MONO = DATA / 'MonoBleedingEdge/bin/mono.exe'
CSC = DATA / 'MonoBleedingEdge/lib/mono/4.5/csc.exe'
PIN = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(folder, run):
    manifest = (BASE / 'built-input.sha256').read_bytes()
    if sha(manifest) != PIN:
        raise ValueError('J16 manifest changed')
    items = {name: key for key, name in (line.split('  ', 1) for line in manifest.decode().splitlines())
             if name.startswith(RUNTIME.as_posix() + '/') and name.endswith('.cs')}
    if len(items) != 152:
        raise ValueError('Unexpected Campaign source count')
    for name, key in items.items():
        data = (PROJECT / name).read_bytes()
        if sha(data) != key:
            raise ValueError('Changed J16 file ' + name)
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    patch = PACK / 'J22.patch'
    for args in [('--check',), (), ('--reverse', '--check')]:
        run('git', 'apply', '--no-index', *args, patch)
    delta = {name: sha((folder / name).read_bytes()) for name, key in items.items()
             if sha((folder / name).read_bytes()) != key}
    if len(delta) != 5:
        raise ValueError('Unexpected delta')
    (folder / 'changes.sha256').write_bytes(''.join(f'{v}  {k}\n' for k,v in sorted(delta.items())).encode())
    print('J16 pinned: 152 sources; J22 forward/reverse OK; changes:', len(delta), flush=True)


def compile_campaign(folder, run):
    rsp, = (PROJECT / 'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    options = [s.replace('"Library/', f'"{PROJECT.as_posix()}/Library/')
               for s in rsp.read_text(encoding='utf-8-sig').splitlines() if s.startswith(('-r:', '-define:'))]
    sources = [f'"{p.as_posix()}"' for p in sorted((folder / RUNTIME).rglob('*.cs'))]
    args = ['-nologo','-utf8output','-nostdlib+','-target:library','-langversion:9.0','-nowarn:0649,0414',
            '-out:DnfPixel.Campaign.dll', *options, *sources]
    (folder / 'compile.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    run(DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll', '-noconfig', '@compile.rsp')
    print('PASS Campaign C# 9:', len(sources), 'sources', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--only', choices=['recovery', 'duel', 'input', 'campaign'])
    task = parser.parse_args().only
    WORK.mkdir(exist_ok=True, parents=True)
    folder = Path(tempfile.mkdtemp(prefix='check-', dir=WORK))
    print('J22:', folder, flush=True)
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TEMP=str(folder), TMP=str(folder))

    def run(*args):
        result = subprocess.run(args, cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
        output = result.stdout.decode('utf-8', errors='replace').replace('\ufeff', '').replace('\r', '')
        with (folder / 'check.log').open('ab') as log:
            log.write(output.encode())
        if output:
            print(output, end='', flush=True)
        result.check_returncode()

    snapshot(folder, run)
    features = folder / RUNTIME / 'Features'
    lan, session = features / 'lan/LanPeer.cs', features / 'lobby/LobbySession.cs'

    def replay(name, *sources):
        exe = folder / (name + '.exe')
        run(MONO, CSC, '/nologo', '/langversion:7.3', f'/out:{exe}', HERE / (name + '.cs'), lan, *sources)
        run(MONO, exe)

    if task in (None, 'campaign'):
        compile_campaign(folder, run)
    if task in (None, 'recovery'):
        replay('LobbyRecoveryReplay', session)
    if task in (None, 'duel'):
        replay('LobbyReplay', session, features / 'duel/BellRaid.cs', features / 'duel/BellLink.cs')
    if task in (None, 'input'):
        # Only the UI adapter lacks a bindAddress argument. Constrain its test build to loopback.
        src = session.read_bytes()
        marker = b'string bindAddress = "0.0.0.0"'
        if src.count(marker) != 1:
            raise ValueError('Unknown default bind address')
        local = folder / 'UI/LobbySession.cs'
        local.parent.mkdir()
        local.write_bytes(src.replace(marker, b'string bindAddress = "127.0.0.1"'))
        inputs = folder / RUNTIME / 'Input'
        replay('InputReplay', local, features / 'lobby/LobbyPage.cs', folder / RUNTIME / 'Adventure/TownAtlas.cs',
               inputs / 'InputKey.cs', inputs / 'InputActionCatalog.cs', inputs / 'InputProfile.cs')


if __name__ == '__main__':
    main()
