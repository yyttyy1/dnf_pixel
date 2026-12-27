"""Install the J50 delta in a new isolated, pinned J23 Project. Use --lab only for development."""
import argparse
import shutil
from stage import BASE, NEXT, RT, HERE, TEMP, WORK, Path, digest, files, read, require, patch, store
from pack import j56, bindings, pack

PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
CODE = RT/'Features/j50'


def scripts(project):
    j56.code(project)
    patch(project,HERE/'J50.patch')
    dst = project/CODE
    dst.mkdir()
    j56.metadata(dst,project)
    shutil.copyfile(NEXT/'J46/Projection.cs',dst/'HandProjection.cs')
    rows = '\n'.join('            hand.Register("{classId}","{itemId}","{visualId}","{rig}");'.format(**r)
                     for r in bindings())
    for name in ('WornAppearance.cs','WornHud.cs','WornBook.cs','LayeredHeroSprites.cs'):
        data = (HERE/name).read_text('utf8').replace('            // J46/visuals.csv',rows)
        (dst/name).write_bytes(data.encode())
    for f in dst.glob('*.cs'): j56.metadata(f,project)


def apply(project,lab=False):
    project = project.resolve(strict=True)
    require(project.name=='Project' and any(project.is_relative_to(TEMP/d) for d in ('p4-j50','p4-j51','p4-j52','p4-j26')),
            'Use a disposable J23 clone in p4-j50/51/52/26')
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK,WORK)
    before = files(project)
    require(before=={**read(BASE.parent/'built-input.sha256'),**read(NEXT/'J23/changes.sha256')},'Expected J23 input')
    manifest = project.parent/'j50-input.sha256'
    store(manifest,before)
    require(digest(manifest)==PIN,'Unrecognized J23 build')
    scripts(project)
    j56.resources(project,lab)
    pack(project)
    after = files(project)
    require(before.keys() <= after.keys(),'unexpected deletion')
    delta = {k:v for k,v in after.items() if before.get(k)!=v}
    expected = HERE/('development.sha256' if lab else 'release.sha256')
    require(delta==read(expected),'Unexpected J50 delta; discard this isolated copy')
    store(project.parent/'j50-delta.sha256',delta)
    store(project.parent/'j50-output.sha256',after)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('--lab',action='store_true')
    args = parser.parse_args()
    apply(args.project,args.lab)
