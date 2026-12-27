"""P38: build an isolated J26 + P23/32 + P24..28 development project."""
from hashlib import sha256
from pathlib import Path
import argparse
import runpy
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
NEXT = PREP.parent/'next'
WORK = AGENTS/'tmp/p4-prep-p38'
SRC = AGENTS/'tmp/p4-j26/Project'
RT = Path('Assets/Campaign/Runtime')
P23, P28, P32 = (PREP/n for n in ('P23','P28','P32'))
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
P38 = '7353162be0bca4d0687f44eb50216f0d8c9ce6d8c5bf55fe519769e54392b83b'
SOURCES = {
    SRC.parent/'candidate.sha256': PIN,
    P23/'evidence.sha256': '90e876de7e5d6a4c6e8d0837faf061dc9c76e30b07bd162abd3630e0df9d6c9c',
    P32/'outputs.sha256': '3db8add0553cffd34b05c3c7f4b859e441d91ad87edf33cbb1a4b4fe5399c750',
    P28/'evidence/j43/inputs.sha256': '5ca2ad9d9d4afdad8a90c97e6f43e32bd5f891f393658896608f9273d291ad4c',
    P28/'evidence/j43/changes.sha256': 'f52f5ceea180d9b8615a99348d1e1b2dc18c9b60caf36b97ac0c25e66a3274d5',
}


def need(ok, what):
    if not ok:
        raise ValueError(str(what))


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def listing(path):
    return {k: v for v,k in (s.split('  ',1) for s in path.read_text('utf8').splitlines())}


def encode(items):
    return ''.join(f'{items[k]}  {k}\n' for k in sorted(items)).encode()


def files(project):
    result = {}
    for f in project.rglob('*'):
        need(f.resolve()==f, f)
        if f.is_file():
            need(f.stat().st_nlink==1, f)
            result[f.relative_to(project).as_posix()] = sha(f)
    return result


def verify_inputs():
    if (HERE/'inputs.sha256').exists():
        for name, digest in listing(HERE/'inputs.sha256').items():
            need(sha(AGENTS/name)==digest,name)
    for path, digest in SOURCES.items():
        need(sha(path)==digest, path)
    for path in (P23/'evidence.sha256', P32/'outputs.sha256', P28/'evidence/j43/inputs.sha256'):
        for name, digest in listing(path).items():
            if name.startswith('tmp/'):  # earlier J43 baseline is already in J26
                continue
            source = (AGENTS if name.startswith('plans/') else path.parent)/name
            need(sha(source)==digest, source)


def forms(project):
    # P32 uses WORK as the allowed disposable destination. Scope the adapter to
    # this private copy; do not touch P32's build, rehearsal or four atlas sources.
    need(project.resolve(strict=True)==project and project.name=='Project' and project.is_relative_to(WORK)
         and not (project.parent/'candidate.sha256').exists(),project)
    sys.path.insert(0,str(P32))
    import install_forms
    install_forms.WORK = project.parent
    install_forms.apply(project)


def hunts(project):
    pkg = runpy.run_path(str(P28/'run.py'))
    def stage(src, key):
        dest = project/key
        dest.parent.mkdir(exist_ok=True,parents=True)
        with dest.open('xb') as dst:
            dst.write(src.read_bytes())
    for pack in (*pkg['ELITES'],'P28'):
        for f in sorted((PREP/pack/'Runtime').glob('*.cs')):
            stage(f,RT/'SideHunts'/('' if pack=='P28' else pack)/f.name)
    pkg['integrate'](project,stage,{})
    upstream = listing(P28/'evidence/j43/changes.sha256')
    for k, h in upstream.items():
        if '/SideHunts' in k:
            need(sha(project/k)==h,k)
    for file in ['SideHunts.patch','changes.sha256']:
        (project/file).rename(project.parent/('p28-'+file))


def apply(project):
    project = Path(project).absolute()
    need(project.resolve(strict=True)==project and project.name=='Project' and
         project.is_relative_to(WORK) and not (project.parent/'candidate.sha256').exists(), project)
    verify_inputs()
    base = listing(SRC.parent/'candidate.sha256')
    need(files(project)==base,'Expected a fresh J26 development copy')
    p23 = runpy.run_path(str(P23/'check.py'))
    p23['configure'](project)
    p23['apply_patch'](project,P23/'SoloCore.patch')
    # Avoid P32/J51 Python module names leaking into downstream installers.
    subprocess.run([sys.executable,'-B','-X','utf8',__file__,'--forms',project],check=True)
    hunts(project)
    sword = project/RT/'Combat/SwordForms.cs'
    text = sword.read_text('utf8')
    old = 'if (!e.IsAlive || e.Definition.kind == "boss" ||'
    need(text.count(old)==1,sword)
    sword.write_bytes(text.replace(old,'if (OnHuntRail(e)) return;\n            '+old).encode())
    for f in (HERE/'Runtime').glob('*.cs*'):
        shutil.copyfile(f,project/RT/'SideHunts'/f.name)
    return base


def build(home):
    need(home.resolve()==home and home.is_relative_to(WORK),home)
    verify_inputs()
    project = home/'Project'
    shutil.copytree(SRC,project)
    base = apply(project)
    result = files(project)
    need(base.keys()<=result.keys(),'missing original files')
    diff = {k:h for k,h in result.items() if h!=base.get(k)}
    need(sha256(encode(result)).hexdigest()==P38, 'Unexpected P38 digest')
    if (HERE/'delta.sha256').exists():
        need(diff==listing(HERE/'delta.sha256'),'Unexpected delta')
    (home/'delta.sha256').write_bytes(encode(diff))
    (home/'candidate.sha256').write_bytes(encode(result))
    print('P38',home,len(result),len(diff),sha(home/'candidate.sha256'),flush=True)
    return project


def check_build(project):
    sys.path.insert(0,str(NEXT/'J26'))
    import freeze
    freeze.verify(project,True)
    sys.path.insert(0,str(NEXT/'J56'))
    freeze.module(NEXT/'J56/check.py').compile_campaign(project,True)
    need(files(project)==listing(project.parent/'candidate.sha256'),'modified by compile')


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--forms',type=Path,help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.forms:
        need(args.forms.resolve()==args.forms and args.forms.is_relative_to(WORK) and
             not (args.forms.parent/'candidate.sha256').exists(),args.forms)
        forms(args.forms)
    else:
        WORK.mkdir(exist_ok=True)
        check_build(build(Path(tempfile.mkdtemp(prefix='build-',dir=WORK))))
