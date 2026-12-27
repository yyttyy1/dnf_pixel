"""Build on a pinned, read-only P80 subset. All generated intermediates stay in P97's temp area."""
from pathlib import Path
from hashlib import sha256
from runpy import run_path
import argparse, tempfile, subprocess, sys, shutil
from wire import HERE,TMP,ART,RT,apply

PREP=HERE.parent
WORK=TMP/'p4-prep-p97'
BASE=TMP/'p4-prep-p80/build-ad63cws_'
J30='ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
P80='db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'
BUILD=PREP.parent/'next/G08/check.py'
def digest(p):return sha256(p.read_bytes()).hexdigest()
def rows(files):return ''.join(f'{h}  {k}\n' for k,h in sorted(files.items())).encode()

def run(case,base,record):
    pins={}
    def pin(path,h=None):
        actual=digest(path)
        if h and h!=actual:raise ValueError('input drift: '+str(path))
        pins[path.relative_to(TMP.parent).as_posix()]=actual
    pin(TMP/'p4-j30/candidate.sha256',J30);pin(base/'candidate.sha256',P80);pin(BUILD)
    pin(PREP/'P96/skills.json')
    for row in (base/'candidate.sha256').read_text('utf8').splitlines():
        h,k=row.split('  ',1)
        if not (k.endswith('.cs') and k.startswith((RT.as_posix()+'/', 'Assets/Scripts/Characters/')) or
                k=='Assets/Data/Campaign.json' or k.startswith(('Assets/Resources/P4/j52/summoner/','Assets/Resources/P4/familiar/'))):continue
        src=base/'Project'/k; pin(src,h)
        dest=case/k; dest.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(src,dest)
    for package in ['P99','P95']:
        path=PREP/package
        for f in [path/'wire.py',*(path/'Runtime').glob('*.cs*')]:pin(f)
        run_path(str(path/'wire.py'))['apply'](case)
    for f in (TMP.parent/'skills/pixelfx/engine/src/core').glob('*.js'):pin(f)
    pin(TMP.parent/'skills/pixelfx/engine/tools/lib/png.mjs')
    regenerated=case.parent/'regenerated'
    subprocess.run([sys.executable,'-B',HERE/'source/deer.py',regenerated],check=True)
    subprocess.run(['node',HERE/'source/water.mjs',regenerated],check=True)
    for f in regenerated.glob('*.png'):
        if digest(f)!=digest(HERE/'art'/f.name): raise ValueError('rebuild mismatch: '+f.name)
    art=case/RT/'Adventure/SummonArt.cs'; pristine=art.read_bytes()
    art.write_bytes(pristine.replace(b'SpriteRenderer[13]',b'SpriteRenderer[12]'))
    try:apply(case)
    except ValueError: pass
    else:raise ValueError('stale input accepted')
    assert not (case/ART/'p97').exists() and not (case/RT/'Adventure/TideArt.cs').exists()
    art.write_bytes(pristine)
    changes=apply(case)
    try:apply(case)
    except ValueError: pass
    else:raise ValueError('duplicate accepted')
    print('Applied',len(changes),flush=True)
    (case/'inputs.sha256').write_bytes(rows(pins))
    (case/'delta.sha256').write_bytes(rows({p.relative_to(case).as_posix():digest(p) for p in changes}))
    shutil.copyfile(HERE/'Check.cs',case/'Check.cs')
    run_path(str(BUILD))['compile_and_run'](case)
    (case/'checks.txt').write_bytes((case/'run.log').read_bytes().replace(b'\r\n',b'\n'))
    from proof import proof
    names=proof(case)+['checks.txt','delta.sha256','inputs.sha256','samples.json']
    for name in names:
        if record:shutil.copyfile(case/name,HERE/name)
        elif digest(case/name)!=digest(HERE/name):raise ValueError('proof drift '+name)
    allfiles=rows({p.relative_to(HERE).as_posix():digest(p) for p in HERE.rglob('*') if p.is_file() and
                   p.name not in ('progress.md','evidence.sha256') and '__pycache__' not in p.parts})
    if record:(HERE/'evidence.sha256').write_bytes(allfiles)
    elif (HERE/'evidence.sha256').read_bytes()!=allfiles:raise ValueError('evidence drift')
    print('P97 PASS',digest(HERE/'evidence.sha256'))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--record',action='store_true');cli.add_argument('--source',type=Path,default=BASE)
    opts=cli.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve()!=WORK:raise ValueError('unexpected temp')
    case=Path(tempfile.mkdtemp(prefix='ford-',dir=WORK))/'Project'
    print(case,flush=True)
    run(case,opts.source.resolve(),opts.record)
