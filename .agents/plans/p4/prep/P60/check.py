"""Reproduce P60 in a fresh, local-only P38 + P39 + P40 working copy."""
import hashlib, json, shutil, sys, tempfile
from pathlib import Path
from runpy import run_path
from wire import HERE, TMP, ART, BOOK, LAB, apply

PREP=HERE.parent
AGENTS=HERE.parents[3]
P38=TMP/'p4-prep-p38'
WORK=TMP/'p4-prep-p60'
BUILD=PREP.parent/'next/G08/check.py'
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    WORK.mkdir(exist_ok=True)
    assert WORK.resolve()==WORK
    test=Path(tempfile.mkdtemp(prefix='orders-',dir=WORK))/'Project'
    print(test,flush=True)
    inputs={}
    def pin(p,h=None):
        value=digest(p)
        if h and h!=value: raise ValueError('drift: '+str(p))
        inputs[p.relative_to(AGENTS).as_posix()]=value
    pin(TMP/'p4-j26/candidate.sha256','e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e')
    pin(P38/'candidate.sha256','7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b')
    pin(BUILD)
    for row in (P38/'candidate.sha256').read_text('utf8').splitlines():
        h,name=row.split('  ',1)
        if (name not in ('Assets/Data/Campaign.json',LAB.as_posix()) and not name.startswith(BOOK.as_posix()+'/')
                and not (name.endswith('.cs') and name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')))): continue
        p=P38/'Project'/name; pin(p,h)
        target=test/name; target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target)
    for p in ['prep/P11/source/rig.py','prep/P11/source/build.py','prep/P11/source/score.py','prep/P03/poses.py',
              'familiar/paint.py','next/J38/source/poses.py','next/J48/source/staves.py','next/J55/palette.json']:
        pin(PREP.parent/p)
    pin(AGENTS/'art/production-v1/summoner-v01/C3/source/model.py')
    for path in ('src/core','tools/lib'):
        for f in (AGENTS/'skills/pixelfx/engine'/path).glob('*.*js'): pin(f)
    for package in ('P39','P40'):
        p=PREP/package
        for f in [p/'wire.py',*(p/'Runtime').glob('*.cs*')]: pin(f)
        run_path(str(p/'wire.py'))['apply'](test)
    changes=apply(test)
    try: apply(test)
    except ValueError: pass
    else: raise ValueError('duplicate install allowed')
    (test/'inputs.sha256').write_bytes(''.join(f'{h}  {k}\n' for k,h in sorted(inputs.items())).encode())
    (test/'delta.sha256').write_bytes(''.join(f'{digest(p)}  {p.relative_to(test).as_posix()}\n' for p in sorted(changes)).encode())
    shutil.copyfile(HERE/'Check.cs',test/'Check.cs')
    run_path(str(BUILD))['compile_and_run'](test)
    from pixels import verify
    verify(test)
    (test/'checks.txt').write_bytes((test/'run.log').read_bytes())
    names=['inputs.sha256','delta.sha256','checks.txt','pixels.json','contact.png','six-tones.png','motion.gif']
    for n in names:
        if '--record' in sys.argv: shutil.copyfile(test/n,HERE/n)
        elif digest(test/n)!=digest(HERE/n): raise ValueError('evidence drift '+n)
    files=[p for p in HERE.rglob('*') if p.is_file() and p.name not in ('progress.md','evidence.sha256') and '__pycache__' not in p.parts]
    evidence=''.join(f'{digest(p)}  {p.relative_to(HERE).as_posix()}\n' for p in sorted(files)).encode()
    if '--record' in sys.argv: (HERE/'evidence.sha256').write_bytes(evidence)
    elif (HERE/'evidence.sha256').read_bytes()!=evidence: raise ValueError('evidence changed')
    print('P60 PASS',digest(HERE/'evidence.sha256'))

if __name__=='__main__': main()
