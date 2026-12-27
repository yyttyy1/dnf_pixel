"""Rebuild only the eight pinned J16 files needed to apply J22 and run J24."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
WORK = ROOT / '.agents/tmp/p4-j24'
BASE = WORK.parent / 'p4-j16/Project'
J22 = HERE.parents[1] / 'J22'
TOOLS = Path('D:/Unity/2022.3.62f3/Editor/Data/MonoBleedingEdge')
MONO = TOOLS / 'bin/mono.exe'
CSC = TOOLS / 'lib/mono/4.5/csc.exe'
PATCH_SHA = '25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def isolated(folder):
    return dict(os.environ, TEMP=str(folder), TMP=str(folder), APPDATA=str(folder),
                LOCALAPPDATA=str(folder), GIT_CEILING_DIRECTORIES=str(WORK))


def manifest(path):
    return {name: key for key, name in (line.split('  ', 1) for line in path.read_text().splitlines())}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot():
    WORK.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='replay-', dir=WORK))
    src, delta = manifest(HERE / 'inputs.sha256'), manifest(J22 / 'changes.sha256')
    require(len(src) == 8 and len(delta) == 5 and delta.keys() <= src.keys(), 'unexpected J16/J22 inputs')
    for name, key in src.items():
        data = (BASE / name).read_bytes()
        require(sha(data) == key, 'J16 drift: ' + name)
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    patch = J22 / 'J22.patch'
    require(sha(patch.read_bytes()) == PATCH_SHA, 'J22 patch drift')
    for args in [('--check',), (), ('--reverse', '--check')]:
        subprocess.run(['git', 'apply', '--no-index', *args, patch], cwd=folder,
                       env=isolated(folder), check=True, timeout=30)
    for name, key in (src | delta).items():
        require(sha((folder / name).read_bytes()) == key, 'post-J22 mismatch: ' + name)
    print('PASS J16 8/8 pinned; J22 forward + reverse check; 5/5 approved output hashes', flush=True)
    return folder


def compile_peer(folder):
    path = folder / 'Assets/Campaign/Runtime/Features'
    runtime = ['lan/LanPeer.cs', 'lobby/LobbySession.cs', 'duel/BellRaid.cs', 'duel/BellLink.cs']
    subprocess.run([MONO, CSC, '/nologo', '/langversion:7.3', '/out:Seat.exe', HERE / 'Seat.cs',
                    *(path / src for src in runtime)], cwd=folder, env=isolated(folder), check=True, timeout=45)


if __name__ == '__main__':
    print(snapshot())
