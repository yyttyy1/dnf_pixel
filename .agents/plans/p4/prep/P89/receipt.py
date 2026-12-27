"""Prove the J29 first-win gap on both pinned inputs, then apply and reverse the same hunk."""
from check import HERE, WORK, TMP, J30, DATA, Path, build, command, listing, need, sha, tempfile, shutil, subprocess, os
from wire import SETTLE
import argparse

JOINED = 'ddf3432df8ca203170e1130e0f4172016fffe9a5107c16f3b379397d27805101'


def patch(project,reverse=False):
    need(project.resolve()==project and project.is_relative_to(WORK),project)
    args=['git','apply','--no-index']+(['--reverse'] if reverse else [])
    for flag in (['--check'],[]):
        subprocess.run([*args,*flag,str(HERE/'Receipt.patch')],cwd=project,check=True,
                       env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(WORK)))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--record',action='store_true')
    args=cli.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    folder=Path(tempfile.mkdtemp(prefix='receipt-',dir=WORK))
    print(folder,flush=True)
    log=[]
    for label,src,pin in [('J30',TMP/'p4-j30',J30),('P74',TMP/'p4-prep-p74/joined',JOINED)]:
        manifest=src/'candidate.sha256'
        need(sha(manifest)==pin,manifest)
        before=folder/(label+'-before')/'Project'
        after=folder/(label+'-after')/'Project'
        for key,h in listing(manifest).items():
            if key!=DATA and not (key.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/')) and key.endswith('.cs')):
                continue
            source=src/'Project'/key
            need(source.resolve()==source and sha(source)==h,key)
            (before/key).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(source,before/key)
        shutil.copytree(before,after)
        patch(after)
        log.append(f'{label} {pin} {sha(before/SETTLE)} -> {sha(after/SETTLE)}')
        for p in (before,after):
            build(p,0,'Receipt.cs')
            msg=command(p,'Replay.dll').strip()
            need(msg.startswith('PASS'),msg)
            log.append(msg)
            print(msg,flush=True)
        patch(after,reverse=True)
        need(sha(after/SETTLE)==sha(before/SETTLE),'reverse patch drift')
        log.append('PASS byte-identical reversal')
    content=('\n'.join(log)+'\n').encode()
    (folder/'receipt.txt').write_bytes(content)
    if args.record: (HERE/'receipt.txt').write_bytes(content)
    else: need((HERE/'receipt.txt').read_bytes()==content,'receipt evidence changed')


if __name__=='__main__': main()
