"""Reproduce the joined HUD offline; all compiler outputs and test saves stay in our own run."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from uuid import uuid4

sys.dont_write_bytecode = True
from apply import HERE, TMP, M4, install


def main():
    work = TMP / 'm4-play-gear' / ('run-' + uuid4().hex)
    if work.resolve() != work:
        raise ValueError('Linked test directory')
    templates = work / 'templates'
    templates.mkdir(parents=True)
    print(work, flush=True)
    os.environ.update(TEMP=str(work), TMP=str(work), TMPDIR=str(work))
    join = M4 / 'unity-join'
    original = TMP / 'm4-join-review'
    project = work / 'Project'
    adventure = project / 'Assets/Scripts/Adventure'
    manifest = (original / 'inputs.json').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != '3b3620b46fa22fb39e5ceab3e0edc6b94756420c1c9dc852f2f9b69955ef2991':
        raise ValueError('Review 17:36 inputs')
    for file, expected in json.loads(manifest)['files'].items():
        if file == 'Assets/Data/CombatConfig.json' or file.startswith('Assets/Scripts/') and file.endswith('.cs'):
            data = (original / 'Project' / file).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(file)
            target = project / file
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    for name in ('Campaign', 'CampaignHud', 'CampaignControls'):
        file = name + '.cs.in'
        (templates / file).write_bytes((join / file).read_bytes())
    for folder in (adventure, templates):
        for package in ('play-routes', 'play-practice'):
            runpy.run_path(str(M4 / package / 'apply.py'))['install'](folder)
        before = {f: f.read_bytes() for f in folder.glob('*.cs*')}
        install(folder)
        for f, data in before.items():
            if f.name.startswith('CampaignHud.'):
                added = b'            if (tab == 1) { GearOverview(); return; }\n'
                if f.read_bytes().replace(added, b'', 1) != data + b'\n' + (HERE / 'GearOverview.part').read_bytes():
                    raise ValueError('Unexpected HUD change outside the new branch')
            elif f.read_bytes() != data:
                raise ValueError(f)
        try:
            install(folder)
        except ValueError as e:
            if 'duplicate' not in str(e):
                raise
        else:
            raise ValueError('Duplicate applied')
    for src in templates.glob('*.cs.in'):
        if src.read_bytes() != (adventure / src.stem).read_bytes():
            raise ValueError('Install mismatch: ' + src.name)
    print('PASS routes + practice + gear, templates == Adventure; only HUD branch + partial', flush=True)
    compiler = runpy.run_path(str(join / 'run.py'))['compile_offline']
    compiler.__globals__.update(WORK=work, PROJECT=project)
    compiler()
    # Exercise the actual installed Workshop method and partial with capture-only rendering primitives.
    hud = (adventure / 'CampaignHud.cs').read_text(encoding='utf-8')
    code = hud[:hud.index('using UnityEngine;')] + 'namespace DnfPixel.Adventure { public sealed partial class M4Game {\n'
    code += hud[hud.index('        void Workshop()'):hud.index('        void PauseMenu()')] + '} }\n'
    code += hud[hud.rindex('namespace DnfPixel.Adventure'):]
    (work / 'Hud.cs').write_text(code, encoding='utf-8')
    keyboard = (join / 'Probe.cs').read_text(encoding='utf-8').split('public static class CampaignProbe')[0]
    (work / 'Keyboard.cs').write_text(keyboard, encoding='utf-8')
    subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', '-Work', work], check=True)


if __name__ == '__main__':
    main()
