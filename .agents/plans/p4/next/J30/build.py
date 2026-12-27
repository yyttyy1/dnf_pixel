"""Rebuild a fresh J30 development candidate in its private scratch area."""
import runpy, sys, tempfile, difflib, zipfile
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
NEXT=HERE.parent
def upstream(name): return runpy.run_path(str(NEXT/name))
j44=upstream('J44/build.py')
from merge import require, sha, text, put, edit, fingerprint, manifest, digest, index, RT, run, patch
import merge
WORK=HERE.parents[3]/'tmp/p4-j30'
SOURCE=j44['SOURCE']
PIN=j44['PIN']
LINK='a520e51b63a48ff3d1c516a170a44fe5aa896be4ab3a8d58e80fb937d3d56e28'
merge.WORK, merge.SRC=WORK,SOURCE

def check(root,path,n):
    rows=index(path.read_bytes())
    require(len(rows)==n and all(sha(root/k)==h for k,h in rows.items()),path)

def stage(case):
    target=case/'Project'
    require(case.is_relative_to(WORK) and case.resolve()==case and not target.exists(),target)
    data=(SOURCE.parent/'candidate.sha256').read_bytes()
    require(digest(data)==PIN and len(index(data))==2165,'wrong J26')
    require(data==fingerprint(SOURCE,target)==fingerprint(target),'drift in J26')
    (case/'source.sha256').write_bytes(data)
    parts=j44['fixed'](case)
    upstream('J28/apply.py')['install'](target,parts)
    check(target,NEXT/'J28/evidence/changes.sha256',9)
    require(sha(NEXT/'J27/J27.patch')=='98435d3bf4eae8c1600d4b6d0fe16bf173b01ade07cffcee9ec22209c60fb03e','J27')
    patch(target,NEXT/'J27/J27.patch')
    check(target,NEXT/'J27/changes.sha256',23)
    for name in ('J29','G10'):
        upstream(name+'/apply.py')['apply'](parts)
        check(parts,NEXT/name/'evidence/runtime.sha256',6)
    for n in (15,16,19):
        for src in sorted((parts/f'P{n}/Runtime').glob('*.cs')): j44['add'](target,src)
    upstream('J44/apply.py')['apply'](target)
    data=fingerprint(target)
    require(digest(data)==LINK,'J44 layout drift')
    (case/'linked.sha256').write_bytes(data)
    print('J26 → E2 → J28 → J27 → J29 → G10 → J44',len(index(data)),LINK,flush=True)

def export_delta():
    linked=WORK.parent/'p4-j44/run-y7ys402i/Project'
    require(digest(fingerprint(linked))==LINK,'J44 reference drift')
    before=index((WORK/'linked.sha256').read_bytes())
    after=index(fingerprint(WORK/'Project'))
    require(before.keys()<=after.keys() and not (WORK/'candidate.sha256').exists(),'lost file or frozen')
    chunks=[]
    for k,h in sorted(after.items()):
        if before.get(k)==h: continue
        a=linked/k; b=WORK/'Project'/k
        require(k.startswith(RT.as_posix()+'/') and (k.endswith('.cs') or k.endswith('.cs.meta')),k)
        lines=lambda p:p.read_bytes().decode().splitlines(True)
        chunks.extend(difflib.unified_diff(lines(a) if a.exists() else [],lines(b),fromfile='a/'+k if a.exists() else '/dev/null',tofile='b/'+k))
    put(HERE/'J30.patch',''.join(chunks))

def seal(case):
    project=case/'Project'
    require(not (case/'candidate.sha256').exists(),'frozen')
    data=fingerprint(project)
    old=index((case/'source.sha256').read_bytes()); final=index(data)
    require(old.keys()<=final.keys() and digest(fingerprint(SOURCE))==PIN,'base drift')
    sys.path.insert(0,str(NEXT/'J26'))
    upstream('J26/freeze.py')['verify'](project,True)
    with (case/'tables.log').open('wb') as log:
        for flags in (['--verify'],['--tables','--verify']):
            run(project,'node','Tools/export-campaign.mjs',*flags,stdout=log)
        run(project,'node','Tools/export-config.mjs','--check',stdout=log)
    merge.compile_campaign(project)
    from probe import probe
    probe(case)
    require(data==fingerprint(project),'project changed during checks')
    with zipfile.ZipFile(case/'rollback.zip','w',zipfile.ZIP_STORED) as archive:
        for k in old: archive.write(SOURCE/k,k)
    restored=Path(tempfile.mkdtemp(prefix='restore-',dir=case))/'Project'
    with zipfile.ZipFile(case/'rollback.zip') as archive: archive.extractall(restored)
    require(digest(fingerprint(restored))==PIN,'rollback mismatch')
    print('restored',len(old),PIN,flush=True)
    (case/'changes.sha256').write_bytes(manifest({k:h for k,h in final.items() if old.get(k)!=h}))
    (case/'candidate.sha256').write_bytes(data)
    print('J30',len(final),digest(data),flush=True)

def rebuild():
    case=Path(tempfile.mkdtemp(prefix='rebuild-',dir=WORK))
    print(case,flush=True)
    stage(case)
    patch(case/'Project',HERE/'J30.patch')
    require(fingerprint(case/'Project')==fingerprint(WORK/'Project'),'patch mismatch')
    seal(case)

if __name__=='__main__':
    WORK.mkdir(exist_ok=True)
    require(WORK==WORK.resolve(),'redirected scratch')
    if sys.argv[1:]==['--export']: export_delta()
    elif sys.argv[1:]==['--seal']: seal(WORK)
    elif not sys.argv[1:]: rebuild()
    else: raise SystemExit('unexpected option')
