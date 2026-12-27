"""Check Guide.patch on a pinned J23 mirror, then verify lessons with J25/Skills tables."""
from pathlib import Path
from runpy import run_path
from hashlib import sha256
import os, shutil, subprocess, tempfile

HERE = Path(__file__).resolve().parent
PACKS = HERE.parents[1]
TEMP = HERE.parents[4] / 'tmp'
WORK = TEMP / 'p4-j25-guide'
BASE = TEMP / 'p4-j23'
RT = Path('Assets/Campaign/Runtime')
PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run():
    source = BASE/'candidate.sha256'
    assert digest(source) == PIN and WORK.resolve() == WORK
    WORK.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(case, flush=True)
    runtime = case/RT
    copied = {}
    for line in source.read_text('utf8').splitlines():
        expected, name = line.split('  ', 1)
        if name != 'Assets/Data/Campaign.json' and not (name.endswith('.cs') and name.startswith(
                ('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            continue
        dest = case/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE/'Project'/name, dest)
        assert digest(dest) == expected, name
        copied[name] = expected
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TEMP=str(case), TMP=str(case))
    subprocess.run(['git','apply','--no-index','--whitespace=error',str(HERE/'Guide.patch')],
                   cwd=case, env=env, check=True)
    changed = {p.relative_to(case).as_posix():digest(p) for p in (case/'Assets').rglob('*')
               if p.is_file() and digest(p) != copied.get(p.relative_to(case).as_posix())}
    assert len(changed) == 7 and all(k.startswith(tuple(f'{RT.as_posix()}/Features/{f}/'
            for f in ('guide','codex','report'))) for k in changed)
    (case/'changes.sha256').write_bytes(''.join(f'{changed[k]}  {k}\n' for k in sorted(changed)).encode())
    compile_campaign = run_path(str(PACKS/'J16/merge.py'))['compile_campaign']
    compile_campaign.__globals__.update(RT=runtime, WORK=case)
    compile_campaign()
    # Only the two choice table providers differ from J23 on the executable probe pass.
    extra = {}
    for spec in (HERE/'skills.sha256').read_text('utf8').splitlines():
        expected, rel = spec.split('  ', 1)
        assert rel in ('Progression/SummonGrowth.cs', 'Combat/SummonPact.cs')
        src = next(p for p in (TEMP/'p4-j25-skills/Project'/RT/rel, WORK/'run-oj4g8fjl'/RT/rel)
                   if p.is_file() and digest(p) == expected)
        shutil.copyfile(src, runtime/rel)
        extra[rel] = digest(runtime/rel)
    shutil.copyfile(HERE/'Check.cs', case/'Check.cs')
    (case/'skills.sha256').write_bytes(''.join(f'{h}  {name}\n' for name,h in extra.items()).encode())
    run_path(str(PACKS/'G08/check.py'))['compile_and_run'](case)
    for artifact in ('skills.sha256', 'lessons.tsv', 'changes.sha256'):
        assert digest(case/artifact) == digest(HERE/artifact), artifact
    assert digest(source) == PIN
    print('PASS', len(copied), 'pinned inputs, Guide.patch:', digest(HERE/'Guide.patch'))


if __name__ == '__main__':
    run()
