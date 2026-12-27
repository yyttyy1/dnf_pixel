"""Stage an entry-only private copy, restore a sibling, and run managed checks. No editor or player."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse, difflib, json, os, runpy, sys, tempfile
sys.dont_write_bytecode=True
from entry import edits, need, RT, ADV, FEATURES, PRODUCT, once, span

HERE=Path(__file__).resolve().parent
P4=HERE.parents[1]
TMP=HERE.parents[3]/'tmp'
WORK=TMP/'p4-win15ready'
MIRROR=TMP/'p4-game-join15/merge-4c1n2mzv/Mirror'
PIN='b85670119536c8ea129c141d0f5aedacd0d108d324ede887b718880bde8e2834'
sys.path.insert(0,str(P4/'game/HubJoin'))
tools=runpy.run_path(str(P4/'game/HubJoin/verify.py'))
from join import read, write, sha, listing, manifest


def index(root):
    need(root.resolve(strict=True)==root,root)
    paths=[]
    for f in root.rglob('*'):
        need(not f.is_symlink() and not f.is_junction(),f)
        if f.is_file(): paths.append(f)
    with ThreadPoolExecutor(6) as pool:
        return dict(pool.map(lambda f:(f.relative_to(root).as_posix(),sha(read(f))),paths))


def checked(layer,pin):
    need(layer.is_relative_to(TMP) and layer.resolve(strict=True)==layer,layer)
    original=manifest(layer/'candidate.sha256',pin)
    need(original==index(layer/'Project') and sha(listing(original))==pin,'input drift')
    need({Path(k).parts[0] for k in original}=={'ProjectSettings','Assets','Config','Packages','Tools'},'unexpected tree')
    return original


def materialize(dst,base,expected,replacements):
    need(dst.is_relative_to(WORK) and not dst.exists() and dst.resolve()==dst,dst)
    def copy(k):
        data=replacements[k] if k in replacements else read(base/k,expected[k])
        write(dst/k,data)
    with ThreadPoolExecutor(6) as pool: list(pool.map(copy,sorted(expected)))
    need(index(dst)==expected,'copy drift: '+str(dst))
    write(dst.parent/'candidate.sha256',listing(expected))


def stage(layer,pin):
    original=checked(layer,pin)
    src=layer/'Project'
    changes=edits(src)
    need(changes.keys()<=original.keys() and all(sha(v)!=original[k] for k,v in changes.items()),'unexpected delta')
    out=Path(tempfile.mkdtemp(prefix='ready-',dir=WORK))
    print(out,flush=True)
    delta={k:sha(v) for k,v in changes.items()}
    after=original|delta
    before={k:read(src/k,original[k]) for k in changes}
    patch=[]
    for k in sorted(before):
        write(out/'before'/k,before[k])
        patch.extend(difflib.unified_diff(before[k].decode().splitlines(True),changes[k].decode().splitlines(True),'a/'+k,'b/'+k))
    write(out/'changes.patch',''.join(patch).encode())
    write(out/'delta.sha256',listing(delta))
    write(out/'parent.sha256',listing(original))
    materialize(out/'Project',src,after,changes)
    write(out/'source.json',json.dumps({'source':layer.relative_to(TMP).as_posix(),'parent':pin,'candidate':sha(listing(after))},indent=2).encode())
    print('Candidate',len(after),'delta',len(delta),sha(listing(after)),flush=True)
    undo(out,out/'rollback/Project',pin,sha(listing(after)))
    return out


def undo(out,dst,parent,pin):
    need(out.parent==WORK and out.name.startswith('ready-'),out)
    after=checked(out,pin)
    old=manifest(out/'parent.sha256',parent)
    need(old.keys()==after.keys(),'entry must only replace files')
    before={k:read(out/'before'/k,v) for k,v in old.items() if after[k]!=v}
    materialize(dst,out/'Project',old,before)
    need(sha(read(dst.parent/'candidate.sha256'))==parent,'rollback drift')
    print('Restored',dst,len(old),parent,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,help='pinned successor layer holding Project and candidate.sha256')
    parser.add_argument('--pin',help='SHA256 of candidate.sha256; required for a successor or existing stage')
    parser.add_argument('--check',type=Path,help='verify an existing private stage into a new QA folder')
    parser.add_argument('--undo',type=Path,help='restore a sibling from an existing private stage')
    parser.add_argument('--parent',help='original input pin for --undo')
    args=parser.parse_args()
    need(sum(bool(x) for x in [args.source,args.check,args.undo])<=1,'choose one mode')
    need(WORK.resolve()==WORK,WORK)
    WORK.mkdir(exist_ok=True)
    if args.undo:
        need(args.parent and args.pin,'both pins required')
        dst=Path(tempfile.mkdtemp(prefix='undo-',dir=WORK))/'Project'
        return undo(args.undo.absolute(),dst,args.parent,args.pin)
    if args.check:
        out=args.check.absolute()
        need(out.parent==WORK and out.name.startswith('ready-') and args.pin,'invalid --check')
        need(sha(read(out/'candidate.sha256'))==args.pin,'stage pin mismatch')
    else:
        need(not args.source or args.pin,'explicit successor pin required')
        out=stage(args.source.absolute() if args.source else MIRROR,args.pin or PIN)
    meta=json.loads(read(out/'source.json'))
    layer=TMP/meta['source']
    candidate=checked(out,meta['candidate'])
    original=checked(out/'rollback',meta['parent'])
    expected=original|{k:sha(v) for k,v in edits(out/'rollback/Project').items()}
    need(expected==candidate,'staged tree no longer matches entry.py')
    qa=Path(tempfile.mkdtemp(prefix='qa-',dir=out))
    print(qa,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(qa) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    p=out/'Project'
    groups=tools['compile_groups'](qa,p)
    print('Four groups:',{k:v['files'] for k,v in groups.items()},flush=True)
    write(qa/'groups.json',json.dumps(groups,indent=2).encode())
    from verify_solo import verify
    report=verify(tools,qa,p)
    need(index(p)==candidate and checked(layer,meta['parent'])==original,'source drift')
    report.update(meta,groups=groups,files=len(candidate),product=PRODUCT,rollback=meta['parent'],
                  editor=False,player=False,release=False)
    write(qa/'report.json',json.dumps(report,ensure_ascii=False,indent=2).encode())
    print('PASS managed preflight only',qa/'report.json',flush=True)


if __name__=='__main__': main()
