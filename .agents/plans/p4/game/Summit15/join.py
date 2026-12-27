"""Rebuild in an empty private directory. Rebase and undo always export a NEW tree."""
import argparse, difflib, hashlib, tempfile, zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
AG=HERE.parents[3]
PREP=HERE.parents[1]/'prep'
TMP=AG/'tmp'
WORK=TMP/'p4-game-summit15'
BASE=TMP/'p4-game-v15'
RT='Assets/Campaign/Runtime/'
PARENT='c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3'


def need(cond,why):
    if not cond: raise ValueError(str(why))


def sha(data): return hashlib.sha256(data).hexdigest()


def read(f, expected=None):
    need(f.resolve(strict=True)==f and f.is_file(),f)
    b=f.read_bytes()
    if expected: need(sha(b)==expected,'changed: '+str(f))
    return b


def write(f,data):
    f.parent.mkdir(parents=True,exist_ok=True)
    with f.open('xb') as out: out.write(data)


def listing(d): return ''.join(f'{v}  {k}\n' for k,v in sorted(d.items())).encode()


def manifest(f, pin=None):
    b=read(f,pin)
    d={row[66:]:row[:64] for row in b.decode().splitlines()}
    need(listing(d)==b and all(not Path(k).anchor and '..' not in Path(k).parts and ':' not in k for k in d),f)
    return d


def tree(root):
    return {f.relative_to(root).as_posix():sha(read(f)) for f in root.rglob('*') if f.is_file()}


def verified(root,pin=None):
    need(root.resolve(strict=True)==root and root.is_relative_to(TMP) and root.name=='Project',root)
    d=manifest(root.parent/'candidate.sha256',pin)
    need(tree(root)==d,'project differs from manifest: '+str(root))
    return d


def once(text,old,new):
    need(text.count(old)==1,'missing/ambiguous: '+old[:150])
    return text.replace(old,new)


def stage():
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    return Path(tempfile.mkdtemp(prefix='stage-',dir=WORK))


def bundle(folder,before,changes):
    old={k:read(BASE/'Project'/k,before[k]) for k in changes if k in before}
    diff=[]
    for k,b in sorted(changes.items()):
        diff.extend(difflib.unified_diff(old.get(k,b'').decode().splitlines(True),b.decode().splitlines(True),
                    'a/'+k if k in old else '/dev/null','b/'+k))
    write(folder/'changes.patch',''.join(diff).encode())
    for name,table in [('overlay',changes),('rollback',old)]:
        with zipfile.ZipFile(folder/(name+'.zip'),'x') as z:
            for k,b in sorted(table.items()): z.writestr(zipfile.ZipInfo(k),b,compress_type=zipfile.ZIP_DEFLATED)
    write(folder/'before.sha256',listing({k:before[k] for k in old}))
    write(folder/'delta.sha256',listing({k:sha(b) for k,b in changes.items()}))


def apply(folder,root,undo=False,prep=False):
    need(folder.resolve()==folder and folder.is_relative_to(WORK) and not (folder/'Project').exists() and
         not (folder/'candidate.sha256').exists(), 'new private output required')
    baseline=manifest(HERE.parent/'V15/candidate.sha256',PARENT)
    source=verified(root,PARENT if root==BASE/'Project' else None)
    if prep:
        from adapt import layers
        need(source==baseline and not undo,'preparation requires the pinned V15 copy')
        data=layers(baseline)
        bundle(folder,baseline,data)
        out=source|{k:sha(v) for k,v in data.items()}
    else:
        before=manifest(HERE/'before.sha256')
        after=manifest(HERE/'delta.sha256')
        need(before=={k:baseline[k] for k in after if k in baseline} and
             manifest(HERE/'candidate.sha256')==baseline|after,'bundle differs from V15')
        prior,post=(after,before) if undo else (before,after)
        for k in after: need(source.get(k)==prior.get(k),'refusing to overwrite '+k)
        with zipfile.ZipFile(HERE/('rollback.zip' if undo else 'overlay.zip')) as z:
            need(sorted(z.namelist())==sorted(post),'bundle entries')
            data={k:z.read(k) for k in post}
        need({k:sha(b) for k,b in data.items()}==post,'bundle hash')
        out={k:v for k,v in source.items() if k not in prior}|post
    for k in sorted(out): write(folder/'Project'/k,data[k] if k in data else read(root/k,source[k]))
    need(tree(folder/'Project')==out,'output drift')
    write(folder/'candidate.sha256',listing(out))
    print('Project:',folder/'Project',len(source),'->',len(out),sha(listing(out)),flush=True)
    return folder/'Project'


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,default=BASE/'Project',help='read-only .agents/tmp/.../Project with sibling candidate.sha256')
    cli.add_argument('--undo',action='store_true')
    cli.add_argument('--from-prep',action='store_true')
    opts=cli.parse_args()
    apply(stage(),opts.source.absolute(),opts.undo,opts.from_prep)
