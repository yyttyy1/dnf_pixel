"""Read-only J50 input verification and private J52 workspaces."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
PREP = NEXT.parent/'prep'
TEMP = HERE.parents[3]/'tmp'
WORK = TEMP/'p4-j52'
SOURCE = TEMP/'p4-j50/run-6xsufltr'
RT = Path('Assets/Campaign/Runtime')
ART = Path('Assets/Resources/P4')
LIVE = ART/'j50/summoner'
LAB = ART/'j56/lab/summoner'
J23 = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
PINS = {'release':'4316587684c422682258060d4139e45200dd997776368cafa94378909d075610',
        'development':'e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf'}


def module(file):
    spec = importlib.util.spec_from_file_location(file.parent.name+file.stem, file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


j16 = module(NEXT/'J16/merge.py')
require, files, digest, store, read = j16.require, j16.files, j16.digest, j16.store, j16.read


def run(project, *args):
    subprocess.run(args, cwd=project, check=True, env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(project.parent),
                   TMP=str(project.parent), TEMP=str(project.parent), PYTHONUTF8='1'))


def scratch():
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK,WORK)
    result=Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(result,flush=True)
    return result


def reference(mode):
    pin = SOURCE/mode/'j50-output.sha256'
    base = SOURCE/mode/'j50-input.sha256'
    require(digest(pin)==PINS[mode] and digest(base)==J23,mode)
    expected=read(pin)
    require(expected=={**read(base),**read(NEXT/f'J50/{mode}.sha256')},'Unexpected J50 inputs')
    return expected


def copy(root, mode):
    src=SOURCE/mode/'Project'
    dst=root/mode/'Project'
    require(dst.resolve()==dst and dst.is_relative_to(WORK) and not dst.exists(),dst)
    expected=reference(mode)
    require(files(src)==expected,src)
    for name in j16.INPUT:
        shutil.copytree(src/name,dst/name)
    require(files(dst)==expected,dst)
    print('Pinned',mode,len(expected),PINS[mode], flush=True)
    return dst


if __name__=='__main__':
    root=scratch()
    for mode in PINS: copy(root,mode)
