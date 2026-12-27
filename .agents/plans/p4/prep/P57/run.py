"""Compile the wired J26 copy and replay synthetic character transactions offline."""
import importlib.util
from pathlib import Path
from hashlib import sha256
import tempfile
import sys

sys.dont_write_bytecode = True
from wire import HERE, TMP, RT, wire

PREP, WORK, BASE = HERE.parent, TMP / 'p4-prep-p57', TMP / 'p4-j26'
J26 = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
pins = {
    'P19/run.py': 'f7887fb3b6d2ba942aa6c425453c6b180e44e4fe23924acdf543556eea922015',
    'P15/Verify/ExpeditionFixture.cs': 'e6f79b613f3746b7e81f7140128ffcd8e07c2c009c21cba74f69bfd06013c062',
    'P15/Runtime/ExpeditionOwner.cs': '86531571e60e95ca88d4de136170bd83b58a35aea245dc19ad179c1d88bf1c62',
    'P30/Runtime/CampaignDataFolder.cs': '31f9a4ce8c06455371f075655ec4d56f091ede59373bb842c6e869548f236daf',
    'P30/M4Game.patch': '97e926280855074eb2f39eafc1dcff02ebb849488c2ee8b67dba777b849c1b46',
}


def run():
    for name, expected in pins.items():
        if sha256((PREP / name).read_bytes()).hexdigest() != expected:
            raise ValueError('dependency drift: ' + name)
    spec = importlib.util.spec_from_file_location('p19', PREP / 'P19/run.py')
    p = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p)
    if WORK.resolve() != WORK:
        raise ValueError('expected private scratch area')
    WORK.mkdir(exist_ok=True)
    p.WORK = WORK
    p.folder = root = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(root, flush=True)
    for name, code in p.manifest(BASE / 'candidate.sha256', J26).items():
        rel = Path(name)
        if rel == p.DATA or rel.suffix == '.cs' and (rel.is_relative_to(RT) or rel.is_relative_to(p.CHAR)):
            p.put(root / rel, BASE / 'Project' / rel, code)
    p.put(root / 'base.rsp', BASE / 'compile.rsp', '165a746700c33dafc340152aa37941c80c7605ec8430e55ee465b40a193fbafc')
    p.put(root / 'run.py', HERE / 'run.py')
    p.put(root / 'Check.cs', HERE / 'Verify/Check.cs')
    for name in pins:
        if name.startswith('P15'):
            p.put(root / name, PREP / name, pins[name])
    p.put(root / RT / 'Adventure/CampaignDataFolder.cs', PREP / 'P30/Runtime/CampaignDataFolder.cs')
    patch = root / 'M4Game.patch'
    patch.write_bytes((PREP / 'P30/M4Game.patch').read_bytes().replace(b'game.ShowHomecoming = OpenHomecoming;',
                                                                       b'game.ShowHomecoming = first => world.OnHomecoming(first);'))
    p.patch(patch)
    wire(root)
    p.build(True)
    p.invoke('play', ['dotnet', 'Pairs.dll'])


if __name__ == '__main__':
    run()
