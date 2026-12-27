"""Build and play the V15 mirror layer against an isolated snapshot. No engine process."""
import argparse, importlib.util, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from hashlib import sha256

sys.dont_write_bytecode = True
from join import HERE, PREP, TMP, RT, ADV, SOUNDS, TEX, checked, install_mirror, install_review

WORK = TMP / 'p4-prep-p85'
P80 = TMP / 'p4-prep-p80/build-ad63cws_'
P80_PIN = 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'
J30_PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
TOWN = Path('Assets/Resources/TownV02')
def module(path):
    spec = importlib.util.spec_from_file_location(path.parent.name + '_' + path.stem, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def snapshot(root):
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


def manifest(rows):
    return ''.join(f'{h}  {name}\n' for name, h in sorted(rows.items())).encode()


def prepare(case):
    project = case / 'Project'
    checked(TMP / 'p4-j30/candidate.sha256', J30_PIN)
    raw = checked(P80 / 'candidate.sha256', P80_PIN)
    extras = {TEX, SOUNDS / 'UiConfirm.wav.meta', Path('Assets/Data/Campaign.json'),
              *(TOWN / (n + '.bytes') for n in ['broken', 'repaired', 'Quay/bell_quay_objects', 'Quay/bell_quay_walkmask'])}
    for row in raw.decode().splitlines():
        h, name = row.split('  ', 1)
        if Path(name) not in extras and not (name.endswith('.cs') and name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/'))):
            continue
        dest = project / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(checked(P80 / 'Project' / name, h))
    return project


def playback(project):
    p19 = module(PREP / 'P19/run.py')
    p19.WORK, p19.folder = WORK, project
    for src in (HERE / 'Verify').glob('*.cs'):
        p19.put(project / src.name, src)
    p19.put(project / 'ExpeditionFixture.cs', PREP / 'P15/Verify/ExpeditionFixture.cs',
            'e6f79b613f3746b7e81f7140128ffcd8e07c2c009c21cba74f69bfd06013c062')
    for file in [ADV/'MirrorVisit.cs', ADV/'MirrorStore.cs', ADV/'FerryHud.cs', ADV/'HallReviewHud.cs',
                 ADV/'MirrorFocus.cs', RT/'Features/keepsake_display/KeepsakeArt.cs']:
        text = (project / file).read_text('utf8').replace('internal interface IMirrorFence { void ClearEdges(); }', '')
        for old, new in [('UnityEngine', 'Stage'), ('M4Game', 'ViewGame'), ('TownCanvas','ViewCanvas'), ('WornBook','PoseLog')]:
            text = text.replace(old, new)
        (project / ('Probe'+file.name)).write_bytes(text.encode())
    # Compile the UI recorder separately from the unmodified production library.
    sdk = Path(p19.os.environ['ProgramFiles']) / 'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args = ['/nologo','/nostdlib+','/utf8output','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Probe.dll']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))+sorted((p19.EDITOR/'Managed/UnityEngine').glob('*.dll'))]
    router = project / RT / 'Input/InputRouter.cs'
    (project / 'Inject.cs').write_bytes(router.read_bytes().replace(b'UnityKeyboardAdapter.',b'Stage.Keyboard.'))
    args += [f'"{p}"' for p in sorted(project.rglob('*.cs')) if p!=router]
    (project/'probe.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    cfg = {'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (project/'Probe.runtimeconfig.json').write_bytes(json.dumps(cfg).encode())
    p19.invoke('probe',['dotnet',csc,'/noconfig','@probe.rsp'])
    p19.invoke('play',['dotnet','Probe.dll'])


def run(case, phase):
    project = prepare(case)
    p19 = module(PREP / 'P19/run.py')
    p19.WORK, p19.folder = WORK, project
    public = module(PREP / 'P88/join.py')
    public.common(project, 15)
    before = snapshot(project)
    if phase == 'core':
        install_mirror(project)
        install_review(project)
    else:
        import join
        join.apply(project)
    after = snapshot(project)
    changes = {k: v for k, v in after.items() if before.get(k) != v}
    print(len(changes), 'changes', sha256(manifest(changes)).hexdigest(), flush=True)
    (case / 'delta.sha256').write_bytes(manifest(changes))
    (case / 'wired.sha256').write_bytes(manifest(after))
    p19.put(project / 'base.rsp', P80 / 'compile.rsp')
    p19.put(project / 'run.py', HERE / 'check.py')
    p19.build(False)
    if phase == 'full':
        playback(project)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=['core', 'full'], default='full')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Bad scratch path')
    case = Path(tempfile.mkdtemp(dir=WORK, prefix='test-'))
    print(case, flush=True)
    run(case, args.phase)
