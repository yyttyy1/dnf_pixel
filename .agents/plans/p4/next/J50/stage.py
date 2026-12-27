"""Reconstruct the common input without borrowing J23's project or scratch space."""
from pathlib import Path
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
TEMP = HERE.parents[3]/'tmp'
WORK = TEMP/'p4-j50'
BASE = TEMP/'p4-j16/Project'
RT = Path('Assets/Campaign/Runtime')


def module(path):
    spec = importlib.util.spec_from_file_location(path.parent.name + path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


j16 = module(NEXT/'J16/merge.py')
require, files, store, read, digest = j16.require, j16.files, j16.store, j16.read, j16.digest


def run(folder,*args):
    subprocess.run(args, check=True, cwd=folder, env=dict(os.environ, TMP=str(WORK), TEMP=str(WORK),
        PYTHONUTF8='1', GIT_CEILING_DIRECTORIES=str(TEMP)))


def patch(folder,path):
    for flags in (['--check'], [], ['--reverse','--check']):
        run(folder,'git','apply','--no-index','--whitespace=error',*flags,path)


def prepare():
    WORK.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='base-',dir=WORK))
    project = root/'p4-j23/Project'
    require(project.resolve()==project,project)
    manifest = BASE.parent/'built-input.sha256'
    require(digest(manifest)=='f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60',manifest)
    expected = read(manifest)
    require(len(expected)==1924 and files(BASE)==expected,BASE)
    for d in j16.INPUT:
        shutil.copytree(BASE/d,project/d)
    require(files(project)==expected,project)
    for name in ('G50','J20','J21','G08'):
        path = NEXT/name/'apply.py'
        if name in ('J20','G08'):
            # Relocate the complete scratch namespace; preserve the installer's directory checks.
            app = module(path)
            app.TEMP = root
            app.apply(project)
        else:
            run(project,sys.executable,'-B',path,project)
        delta = read(NEXT/name/('Checks/assembled.sha256' if name=='J21' else 'changes.sha256'))
        if name=='J21':
            for key in delta.keys() & read(NEXT/'J20/changes.sha256').keys():
                delta[key] = digest(project/key)
        expected.update(delta)
        require(files(project)==expected,name)
    for name in ('J38','J57'):
        if name=='J57': patch(project,NEXT/'J57/J57.patch')
        for file in files(NEXT/name,('Assets',)):
            require(not (project/file).exists(),file)
            (project/file).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(NEXT/name/file,project/file)
        additions = read(NEXT/name/('outputs.sha256' if name=='J38' else 'changes.sha256'))
        expected.update({k:v for k,v in additions.items() if k.startswith('Assets/')})
        require(files(project)==expected,name)
    store(project.parent/'staged.sha256',expected)
    print(project,flush=True)
    return project


def wire(staged,project):
    require(project.resolve()==project and project.is_relative_to(WORK),project)
    require(files(staged)==read(staged.parent/'staged.sha256'),staged)
    shutil.copytree(staged,project)
    j23 = module(NEXT/'J23/merge.py')
    j23.PROJECT, j23.RT, j23.WORK = project, project/RT, project.parent
    j23.run = lambda *args: run(project,*args)
    shutil.copyfile(staged.parent/'staged.sha256', project.parent/'staged.sha256')
    j23.wire()
    upstream = files(project)
    require(upstream=={**read(BASE.parent/'built-input.sha256'),**read(NEXT/'J23/changes.sha256')},'J23 drift')
    store(project.parent/'input.sha256',upstream)


if __name__=='__main__': prepare()
