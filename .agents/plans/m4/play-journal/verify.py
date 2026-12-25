"""Run the journal against a verified, private copy of the 17:36 runtime. Offline only."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from apply import HERE, M4, TMP, install


def method(text, start, end):
    return text[text.index(start):text.index(end, text.index(start))]


def main():
    root = TMP / 'm4-play-journal'
    if root.resolve() != root:
        raise ValueError('Expected unlinked test directory')
    root.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='run-', dir=root))
    os.environ.update(TMP=str(work), TEMP=str(work), TMPDIR=str(work))
    print(work, flush=True)
    original = TMP / 'm4-join-review'
    manifest = (original / 'inputs.json').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != '3b3620b46fa22fb39e5ceab3e0edc6b94756420c1c9dc852f2f9b69955ef2991':
        raise ValueError('Review the 17:36 manifest')
    project = work / 'Project'
    for name, digest in json.loads(manifest)['files'].items():
        if name != 'Assets/Data/CombatConfig.json' and not (name.startswith('Assets/Scripts/') and name.endswith('.cs')):
            continue
        data = (original / 'Project' / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(name)
        target = project / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    templates = work / 'templates'
    templates.mkdir()
    join = M4 / 'unity-join'
    for src in join.glob('*.cs.in'):
        (templates / src.name).write_bytes(src.read_bytes())
    adventure = project / 'Assets/Scripts/Adventure'
    for module in ['play-routes', 'play-practice', 'play-journal']:
        apply = runpy.run_path(str(M4 / module / 'apply.py'))['install']
        apply(templates)
        apply(adventure)
    try:
        install(templates)
        raise AssertionError('Double installation')
    except ValueError as e:
        if str(e) != 'Already installed':
            raise
    for src in templates.glob('*.cs.in'):
        if not src.name.startswith('Build') and src.read_bytes() != (adventure / src.stem).read_bytes():
            raise ValueError('Template mismatch: ' + src.name)
    print('PASS template and generated copy match; duplicate rejected', flush=True)
    compile_offline = runpy.run_path(str(join / 'run.py'))['compile_offline']
    compile_offline.__globals__.update(WORK=work, PROJECT=project)
    compile_offline()
    # Exercise the actual menu dispatch and input gate. Only drawing, hardware and other tabs are stubs.
    main = (adventure / 'M4Game.cs').read_text(encoding='utf-8')
    hud = (adventure / 'CampaignHud.cs').read_text(encoding='utf-8')
    menu = (HERE / 'Headless.cs.in').read_text(encoding='utf-8')
    menu = menu.replace('// UPDATE', method(main, '        void Update()', '        void DrawStage()'))
    menu = menu.replace('// TOWN', method(hud, '        void TownHud()', '        void Skills()'))
    (work / 'Menu.cs').write_text(menu + '\n' + (HERE / 'JournalHud.cs.inc').read_text(encoding='utf-8'), encoding='utf-8')
    adapter = (join / 'Probe.cs').read_text(encoding='utf-8').split('public static class CampaignProbe')[0]
    (work / 'Keyboard.cs').write_text(adapter, encoding='utf-8')
    subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', '-Work', work], check=True)


if __name__ == '__main__':
    main()
