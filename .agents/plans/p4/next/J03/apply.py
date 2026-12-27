"""Install J03 hunks on a private candidate, normally after G02 and G01."""
import argparse
from pathlib import Path

here = Path(__file__).resolve().parent
runtime = Path('Assets/Campaign/Runtime')
allowed = {runtime/'Adventure/CampaignHud.cs', runtime/'Features/forge/ForgeBook.cs',
           runtime/'Features/forge/ForgePage.cs', runtime/'Features/forge/ForgeTrail.cs'}


def hunks(name):
    target = None
    for line in (here/name).read_text(encoding='utf-8').splitlines(keepends=True) + ['--- end']:
        if line.startswith(('--- ', '@@ ')):
            if target and old:
                yield target, ''.join(old), ''.join(new)
            old, new = [], []
        elif line.startswith('+++ b/'):
            target = Path(line[6:].rstrip())
            if target not in allowed:
                raise ValueError('Unknown J03 patch target: '+str(target))
        else:
            if line[0] != '+': old.append(line[1:])
            if line[0] != '-': new.append(line[1:])


def apply(project, baseline=False):
    project = Path(project).resolve(strict=True)
    if project == here.parents[4] or (project/runtime).resolve() != project/runtime:
        raise ValueError('Use a private candidate, not the live project')
    pending = {}
    for file in (here/'Runtime').glob('*.cs'):
        path = project/runtime/'Features/forge'/file.name
        if path.exists():
            raise ValueError('Already installed: '+str(path))
        pending[path] = file.read_text(encoding='utf-8')
    if not baseline and not (project/runtime/'Progression/LegacyForge.cs').exists():
        raise ValueError('Apply G02 and G01 first')
    patches = ['entry.patch'] if baseline else ['entry.patch', 'growth.patch']
    for name in patches:
        for rel, old, new in hunks(name):
            path = project/rel
            if path.resolve() != path:
                raise ValueError('Redirected target: '+str(path))
            text = pending[path] if path in pending else path.read_text(encoding='utf-8')
            # The furnace button and defeat report also touch lines next to our anchors.
            if 'DrawTrail(false)' in new:
                old = '            ForgeFill(area,new Color32(24,28,44,255));\n'
                new = old + '            if (forgeTicket == null && DrawTrail(false)) return;\n'
            elif 'FirstForgeReceipt()' in new:
                old = next(line for line in old.splitlines(True) if 'Label(335,245,600' in line)
                new = next(line for line in new.splitlines(True) if 'FirstForgeReceipt()' in line)
            if text.count(old) != 1:
                raise ValueError(f'J03 anchor absent or ambiguous in {rel}: {old!r}')
            pending[path] = text.replace(old,new)
    for path, text in pending.items():
        newline = '\r\n' if path.exists() and b'\r\n' in path.read_bytes() else '\n'
        path.write_text(text, encoding='utf-8', newline=newline)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('project', type=Path)
    parser.add_argument('--baseline', action='store_true')
    opts = parser.parse_args()
    apply(opts.project, opts.baseline)
