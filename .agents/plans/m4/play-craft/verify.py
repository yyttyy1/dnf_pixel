"""Compile and drive the workshop in a new private 17:36 campaign copy. No editor or player."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from apply import HERE, M4, TMP, install


def main():
    base = TMP / 'm4-play-craft'
    if base.resolve() != base:
        raise ValueError('Linked work directory')
    base.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=base, prefix='run-'))
    print('Private copy:', work, flush=True)
    os.environ.update(TMP=str(work), TEMP=str(work), TMPDIR=str(work))
    project = work / 'Project'
    old = TMP / 'm4-join-review'
    manifest = (old / 'inputs.json').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != '3b3620b46fa22fb39e5ceab3e0edc6b94756420c1c9dc852f2f9b69955ef2991':
        raise ValueError('Review old assembly manifest')
    for name, expected in json.loads(manifest)['files'].items():
        if name != 'Assets/Data/CombatConfig.json' and not (name.startswith('Assets/Scripts/') and name.endswith('.cs')):
            continue
        data = (old / 'Project' / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(name)
        target = project / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    templates = work / 'templates'
    templates.mkdir()
    for stem in ('Campaign', 'CampaignControls', 'CampaignHud'):
        name = stem + '.cs.in'
        (templates / name).write_bytes((M4 / 'unity-join' / name).read_bytes())
    adventure = project / 'Assets/Scripts/Adventure'
    install(templates)
    install(adventure)
    for p in templates.glob('*.cs.in'):
        if p.read_bytes() != (adventure / p.stem).read_bytes():
            raise ValueError('Template mismatch: ' + p.name)
    for denied in [templates, M4 / 'unity-join', TMP / 'm4-join-review', TMP / 'm4-unity-join']:
        try:
            install(denied)
        except ValueError:
            continue
        raise ValueError('Unexpected installation allowed')
    print('PASS .cs.in / .cs parity and guards', flush=True)
    for name in ('play-routes', 'play-practice'):
        runpy.run_path(str(M4 / name / 'apply.py'))['install'](adventure)
    compile_offline = runpy.run_path(str(M4 / 'unity-join/run.py'))['compile_offline']
    compile_offline.__globals__.update(WORK=work, PROJECT=project)
    compile_offline()
    if '--compile-only' not in sys.argv:
        subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', '-Work', work], check=True)


if __name__ == '__main__':
    main()
