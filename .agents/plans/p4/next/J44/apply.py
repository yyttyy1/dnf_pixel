"""J30: apply the J44 map delta once. The E2 P17 runtime is included in this patch."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
BASE = TMP/'p4-j26/candidate.sha256'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def read(path):
    return {name: value for value, name in (line.split('  ', 1) for line in path.read_text('utf8').splitlines())}


def expect(ok, what):
    if not ok:
        raise ValueError(what)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def apply(project, reverse=False):
    project=Path(project).absolute()
    expect(project.name=='Project' and project.resolve(strict=True)==project and
           any(project.is_relative_to(TMP/key) for key in ('p4-j44','p4-j30')), 'private J30 or J44 Project required')
    expect(not any((project.parent/key).exists() for key in ('candidate.sha256','built-input.sha256','linked.sha256')), 'frozen project')
    expect(digest(BASE)==PIN, 'J26 manifest drift')
    original=read(BASE)
    delta=read(HERE/'changes.sha256')
    expect(len(delta)==25 and len(set(delta)&set(original))==9, 'wrong change set')
    patch=HERE/'J44.patch'
    expect(digest(patch)=='6056c8cf1fce1768db1dbc91d4850cdc7ae143247e8c564fd31eab3331a0fcea','J44 patch drift')

    def check(rows):
        for key in delta:
            path=project/key
            expect(path.resolve()==path and path.is_relative_to(project/'Assets/Campaign/Runtime'),key)
            if key not in rows:
                expect(not path.exists(), 'existing addition '+key)
                if key.endswith('.cs'):
                    expect(not any((project/'Assets/Campaign/Runtime').rglob(path.name)), 'duplicate P17 or J44 '+key)
            else:
                expect(path.is_file() and path.stat().st_nlink==1 and digest(path)==rows[key], 'changed input '+key)
    check(delta if reverse else original)
    env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(project.parent),TMP=str(project.parent),TEMP=str(project.parent))
    for flags in (['--check'],[]):
        args=['git','-c','core.whitespace=cr-at-eol','apply','--no-index','--whitespace=error',*flags]
        if reverse: args.append('--reverse')
        subprocess.run([*args,patch],cwd=project,env=env,check=True,timeout=30)
    check(original if reverse else delta)
    return delta


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    cli.add_argument('--reverse',action='store_true')
    args=cli.parse_args()
    print('J44', 'reverted' if args.reverse else 'applied', len(apply(args.project,args.reverse)))
