"""Replay P52, or check one unpacked folder read-only with --mods <parent of Mods>."""
import argparse
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
WORK = HERE.parents[3] / 'tmp/p4-prep-p52'
P51 = runpy.run_path(str(PREP/'P51/verify_packs.py'))
PROJECT = P51['BASE'] / 'Project'
RT = P51['RT']
MONO = P51['MONO']
CODE = HERE/'Runtime/Features/townMods'


def compile_loader(case, entry):
    locks = P51['manifest']()
    p33 = P51['P33']
    source = PREP/'P51/Runtime/Features/residents'
    manifest = case/'SkinModManifest.cs'
    manifest.write_text(P51['expose']((p33/manifest.name).read_text('utf8')), 'utf8')
    table = case/'ResidentModAtlas.cs'
    table.write_text(P51['atlas'](PROJECT), 'utf8')
    files = [manifest, table, source/'ResidentModStore.cs', source/'ResidentModChoice.cs',
             p33/'SkinModFiles.cs', p33/'SkinModPng.cs', CODE/'TownModStore.cs',
             P51['trusted'](PROJECT, locks, RT/'Progression/SaveJson.cs')]
    subprocess.run([MONO, P51['CSC'], '-nologo', '-out:Check.exe', *files, *entry], cwd=case, check=True)
    return P51['trusted'](PROJECT, locks, Path('Assets/Resources/TownV02/town_base.bytes'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mods', type=Path, help='Directory containing Mods/Towns')
    args = p.parse_args()
    if sys.flags.optimize:
        raise ValueError('Assertions required')
    WORK.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='replay-', dir=WORK))
    print(case, flush=True)
    if args.mods:
        base = compile_loader(case, [HERE/'PackCheck.cs'])
        sys.exit(subprocess.run([MONO, 'Check.exe', base, args.mods.resolve()], cwd=case).returncode)
    from checks import run
    run(case, compile_loader, MONO)
