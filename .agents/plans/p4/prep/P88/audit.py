"""Check the complete J30 -> V15 chain, including the payload of every rollback stage."""
import argparse
from pathlib import Path
import sys
from zipfile import ZipFile

sys.dont_write_bytecode = True
from build import HERE, TMP, WORK, TREES, digest, merge, need


def verify_chain(project, restored=None):
    project = project.absolute()
    need(project.resolve(strict=True) == project and project.is_relative_to(WORK) and project.name=='Project', project)
    for key, pin in merge.index((HERE/'inputs.sha256').read_bytes()).items():
        path = TMP.parent/key
        need(path.resolve() == path and path.is_relative_to(TMP.parent) and digest(path.read_bytes()) == pin, key)
    base = project.parent
    stages = (HERE/'stages.sha256').read_bytes()
    need((base/'stages.sha256').read_bytes() == stages,'expected all eight stages from J30')
    previous, objects = {}, set()
    for name, pin in merge.index(stages).items():
        data = (base/name).read_bytes()
        current = merge.index(data)
        need(digest(data) == pin and merge.manifest(current) == data and previous.keys() <= current.keys(), name)
        objects.update(current.values())
        changed = sum(current[key]!=value for key,value in previous.items())
        print(name,len(current),'added',len(current)-len(previous),'edited',changed)
        previous = current
    with ZipFile(base/'objects.zip') as archive:
        need(len(archive.namelist()) == len(objects) and set(archive.namelist()) == objects, 'unexpected rollback payload')
        for key in objects:
            need(digest(archive.read(key)) == key, key)
    print('Verified rollback objects:',len(objects))
    need({p.name for p in project.iterdir()} == TREES and
         merge.fingerprint(project) == (base/'candidate.sha256').read_bytes() == (base/'V15-Archives.sha256').read_bytes(),project)
    if restored:
        folder = restored.absolute()
        need(folder.resolve(strict=True) == folder and folder.is_relative_to(WORK) and folder.name=='Project' and
             merge.fingerprint(folder) == (base/'V14.sha256').read_bytes(), 'V14 rollback mismatch')
        print('PASS clean V14 restore')
    print('PASS pinned J30 -> V15-Archives',digest(merge.manifest(previous)))


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    cli.add_argument('--restored',type=Path,help='optional clean V14 rollback Project')
    args=cli.parse_args()
    verify_chain(args.project,args.restored)
