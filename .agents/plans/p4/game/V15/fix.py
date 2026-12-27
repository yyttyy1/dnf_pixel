"""Derive Fix from the frozen V15 baseline, keeping both project trees available."""
from join import HERE, WORK, V14, V15, RT, manifest, need, read, sha, listing, once, files, write, export
from pathlib import Path
import argparse, tempfile, difflib

FIX=HERE/'Fix'
PIN='b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253'
ENTRY=RT+'MirrorPairEntry.cs'


def fix(src):
    text=once(src,'bool leaveSent, soloPaid;', 'bool leaveSent, soloPaid, pairResults;')
    text=once(text,'pairRun=null; soloPaid=leaveSent=false;', 'pairRun=null; pairResults=soloPaid=leaveSent=false;')
    hook='                if (view.Frame.HasValue && pairPanel!=null) pairPanel.Observe(view);'
    return once(text,hook,hook+'''
                // The last attack can also be the key for opening review. Consume the
                // battle frame once, including when the remaining host finishes alone.
                bool results=view.Quay.Phase==QuayPhase.Settlement || view.Quay.Phase==QuayPhase.Results;
                if (results && !pairResults) Fence();
                pairResults=results;''')


def build(source,out):
    need(source.resolve(strict=True)==source and source.name=='Project' and source.is_relative_to(WORK),source)
    need(out.resolve()==out and out.is_relative_to(WORK) and not out.is_relative_to(source),out)
    need(not (out/'Project').exists() and not (out/'candidate.sha256').exists(),'fresh output required')
    prior=manifest(source.parent/'candidate.sha256',V15)
    v14=manifest(HERE.parent/'V14/candidate.sha256',V14)
    original=read(source/ENTRY,prior[ENTRY]).decode()
    patched=fix(original)
    after=prior|{ENTRY:sha(patched.encode())}
    delta={k:v for k,v in after.items() if v14.get(k)!=v}
    need(sha(listing(after))==PIN and manifest(FIX/'candidate.sha256',PIN)==after,'unexpected fix')
    print(out,len(after),sha(listing(after)),flush=True)
    for k,v in prior.items():
        raw=read(source/k,v)
        write(out/'Project'/k,patched.encode() if k==ENTRY else raw)
    need(files(out/'Project')==after,'copy drift')
    write(out/'candidate.sha256',listing(after))
    write(out/'delta.sha256',listing(delta))
    write(out/'fix.patch',''.join(difflib.unified_diff(original.splitlines(True),patched.splitlines(True),
                                                        'a/'+ENTRY,'b/'+ENTRY)).encode())
    export(out/'Project')
    for name in ('fix.patch','changes.patch','delta.sha256'):
        need(read(out/name)==read(FIX/name),name)
    return out/'Project'


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--project',type=Path,default=WORK/'Project')
    build(cli.parse_args().project.absolute(),Path(tempfile.mkdtemp(dir=WORK,prefix='fix-')))
