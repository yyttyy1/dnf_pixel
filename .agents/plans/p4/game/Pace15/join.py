"""Copy the pinned V15 candidate; apply only the journal delta in the new workspace."""
from pathlib import Path
from hashlib import sha256
import argparse, difflib, tempfile

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
SRC = TMP/'p4-game-v15'
WORK = TMP/'p4-game-pace15'
ADV = 'Assets/Campaign/Runtime/Adventure/'
V15 = 'c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3'
PACE = '2fdbf3e1f7d97f6a1a9975d4cf5c0e6bb2dc1d85712e8ddce45166a4c4ac996d'


def need(test, reason):
    if not test: raise ValueError(str(reason))


def sha(data): return sha256(data).hexdigest()


def read(path, pin=None):
    need(path.resolve(strict=True) == path, path)
    data = path.read_bytes()
    if pin: need(sha(data) == pin, 'Unexpected input: '+str(path))
    return data


def write(path, data):
    need(path.is_relative_to(WORK) and path.resolve() == path, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f: f.write(data)


def files(p):
    return {f.relative_to(p).as_posix(): sha(read(f)) for f in p.rglob('*') if f.is_file()}


def listing(data):
    return ''.join(f'{v}  {k}\n' for k,v in sorted(data.items())).encode()


def parent():
    lines = read(SRC/'candidate.sha256', V15).decode().splitlines()
    before = {s[66:]:s[:64] for s in lines}
    need(sha(listing(before)) == V15 and files(SRC/'Project') == before, 'V15 tree drift')
    print('V15 input verified:',len(before),V15,flush=True)
    return before


def changes(project, reverse=False):
    """Read-only overlay plan, including for sibling integrations. Reject drift and duplicates."""
    before = {s[66:]:s[:64] for s in read(HERE.parent/'V15/candidate.sha256',V15).decode().splitlines()}
    after = {s[66:]:s[:64] for s in read(HERE/'candidate.sha256',PACE).decode().splitlines()}
    keys = {ADV+'JournalHud.cs', ADV+'JournalTasks.cs'}
    need(before.keys()==after.keys() and {k for k in after if after[k]!=before[k]}==keys,'non-journal change')
    result={}
    for k in sorted(keys):
        read(project/k,after[k] if reverse else before[k])
        result[k] = read(SRC/'Project'/k,before[k]) if reverse else read(HERE/'Runtime'/Path(k).name,after[k])
    return result


def build(before, delta, path, source=SRC/'Project'):
    need(path.is_relative_to(WORK) and path.resolve() == path and not path.exists(),path)
    need(delta.keys() <= before.keys(), 'unexpected file')
    for key,h in before.items():
        data = delta[key] if key in delta else read(source/key,h)
        write(path/key,data)
    after = before | {k:sha(v) for k,v in delta.items()}
    need(files(path) == after, 'copy mismatch')
    write(path.parent/'candidate.sha256',listing(after))
    return after


def stage(source_only=False):
    before=parent()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, WORK)
    out = Path(tempfile.mkdtemp(prefix='build-',dir=WORK))
    print(out,flush=True)
    delta = {} if source_only else changes(SRC/'Project')
    after=build(before,delta,out/'Project')
    if not source_only:
        patch=[]
        for k, raw in sorted(delta.items()):
            original=read(SRC/'Project'/k,before[k])
            need(raw!=original,k)
            patch.extend(difflib.unified_diff(original.decode().splitlines(True),raw.decode().splitlines(True),'a/'+k,'b/'+k))
        need(sha(listing(after)) == PACE, 'Pace15 drift')
        write(out/'changes.patch',''.join(patch).encode())
        write(out/'delta.sha256',listing({k:after[k] for k in delta}))
        print('Pace15 candidate:',len(after),sha(listing(after)),flush=True)
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parent-only',action='store_true')
    stage(ap.parse_args().parent_only)
