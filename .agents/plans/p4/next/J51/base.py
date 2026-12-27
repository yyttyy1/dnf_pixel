"""Pinned inputs and disposable staging only. No writes outside J51/J26."""
from pathlib import Path
import shutil, sys, tempfile, json
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
PREP = NEXT.parent/'prep'
TEMP = HERE.parents[3]/'tmp'
WORK = TEMP/'p4-j51'
BASE = TEMP/'p4-j50/run-6xsufltr'
RT = Path('Assets/Campaign/Runtime')
ART = Path('Assets/Resources/P4')
PIN = {'release':'4316587684c422682258060d4139e45200dd997776368cafa94378909d075610',
       'development':'e3e3d1a78821e2b269ef831a669a713fed700968574f10dce5e8874bb3979edf'}
sys.path.insert(0,str(NEXT/'J50'))
import stage
stage.WORK = WORK
module, files, read, store, require, digest = stage.module, stage.files, stage.read, stage.store, stage.require, stage.digest
j56 = module(NEXT/'J56/apply.py')
j56.WORK = WORK
load = j56.read

def manifest(mode):
    path = BASE/mode/'j50-output.sha256'
    require(digest(path)==PIN[mode],path)
    return read(path)

def fresh():
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK,WORK)
    root = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(root,flush=True)
    for mode in PIN:
        before = manifest(mode)
        source, target = BASE/mode/'Project', root/mode/'Project'
        require(files(source)==before,source)
        for name in stage.j16.INPUT:
            shutil.copytree(source/name,target/name)
        require(files(target)==before,target)
        store(target.parent/'j51-input.sha256',before)
    return root

if __name__=='__main__': fresh()
