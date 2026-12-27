"""Apply or remove a pinned layer in a new folder. Reject drift before writing."""
from extend import *
import argparse
from concurrent.futures import ThreadPoolExecutor

def replay(layer,path,undo):
    pins={'Mirror':(BASE,2063),**PINS}
    previous='Pace' if layer=='Summit' else 'Mirror'
    src,dst=(layer,previous) if undo else (previous,layer)
    need(path.resolve(strict=True)==path and path.is_relative_to(TMP) and path.name=='Project',path)
    current=confirm(path.parent,*pins[src])
    target=manifest((GAME/'Join15/Mirror' if dst=='Mirror' else HERE/dst)/'candidate.sha256',pins[dst][0])
    folder=HERE/layer
    old,updated=manifest(folder/'before.sha256'),manifest(folder/'delta.sha256')
    prior,after=(target,current) if undo else (current,target)
    need(old=={k:prior[k] for k in updated if k in prior} and prior|updated==after,'parent drift')
    supplied=old if undo else updated
    with zipfile.ZipFile(folder/('rollback.zip' if undo else 'overlay.zip')) as z:
        need(sorted(z.namelist())==sorted(supplied),'archive entries')
        blobs={k:z.read(k) for k in supplied}
        need({k:sha(b) for k,b in blobs.items()}==supplied,'archive hash')
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    out=Path(tempfile.mkdtemp(prefix='replay-',dir=WORK))/dst
    def one(k): write(out/'Project'/k,blobs[k] if k in blobs else read(path/k,current[k]))
    with ThreadPoolExecutor(6) as pool: list(pool.map(one,sorted(target)))
    write(out/'candidate.sha256',listing(target))
    confirm(out,*pins[dst])
    return out/'Project'

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('layer',choices=PINS)
    ap.add_argument('project',type=Path)
    ap.add_argument('--undo',action='store_true')
    args=ap.parse_args()
    print(replay(args.layer,args.project.absolute(),args.undo))
