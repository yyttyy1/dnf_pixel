"""Isolated M3 Unity trial. Run with Python from any directory on the project PC."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from PIL import Image

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[5]
TMP = ROOT / '.agents/tmp/town-unity-trial'
PROJECT = TMP / 'Project'
ASSEMBLY = OUT.parent / 'assembly'
ART = Path('Assets/Art/World/DuskTown')
HUD = Path('Assets/Scripts/Adventure/M3TownHud.cs')
SCENE = Path('Assets/Scenes/DuskTown.unity')
UNITY = Path('D:/Unity/2022.3.62f3/Editor/Unity.exe')
PATCH = OUT.parent / 'hud-trial/M3TownHud.patch'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def apply_hud():
    # Apply the peer's single exact hunk to the disposable copy, without touching any git tree.
    lines = PATCH.read_text(encoding='utf8').splitlines(keepends=True)
    i, = [i for i, line in enumerate(lines) if line.startswith('@@ ')]
    hunk = lines[i + 1:]
    old, new = [''.join(line[1:] for line in hunk if line[0] in (' ', op)) for op in '-+']
    before = (ROOT / HUD).read_text(encoding='utf8')
    assert old and new and before.count(old) == 1
    (PROJECT / HUD).write_text(before.replace(old, new), encoding='utf8', newline='\n')


def stage(patch=False, observer=False):
    if not (ROOT / SCENE).is_file() or not UNITY.is_file():
        raise RuntimeError('Unity 2022.3.62f3 or scene missing')
    if not PROJECT.resolve().is_relative_to((ROOT / '.agents/tmp').resolve()) or (PROJECT / 'Temp/UnityLockfile').exists():
        raise RuntimeError('Unsafe path or busy project')
    manifest = json.loads((ASSEMBLY / 'runtime-manifest.json').read_text(encoding='utf8'))
    assert len(manifest['files']) == 8 and manifest['provenanceSha256'] == sha(ASSEMBLY / 'provenance.json')
    files = {f['name']: f for f in manifest['files']}
    assert set(files) == {p.name for p in (ROOT / ART).glob('town_*.png')}
    inputs = {}
    patterns = ['ProjectSettings/*', 'Assets/Scripts/**/*.cs', 'Assets/Editor/BuildDuskTown.cs',
                'Assets/Editor/M3PlayModeSmoke.cs', SCENE.as_posix(), 'Assets/Data/CombatConfig.json',
                'Assets/Art/Characters/Swordsman/**/*.png', 'Assets/Art/Characters/Swordsman/Hero*',
                'Assets/Art/Training/TrainingDummy.png', ART.as_posix() + '/*.png']
    for pattern in patterns:
        for src in ROOT.glob(pattern):
            if src.is_file() and src.suffix != '.meta':
                inputs[src.relative_to(ROOT)] = src
                if src.is_relative_to(ROOT / 'Assets'):
                    while src != ROOT / 'Assets':
                        meta = src.with_name(src.name + '.meta')
                        inputs[meta.relative_to(ROOT)] = meta
                        src = src.parent
    records = []
    for name, row in files.items():
        src = ASSEMBLY / 'exports' / name
        image = Image.open(src)
        assert sha(src) == row['fileSha256'] and image.mode == 'RGBA' and image.size == (640, 360)
        assert hashlib.sha256(image.tobytes()).hexdigest() == row['rgbaSha256']
        target = ART / name
        meta = ROOT / ART / (name + '.meta')
        guid = re.search('^guid: (.+)$', meta.read_text(), re.M)[1]
        assert guid in (ROOT / SCENE).read_text(encoding='utf8')
        records.append(dict(name=name, guid=guid, meta=sha(meta), old=sha(ROOT / target), new=sha(src)))
        inputs[target] = src
    assert Image.open(inputs[ART / 'town_base.png']).getpixel((68, 236)) == (111, 114, 86, 255)
    for target, src in inputs.items():
        dest = PROJECT / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists() or sha(dest) != sha(src):
            shutil.copyfile(src, dest)
    modules = 'animation audio imageconversion imgui jsonserialize physics physics2d screencapture ui'
    packages = {'com.unity.modules.' + key: '1.0.0' for key in modules.split()}
    packages.update({'com.unity.ugui': '1.0.0', 'com.unity.2d.sprite': '1.0.0'})
    write(PROJECT / 'Packages/manifest.json', {'dependencies': packages})
    if patch:
        apply_hud()
    hud_used = sha(PROJECT / HUD)
    if observer:
        code = (PROJECT / HUD).read_text(encoding='utf8')
        # Hidden players may skip IMGUI Repaint entirely. During a separate synchronous
        # DrawTownChrome pass, record draw arguments before Unity's GUI-only boundary.
        for draw in ('GUI.Box(rect, "", style)', 'GUI.DrawTexture(rect, texture)', 'GUI.Label(rect, text ?? "", style)'):
            assert code.count('=> ' + draw + ';') == 1
            arg = 'rect, text' if draw.startswith('GUI.Label') else 'rect'
            code = code.replace('=> ' + draw + ';', '{ if (!TrialPlayer.Observe(' + arg + ')) ' + draw + '; }')
        assert code.count('if (GUI.Button(new Rect(') >= 2
        code = code.replace('if (GUI.Button(new Rect(', 'if (!TrialPlayer.Record && GUI.Button(new Rect(', 2)
        (PROJECT / HUD).write_text(code, encoding='utf8', newline='\n')
    for src in OUT.glob('*.cs.in'):
        dest = PROJECT / 'Assets' / ('Editor' if 'Editor' in src.name else '') / src.stem
        shutil.copyfile(src, dest)
    write(TMP / 'fingerprint.json', dict(manifest=sha(ASSEMBLY / 'runtime-manifest.json'),
        scene=sha(ROOT / SCENE), config=sha(ROOT / 'Assets/Data/CombatConfig.json'),
        hudSource=sha(ROOT / HUD), hudPatch=sha(PATCH) if patch else None, hudUsed=hud_used, hudWithObserver=sha(PROJECT / HUD) if observer else None,
        packages=packages, inputs={path.as_posix(): sha(src) for path, src in sorted(inputs.items())},
        files=records))


def execute(name, cmd):
    work = TMP / name
    work.mkdir(parents=True, exist_ok=True)
    args = [str(x) for x in cmd] + ['-batchmode', '-logFile', str(work / 'unity.log'),
        '-save-path', str(work / 'save.json'), '-input-settings-path', str(work / 'input.json'),
        '-trial-folder', str(work)]
    print('Running', name, flush=True)
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    process = subprocess.run(args, cwd=PROJECT, startupinfo=startup, timeout=450 if cmd[0] == UNITY else 60)
    print('Exit', process.returncode, 'log', work / 'unity.log', flush=True)
    process.check_returncode()
    return work


def editor(name, entry, quit=False):
    return execute(name, [UNITY, '-projectPath', PROJECT, '-executeMethod', entry] + (['-quit'] if quit else []))


def rules():
    tmp = TMP / 'rules'
    tmp.mkdir(parents=True, exist_ok=True)
    commands = [['node', 'Tools/export-config.mjs', '--check']]
    commands.extend(['pwsh', '-NoProfile', '-File', f'Tools/Tests/Run-{name}Tests.ps1']
                    for name in ['M3', 'Input', 'Combat', 'Progression'])
    results = []
    for cmd in commands:
        proc = subprocess.run(cmd, cwd=ROOT, env=dict(os.environ, TEMP=str(tmp), TMP=str(tmp)),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf8', errors='replace')
        print(cmd, proc.returncode, flush=True)
        if proc.returncode:
            print(ascii(proc.stdout))
        proc.check_returncode()
        results.append(dict(cmd=cmd, exit=proc.returncode, output=proc.stdout.splitlines()))
    write(TMP / 'rules.json', results)


def player(label):
    exe = PROJECT / 'Builds/DuskTown/DnfPixelM3.exe'
    smoke = label + '-m3'
    report = TMP / smoke / 'smoke.txt'
    execute(smoke, [exe, '-m3-smoke', report])
    assert report.read_text(encoding='utf8').startswith('PASS M3 build smoke')
    for w, h in [(1280,720), (640,360)]:
        work = execute(label + '-' + str(w), [exe, '-trial-player', '-screen-fullscreen', '0', '-runInBackground',
                       '-screen-width', w, '-screen-height', h])
        image = Image.open(work / f'town-{w}.png').convert('RGB')
        assert image.size == (w,h) and image.getpixel((68*w//640,236*w//640)) == (111,114,86)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('task', choices=['rules', 'smoke', 'play', 'build', 'player', 'verify'])
    parser.add_argument('--hud', action='store_true')
    args = parser.parse_args()
    if args.task in ('smoke', 'play', 'build'):
        stage(args.hud, args.task == 'build')
    label = args.task + '-' + str(time.time_ns())
    if args.task == 'smoke':
        editor(label, 'DnfPixel.EditorTools.M3PlayModeSmoke.Run')
    if args.task == 'play':
        editor(label, 'TrialEditor.Run')
    if args.task == 'build':
        editor(label, 'DnfPixel.EditorTools.BuildDuskTown.Windows', True)
    if args.task == 'player':
        player(label)
    if args.task == 'rules':
        rules()
    if args.task == 'verify':
        stage(True)
        editor(label + '-play', 'TrialEditor.Run')
        stage(True, True)
        editor(label + '-build', 'DnfPixel.EditorTools.BuildDuskTown.Windows', True)
        player(label)
