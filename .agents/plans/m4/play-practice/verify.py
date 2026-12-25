"""Copy only 17:36 runtime sources and config. No Unity launch or player profile access."""
import hashlib
import json
import runpy
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOIN = HERE.parent / 'unity-join'
TEMP = HERE.parents[2] / 'tmp'
WORK = TEMP / 'm4-play-practice'
ORIGINAL = TEMP / 'm4-join-review'


def main():
    if WORK.resolve() != WORK:
        raise ValueError('Expected private temp directory')
    WORK.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=WORK, prefix='run-')).resolve()
    print('Private folder:', work, flush=True)
    project = work / 'Project'
    manifest = (ORIGINAL / 'inputs.json').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != '3b3620b46fa22fb39e5ceab3e0edc6b94756420c1c9dc852f2f9b69955ef2991':
        raise ValueError('Review 17:36 manifest')
    for name, expected in json.loads(manifest)['files'].items():
        if name != 'Assets/Data/CombatConfig.json' and not (name.startswith('Assets/Scripts/') and name.endswith('.cs')):
            continue
        data = (ORIGINAL / 'Project' / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(name)
        target = project / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
    install = runpy.run_path(str(HERE / 'apply.py'))['install']
    templates = work / 'templates'
    templates.mkdir()
    for stem in ['Campaign', 'CampaignControls', 'CampaignHud']:
        name = stem + '.cs.in'
        (templates / name).write_bytes((JOIN / name).read_bytes())
    install(templates)
    adventure = project / 'Assets/Scripts/Adventure'
    install(adventure)
    for p in templates.glob('*.cs.in'):
        if p.read_bytes() != (adventure / p.stem).read_bytes():
            raise ValueError('Template mismatch: ' + p.name)
    compile_offline = runpy.run_path(str(JOIN / 'run.py'))['compile_offline']
    compile_offline.__globals__.update(WORK=work, PROJECT=project)
    compile_offline()
    subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', '-Project', project], check=True)


if __name__ == '__main__':
    main()
