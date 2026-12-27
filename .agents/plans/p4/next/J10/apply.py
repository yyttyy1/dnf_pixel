"""Install the J10 workshop on a private J16 copy of the J07 campaign."""
import argparse
from pathlib import Path

here = Path(__file__).resolve().parent
baseline = here.parents[3] / 'tmp/p4-j07/Project'
folder = Path('Assets/Campaign/Runtime/Features/forge')


def patched(project, relative, diff):
    path = project/relative
    if path.resolve() != path or path.stat().st_nlink > 1:
        raise ValueError('Not a private copy: ' + str(path))
    text = path.read_text(encoding='utf-8')
    patch = diff.read_text(encoding='utf-8').split('\n@@ ')
    if len(patch) < 2 or patch[0].splitlines() != [f'--- a/{relative.as_posix()}', f'+++ b/{relative.as_posix()}']:
        raise ValueError('Unexpected patch target: ' + str(diff))
    for hunk in patch[1:]:
        lines = hunk.splitlines()[1:]
        old = ''.join(line[1:] + '\n' for line in lines if line.startswith((' ', '-')))
        new = ''.join(line[1:] + '\n' for line in lines if line.startswith((' ', '+')))
        if text.count(old) != 1:
            raise ValueError('Missing or ambiguous anchor: ' + old)
        text = text.replace(old, new)
    endings = '\r\n' if b'\r\n' in path.read_bytes() else '\n'
    return text.replace('\n',endings).encode('utf-8')


def apply(project):
    project = Path(project).resolve(strict=True)
    if project in (here.parents[4], baseline.resolve()) or (project/folder).resolve() != project/folder:
        raise ValueError('J10 needs a private candidate')
    files = {project/folder/name: (here/folder/name).read_bytes() for name in
             ('ForgeRoute.cs', 'ForgeRouteHud.cs', 'ForgeRoute.cs.meta', 'ForgeRouteHud.cs.meta')}
    if any(f.exists() or f.resolve() != f for f in files):
        raise ValueError('J10 files already present or redirected')
    hud = folder/'ForgeTrailHud.cs'
    files[project/hud] = patched(project, hud, here/'entry.patch')
    for target, data in files.items():
        target.write_bytes(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    apply(parser.parse_args().project)
