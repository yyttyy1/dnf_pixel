"""Build G10 on the signed J26 runtime, with the fixed-seat P19 overlay first."""
import hashlib
import importlib.util
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parents[1] / 'prep'
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-g10'
BASE = TMP / 'p4-j26'
GROWTH = HERE.parent / 'J26/Growth'
LEDGER = TMP / 'p4-j26-growth/run-td9nzmfk/full-9k730l42'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
FIXTURE = 'f49024607942f49442e5d20badf88edee854433e5539d2372db804c6a080d0bb'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, what):
    if not ok:
        raise ValueError(what)


def module(name, path, pin):
    require(digest(path) == pin, path)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def manifest(path, pin):
    require(digest(path) == pin, path)
    return {key: sha for sha, key in (line.split('  ', 1) for line in path.read_text(encoding='utf8').splitlines())}


def check_base():
    rows = manifest(BASE/'candidate.sha256', PIN)
    root = BASE / 'Project'
    actual = {f.relative_to(root).as_posix(): digest(f) for tree in ('Assets','Config','Packages','ProjectSettings','Tools')
              for f in (root/tree).rglob('*') if f.is_file() and f.resolve().is_relative_to(root)}
    require(len(rows) == 2165 and rows == actual, 'J26 candidate drift')
    return rows


def stage(out):
    rows = check_base()
    g = module('seats', PREP/'P19/SeatCheck/run_seats.py', 'b6ad0bf92319fa7890a58e9a6f68c74811a93015e8cda7a6c1f61bcb698d4f38')
    initial = g.baseline()
    p = module('p19', PREP/'P19/run.py', initial['run.py'])
    p.WORK, p.folder = WORK, out
    for key, sha in rows.items():
        if key == p.DATA.as_posix() or (key.endswith('.cs') and key.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            p.put(out/key, BASE/'Project'/key, sha)
    p.put(out/'base.rsp', BASE/'compile.rsp', '165a746700c33dafc340152aa37941c80c7605ec8430e55ee465b40a193fbafc')
    p.put(out/'run.py', PREP/'P19/run.py', initial['run.py'])
    require(not p.stage_parts(), 'missing P13–19 files')
    for key, sha in initial.items():
        if key.startswith('P1'):
            require(digest(out/key) == sha, key)
    p.patch(PREP/'P19/SeatCheck/Seats.patch', pin='ba55542b0ff7aff672c25d64fa6bacabe2ae4c80486ed06608eb0a740be88394')
    p.patch(PREP/'P19/SeatCheck/Driver.patch', pin='c1bee51f42e0755efc668f7dbbadf7b1da6e5c8967880210e0103a72348028d0')
    fixed = manifest(PREP/'P19/SeatCheck/evidence/inputs.sha256', '147e1a0a61b54e2feac945dec2a386ededf57045bce6592941d5d3cc9edf5438')
    for key, sha in fixed.items():
        if key.startswith(('P1', 'patches/TrialHooks')):
            require(digest(out/key) == sha, 'post-Seats mismatch: '+key)
    j29 = HERE.parent/'J29'
    p.put(out/'P15/Runtime/ExpeditionSettlement.cs', j29/'Runtime/ExpeditionSettlement.cs',
          'e50ac9ce53a49af807aadb0b50aef02654124b4e0ed9fd7944b21ed5e422048e')
    p.patch(j29/'P19.patch', pin='c418d7d106d9f45279706aadbbb82f107e485521ce54cda72fb6ae84cacd8d0d')
    (out/'patches/P19.patch').rename(out/'patches/J29.patch')
    for key, sha in {
        'P16/Runtime/RaidBuildLock.cs':'2303438b4ed5f52319a6ac4c2e60eceacde3814121ab93a1cfefb2a158ad24bc',
        'P19/Runtime/ExpeditionSession.cs':'bb4ff883f8b4b8003eb43f66ae14210ef7e554104ce90d957d56dd33c84956d5',
        'P19/Runtime/ExpeditionView.cs':'8cc99bf9dcda69215376613fd5b51edf15b1589cc75f54aa2d6fe1c670dae9ff',
        'P19/Checks/Driver.cs':'e9795c8981bcef58674a117a3437c931dd0e749743da3e75f99943a80c59ea6f',
    }.items():
        require(digest(out/key) == sha, 'post-J29 mismatch: '+key)
    for filename in ('P16.patch','P19.patch','Checks.patch'):
        p.patch(HERE/filename)
    for part, filename in [('P16','RaidBuildGate.cs'), ('P19','GuestBuildGate.cs')]:
        p.put(out/part/'Runtime'/filename, HERE/'Runtime'/filename)
    return p


def workspace():
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, WORK)
    folder = Path(tempfile.mkdtemp(dir=WORK, prefix='run-'))
    print(folder, flush=True)
    return folder


