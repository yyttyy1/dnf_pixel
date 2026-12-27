"""Stage J17, G06, G07 from their read-only source fixtures against one G50 mirror."""
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tempfile
from apply import HERE, WORK, J16, CFG, apply, verify, read, require, edit, thresholds, fingerprint

PACK = HERE.parent
J17 = run_path(str(PACK / 'J17/run.py'))


def journey(case, manifest):
    J17['stage'](case)
    edit(case / 'rules.ps1', {"'p4-j17'": "'p4-g50'"})
    progress = thresholds(read(case / 'Project' / CFG / 'Progression.csv'))
    plans = json.loads((case/'route.json').read_bytes())
    for run in plans['runs']:
        for step in run['checkpoints']:
            step['level'] = bisect_right(progress, step['xp'])
    (case/'route.json').write_bytes(json.dumps(plans, ensure_ascii=False).encode())
    for name in ('Check.cs','Matrix.cs','samples/Matrix.cs','samples/Extra.cs','samples/RescueProbe.cs','observe/RescueProbe.cs'):
        p = case/name
        text = p.read_text(encoding='utf-8-sig')
        require('P.level == 90' in text, name)
        p.write_bytes(text.replace('P.level == 90','P.level == 50').replace('Lv.90','Lv.50').encode())
    J17['manifest'](case, [*case.glob('*.*'), *case.glob('observe/*.cs'), *case.glob('samples/*.cs')], 'inputs.sha256')
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(J17['run'], case, name) for name in ('clean', 'trace', 'extra')]
        for job in jobs:
            job.result()
    after = fingerprint(case/'Project')
    require(manifest == after, 'Changed G50 during J17')
    (case/'after.sha256').write_bytes(after)
    # J17's oracle verifies the supplied candidate and its assembly manifests, not J16's old pin.
    shutil.copyfile(PACK/'J17/verify.py', case/'verify.py')
    edit(case/'verify.py', {"r['level']=='90'": "r['level']=='50'",
        'from run import HERE, WORK, EXPECTED, J07, PROJECT, digest, text, require':
        'from pathlib import Path\nHERE = Path(__file__).parent\nWORK = HERE.parent\nPROJECT = HERE / "Project"'})
    scope = {k:J17[k] for k in ('J07','digest','text','require')}
    scope['EXPECTED'] = sha256(manifest).hexdigest()
    run_path(str(case/'verify.py'), init_globals=scope)['verify'](case)


def clone_rules(case, name, manifest):
    folder = case/name
    folder.mkdir()
    (folder/'before.sha256').write_bytes(manifest)
    for line in manifest.decode().splitlines():
        h, key = line.split('  ',1)
        if key == 'Assets/Data/Campaign.json' or key.startswith('Config/Campaign/') or (
                key.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/')) and key.endswith('.cs')):
            dest = folder/key
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(case/'Project'/key, dest)
            require(sha256(dest.read_bytes()).hexdigest() == h, key)
    return folder


def economy(case, manifest):
    f = clone_rules(case, 'economy', manifest)
    for name in ('Check.cs','oracle.py','run.py'):
        shutil.copyfile(PACK/'G06'/name, f/name)
    edit(f/'Check.cs', {'Take(89)':'Take(49)', 'test.level == 90':'test.level == 50', 'P.level==88':'P.level==49',
                        'J16 is compiled':'G50 is compiled'})
    edit(f/'oracle.py', {'len(probes)==89':'len(probes)==49',
         'len(curve)==90 and curve[9::10]==[1880,7252,13530,20823,29246,38906,49917,62388,76433]':
         'len(curve)==50 and [curve[n-1] for n in (10,20,35,50)]==[1880,17043,44236,76433]'})
    sys.path.insert(0,str(f))
    try:
        tool = run_path(str(f/'run.py'))
    finally:
        sys.path.pop(0)
    tool['run'](f)
    after = fingerprint(case/'Project')
    require(manifest == after, 'Changed G50 during G06')
    (f/'after.sha256').write_bytes(after)
    run_path(str(f/'oracle.py'))['audit'](f)


def balance(case, manifest):
    f = clone_rules(case, 'balance', manifest)
    for name in ('Replay.cs','report.py','rules.ps1','inputs.txt','run.py'):
        shutil.copyfile(PACK/'G07'/name,f/name)
    edit(f/'Replay.cs', {'p.level < 30': 'p.level < def.requiredLevel'})
    edit(f/'report.py', {'[8,30,58,84]':'[8,18,31,46]', 'Matched J16:':'Matched G50:'})
    edit(f/'rules.ps1', {"'p4-g07'":repr(case.name)})
    for cmd in (['pwsh','-NoProfile','-NonInteractive','-File','rules.ps1'], [sys.executable,'-B','report.py']):
        subprocess.run(cmd,cwd=f,env=dict(os.environ,TEMP=str(f),TMP=str(f)),check=True)


def check(case, manifest):
    (case/'source.sha256').write_bytes(manifest)
    (case/'built-input.sha256').write_bytes(manifest)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(test,case,manifest) for test in (journey,economy,balance)]
        for job in jobs:
            job.result()


if __name__ == '__main__':
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, WORK)
    case = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(case,flush=True)
    orig = verify(J16,case/'Project')
    (case/'j16-before.sha256').write_bytes(orig)
    changed, manifest = apply(case/'Project')
    (case/'changes.sha256').write_bytes(changed)
    try:
        check(case,manifest)
    finally:
        after = verify(J16)
        (case/'j16-after.sha256').write_bytes(after)
        require(orig == after and manifest == fingerprint(case/'Project'), 'Inputs changed')
