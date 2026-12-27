"""Build J30's real lobby, map, transport and battle with synthetic local profiles."""
import argparse
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from join import HERE, RT, TMP, J30, PIN, apply, digest, manifest, need

WORK = TMP/'p4-prep-p79'
P78 = TMP/'p4-prep-p78'
V11 = 'f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50'
DRIVER = '7eeb8ea46853eb0227b3923f0ba33e338dc794398fbe5b3f12a42cecf9edc0ba'


def checked(path, value):
    raw = path.read_bytes()
    need(digest(raw) == value, path)
    return raw


def write_manifest(path, rows):
    path.write_bytes(''.join(f'{v}  {k}\n' for k,v in sorted(rows.items())).encode())


def build(case):
    project = case/'Project'
    base = manifest(J30/'candidate.sha256', PIN)
    rows = manifest(P78/'candidate.sha256', V11)
    need(base.keys() <= rows.keys(), 'P78 missing J30 inputs')
    for name,h in rows.items():
        if not (name.startswith('Assets/Resources/') or name.startswith('Assets/Campaign/Runtime/') or
                name == 'Assets/Data/Campaign.json'):
            continue
        path = project/name
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(checked(P78/'Project'/name,h))
    conflict = project/RT/'Eraser/RaidHudCues.cs'
    original = conflict.read_bytes()
    conflict.write_bytes(original+b'// conflict\n')
    try:
        apply(project)
        raise AssertionError('unexpectedly installed on conflict')
    except ValueError as e:
        need('conflict: Eraser/RaidHudCues' in str(e),e)
        need(not (project/RT/'Adventure/ExpeditionForms.cs').exists(),'partial install')
        conflict.write_bytes(original)
    diff = apply(project)
    write_manifest(case/'delta.sha256',diff)
    if (HERE/'delta.sha256').exists():
        need((case/'delta.sha256').read_bytes()==(HERE/'delta.sha256').read_bytes(), 'delta drift')
    tool = HERE.parents[1]/'next/J56'
    checked(tool/'check.py','17486525a73521312cd0b24ba90543de86e1b042d437f292f4ba5a0093b36488')
    sys.path.insert(0,str(tool))
    runpy.run_path(str(tool/'check.py'))['compile_campaign'](project, True)
    return diff


def rollback(case, diff):
    # Reconstruct the pre-install runtime in a sibling, preserving the verified test build.
    rows = manifest(P78/'candidate.sha256', V11)
    restored = {}
    for path in (case/'Project'/RT).rglob('*'):
        if not path.is_file():
            continue
        name = path.relative_to(case/'Project').as_posix()
        if name in diff:
            checked(path,diff[name])
            if name not in rows:
                continue
            raw = checked(P78/'Project'/name,rows[name])
        else:
            raw = path.read_bytes()
        dest = case/'rollback'/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(raw)
        restored[name] = digest(dest.read_bytes())
    need(restored=={k:h for k,h in rows.items() if k.startswith(RT.as_posix()+'/')},'rollback drift')
    write_manifest(case/'rollback.sha256',restored)
    print('PASS restored',len(restored),'runtime files')


def probe(case):
    project = case/'Project'
    runtime = project/RT
    sources = []
    for name,h in manifest(J30/'compiled.sha256',DRIVER).items():
        if name.startswith('Project/'):
            sources.append(case/name)
            continue
        raw = checked(J30/name,h)
        if name == 'J30Probe.cs':
            text = raw.decode().replace('sealed class Loopback','sealed partial class Loopback')
            text = text.replace('Loopback.Run();','Loopback.Forms();')
            text = text.replace('Open(team+i,', 'Open(folder+team+i,')
            text = text.replace('if(job=="summoner"', 'if (legacy) profile.unlockedSkills.RemoveAll(SwordForms.Includes);\n                if(job=="summoner"')
            (case/name).write_bytes(text.encode())
            sources.append(case/name)
        elif name != 'Observer.cs':
            sources.append(J30/name)
    sources += [runtime/(name+'.cs') for name in ['Adventure/JournalTasks','Adventure/ExpeditionForms','Features/bounty/BountyBook',
        'Combat/SwordDrillView','Combat/SwordForms','Features/sword/SwordYard','Eraser/LockedSlots',
        'Features/j52/SummonPose','Features/j52/SignalTable','Features/hero/BattleHeroPose']]
    sources += [f for f in sorted((runtime/'SideHunts').rglob('*.cs')) if f.name!='HuntView.cs']
    sources.append(HERE/'Verify/Forms.cs')
    write_manifest(case/'compiled.sha256',{f.relative_to(TMP.parent).as_posix():digest(f.read_bytes()) for f in sources})
    sdk, parent = subprocess.check_output(['dotnet','--list-sdks'],text=True).splitlines()[-1].split(' [')
    sdk = Path(parent[:-1])/sdk
    refs = sorted((sdk.parents[1]/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe',
            '/out:Probe.dll','/main:DnfPixel.Adventure.J30Probe']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))]
    args += [f'"{p}"' for p in sources]
    (case/'probe.rsp').write_bytes(('\n'.join(args)+'\n').encode())
    (case/'Probe.runtimeconfig.json').write_text('{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}',encoding='utf8')
    subprocess.run(['dotnet',sdk/'Roslyn/bincore/csc.dll','@probe.rsp'],cwd=case,check=True)
    with (case/'results.txt').open('wb') as out:
        try: subprocess.run(['dotnet','Probe.dll'],cwd=case,check=True,stdout=out,stderr=-2,timeout=160)
        finally: print((case/'results.txt').read_text('utf8')[-2400:],flush=True)


if __name__ == '__main__':
    opt = argparse.ArgumentParser(description=__doc__)
    opt.add_argument('--project',type=Path,help='read-only check of a previously integrated prep copy')
    args = opt.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,WORK)
    case = Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(case,flush=True)
    if args.project:
        src = args.project.resolve(strict=True)
        need(src.name=='Project' and src.is_relative_to(TMP) and src.relative_to(TMP).parts[0].startswith('p4-prep-'),src)
        for folder in ['Assets/Resources',RT,'Assets/Data']:
            shutil.copytree(src/folder,case/'Project'/folder)
    else:
        diff = build(case)
    probe(case)
    if not args.project:
        rollback(case,diff)
