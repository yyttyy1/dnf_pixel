"""Isolated compile and real two-seat loopback. python -B -X utf8 .../P49/check.py"""
import hashlib
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
sys.dont_write_bytecode = True
from splice import splice

HERE = Path(__file__).resolve().parent
PRE = HERE.parent
NEXT = PRE.parent/'next'
WORK = PRE.parents[2]/'tmp/p4-prep-p49'
MASK = 'Assets/Resources/TownV02/Quay/bell_quay_walkmask.bytes'


def module(path, pin):
    if hashlib.sha256(path.read_bytes()).hexdigest() != pin:
        raise ValueError(path)
    spec = importlib.util.spec_from_file_location('g10', path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def stage(out):
    g = module(NEXT/'G10/check.py','306dc5b3a7e26f7146667e657f64e36f717bfcb972fdf8b2e20f2a865f1b4312')
    g.WORK = WORK
    p = g.stage(out)
    rows = g.manifest(g.BASE/'candidate.sha256',g.PIN)
    p.put(out/MASK,g.BASE/'Project'/MASK,rows[MASK])
    for key,h in g.manifest(NEXT/'G10/evidence/runtime.sha256','f6bf57ecfdc91b56c8d874750dd17688ac6451434edc8910d9dc488f925fc890').items():
        g.require(g.digest(out/key)==h,key)
    for key,h in [('Adapters/ExpeditionSeat.cs','fd50df4532630e645ab271a81cad494ae51e5b58cb8ac6e655bc07e380b0c9e5'),
                  ('Runtime/ExpeditionControls.cs','bff4daf5640a716df169e96eb974d49c9a158cc9e5e393ae81e4f26e88a348aa')]:
        p.put(out/'J28'/key,NEXT/'J28'/key,h)
    # J44 carries its own P17 + E2 map sources. Retain the original staging bytes outside the compiler set.
    for src in (out/'P17/Runtime').glob('*.cs'):
        src.rename(src.with_suffix('.cs.before'))
    p.patch(NEXT/'J44/J44.patch',pin='6056c8cf1fce1768db1dbc91d4850cdc7ae143247e8c564fd31eab3331a0fcea')
    for key,h in g.manifest(NEXT/'J44/changes.sha256','490bdf964a1b6ea9bc8f5ed8175023535bc95a7f7802f055d3de14e4432cbe4e').items():
        g.require(g.digest(out/key)==h,key)
    hud='Assets/Campaign/Runtime/Eraser/RaidHudUnity.cs'
    p.patch(NEXT/'J27/J27.patch',hud,pin='98435d3bf4eae8c1600d4b6d0fe16bf173b01ade07cffcee9ec22209c60fb03e')
    g.require(g.digest(out/hud)=='b141c286c0327b6080f1d4df82234c6f944eca1f5c57b2b630ec43e952332ce7',hud)
    old,=(out/'P18/Runtime').rglob('RaidHudUnity.cs')
    old.rename(old.with_suffix('.cs.before'))
    splice(out)
    inputs=[PRE/'P56/Runtime/FerryContract.cs', HERE/'splice.py', HERE/'check.py']
    for package in ['P48','P49','P57']:
        inputs.extend(sorted((PRE/package/'Runtime').glob('*.cs')))
    pins=HERE/'evidence/dependencies.sha256'
    upstream={s.relative_to(PRE).as_posix():g.digest(s) for s in inputs if not s.is_relative_to(HERE)}
    if pins.is_file():
        g.require(upstream=={n:h for h,n in (line.split('  ',1) for line in pins.read_text().splitlines())},'side package drift')
    (out/'dependencies.sha256').write_bytes(''.join(f'{h}  {n}\n' for n,h in sorted(upstream.items())).encode())
    for src in inputs:
        p.put(out/src.relative_to(PRE),src)
    p.build(True)
    return p


def main():
    WORK.mkdir(exist_ok=True)
    if WORK.resolve()!=WORK:
        raise ValueError(WORK)
    out=Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(out,flush=True)
    p=stage(out)
    if '--build' in sys.argv: return
    p.put(out/'MirrorCheck.cs',HERE/'Checks/MirrorCheck.cs')
    paths=['MirrorCheck.cs',MASK,'P49/splice.py','P49/check.py','dependencies.sha256']
    with (out/'inputs.sha256').open('ab') as f:
        for name in paths: f.write(f'{p.digest(out/name)}  {name}\n'.encode())
    options=(out/'pairs.rsp').read_text('utf-8-sig').replace('/out:Pairs.dll','/out:Mirror.dll')
    (out/'mirror.rsp').write_text(options+'\n/main:MirrorCheck\nMirrorCheck.cs\n','utf-8-sig')
    p.put(out/'Mirror.runtimeconfig.json',out/'Pairs.runtimeconfig.json')
    csc=max((Path(os.environ['ProgramFiles'])/'dotnet/sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    p.invoke('compile',['dotnet',csc,'/noconfig','@mirror.rsp'])
    p.invoke('play',['dotnet','Mirror.dll',*sys.argv[1:]])
    if '--smoke' not in sys.argv:
        p.invoke('formal',['dotnet','Pairs.dll','smoke','normal'])
        print((out/'formal.log').read_text('utf8'))
    for row in (out/'inputs.sha256').read_text().splitlines():
        h,n=row.split('  ',1)
        if p.digest(out/n)!=h: raise ValueError(n)
    print('verified inputs',p.digest(out/'inputs.sha256'))


if __name__=='__main__': main()
