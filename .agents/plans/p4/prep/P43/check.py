"""Offline J26 or P38 + P39 + P42 integration. Each invocation uses a fresh copy."""
from hashlib import sha256
from pathlib import Path
import runpy, sys, tempfile
from wire import HERE, TMP, RT, install

PINS = {'p4-j26':'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e',
        'p4-prep-p38':'7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b'}


def run(base):
    work = TMP/'p4-prep-p43'
    if work.resolve()!=work: raise ValueError(work)
    work.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='crew-',dir=work))
    print(folder, flush=True)
    used = {}
    def read(src, pin=None):
        data = src.read_bytes()
        key = src.relative_to(TMP.parent).as_posix()
        used[key]=sha256(data).hexdigest()
        if pin and pin!=used[key]: raise ValueError(key)
        return data
    def stage(src, key, pin=None):
        out = folder/key
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f: f.write(read(src,pin))
    read(TMP/'p4-j26/candidate.sha256', PINS['p4-j26'])
    source=TMP/base
    manifest=read(source/'candidate.sha256',PINS[base])
    for row in manifest.decode().splitlines():
        pin, key=row.split('  ',1)
        if key in ('Assets/Data/Campaign.json','Assets/Resources/P4/j01/markers.png.meta') or (
            key.endswith('.cs') and key.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/'))):
            stage(source/'Project'/key,key,pin)
    for f in ['MistContract.cs','MistVoyage.cs']:
        stage(HERE.parent/'P42/Runtime'/f,RT/'MistMap'/f)
    for f in ['mist-east.bytes','mist-west.bytes']:
        stage(HERE.parent/'P42/Masks'/f,f)
    if base!='p4-j26':
        p=HERE.parent/'P39'
        for f in [p/'wire.py', *p.glob('Runtime/*.cs*')]: read(f)
        runpy.run_path(str(p/'wire.py'))['apply'](folder)
        (folder/'new').touch()
    for f in [HERE/'check.py',HERE/'wire.py', *HERE.glob('Runtime/*.cs'), *HERE.glob('Integration/*.cs'),
              *HERE.glob('Art/*'),*HERE.glob('Source/*.py')]: read(f)
    install(folder)
    stage(HERE/'Verify/Check.cs','Check.cs')
    tool=HERE.parents[1]/'next/G08/check.py'
    read(tool)
    (folder/'inputs.sha256').write_bytes(''.join(f'{used[k]}  {k}\n' for k in sorted(used)).encode())
    runpy.run_path(str(tool))['compile_and_run'](folder)
    reports=['inputs.sha256','matrix.csv']
    hashes={p.name:sha256(p.read_bytes()).hexdigest() for p in folder.glob('*.csv')}
    (folder/'traces.sha256').write_bytes(''.join(f'{hashes[k]}  {k}\n' for k in sorted(hashes)).encode())
    for key in reports+['traces.sha256']:
        target=HERE/'Review'/(base+'-'+key)
        data=(folder/key).read_bytes()
        if '--record' in sys.argv:target.write_bytes(data)
        elif data!=target.read_bytes():raise ValueError('Replay drift: '+key)
    return folder


if __name__=='__main__':
    for key in (PINS if '--all' in sys.argv else ['p4-prep-p38']): run(key)
