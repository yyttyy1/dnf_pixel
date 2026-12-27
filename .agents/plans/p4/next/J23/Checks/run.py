"""Read-only J23 checks. Run from the project root with -B and a pinned --sha256."""
import argparse
import hashlib
from pathlib import Path
from runpy import run_path
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
PACKS = HERE.parents[1]
TEMP = HERE.parents[4] / 'tmp'
PRIVATE = TEMP / 'p4-j23-checks'
SOURCE = TEMP / 'p4-j23/Project'
RT = Path('Assets/Campaign/Runtime')
LEVELS = Path('Config/Campaign/Progression.csv')
J16 = run_path(str(PACKS/'J16/Checks/run.py'))
fingerprint, manifest, require = [J16[k] for k in ('fingerprint','manifest','require')]


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def text(file):
    return file.read_text(encoding='utf-8-sig')


def create_case():
    require(PRIVATE.resolve() == PRIVATE, 'redirected output')
    PRIVATE.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-',dir=PRIVATE))
    print(case,flush=True)
    return case


def compile_rules(case, project):
    old = TEMP / 'p4-j16/Project' / LEVELS
    require(sha(old)=='13a2d3ec627225d1629238f7e3e908b19a32221d2167956f8e0631d1ef687a5e', 'J16 XP source')
    require(sha(project/LEVELS)=='21f0f8da0b170415e7d050550b394d7726710929789bf8b4bfeabc19f38c8027', 'G50 XP source')
    shutil.copyfile(old,case/'old.csv')
    scripts = [*sorted((project/RT).rglob('*.cs')), *sorted((project/'Assets/Scripts/Characters').glob('*.cs'))]
    for src in scripts:
        dest = case/src.relative_to(project)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dest)
    print(f'{len(scripts)} campaign + character C# files',flush=True)
    for name in ('RosterCheck.cs','MigrationCheck.cs','RecoveryCheck.cs'):
        shutil.copyfile(PACKS/'J20'/name,case/'Assets'/name)
    page = text(project/RT/'Features/forge/ForgePage.cs')
    fields = page[page.index('        Texture2D forgeTiles'):page.index('        GUIStyle forgeText')]
    method = page[page.index('        void ForgeTile('):page.index('        void DrawForge(')]
    shim = text(PACKS/'J57/Probe.cs').replace('    // INSERT_FORTILE',fields+method)
    check = text(HERE/'Check.cs')
    shutil.copyfile(HERE/'MotionCheck.cs',case/'Assets/MotionCheck.cs')
    canvas = text(project/RT/'Adventure/SummonTownMotion.cs')
    methods = canvas[canvas.index('        readonly Dictionary<string,Texture2D> summonPages'):canvas.rindex('\n    }')]
    town = text(HERE/'TownProbe.cs').replace('    // INSERT_DRAW',methods)
    (case/'Assets/TownProbe.cs').write_bytes(town.encode())
    battle = text(project/RT/'Adventure/SummonArt.cs')
    ground = battle[battle.index('        Sprite Ground('):].split('\n        }',1)[0]+'\n        }'
    require('GroundFrame(' in ground,'missing battle motion sampler')
    capture = text(HERE/'GroundProbe.cs').replace('    // INSERT_GROUND',ground)
    (case/'Assets/GroundProbe.cs').write_bytes(capture.encode())
    (case/'Check.cs').write_bytes((check+'\n'+shim).encode())
    inputs = [*sorted((case/'Assets').rglob('*.cs')),case/'Check.cs',case/'old.csv']
    (case/'compiled.sha256').write_bytes(manifest({p.relative_to(case).as_posix():sha(p) for p in inputs}))
    run_path(str(PACKS/'G08/check.py'))['compile_and_run'](case)


def run(pin):
    from resources import audit
    case = create_case()
    project = case/'Project'
    listing = SOURCE.parent/'candidate.sha256'
    require(sha(listing)==pin,'candidate manifest changed')
    before = fingerprint(SOURCE, project)
    require(before==listing.read_bytes()==fingerprint(project),'candidate or private mirror drift')
    (case/'source.sha256').write_bytes(before)
    print(f'{len(before.splitlines())} files, SHA-256 {pin}', flush=True)
    audit(project,case)
    compile_rules(case,project)
    require(before==fingerprint(project)==fingerprint(SOURCE)==listing.read_bytes(),'source changed, discard run')
    note = f'J23 PASS {pin}: {len(before.splitlines())} files, exact mirror, candidate unchanged; compiled inputs {sha(case/"compiled.sha256")}\n'
    reports = [note.strip(),text(case/'resources.txt').strip(),*(s for s in text(case/'run.log').splitlines() if s)]
    (case/'checks.txt').write_bytes(('\n'.join(reports)+'\n').encode())
    (case/'pass.txt').write_bytes(note.encode())
    print(note,end='')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sha256',required=True)
    run(parser.parse_args().sha256.lower())
