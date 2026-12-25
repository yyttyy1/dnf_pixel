"""Stage verified sources, compare both patch formats, compile offline and exercise the controls."""
from pathlib import Path
from uuid import uuid4
import hashlib
import json
import runpy
import subprocess
import sys

sys.dont_write_bytecode = True
from apply import HERE, M4, TMP, install


def main():
    work = TMP / 'm4-play-rescue' / ('run-' + uuid4().hex)
    if work.resolve() != work:
        raise ValueError('Linked output directory')
    work.mkdir(parents=True)
    print('Private folder:', work, flush=True)
    join = M4 / 'unity-join'
    original = TMP / 'm4-join-review'
    manifest = (original / 'inputs.json').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != '3b3620b46fa22fb39e5ceab3e0edc6b94756420c1c9dc852f2f9b69955ef2991':
        raise ValueError('Review the 17:36 manifest')
    project = work / 'Project'
    for name, expected in json.loads(manifest)['files'].items():
        if name != 'Assets/Data/CombatConfig.json' and not (name.startswith('Assets/Scripts/') and name.endswith('.cs')):
            continue
        data = (original / 'Project' / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(name)
        target = project / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)

    templates = work / 'templates'
    templates.mkdir()
    for stem in ('Campaign', 'CampaignControls', 'CampaignHud'):
        name = stem + '.cs.in'
        (templates / name).write_bytes((join / name).read_bytes())
    adventure = project / 'Assets/Scripts/Adventure'
    for package in ('play-routes', 'play-practice'):
        patch = runpy.run_path(str(M4 / package / 'apply.py'))['install']
        patch(templates)
        patch(adventure)
    for folder in (templates, adventure):
        install(folder)
        try:
            install(folder)
        except ValueError as error:
            if 'already installed' not in str(error):
                raise
        else:
            raise AssertionError('Duplicate install accepted')
    for p in templates.glob('*.cs.in'):
        if p.read_bytes() != (adventure / p.stem).read_bytes():
            raise AssertionError('Template mismatch: ' + p.name)
    print('PASS .cs/.cs.in byte parity; duplicate refused', flush=True)
    compile_offline = runpy.run_path(str(join / 'run.py'))['compile_offline']
    compile_offline.__globals__.update(WORK=work, PROJECT=project)
    compile_offline()
    subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', '-Assets', project / 'Assets'], check=True)


if __name__ == '__main__':
    main()
