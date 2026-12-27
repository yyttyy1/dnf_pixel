"""Apply the two G10 runtime patches once, after E2 + J29 and before J44."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
BEFORE = {
    'P15/Runtime/ExpeditionSettlement.cs': 'e50ac9ce53a49af807aadb0b50aef02654124b4e0ed9fd7944b21ed5e422048e',
    'P16/Runtime/RaidBuildLock.cs': '2303438b4ed5f52319a6ac4c2e60eceacde3814121ab93a1cfefb2a158ad24bc',
    'P16/Runtime/RaidBuildWire.cs': 'f13e6b485af8396f72f57ba9f96cffd98b5c982103266a510c81cf8b6e578539',
    'P19/Runtime/ExpeditionSession.cs': 'bb4ff883f8b4b8003eb43f66ae14210ef7e554104ce90d957d56dd33c84956d5',
    'P19/Runtime/ExpeditionView.cs': '8cc99bf9dcda69215376613fd5b51edf15b1589cc75f54aa2d6fe1c670dae9ff',
}
PATCHES = {
    'P16.patch': 'a1bd63c47503564e503bf9bf85ca254f23cca0f6cb0ed9754c7cb351848f74fc',
    'P19.patch': '114e586370b910b4f7d4c3001fb0db2a8b05364659de7edafd84ddf1869db4af',
}


def check(path, pin):
    if path.resolve() != path or sha256(path.read_bytes()).hexdigest() != pin:
        raise ValueError(f'wrong input: {path}')


def apply(folder):
    root = Path(folder).resolve(strict=True)
    if not any(root.is_relative_to(TMP/name) for name in ('p4-g10','p4-j30','p4-j44')):
        raise ValueError('use a G10, J30 or J44 private staging tree')
    manifest = HERE/'evidence/runtime.sha256'
    check(manifest, 'f6bf57ecfdc91b56c8d874750dd17688ac6451434edc8910d9dc488f925fc890')
    outputs = {key: pin for pin,key in (s.split('  ',1) for s in manifest.read_text().splitlines())}
    for key, pin in BEFORE.items():
        check(root/key,pin)
    for key, pin in PATCHES.items():
        check(HERE/key,pin)
    additions = {}
    for key in set(outputs) - set(BEFORE):
        dst = root/key
        if dst.resolve() != dst or dst.exists():
            raise ValueError(f'expected unused path: {dst}')
        src = HERE/'Runtime'/dst.name
        check(src,outputs[key])
        additions[dst] = src.read_bytes()
    subprocess.run(['git','apply','--no-index',*(str(HERE/key) for key in PATCHES)],cwd=root,check=True,
                   env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(root.parent)))
    for dst, data in additions.items():
        with dst.open('xb') as stream:
            stream.write(data)
    for key, pin in outputs.items():
        check(root/key,pin)
    return outputs


if __name__ == '__main__':
    for key,pin in apply(sys.argv[1]).items():
        print(pin,key)
