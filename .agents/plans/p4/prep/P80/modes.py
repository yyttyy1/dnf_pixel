"""Optional V12 expedition and solo layers; run once after P80 and before later HUD edits."""
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import argparse

base = run_path(str(Path(__file__).resolve().with_name('join.py')))
RT, need = base['RT'], base['need']
LAYERS = ('P79/join.py', 'P81/join.py', 'P82/wire.py')


def apply(project):
    project = base['private'](project)
    before = {}
    changes = {}
    with TemporaryDirectory(prefix='modes-', dir=project.parent) as tmp:
        work = Path(tmp)/'Project'
        for file in (project/RT).rglob('*.cs*'):
            need(file.resolve() == file and file.is_file() and file.stat().st_nlink == 1, file)
            key = file.relative_to(project)
            before[key] = file.read_bytes()
            (work/key).parent.mkdir(parents=True, exist_ok=True)
            (work/key).write_bytes(before[key])
        for layer in LAYERS:
            run_path(str(base['PREP']/layer))['apply'](work)
        for file in (work/RT).rglob('*.cs*'):
            key = file.relative_to(work)
            data = file.read_bytes()
            if data == before.get(key):
                continue
            dest = project/key
            need(dest.resolve() == dest and not dest.is_symlink(), dest)
            if key in before:
                need(dest.stat().st_nlink == 1 and dest.read_bytes() == before[key], dest)
            else:
                need(not dest.exists(), dest)
            changes[key] = data
    for key, data in changes.items():
        with (project/key).open('wb' if key in before else 'xb') as f:
            f.write(data)
    return [project/key for key in changes]


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    print('P80 modes:', len(apply(cli.parse_args().project)))