def fixtures():
    require(LEDGER.resolve() == LEDGER and digest(GROWTH/'run.sha256') == FIXTURE, 'J26 fixture')
    for tag in ('before', 'after'):
        require(digest(LEDGER/(tag+'.sha256')) == PIN, tag)
    for name, sha in manifest(LEDGER/'evidence.sha256', FIXTURE).items():
        require(digest(LEDGER/name) == sha, name)
    inputs = {}
    for lane in ('standard','bridge','clock'):
        for preset in ('build_a','build_b','build_c'):
            pair = LEDGER/f'{lane}-{preset}'
            summoner, = (pair/'Characters').glob('*/save.json')
            for job, path in [('swordsman',pair/'save.json'), ('summoner',summoner)]:
                require(path.resolve() == path, path)
                inputs[f'G09/{pair.name}-{job}.json'] = (path,digest(path))
    return inputs


def build_gates(p):
    out = p.folder
    extra = []
    for key, sha in manifest(PREP/'P16/evidence.sha256','62e00cd51177b4eb1a660ac5d47389aa6421ef32484e6105e99406bd7413ced2').items():
        if key.startswith('Checks/') and key != 'Checks/RaidProfiles.cs':
            p.put(out/'P16'/key, PREP/'P16'/key, sha)
            extra.append(out/'P16'/key)
    p.put(out/'GateChecks.cs',HERE/'Checks/GateChecks.cs')
    extra.append(out/'GateChecks.cs')
    options = (out/'pairs.rsp').read_text(encoding='utf-8-sig').replace('/out:Pairs.dll','/out:G10.dll')
    options += '\n/main:DnfPixel.Expedition.GateDriver\n/define:P16_FULL\n'
    (out/'gates.rsp').write_text(options+'\n'.join(f'"{file}"' for file in extra),encoding='utf-8-sig')
    p.put(out/'G10.runtimeconfig.json',out/'Pairs.runtimeconfig.json')
    csc = max((Path(os.environ['ProgramFiles'])/'dotnet/sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    p.invoke('gate-build',['dotnet',csc,'/noconfig','@gates.rsp'])
    return extra


def run():
    out = workspace()
    before = fixtures()
    p = stage(out)
    p.build(True)
    extra = build_gates(p)
    for key, (path,sha) in before.items():
        p.put(out/key,path,sha)
        extra.append(out/key)
    p.put(out/'check.py',Path(__file__))
    extra.append(out/'check.py')
    with (out/'inputs.sha256').open('ab') as f:
        for path in extra:
            f.write(f'{digest(path)}  {path.relative_to(out).as_posix()}\n'.encode())
    inputs = digest(out/'inputs.sha256')
    print('all inputs',inputs,flush=True)
    p.invoke('checks',['dotnet','G10.dll'])
    lines = (out/'checks.log').read_text(encoding='utf8').splitlines()
    require(lines[-2].startswith('PASS j26 ') and lines[-1].startswith('PASS G10 '), 'missing gate checks')
    print('\n'.join(lines[-2:]),flush=True)
    (out/'panels.csv').write_bytes(('\n'.join(lines[:-2])+'\n').encode())
    p.invoke('play',['dotnet','Pairs.dll','matrix','all'])
    check_base()
    require(before == fixtures(), 'fixtures changed')
    for key,sha in manifest(out/'inputs.sha256',inputs).items():
        require(digest(out/key) == sha, 'changed input: '+key)
    files = ['inputs.sha256','actions.csv','panels.csv','reject.csv','locks.csv','matrix.csv','trace.csv',
             'runtime.log','build.log','gate-build.log','play.log','checks.log']
    (out/'run.sha256').write_bytes(''.join(f'{digest(out/key)}  {key}\n' for key in files).encode())
    print('PASS J26 candidate, fixtures and compiler inputs unchanged',digest(out/'run.sha256'))


if __name__ == '__main__':
    run()
