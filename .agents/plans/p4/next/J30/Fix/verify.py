"""Read-only J30/Fix manifest, verification artifacts and rollback checks."""
from common import *
import zipfile


def verify(case,unsealed=False):
    old,units,pins=inputs()
    need(listing(case/'inputs.sha256')==pins and listing(case/'source.sha256')==old,'base')
    delta={k:h for _,_,k,h in STEPS}
    plan=case/('planned.sha256' if unsealed else 'candidate.sha256')
    need(listing(case/'changes.sha256')==delta and tree(case/'Project')==listing(plan)=={**old,**delta} and sha(plan)==FINAL,'candidate')
    need(sha(case/'Fix.patch')==PATCH and (case/'Fix.patch').read_bytes()==b''.join((P4/k).read_bytes() for k,*_ in STEPS),'patch')
    with zipfile.ZipFile(case/'rollback.zip') as z:
        need(len(z.namelist())==len(old) and all(rawsha(z.read(k))==h for k,h in old.items()),'rollback')
    units['Project/'+STEPS[0][2]]=STEPS[0][3]
    need(sha(case/'compiled.sha256')==COMPILED and listing(case/'compiled.sha256')==units,'units')
    check(case,units)
    need(sha(case/'Probe.runtimeconfig.json')==PINS[BASE/'Probe.runtimeconfig.json'],'runtimeconfig')
    trace(case)
    result=read(case/'boundary/result.txt')
    need(result.count('paired-ready')==4 and result.count('ACK then corrupt')==2 and 'PASS J30-fix 201 checks' in result,'boundary')
    need('34 receipt assertions' in read(case/'receipt.txt'),'receipt')
    clock=listing(case/'clock.sha256')
    check(case/'clock',clock)
    need(len(clock)==7 and all(read(case/'clock'/k)==read(P4/'solo/Resume/evidence'/k) for k in clock),'clock')
    print('PASS 2235 originals and restored, 3-file patch, 2235 revised, 149 loopback units, 252 + 201 + 34 assertions, 15 clock processes')
    if not unsealed:
        archive=listing(HERE/'evidence.sha256')
        check(HERE,archive)
        check(AG,listing(HERE/'player.sha256'))
        for k,h in archive.items():
            if k.startswith('evidence/'): need(sha(case/k[9:])==h,k)
        need(sha(HERE/'Fix.patch')==PATCH,'archived patch')
        print('PASS',len(archive),'records',FINAL)


if __name__=='__main__': verify(WORK)
