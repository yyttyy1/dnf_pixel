"""Isolated J30 -> P80 -> P88.common -> P83 build, gameplay and rollback."""
import argparse
import importlib.util
import os
import shutil
from tempfile import mkdtemp
from pathlib import Path
from runpy import run_path
from install import HERE, PREP, TMP, ADV, RT, J30, apply, digest, need

WORK = TMP/'p4-prep-p83'
BASE = TMP/'p4-j30'
DATA = Path('Assets/Data/Campaign.json')
REPLAY = PREP/'P19/run.py'
REFERENCES = '9107d45210eb2be25707585963ce767fc0bfe8dc340d5ffbe78173d238577261'


def record(root):
    return {p.relative_to(root).as_posix():digest(p) for p in root.rglob('*') if p.is_file()}


def save(path, files):
    path.write_bytes(''.join(f'{pin}  {name}\n' for name,pin in sorted(files.items())).encode())
    print(path.name, len(files), digest(path), flush=True)


def runner_sources(project,folder):
    for key in [RT,Path('Assets/Scripts/Characters')]:
        for src in (project/key).rglob('*.cs'):
            copy(src,folder/src.relative_to(project))
    copy(project/DATA,folder/DATA)


def build(folder):
    project = folder/'Project'
    need(digest(BASE/'candidate.sha256') == J30, 'J30 manifest drift')
    shutil.copytree(BASE/'Project',project)
    run_path(str(PREP/'P80/join.py'))['apply'](project)
    before = record(project)
    save(folder/'v12.sha256',before)
    runner_sources(project,folder/'rollback')
    pub = run_path(str(PREP/'P88/join.py'))['common'](project,13)
    middle = record(project)
    save(folder/'public.sha256',middle)
    # Prove a late collision in the bank leaves even the earlier stage/view edits unwritten.
    trap = project/'Assets/Resources/CampaignSounds/MistFerryLamp.wav.meta'
    with trap.open('xb') as f:
        f.write(b'preexisting')
    try:
        apply(project)
        raise RuntimeError('accepted asset collision')
    except FileExistsError:
        need(trap.read_bytes()==b'preexisting','asset overwrite')
    trap.unlink()
    need(middle==record(project),'partial installation on collision')
    changed = apply(project)
    after = record(project)
    save(folder/'night.sha256',after)
    save(folder/'changes.sha256',{p.relative_to(project).as_posix():digest(p) for p in changed})
    delta = {p.relative_to(project).as_posix() for p in [*pub,*changed]}
    need(delta == {name for name in after if before.get(name) != after[name]}, 'unlisted edit')
    try:
        apply(project)
        raise RuntimeError('accepted duplicate P83')
    except ValueError as exc:
        need('duplicate hook' in str(exc),str(exc))
    need(after == record(project), 'partial duplicate')
    print('PASS input digests, overlay, collision and duplicate rejected',flush=True)
    return project


def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)


