"""Compile in an isolated folder with the locked J23 transport plus the J22 transport delta."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile


PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parents[4]
J23 = ROOT / '.agents/tmp/p4-j23'
NEXT = PACKAGE.parents[1] / 'next'
WORK = J23.parent / 'p4-prep-p14'
MONO = Path('D:/Unity/2022.3.62f3/Editor/Data/MonoBleedingEdge')
LAN = 'Assets/Campaign/Runtime/Features/lan/LanPeer.cs'


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise RuntimeError(f'Input changed: {path}')
    return data


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    isolated = dict(os.environ, LOCALAPPDATA=str(dest), APPDATA=str(dest), TMP=str(dest), TEMP=str(dest),
                    GIT_CEILING_DIRECTORIES=str(WORK))

    def run(*args):
        subprocess.run(args, cwd=dest, env=isolated, check=True, timeout=45)

    pinned(J23 / 'candidate.sha256', '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22')
    source = pinned(J23 / 'Project' / LAN, 'e816d6ccc6104716a1e58917edc6f0acd9442ec74c9cfe1e990d2e1aaac18fb0')
    patch = NEXT / 'J22/J22.patch'
    pinned(patch, '25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7')
    (dest / LAN).parent.mkdir(parents=True)
    (dest / LAN).write_bytes(source)
    for flags in [('--check',), (), ('--reverse', '--check')]:
        run('git', 'apply', '--no-index', '--include=' + LAN, *flags, patch)
    pinned(dest / LAN, 'dbbb2cd6b676f1d4240216731c2de42294213fc0b4897dd365dd81090f9da0d3')
    print(f'PASS {dest.name} J23 + J22 LanPeer checksum and reverse check', flush=True)
    files = sorted((PACKAGE / 'Runtime').glob('*.cs')) + sorted((PACKAGE / 'Validation').glob('*.cs'))
    mono = MONO / 'bin/mono.exe'
    run(mono, MONO / 'lib/mono/4.5/csc.exe', '/nologo', '/langversion:7.3', '/warnaserror+',
        '/out:Replay.exe', LAN, *files)
    run(mono, 'Replay.exe')


if __name__ == '__main__':
    main()
