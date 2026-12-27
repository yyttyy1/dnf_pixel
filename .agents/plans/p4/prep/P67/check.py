"""Copy verified P42 sources only. Recheck the local J26 bank before applying the overlay."""
import importlib.util
from pathlib import Path
import tempfile
from forge import bake
from wire import HERE, TEMP, SFX, sha256, wire

PREP = HERE.parent
PRIVATE = TEMP/'p4-prep-p67'
BASE = TEMP/'p4-j26'
P42 = '59ba5782ecb2e7a3f5439d33bd17794e02285335e02ba68cef7ba1889d9f5a57'
J26 = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def check():
    bake()
    PRIVATE.mkdir(exist_ok=True)
    if PRIVATE.resolve() != PRIVATE:
        raise ValueError(PRIVATE)
    work = Path(tempfile.mkdtemp(prefix='listen-', dir=PRIVATE))
    print(work, flush=True)
    inputs = {}

    def read(src, pin=None):
        raw = src.read_bytes()
        value = sha256(raw).hexdigest()
        if pin and pin != value:
            raise ValueError('Input mismatch: '+str(src))
        inputs[src.relative_to(TEMP.parents[1]).as_posix()] = value
        return raw

    def take(src, name, pin=None):
        data = read(src, pin)
        target = work/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def manifest(file, digest):
        return {name:pin for pin,name in (s.split('  ',1) for s in read(file,digest).decode().splitlines())}

    j26 = manifest(BASE/'candidate.sha256',J26)
    for name in ('WarningWall.wav.meta','Defeat.wav','RoomClear.wav','Hurt.wav'):
        key = (SFX/name).as_posix()
        take(BASE/'Project'/key, key, j26[key])
    p42 = manifest(PREP/'P42/Review/inputs.sha256', P42)
    source = next((path.parent for path in (TEMP/'p4-prep-p42').glob('mist-*/inputs.sha256')
                   if sha256(path.read_bytes()).hexdigest() == P42), None)
    if not source:
        raise FileNotFoundError('P42 offline source snapshot required: '+P42)
    for name, pin in p42.items():
        if name.startswith(('Assets/','Verify/Expedition')) or name=='base.rsp':
            take(source/name,name,pin)
    for name in ('mist-west.bytes','mist-east.bytes'):
        take(PREP/'P42/Masks'/name,'Assets/Resources/TownV02/Mist/'+name)
    for src in [*HERE.glob('*.py'), *HERE.glob('Runtime/*.cs'), *HERE.glob('Bank/*.wav'), HERE/'bank.json']:
        read(src)
    take(HERE/'check.py','run.py')
    take(HERE/'Verify/Replay.cs','Verify/Replay.cs')
    updates = wire(work)
    try:
        wire(work)
        raise RuntimeError('duplicate install')
    except FileExistsError:
        assert all(p.read_bytes()==data for p,data in updates.items())
    print('PASS',len(updates),'files wired; duplicate install rejected')
    runner = PREP/'P19/run.py'
    read(runner,'f7887fb3b6d2ba942aa6c425453c6b180e44e4fe23924acdf543556eea922015')
    spec = importlib.util.spec_from_file_location('offline',runner)
    p = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p)
    p.WORK, p.folder = PRIVATE, work
    (work/'source.sha256').write_bytes(''.join(f'{inputs[k]}  {k}\n' for k in sorted(inputs)).encode())
    print('source',p.digest(work/'source.sha256'))
    p.build(True)
    p.invoke('play',['dotnet','Pairs.dll'])


if __name__ == '__main__':
    check()
