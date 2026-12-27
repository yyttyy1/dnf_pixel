"""Apply J09 in a private campaign checkout; --with-j10 also connects the rail copper map."""
import argparse, os, subprocess
from pathlib import Path

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('project', type=Path)
parser.add_argument('--with-j10', action='store_true')
args = parser.parse_args()
project = args.project.resolve(strict=True)
tmp = here.parents[3]/'tmp'
if not project.is_relative_to(tmp) or project.is_relative_to(tmp/'p4-j07'):
    raise ValueError('Only a private copy under .agents/tmp is supported.')
features = project/'Assets/Campaign/Runtime/Features'
roots = [here/'Assets']
if args.with_j10:
    if not (features/'forge/ForgeRouteHud.cs').exists(): raise ValueError('Install J10 first')
    roots.append(here/'WithJ10/Assets')
files = {project/'Assets'/p.relative_to(root):p for root in roots for p in root.rglob('*') if p.is_file()}
if any(p.exists() or p.resolve() != p for p in files): raise ValueError('Existing or redirected asset')
patch = here/'hooks.patch'
for line in patch.read_text(encoding='utf-8').splitlines():
    if line.startswith('--- a/'):
        target = project/line[6:]
        if target.resolve() != target or target.stat().st_nlink != 1: raise ValueError(str(target))
env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(project.parent))
subprocess.run(['git','apply','--whitespace=nowarn',patch],check=True,cwd=project,env=env)
if b'OfferRumorLead(next)' not in (features.parent/'Adventure/Campaign.cs').read_bytes(): raise ValueError('Patch skipped')
for target,source in files.items():
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(source.read_bytes())
print('J09 patched; added',len(files),'files')
