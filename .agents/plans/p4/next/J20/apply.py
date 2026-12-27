"""Install J20 on a G50 staging copy only. G08 supplies SummonGrowth.cs."""
import argparse
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')


def apply(project):
    project = project.resolve(strict=True)
    if not any(project.is_relative_to(TEMP / d) for d in ('p4-j20', 'p4-j21', 'p4-j23', 'p4-g08')):
        raise ValueError('J20 requires an isolated staging copy')
    if 'MaxLevel = 50;' not in (project / RT / 'Progression/ProgressionCatalog.cs').read_text('utf8'):
        raise ValueError('Apply G50 first')
    added = [(src, project / src.relative_to(HERE)) for src in (HERE / RT).rglob('*') if src.is_file()]
    if any(dst.exists() or dst.resolve() != dst for _, dst in added):
        raise ValueError('Conflicting J20 destination')
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(TEMP))
    for args in (['--check'], [], ['--reverse','--check']):
        subprocess.run(['git','apply','--no-index',*args,HERE/'J20.patch'], cwd=project, env=env, check=True)
    for src, dst in added:
        with dst.open('xb') as out:
            out.write(src.read_bytes())
    print('J20 installed:', project, flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    apply(cli.parse_args().project)