def replay(project, folder):
    need(digest(BASE/'compile.rsp')==REFERENCES and digest(REPLAY)=='f7887fb3b6d2ba942aa6c425453c6b180e44e4fe23924acdf543556eea922015','compiler drift')
    spec = importlib.util.spec_from_file_location('p19',REPLAY)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    tool.folder, tool.WORK = folder, WORK
    runner_sources(project,folder)
    for file in ('broken','repaired','Mist/mist-east','Mist/mist-west','Mist/mist-atlas','Quay/bell_quay_objects','Quay/bell_quay_walkmask'):
        key=Path('Assets/Resources/TownV02')/(file+'.bytes')
        copy(project/key,folder/key)
    copy(BASE/'compile.rsp',folder/'base.rsp')
    copy(HERE/'check.py',folder/'run.py')
    tool.build(False)
    shutil.copyfile(folder/'inputs.sha256',folder/'runtime.sha256')
    # Only the offline runner is instrumented; the earlier runtime pass above
    # compiles the unmodified candidate against the project engine references.
    def swap(key, old, new):
        file = folder/key
        data = file.read_text('utf8')
        need(data.count(old) == 1, old)
        file.write_bytes(data.replace(old,new).encode())
    for method, key in [('GetKeyDown','Down'),('GetKey','Held')]:
        swap(RT/'Input/UnityKeyboardAdapter.cs',f'UnityEngine.Input.{method}(ToKeyCode(key))', f'VoyageProbe.{key}.Contains(key)')
    visit = ADV/'MistVisit.cs'
    swap(visit,'readonly Texture2D atlas;', 'readonly bool atlas;')
    swap(visit,'TownCanvas.LoadMistAtlas();','VoyageProbe.Atlas();')
    swap(visit,'west,east,atlas != null','west,east,atlas')
    for side in ['west','east']:
        swap(visit, f'TownCanvas.Bytes("Mist/mist-{side}")', f'VoyageProbe.Map("Mist/mist-{side}")')
    swap(visit,'if (atlas) UnityEngine.Object.Destroy(atlas);','if (atlas) VoyageProbe.Closed++;')
    body = (folder/visit).read_text('utf8')
    swap(visit,body[body.index('        internal void Paint('):body.index('        public void Draw()')],
         '        internal void Paint(TownCanvas canvas) => throw new NotSupportedException();\n')
    src = (folder/ADV/'MistHud.cs').read_text('utf8')
    register = src[src.index('world.Ferries.Register('):src.index('        bool DrawMistStage()')].strip()
    copy(PREP/'P15/Verify/ExpeditionFixture.cs',folder/'Verify/ExpeditionFixture.cs')
    copy(HERE/'Verify/Replay.cs',folder/'Verify/Replay.cs')
    swap('Verify/Replay.cs','// REGISTER', register)
    run_driver(tool,folder)
    return tool


def run_driver(tool,folder):
    tool.folder=folder
    sdk=Path(os.environ['ProgramFiles'])/'dotnet'
    csc=max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs=max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    opts=['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Pairs.dll']
    opts += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted((tool.EDITOR/'Managed/UnityEngine').glob('*.dll'))]
    files=sorted(folder.rglob('*.cs'))
    save(folder/'probe.sha256',{p.relative_to(folder).as_posix():digest(p) for p in files})
    (folder/'pairs.rsp').write_text('\n'.join(opts+[f'"{p}"' for p in files]),encoding='utf-8-sig')
    (folder/'Pairs.runtimeconfig.json').write_text('{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}',encoding='utf8')
    tool.invoke('build',['dotnet',csc,'/noconfig','@pairs.rsp'])
    tool.invoke('play',['dotnet','Pairs.dll'])


def rollback(tool,folder):
    probe=folder/'probe'
    old=folder/'rollback'
    snapshots={}
    for number in range(1,9):
        name=f'trip-{number}'
        snapshots[name]=record(probe/name)
        source,=probe.glob(name+'.before-v13-*')
        dst=old/'copies'/name
        shutil.copytree(source,dst)
        need(record(source)==record(dst),'incorrect backup copy')
        copy(probe/(name+'.before.txt'),dst.with_suffix('.txt'))
    copy(HERE/'Verify/Rollback.cs',old/'Verify/Rollback.cs')
    run_driver(tool,old)
    for name,expected in snapshots.items():
        need(record(probe/name)==expected,'downgrade touched new profile')
    print('PASS all V13 profiles preserved')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, help='read-only prewired P83 Project in .agents/tmp')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve() == WORK, 'redirected work folder')
    folder = Path(mkdtemp(prefix='sail-', dir=WORK))
    print(folder,flush=True)
    project = args.project.absolute() if args.project else build(folder)
    need(project.resolve(strict=True)==project and project.is_relative_to(TMP) and project.name=='Project','isolated project required')
    watched=[HERE/'check.py',HERE/'install.py',HERE/'sources.sha256',*HERE.glob('Verify/*.cs'),REPLAY,
             PREP/'P15/Verify/ExpeditionFixture.cs',PREP/'P78/join.py',PREP/'P80/join.py',PREP/'P88/join.py',
             BASE/'compile.rsp',BASE/'candidate.sha256']
    sources={p.relative_to(TMP.parent).as_posix():digest(p) for p in watched}
    save(folder/'inputs.sha256',sources)
    tool=replay(project,folder/'probe')
    if not args.project:
        rollback(tool,folder)
    need(all(digest(TMP.parent/key)==pin for key,pin in sources.items()),'inputs drifted during verification')
