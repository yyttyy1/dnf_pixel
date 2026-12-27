"""Install the optional chorus stack on a disposable P80 copy; leave P80 itself untouched."""
import argparse
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')


def apply(project):
    project = Path(project).absolute()
    if (project.name!='Project' or project.resolve(strict=True)!=project or not project.is_relative_to(TMP)
            or not project.relative_to(TMP).parts[0].startswith('p4-prep-p') or
            any((p/'candidate.sha256').exists() for p in [project,*project.parents] if p.is_relative_to(TMP))):
        raise ValueError('Expected an unfrozen, independent .agents/tmp/p4-prep-p*/.../Project')
    if (project/'Assets/Resources/P4/p97').exists(): raise ValueError('P97 already present')
    for name in ('Adventure/CampaignRange.cs','Adventure/SkillBookHud.cs','Combat/OrderState.cs'):
        if not (project/RT/name).is_file(): raise ValueError('Missing P80 layer: '+name)
    # Stage only code and import template; collision and context checks run before any writes.
    with TemporaryDirectory(prefix='chorus-',dir=project.parent) as folder:
        stage = Path(folder)/'Project'
        old = {}
        template = project/'Assets/Resources/P4/j52/summoner/page0.png.meta'
        for path in [template,*sorted((project/RT).rglob('*.cs'))]:
            if path.resolve(strict=True)!=path or path.stat().st_nlink!=1: raise ValueError(path)
            rel = path.relative_to(project)
            old[rel] = path.read_bytes()
            (stage/rel).parent.mkdir(parents=True,exist_ok=True)
            (stage/rel).write_bytes(old[rel])
        for name in ('P94','P99','P95','P97','P98'):
            install = run_path(str(HERE.parent/name/'wire.py'))['apply']
            touched = install(stage, **({'with_hud':'book'} if name=='P94' else {}))
            if not touched: raise ValueError('Missing increment: '+name)
        changes = {}
        for src in sorted(stage.rglob('*')):
            if not src.is_file(): continue
            rel = src.relative_to(stage)
            data = src.read_bytes()
            if data==old.get(rel): continue
            dest = project/rel
            if dest.resolve()!=dest or dest.is_symlink(): raise ValueError(dest)
            if rel in old:
                if dest.stat().st_nlink!=1 or dest.read_bytes()!=old[rel]: raise ValueError('Drift: '+str(rel))
            elif dest.exists(): raise ValueError('Collision: '+str(rel))
            changes[dest] = data
    for dest,data in changes.items():
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('wb' if dest.relative_to(project) in old else 'xb') as out: out.write(data)
    return list(changes)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path)
    print('P95 chorus:',len(apply(p.parse_args().project)),'files')
