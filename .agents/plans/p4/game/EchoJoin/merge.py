"""Make two independent, reversible one-file overlays; never change the supplied projects."""
import argparse
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
TWIN = P4/'solo/TwinSummon'
sys.path[:0] = [str(P4/'solo/Win15Ready'), str(TWIN)]
import ready
from ready import TMP, need, sha, read, write, manifest, listing, index

WORK = TMP/'p4-game-echojoin'
ready.WORK = WORK
read(TWIN/'admission.py','b63943bf235baba15ddde318bb70733530288f2ec043e089924c0d9d6ba1d5c1')
import admission

KEY = admission.KEY
FIX = 'd56f71a0e21f050b2f08d1629ef17e9055de439011835113f23edf4e4e230a19'
PARENTS = {
    'Walk': (TMP/'p4-game-walkjoin/merge-6uaqzqcb/Walk/Project', P4/'game/WalkJoin',
             '7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7',
             'd0f3c5619f6aa0e39d10aa84796bf20956319de7adc4d67c8d5f3041d95dd501'),
    'Solo': (TMP/'p4-win15walk/ready-ddr9mvch/Project', P4/'solo/Win15Walk',
             'e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f',
             '986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4')}


def scratch(prefix):
    need(WORK.resolve()==WORK, WORK)
    WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=prefix+'-', dir=WORK))
    print(run, flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1',
                      **{k:str(run) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    return run


def expected(name):
    src, archive, old, new = PARENTS[name]
    before = manifest(archive/'candidate.sha256',old)
    need(len(before)==2065 and before[KEY]==admission.SOURCE and sha(listing(before))==old, name)
    after = before | {KEY:FIX}
    need(sha(listing(after))==new,name+' overlay drift')
    if (HERE/name/'candidate.sha256').exists():
        need(manifest(HERE/name/'candidate.sha256',new)==after, name+' archive')
    return before,after


def entry_difference(trees):
    walk,solo = trees['Walk'], trees['Solo']
    entry = manifest(P4/'solo/Win15Walk/delta.sha256',
                     '7536171a6be48207fcfcab3d775891b036d9559aa5a03e708bc437b3090bc743')
    need(len(entry)==25 and KEY not in entry and walk.keys()==solo.keys() and
         {k:v for k,v in solo.items() if walk[k]!=v}==entry, 'standalone entry drift')


def overlay(raw):
    data = admission.adapt(raw)
    need(admission.patch(raw)==read(TWIN/'admission.patch','86024db9dcbe4a34cde3515988137e119a0aa4593806bc557d2061af90e22f76'),
         'different patch')
    need(sha(data)==FIX and manifest(TWIN/'delta.sha256')=={KEY:FIX},'different output')
    return data


def restore(layer,dest,name):
    before,after = expected(name)
    checked(layer,after)
    fixed = read(layer/'Project'/KEY,FIX)
    need(fixed.count(admission.LINE)==1,'ambiguous rollback')
    original = fixed.replace(admission.LINE,b'')
    need(overlay(original)==fixed,'not a reversible overlay')
    ready.materialize(dest/'Project',layer/'Project',before,{KEY:original})
    checked(dest,before)
    print(name,'rollback PASS',sha(listing(before)),flush=True)


def checked(layer,table):
    need(layer.is_relative_to(WORK) and layer.resolve(strict=True)==layer,layer)
    need(manifest(layer/'candidate.sha256',sha(listing(table)))==index(layer/'Project')==table,layer)


def merge(run):
    trees = {}
    for name,(src,_,_,pin) in PARENTS.items():
        before,after = expected(name)
        need(index(src)==before,'source drift '+name)
        changed = overlay(read(src/KEY,before[KEY]))
        layer = run/name
        ready.materialize(layer/'Project',src,after,{KEY:changed})
        write(layer/'delta.sha256',listing({KEY:FIX}))
        write(layer/'before.sha256',listing({KEY:before[KEY]}))
        print(name,len(after),pin,flush=True)
        trees[name] = after
    entry_difference(trees)
    for name in PARENTS:
        restore(run/name,run/name/'rollback',name)


def verify(run):
    trees = {}
    for name,(src,_,_,_) in PARENTS.items():
        before,after = expected(name)
        layer = run/name
        need(index(src)==before and overlay(read(src/KEY))==read(layer/'Project'/KEY,FIX), name)
        checked(layer,after)
        checked(layer/'rollback',before)
        need(manifest(layer/'delta.sha256')=={KEY:FIX} and manifest(layer/'before.sha256')=={KEY:before[KEY]},name)
        trees[name] = after
    entry_difference(trees)
    print('PASS two originals, two candidates, two rollbacks; 25 entry differences',flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check',type=Path,metavar='MERGE_DIR')
    mode.add_argument('--undo',type=Path,metavar='MERGE_DIR')
    args = parser.parse_args()
    if args.check or args.undo:
        run = (args.check or args.undo).absolute()
        need(run.parent==WORK and run.name.startswith('merge-') and run.resolve(strict=True)==run,run)
        if args.undo:
            out = scratch('undo')
            for name in PARENTS:
                restore(run/name,out/name,name)
            return
        verify(run)
        qa = scratch('check')
    else:
        run = scratch('merge')
        merge(run)
        qa = run/'qa'
    from smoke import test
    test(run,qa)
    verify(run)
    print('PASS',run,qa,flush=True)


if __name__=='__main__':
    main()
