import sys
sys.dont_write_bytecode=True
from recheck import WORK, HERE, RECORD, ARTIFACTS, frozen, validate, manifest, need, write, text, shutil

if __name__=='__main__':
    frozen()
    if len(sys.argv)==3 and sys.argv[1]=='--archive':
        case=(WORK/sys.argv[2]).resolve()
        need(case.parent==WORK and case.name.startswith('run-') and not RECORD.exists(),'fresh archive only')
        validate(case)
        RECORD.mkdir()
        for name in ARTIFACTS: shutil.copyfile(case/name,RECORD/name)
        write(HERE/'evidence.sha256',manifest())
    elif len(sys.argv)==1:
        need(text(HERE/'evidence.sha256')==manifest(),'J31/Fix evidence drift')
        validate(RECORD)
    else: raise SystemExit('use python -B verify.py')
