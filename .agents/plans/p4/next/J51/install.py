"""Replay only on a private J50 copy. Run before J52, then overlay the town changes."""
import argparse, shutil
from base import (ART, BASE, HERE, NEXT, PIN, RT, TEMP, WORK, Path, digest, files, j56,
                  manifest, read, require, stage, store)
from books import HOME_ART, LAB, export

CODE=RT/'Features/j51'

def scripts(project):
    folder=project/CODE
    folder.mkdir()
    dst=folder/'WornActions.cs'
    shutil.copyfile(HERE/dst.name,dst)
    for path in [folder,dst]: j56.metadata(path,project)


def apply(project,overlay=False):
    require(project.absolute()==project.resolve(strict=True),'redirected path')
    project=project.resolve()
    require(project.name=='Project' and any(project.is_relative_to(TEMP/name) for name in ('p4-j51','p4-j26')),
            'Use a disposable J50 copy under p4-j51 or p4-j26')
    require(not overlay or project.is_relative_to(TEMP/'p4-j26'),'overlay only for J26')
    lab=(project/LAB).is_file()
    mode='development' if lab else 'release'
    before=files(project)
    expected=manifest(mode)
    if overlay:
        # A town overlay can change unrelated assets, never replace any file J51 touches.
        touched=[s[6:] for s in (HERE/'J51.patch').read_text('utf8').splitlines() if s.startswith('--- a/')]
        touched.extend([str(ART/n).replace('\\','/') for n in ('hero/base.png.meta','hero/poses.json','j14/motions.json')])
        required=set(touched)|set(read(NEXT/'J50'/f'{mode}.sha256'))
        require(all(before.get(k)==expected[k] for k in required),'J50 overlay conflict')
    else: require(expected==before,'Expected exact J50 '+mode+' input')
    for path in [CODE,HOME_ART]:
        require(not (project/path).exists() and not (project/path.with_suffix('.meta')).exists(),path)
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK,WORK)
    store(project.parent/'j51-input.sha256',before)
    stage.patch(project,HERE/'J51.patch')
    scripts(project)
    export(project,lab)
    after=files(project)
    delta={k:h for k,h in after.items() if before.get(k)!=h}
    require(before.keys() <= after.keys(),'Unexpected deletion')
    store(project.parent/'j51-delta.sha256',delta)
    store(project.parent/'j51-output.sha256',after)
    require(read(HERE/f'{mode}.sha256')==delta,'J51 output drift; discard the temporary copy')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    cli.add_argument('--overlay',action='store_true')
    args=cli.parse_args()
    apply(args.project,args.overlay)
