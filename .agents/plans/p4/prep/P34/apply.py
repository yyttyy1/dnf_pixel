"""Apply P34 after P33 to a fresh, isolated J26 candidate copy."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
sys.dont_write_bytecode = True
from cloth import generate

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
WORK = REPO/'.agents/tmp'
RT = Path('Assets/Campaign/Runtime')


def meta(path):
    guid = hashlib.sha256(('dnf-p34/'+path.as_posix()).encode('utf8')).hexdigest()[:32]
    return f'fileFormatVersion: 2\nguid: {guid}\n'.encode('ascii')


def apply(project):
    project = project.resolve()
    if not project.is_relative_to(WORK.resolve()) or project.is_relative_to((WORK/'p4-j26').resolve()):
        raise ValueError('Use a separate project copy under .agents/tmp; original J26 is read only.')
    if not (project/RT/'Features/wardrobe/SkinModStore.cs').is_file():
        raise ValueError('Apply P33 before P34.')
    for name,locks in json.loads((HERE/'j26.json').read_bytes()).items():
        if hashlib.sha256((project/name).read_bytes()).hexdigest() not in locks:
            raise ValueError('Changed atlas index: '+name)
    if sys.flags.optimize: raise ValueError('Run without -O; the bake checks its inputs with assertions.')
    # Bypass the enclosing worktree; both patch passes are scoped to this disposable copy.
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(project.parent))
    command = ['git','apply','--no-index','--whitespace=nowarn']
    patch = (HERE/'runtime.patch').read_bytes().replace(b'\r\n',b'\n')
    subprocess.run(command+['--check','-'],env=env,input=patch,cwd=project,check=True)
    items = list(generate(project))
    for src in sorted((HERE/'Runtime').rglob('*.cs')):
        items.append((project/'Assets/Campaign'/src.relative_to(HERE),src.read_bytes()))
    extras = [(Path(str(dst)+'.meta'),meta(dst.relative_to(project))) for dst,_ in items]
    for dst,_ in items+extras:
        if dst.exists() or not dst.resolve().is_relative_to(project): raise FileExistsError(dst)
    subprocess.run(command+['-'],env=env,input=patch,cwd=project,check=True)
    for dst,data in items+extras:
        with dst.open('xb') as stream: stream.write(data)
    print('P34 cloth bytes:',sum(len(raw) for p,raw in items if p.suffix=='.bytes'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('project',type=Path)
    apply(ap.parse_args().project)
